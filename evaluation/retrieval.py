"""Run the production retrieval preview against a disposable, labeled corpus."""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi.testclient import TestClient

from forest import create_app

PREVIEW = "/api/ai-desk/preview"
CONTEXT = "/api/context"
FPGA = {
    "H1": (
        "observation",
        "PC-side design and requirements on ZU47DR. Another team owned PL.",
    ),
    "H2": (
        "observation",
        "pcap observed approximately 1.5 Gbit/s under unspecified conditions.",
    ),
    "H3": (
        "question",
        "Confirm 10G interface, packetizer and Span and Fc definitions.",
    ),
    "H4": ("proposal", "PS simulator for command replay and stored test results."),
    "H5": (
        "proposal",
        "UDP headers, sequence numbers, timestamps and chunking were options.",
    ),
}
PEOPLE = {
    "Facilities": (
        "observation",
        "Alex Morgan Facilities review noted the elevator inspection.",
    ),
    "Hardware": (
        "observation",
        "Alex Morgan Hardware review noted the bench calibration.",
    ),
    "Mixed": ("observation", "\u06a9\u0631\u06cc\u0645\u06cc reported the 10G test."),
}
OTHER = {
    "Other project": ("observation", "Alex Morgan reported a separate archive result.")
}


@dataclass(frozen=True)
class Case:
    id: str
    pack: str
    terms: str
    expected: tuple[str, ...]
    same_name: tuple[str, ...] = ()
    purpose: str = "question"
    pin: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()


CASES = (
    Case("fpga-resume", "receiver", "", tuple(FPGA), purpose="resume"),
    Case("fpga-measurement", "receiver", "pcap", ("H2",)),
    Case("fpga-simulator", "receiver", "simulator", ("H4",)),
    Case("fpga-protocol", "receiver", "UDP", ("H5",)),
    Case("missing-evidence", "receiver", "zzmissing", ()),
    Case("same-name", "people", "Alex Morgan", ("Hardware",), ("Facilities",)),
    Case(
        "qualified-name",
        "people",
        "Alex Morgan Hardware",
        ("Hardware",),
        ("Facilities",),
    ),
    Case(
        "reviewed-name",
        "people",
        "Alex Morgan",
        ("Hardware",),
        ("Facilities",),
        pin=("Hardware",),
        exclude=("Facilities",),
    ),
    Case("mixed-script", "people", "\u0643\u0631\u064a\u0645\u064a 10G", ("Mixed",)),
)


def new_id():
    return str(uuid4())


def post(api, path, body, scope=None):
    response = api.post(path, json=body, headers=scope)
    response.raise_for_status()
    return response.json()


def get(api, path, scope=None):
    response = api.get(path, headers=scope)
    response.raise_for_status()
    return response.json()


def project(api, name):
    data = post(api, "/api/projects", {"id": new_id(), "approved": True, "name": name})
    return {"X-Forest-Project": data["events"][0]["project_id"]}


def capture(api, text):
    return post(api, "/api/captures", {"id": new_id(), "text": text})["id"]


def seed_pack(api, scope, activity, evidence, *, sources=None):
    rows = {}
    for label, (kind, text) in evidence.items():
        source = capture(api, text) if sources is None else sources[label]
        item = {
            "id": new_id(),
            "source": source,
            "text": text,
            "kind": kind,
            "activity": activity,
            "approved": True,
            "previous": 0,
        }
        rev = post(api, CONTEXT + "/items", item, scope)["rev"]
        rows[label] = dict(item, rev=rev)
    ordered = sorted(rows.values(), key=lambda row: (row["kind"], row["id"]))
    post(
        api,
        CONTEXT + "/packs",
        {
            "activity": activity,
            "approved": True,
            "previous": 0,
            "revisions": [row["rev"] for row in ordered],
        },
        scope,
    )
    pack = next(
        p for p in get(api, CONTEXT, scope)["packs"] if p["activity"] == activity
    )
    return pack["id"], rows


def score(case, selected):
    k = 5 if case.purpose == "resume" else 3
    expected = set(case.expected)
    top = set(selected[:k])
    return {
        "expected": list(case.expected),
        "selected": selected,
        "k": k,
        "hits_at_k": len(top & expected),
        "first_relevant_rank": next(
            (i for i, label in enumerate(selected, 1) if label in expected), None
        ),
        "missing_at_k": [label for label in case.expected if label not in top],
        "unexpected": [label for label in selected if label not in expected],
        "wrong_person": [label for label in selected if label in case.same_name],
    }


def evaluate_case(api, scope, case, pack, evidence, entity=None):
    selection = {
        "terms": case.terms,
        "purpose": case.purpose,
        "coverage": "minimal",
        "pin": [evidence[label]["rev"] for label in case.pin],
        "exclude": [evidence[label]["rev"] for label in case.exclude],
    }
    if entity:
        selection["entity"] = entity
    preview = post(
        api,
        PREVIEW,
        {
            "pack": pack,
            "prompt": case.terms or "Resume receiver work",
            "selection": selection,
        },
        scope,
    )
    manifest = preview["manifest"]
    labels = {row["rev"]: label for label, row in evidence.items()}
    selected, trace_errors = [], []
    for revision in manifest["selected"]:
        label = labels.get(revision, f"out-of-pack revision {revision}")
        selected.append(label)
        row = evidence.get(label)
        if (
            row is None
            or manifest["sources"].get(str(revision)) != row["source"]
            or f"[K{revision}] {row['kind'].capitalize()}\n{row['text']}"
            not in preview["material"]
        ):
            trace_errors.append(label)
    return dict(
        score(case, selected),
        id=case.id,
        blocked=preview["blocked"],
        trace_errors=trace_errors,
        out_of_pack=[
            row["rev"] for row in manifest["decisions"] if row["rev"] not in labels
        ],
    )


def evaluate(path):
    scope_header = {"X-Forest": "1"}
    with TestClient(
        create_app(path), base_url="http://127.0.0.1", headers=scope_header
    ) as api:
        lab, archive = project(api, "Lab"), project(api, "Archive")
        packs = {
            "receiver": seed_pack(api, lab, "Receiver", FPGA),
            "people": seed_pack(api, lab, "Review", PEOPLE),
        }
        foreign, _ = seed_pack(api, archive, "Review", OTHER)
        person_rows = packs["people"][1]
        linked = {}
        for label, kind, name, detail in (
            ("Facilities", "person", "Alex Morgan", "Facilities"),
            ("Hardware", "person", "Alex Morgan", "Hardware"),
            ("Mixed", "topic", "10G", ""),
        ):
            source = person_rows[label]["source"]
            linked[label] = post(
                api,
                f"/api/captures/{source}/entities",
                {
                    "action": "create",
                    "id": new_id(),
                    "approved": True,
                    "previous": 0,
                    "kind": kind,
                    "name": name,
                    "detail": detail,
                },
            )["entity"]
        probe = capture(api, "Alex Morgan shared notes.")
        probe_path = f"/api/captures/{probe}/entities"
        before = get(api, CONTEXT, lab), get(api, "/api/captures"), get(api, probe_path)
        candidates = before[-1]
        cases = [evaluate_case(api, lab, case, *packs[case.pack]) for case in CASES]
        for case in (
            Case(
                "linked-name", "people", "Alex Morgan", ("Hardware",), ("Facilities",)
            ),
            Case("linked-topic", "people", "unmatched term", ("Mixed",)),
        ):
            cases.append(
                evaluate_case(
                    api, lab, case, *packs[case.pack], entity=linked[case.expected[0]]
                )
            )
        denied = api.post(
            PREVIEW,
            json={
                "pack": foreign,
                "prompt": "Alex Morgan",
                "selection": {},
            },
            headers=lab,
        )
        return {
            "cases": cases,
            "directory": {
                "candidates": [row["detail"] for row in candidates["candidates"]],
                "confirmed": [row["detail"] for row in candidates["links"]],
            },
            "other_project_status": denied.status_code,
            "preview_preserved_state": (
                before
                == (
                    get(api, CONTEXT, lab),
                    get(api, "/api/captures"),
                    get(api, probe_path),
                )
                and get(api, "/api/ai-desk", lab) == []
            ),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json", action="store_true", help="Print the full scorecard as JSON"
    )
    args = parser.parse_args()
    with TemporaryDirectory(prefix="forest-retrieval-") as directory:
        report = evaluate(Path(directory) / "evaluation.sqlite3")
    if args.json:
        print(json.dumps(report, indent=2))
        return
    for case in report["cases"]:
        ranked = ", ".join(case["selected"]) or "none"
        expected = ", ".join(case["expected"]) or "none"
        unexpected = ", ".join(case["unexpected"]) or "none"
        missing = ", ".join(case["missing_at_k"]) or "none"
        first = case["first_relevant_rank"] or "none"
        print(
            f"{case['id']} | expected: {expected} | selected: {ranked}"
            f" | first relevant: {first} | missing: {missing} | unexpected: {unexpected}"
        )
        if case["wrong_person"]:
            print(f"  Wrong person: {', '.join(case['wrong_person'])}")
        if case["trace_errors"] or case["out_of_pack"]:
            print(
                f"  Evidence check failed: trace={case['trace_errors']} scope={case['out_of_pack']}"
            )
    print(f"Directory name candidates: {', '.join(report['directory']['candidates'])}")
    print(f"Confirmed for ambiguous capture: {len(report['directory']['confirmed'])}")
    print(f"Cross-project preview status: {report['other_project_status']}")
    print(f"Previews preserved state: {report['preview_preserved_state']}")


if __name__ == "__main__":
    main()
