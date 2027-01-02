"""Evaluate pack retrieval over explicitly imported synthetic Markdown excerpts."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from evaluation.retrieval import (
    CONTEXT,
    PREVIEW,
    Case,
    evaluate_case,
    get,
    post,
    project,
    seed_pack,
)
from forest import create_app

SOURCES = "/api/sources"
NOTES = {
    "Facilities": "Alex Morgan Facilities checked the elevator.",
    "Hardware": "Alex Morgan Hardware calibrated the bench scope.",
    "Mixed": "\u06a9\u0631\u06cc\u0645\u06cc CRC 10G passed.",
}
UNIMPORTED = "raw-only-marker"
CASES = (
    Case("same-name", "notes", "Alex Morgan", ("Hardware",), ("Facilities",)),
    Case(
        "reviewed-name",
        "notes",
        "Alex Morgan",
        ("Hardware",),
        ("Facilities",),
        pin=("Hardware",),
        exclude=("Facilities",),
    ),
    Case("mixed-script", "notes", "\u0643\u0631\u064a\u0645\u064a 10G", ("Mixed",)),
    Case("synonym-gap", "notes", "oscilloscope", ("Hardware",)),
    Case("unimported-line", "notes", UNIMPORTED, ()),
)


def import_notes(api, root, kind, notes):
    root.mkdir()
    for key, text in notes.items():
        (root / f"{key}.md").write_bytes(f"{UNIMPORTED}\r\n{text}\r\n".encode())

    registration = post(
        api,
        SOURCES,
        {"root": str(root), "kind": kind, "name": kind, "recursive": False},
    )
    url = f"{SOURCES}/{registration['id']}"
    scanned = post(
        api,
        url + "/scan",
        {
            "generation": registration["generation"],
            "decision": "approve",
        },
    )
    captures = {}
    for key in notes:
        path = f"{key}.md"
        digest = scanned["files"][path]["digest"]
        result = post(
            api,
            url + "/import",
            {
                "approved": True,
                "generation": scanned["generation"],
                "path": path,
                "digest": digest,
                "first": 2,
                "last": 2,
            },
        )
        captures[key] = result["id"], digest
    originals = {row["id"]: row for row in get(api, "/api/captures")}
    return registration["id"], {
        key: (originals[identity], digest)
        for key, (identity, digest) in captures.items()
    }


def saved_pack(api, scope, activity, notes, captures):
    return seed_pack(
        api,
        scope,
        activity,
        {key: ("observation", text) for key, text in notes.items()},
        sources={key: row["id"] for key, (row, _) in captures.items()},
    )


def quotation(pack, revision):
    return {
        "pack": pack,
        "prompt": "Review the selected evidence",
        "selection": {
            "terms": "",
            "quotes": [
                {"rev": revision, "first": 1, "last": 1, "path": True},
            ],
        },
    }


def verify_boundaries(api, lab, archive, pack, evidence, captures, foreign, source):
    rev = evidence["Mixed"]["rev"]
    quote = quotation(pack, rev)
    preview = post(api, PREVIEW, quote, lab)
    captured, digest = captures["Mixed"]
    provenance = {
        "capture_matches": preview["manifest"]["sources"].get(str(rev))
        == captured["id"],
        "locator_matches": f"Mixed.md · L2-2 · SHA256 {digest}" in captured["origin"],
        "quote_matches": (
            f"[E1] Historical excerpt · Mixed.md for K{rev} · lines 1-1\n{NOTES['Mixed']}\r\n"
            in preview["material"]
        ),
        "unimported_line_absent": UNIMPORTED not in preview["material"],
    }
    unrelated = api.post(PREVIEW, json={**quote, "pack": foreign}, headers=lab)
    swapped = api.post(PREVIEW, json=quote, headers=archive)

    current = next(row for row in get(api, SOURCES) if row["id"] == source)
    post(
        api,
        f"{SOURCES}/{source}/lifecycle",
        {
            "approved": True,
            "action": "disable",
            "generation": current["generation"],
        },
    )
    denied = api.post(PREVIEW, json=quote, headers=lab)
    retained = evaluate_case(api, lab, CASES[2], pack, evidence)
    return {
        "provenance": provenance,
        "foreign_pack": [unrelated.status_code, unrelated.json().get("detail")],
        "foreign_project": [swapped.status_code, swapped.json().get("detail")],
        "revoked_quote": [denied.status_code, denied.json().get("detail")],
        "saved_statement_after_revocation": retained["selected"],
    }


def evaluate_documents(root: Path):
    with TestClient(
        create_app(root / "evaluation.sqlite3"),
        base_url="http://127.0.0.1",
        headers={"X-Forest": "1"},
    ) as api:
        lab, archive = project(api, "Lab"), project(api, "Archive")
        _, folder = import_notes(
            api,
            root / "notes",
            "folder",
            {key: NOTES[key] for key in ("Facilities", "Hardware")},
        )
        source, vault = import_notes(
            api, root / "vault", "obsidian", {"Mixed": NOTES["Mixed"]}
        )
        other = {"Foreign": "Alex Morgan Hardware checked a different bench scope."}
        _, foreign_captures = import_notes(api, root / "archive", "folder", other)
        captures = folder | vault
        pack, evidence = saved_pack(api, lab, "Review", NOTES, captures)
        foreign, _ = saved_pack(api, archive, "Review", other, foreign_captures)

        def state():
            return [
                get(api, CONTEXT, lab),
                get(api, CONTEXT, archive),
                get(api, "/api/captures"),
                get(api, "/api/ai-desk", lab),
                get(api, "/api/ai-desk", archive),
            ]

        before = state()
        paths = {path: path.read_bytes() for path in root.glob("*/*.md")}
        cases = [evaluate_case(api, lab, case, pack, evidence) for case in CASES]
        boundaries = verify_boundaries(
            api, lab, archive, pack, evidence, captures, foreign, source
        )
        return {
            "cases": cases,
            **boundaries,
            "pack_capture_and_request_state_preserved": before == state(),
            "original_files_preserved": paths
            == {path: path.read_bytes() for path in root.glob("*/*.md")},
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json", action="store_true", help="Print the full scorecard as JSON"
    )
    args = parser.parse_args()
    with TemporaryDirectory(prefix="forest-document-evaluation-") as directory:
        report = evaluate_documents(Path(directory))
    if args.json:
        print(json.dumps(report, indent=2))
        return
    for case in report["cases"]:
        print(
            f"{case['id']} | {case['hits_at_k']}/{len(case['expected'])} expected at {case['k']}"
            f" | selected: {case['selected']} | missed: {case['missing_at_k']}"
            f" | unexpected: {case['unexpected']}"
        )
    for key, value in report.items():
        if key != "cases":
            print(f"{key}: {value}")


if __name__ == "__main__":
    main()
