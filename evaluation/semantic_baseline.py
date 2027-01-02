"""Compare offline E5 Small and lexical search on the stage 4A fixtures."""

import argparse
import json
import platform
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from sqlite3 import connect
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from fastapi.testclient import TestClient

from evaluation.e5_small import REVISION, E5Small
from evaluation.lexical_baseline import (
    ACTIVITY,
    DOCUMENTS,
    QUERIES,
    RAW_ONLY,
    STATEMENTS,
    evaluate_lexical,
    seed_sources,
)
from evaluation.retrieval import CONTEXT, get, post, project, score, seed_pack
from forest import create_app


def file_passages(api, url, source, paths):
    for path in paths:
        entry = source["files"].get(path)
        if entry is None:
            continue
        response = api.post(
            url + "/preview",
            json={
                "approved": True,
                "generation": source["generation"],
                "path": path,
                "digest": entry["digest"],
            },
        )
        if response.status_code in (404, 409, 422):
            continue
        response.raise_for_status()
        # The fixture places its labeled witness on line two.
        text = response.json()[1].rstrip("\r\n")
        yield path, text, {"path": path, "line": 2, "digest": entry["digest"]}


def pack_passages(api, scope, pack_id, labels):
    state = get(api, CONTEXT, scope)
    pack = next((p for p in state["packs"] if p["id"] == pack_id), None)
    if pack is None:
        return
    for row in state["items"]:
        rev = row["rev"]
        if rev in pack["revisions"] and rev in labels:
            yield (
                labels[rev],
                row["text"],
                {"version": pack["version"], "revision": rev},
            )


class Vectors:
    def __init__(self, encoder, disk=None):
        self.encoder = encoder
        self.disk = disk
        self.memory = {}
        self.hits = 0
        self.misses = 0

    def passage(self, route, label, text, locator):
        key = sha256(
            json.dumps(
                [self.encoder.fingerprints, route, label, text, locator],
                sort_keys=True,
            ).encode()
        ).hexdigest()
        if self.disk is None:
            vector = self.memory.get(key)
        else:
            row = self.disk.execute(
                "SELECT vector FROM forest_e5_vectors WHERE key=?", (key,)
            ).fetchone()
            vector = json.loads(row[0]) if row else None
        if vector is not None:
            self.hits += 1
            return vector
        self.misses += 1
        vector = self.encoder.encode("passage", text)
        if self.disk is None:
            self.memory[key] = vector
        else:
            with self.disk:
                self.disk.execute(
                    "INSERT OR IGNORE INTO forest_e5_vectors VALUES (?,?)",
                    (key, json.dumps(vector)),
                )
        return vector


def rank(vectors, route, passages, terms):
    if not passages:
        return []
    query = vectors.encoder.encode("query", terms)
    ranked = []
    for label, text, locator in passages:
        vector = vectors.passage(route, label, text, locator)
        similarity = sum(a * b for a, b in zip(vector, query, strict=True))
        ranked.append({"label": label, "similarity": round(similarity, 6), **locator})
    return sorted(ranked, key=lambda row: (-row["similarity"], row["label"]))[:3]


def compare(vectors, route, passages, baseline):
    cases = []
    for query, lexical in zip(QUERIES, baseline["cases"], strict=True):
        start = perf_counter()
        ranked = rank(vectors, route, passages, query.terms)
        elapsed = perf_counter() - start
        labels = [r["label"] for r in ranked]
        case = query.for_path(pack=route == "context_pack")
        coverage = lexical.get("coverage")
        complete = coverage is None or (
            coverage["checked"] and not coverage["skipped"] and not coverage["limited"]
        )
        recovered = [
            label for label in labels if complete and label in lexical["missing_at_k"]
        ]
        cases.append(
            {
                **score(case, labels),
                "id": query.id,
                "direction": query.direction,
                "results": ranked,
                "lexical_top3": lexical["selected"][:3],
                "recovered": recovered,
                "similar_in_top3": [
                    label for label in labels if label in query.similar
                ],
                "conditional_would_run": bool(
                    complete and passages and not lexical["selected"]
                ),
                "seconds": elapsed,
            }
        )
    return {
        "cases": cases,
        "hybrid_gate": any(case["recovered"] for case in cases),
        "conditional_calls": sum(case["conditional_would_run"] for case in cases),
        "conditional_missed": [
            case["id"]
            for case in cases
            if case["recovered"] and not case["conditional_would_run"]
        ],
    }


def run(root, encoder, *, cache_file=None):
    disk = cache_file is not None
    import psutil

    control = root / "lexical"
    control.mkdir()
    lexical_timings = {route: [] for route in ("sources", "context_pack")}
    baseline = evaluate_lexical(control, timings=lexical_timings)
    with TestClient(
        create_app(root / "evaluation.sqlite3"),
        base_url="http://127.0.0.1",
        headers={"X-Forest": "1"},
    ) as api:
        folder = root / "notes"
        url, source, captures = seed_sources(api, folder)
        lab, archive = project(api, "Lab"), project(api, "Archive")
        pack_id, rows = seed_pack(
            api,
            lab,
            ACTIVITY,
            {key: ("observation", text) for key, text in STATEMENTS.items()},
            sources=captures,
        )
        labels = {row["rev"]: label for label, row in rows.items()}
        paths = tuple(DOCUMENTS)
        source_rows = list(file_passages(api, url, source, paths))
        pack_rows = list(pack_passages(api, lab, pack_id, labels))
        report = {}
        process = psutil.Process()
        memory_before = process.memory_info().rss
        with closing(connect(cache_file if disk else ":memory:")) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS forest_e5_vectors(key TEXT PRIMARY KEY, vector TEXT NOT NULL)"
            )
            vectors = Vectors(encoder, db if disk else None)
            for route, passages in (
                ("sources", source_rows),
                ("context_pack", pack_rows),
            ):
                first = compare(vectors, route, passages, baseline[route])
                start = perf_counter()
                warm = compare(vectors, route, passages, baseline[route])
                first["repeat_seconds"] = perf_counter() - start
                first["lexical_median_query_seconds"] = median(lexical_timings[route])
                first["lexical_top3_hits"] = sum(
                    row["hits_at_k"] for row in baseline[route]["cases"]
                )
                first["semantic_top3_hits"] = sum(
                    row["hits_at_k"] for row in first["cases"]
                )
                first["semantic_unexpected"] = sum(
                    len(row["unexpected"]) for row in first["cases"]
                )
                first["repeat_median_query_seconds"] = median(
                    case["seconds"] for case in warm["cases"]
                )
                first["repeat_ranking_equal"] = all(
                    a["results"] == b["results"]
                    for a, b in zip(first["cases"], warm["cases"], strict=True)
                )
                report[route] = first
        if disk:
            with closing(connect(cache_file)) as reopened:
                cache = Vectors(encoder, reopened)
                for route, passages in (
                    ("sources", source_rows),
                    ("context_pack", pack_rows),
                ):
                    for label, text, locator in passages:
                        cache.passage(route, label, text, locator)
                report["disk_reopen_hits"] = cache.hits

        changed = folder / "crc-10g.txt"
        changed.write_bytes(b"Changed after scan")
        stale = list(file_passages(api, url, source, (changed.name,)))
        current = next(
            row for row in get(api, "/api/sources") if row["id"] == source["id"]
        )
        disabled = post(
            api,
            url + "/lifecycle",
            {
                "approved": True,
                "generation": current["generation"],
                "action": "disable",
            },
        )
        enabled = post(
            api,
            url + "/lifecycle",
            {
                "approved": True,
                "generation": disabled["generation"],
                "action": "enable",
            },
        )
        report["boundary_checks"] = {
            "changed_file_blocked": not stale,
            "disabled_source_blocked": not list(
                file_passages(api, url, disabled, paths)
            ),
            "needs_approved_rescan": not list(file_passages(api, url, enabled, paths)),
            "foreign_pack_blocked": not list(
                pack_passages(api, archive, pack_id, labels)
            ),
            "raw_only_absent_from_pack": all(
                label != RAW_ONLY for label, _, _ in pack_rows
            ),
        }
        info = process.memory_info()
        report["resources"] = {
            "platform": platform.platform(),
            "cache": "disk" if disk else "ram",
            "model_load_seconds": encoder.load_seconds,
            "initial_rss_bytes": memory_before,
            "final_rss_bytes": info.rss,
            "process_peak_rss_bytes": getattr(info, "peak_wset", None),
            "passage_cache_hits": vectors.hits,
            "passage_cache_misses": vectors.misses,
            "model_revision": REVISION,
            "artifact_sha256": encoder.fingerprints,
        }
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--cache", choices=("ram", "disk"), default="ram")
    parser.add_argument(
        "--cache-file", type=Path, help="Reuse a disposable disk cache across runs"
    )
    args = parser.parse_args()
    if args.cache_file and args.cache != "disk":
        parser.error("--cache-file requires --cache disk")
    encoder = E5Small(args.model_dir)
    with TemporaryDirectory(prefix="forest-semantic-evaluation-") as directory:
        cache_file = (
            (args.cache_file or Path(directory) / "vectors.sqlite3")
            if args.cache == "disk"
            else None
        )
        print(
            json.dumps(run(Path(directory), encoder, cache_file=cache_file), indent=2)
        )


if __name__ == "__main__":
    main()
