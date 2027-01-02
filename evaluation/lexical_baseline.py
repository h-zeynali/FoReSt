"""Measure both production lexical search paths on labeled bilingual fixtures."""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from fastapi.testclient import TestClient

from evaluation.local_documents import NOTES, SOURCES
from evaluation.retrieval import (
    CONTEXT,
    PREVIEW,
    Case,
    evaluate_case,
    get,
    post,
    project,
    score,
    seed_pack,
)
from forest import create_app

# Keys double as relative file paths and provide stable evidence labels.
STATEMENTS = {
    "facilities.md": NOTES["Facilities"],
    "hardware.md": NOTES["Hardware"],
    "crc-10g.txt": NOTES["Mixed"],
    "crc-1g.txt": "CRC 1G passed.",
    "disconnects.txt": "ارتباط مدام قطع و وصل شد.",
    "latency.md": "High latency on the 10G link.",
    "packet-loss.md": "Packet loss on the 10G link.",
    "receiver.md": "FPGA-417 receiver calibration complete.",
    "simulator.md": "FPGA-471 simulator replay complete.",
    "home.txt": "بیمهٔ آتش‌سوزی منزل تمدید شد.",
}
RAW_ONLY = "raw-only.txt"
RAW_TEXT = "inspectionmarker"
DOCUMENTS = STATEMENTS | {RAW_ONLY: RAW_TEXT}
ACTIVITY = "Bilingual benchmark"


@dataclass(frozen=True)
class Query:
    id: str
    direction: str
    terms: str
    expected: tuple[str, ...] = ()
    similar: tuple[str, ...] = ()
    wrong_person: tuple[str, ...] = ()

    def for_path(self, pack=False):
        expected = () if pack and self.expected == (RAW_ONLY,) else self.expected
        return Case(self.id, ACTIVITY, self.terms, expected, self.wrong_person)


QUERIES = (
    Query("crc", "mixed", "CRC", ("crc-10g.txt", "crc-1g.txt")),
    Query("exact-speed", "mixed", "CRC 10G", ("crc-10g.txt",), ("crc-1g.txt",)),
    Query("exact-id", "en-en", "FPGA-417", ("receiver.md",), ("simulator.md",)),
    Query(
        "same-name",
        "en-en",
        "Alex Morgan",
        ("hardware.md",),
        wrong_person=("facilities.md",),
    ),
    Query("mixed-script", "mixed", "كريمي 10G", ("crc-10g.txt",)),
    Query("english-synonym", "en-en", "oscilloscope", ("hardware.md",)),
    Query("persian-paraphrase", "fa-fa", "ناپایداری شبکه", ("disconnects.txt",)),
    Query("persian-exact", "fa-fa", "تمدید شد", ("home.txt",)),
    Query(
        "persian-to-english",
        "fa-en",
        "افت بسته",
        ("packet-loss.md",),
        ("latency.md",),
    ),
    Query(
        "english-to-persian", "en-fa", "intermittent disconnects", ("disconnects.txt",)
    ),
    Query("no-evidence", "en-en", "inspectionunicorn"),
    Query("source-only", "en-en", RAW_TEXT, (RAW_ONLY,)),
)


def seed_sources(api, root):
    root.mkdir()
    for path, content in DOCUMENTS.items():
        (root / path).write_bytes(f"Local notes\r\n{content}\r\n".encode())
    source = post(
        api,
        SOURCES,
        {
            "root": str(root),
            "kind": "folder",
            "name": "Bilingual benchmark",
            "recursive": False,
            "formats": ["md", "txt"],
        },
    )
    url = f"{SOURCES}/{source['id']}"
    scanned = post(
        api,
        url + "/scan",
        {"generation": source["generation"], "decision": "approve"},
    )
    request = {"approved": True, "generation": scanned["generation"]}
    captures = {
        path: post(
            api,
            url + "/import",
            {
                **request,
                "path": path,
                "digest": scanned["files"][path]["digest"],
                "first": 2,
                "last": 2,
            },
        )["id"]
        for path in STATEMENTS
    }
    return url, scanned, captures


def source_case(api, url, request, query):
    data = post(api, url + "/search", {**request, "query": query.terms})
    matches = data["matches"]
    paths = [match["path"] for match in matches]
    return dict(
        score(query.for_path(), paths),
        id=query.id,
        results=[{"path": m["path"], "line": m["line"]} for m in matches],
        trace_errors=[
            m["path"]
            for m in matches
            if m["line"] != 2 or DOCUMENTS.get(m["path"]) != m["text"]
        ],
        coverage={key: data[key] for key in ("checked", "skipped", "limited")},
    )


def evaluate_lexical(root: Path, *, timings=None):
    with TestClient(
        create_app(root / "evaluation.sqlite3"),
        base_url="http://127.0.0.1",
        headers={"X-Forest": "1"},
    ) as api:
        folder = root / "notes"
        url, source, captures = seed_sources(api, folder)
        request = {"approved": True, "generation": source["generation"]}
        lab, archive = project(api, "Lab"), project(api, "Archive")
        pack_id, evidence = seed_pack(
            api,
            lab,
            ACTIVITY,
            {key: ("observation", text) for key, text in STATEMENTS.items()},
            sources=captures,
        )
        version = get(api, CONTEXT, lab)["packs"][0]["version"]

        def state():
            return (
                get(api, "/api/captures"),
                get(api, CONTEXT, lab),
                get(api, "/api/ai-desk", lab),
            )

        before = state()
        paths = {path: path.read_bytes() for path in folder.iterdir()}
        sources, packs = [], []
        for query in QUERIES:
            common = {
                "query": query.terms,
                "direction": query.direction,
                "similar": list(query.similar),
            }
            start = perf_counter()
            sources.append({**source_case(api, url, request, query), **common})
            if timings is not None:
                timings["sources"].append(perf_counter() - start)
            start = perf_counter()
            result = evaluate_case(api, lab, query.for_path(True), pack_id, evidence)
            if timings is not None:
                timings["context_pack"].append(perf_counter() - start)
            result["results"] = [
                {"label": label, "version": version, "revision": evidence[label]["rev"]}
                for label in result["selected"]
                if label in evidence
            ]
            packs.append({**result, **common})

        def rejection(path, body, scope=None):
            response = api.post(path, json=body, headers=scope)
            return {"status": response.status_code, "detail": response.json()["detail"]}

        search = {**request, "query": "CRC"}
        source_checks = {
            "unapproved": rejection(url + "/search", {**search, "approved": False}),
            "stale_scan": rejection(url + "/search", {**search, "generation": 0}),
            "unlisted_file": rejection(
                url + "/search", {**search, "path": "absent.txt"}
            ),
        }
        changed = folder / "crc-10g.txt"
        changed.write_bytes(paths[changed] + b"Changed after scan\r\n")
        stale = post(api, url + "/search", {**search, "path": changed.name})
        source_checks["changed_file"] = {
            "checked": stale["checked"],
            "skipped": stale["skipped"],
            "matches": stale["matches"],
        }
        changed.write_bytes(paths[changed])
        post(api, url + "/lifecycle", {**request, "action": "disable"})
        source_checks["disabled"] = rejection(
            url + "/search", {**search, "generation": source["generation"] + 1}
        )
        pack_checks = {
            "foreign_project": rejection(
                PREVIEW, {"pack": pack_id, "prompt": "CRC", "selection": {}}, archive
            ),
        }
        return {
            "sources": {"cases": sources, "access_checks": source_checks},
            "context_pack": {"cases": packs, "access_checks": pack_checks},
            "original_files_preserved": paths
            == {path: path.read_bytes() for path in folder.iterdir()},
            "captures_pack_and_requests_preserved": before == state(),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json", action="store_true", help="Include full evidence references"
    )
    args = parser.parse_args()
    with TemporaryDirectory(prefix="forest-lexical-baseline-") as directory:
        report = evaluate_lexical(Path(directory))
    if args.json:
        print(json.dumps(report, indent=2))
        return
    for name in ("sources", "context_pack"):
        section = report[name]
        print(name)
        for case in section["cases"]:
            print(
                f"  {case['id']:<22} top 3: {case['hits_at_k']}/{len(case['expected'])}"
                f" | selected: {', '.join(case['selected']) or '-'}"
                f" | unexpected: {', '.join(case['unexpected']) or '-'}"
            )
        print(f"  Access checks: {section['access_checks']}")
    for key in ("original_files_preserved", "captures_pack_and_requests_preserved"):
        print(f"{key}: {report[key]}")


if __name__ == "__main__":
    main()
