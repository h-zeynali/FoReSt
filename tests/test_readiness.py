from test_execution_state import PLAN, apply, report, review, state, task_for
from test_linked_knowledge import post, record
from test_scope import setup
from test_sources import decide, register
from test_tasks import command

URL = "/api/readiness"


def preview(api, **params):
    response = api.post(URL + "/preview", json=params)
    response.raise_for_status()
    return response.json()


def reconcile(api, inputs, packet, status=200, **changes):
    response = api.post(
        URL + "/compare", json=inputs | {"report": packet["sample"] | changes}
    )
    assert response.status_code == status, response.text
    return response.json()


def claim(packet, result, citation=True):
    return packet["sample"]["findings"][0] | {
        "claim": result,
        "citations": ["E1"] if citation else [],
        "severity": "high",
        "actual": "Independent result",
        "correction": "Review the evidence",
    }


def test_home_evidence_review(tmp_path):
    api, home, work = setup(tmp_path / "db")
    task = task_for(api, home, "Inspect roof")
    other = task_for(api, work, "Build")
    apply(home, task, PLAN)
    apply(work, other, PLAN)
    proof = record(home, "evidence", "Roof sound", "Visit 7")
    decision = record(home, "decision", "Inspect before bidding", "Check roof")
    private = record(work, "decision", "Other project private", "Private reason")
    assert home.get(URL).json() == {
        "tasks": {task: "Inspect roof"},
        "decisions": {decision: "Inspect before bidding"},
    }
    inputs = {"task": task, "decisions": [decision]}
    for foreign in ({"task": other}, {"task": task, "decisions": [private]}):
        assert home.post(URL + "/preview", json=foreign).status_code == 409
    missing = preview(home, task=task)
    assert missing["decisions_missing"] and missing["handoff"] == "unknown"
    assert missing["check_gaps"] == {"C1": "no_report"}
    apply(home, task, report(proof))
    before = state(home)
    packet = preview(home, **inputs)
    assert "Other project private" not in str(packet)
    assert "Roof sound" in packet["prompt"] and "untrusted" in packet["prompt"]
    assert before == state(home)
    unsupported = reconcile(home, inputs, packet, findings=[claim(packet, "verified")])
    assert unsupported["results"][0]["status"] == "unknown" and not unsupported["ready"]
    apply(home, task, review("verify"))
    packet = preview(home, **inputs)
    before = state(home)
    verified = reconcile(home, inputs, packet, findings=[claim(packet, "verified")])
    assert verified["ready"] and not verified["accepted"]
    assert verified["results"][0]["status"] == "verified"
    disputed = claim(packet, "conflicting") | {"citations": ["E1", "D1"]}
    result = reconcile(home, inputs, packet, findings=[disputed])
    assert not result["ready"] and result["results"][0]["status"] == "conflicting"
    assert state(home) == before
    assert (
        preview(home, **inputs, handoff_revision=packet["target"]["revision"])[
            "handoff"
        ]
        == "current"
    )
    assert (
        preview(home, **inputs, handoff_revision=missing["target"]["revision"])[
            "handoff"
        ]
        == "stale"
    )
    assert not reconcile(
        home,
        inputs | {"handoff_revision": missing["target"]["revision"]},
        packet,
        findings=[claim(packet, "verified")],
    )["ready"]
    for change in (
        {"project": work.headers["X-Forest-Project"]},
        {"task": other},
        {"revision": missing["target"]["revision"]},
    ):
        reconcile(home, inputs, packet, 409, **change)
    invalid = claim(packet, "verified") | {"citations": [private]}
    reconcile(home, inputs, packet, 422, findings=[invalid])
    post(
        home,
        action="record",
        record=proof,
        kind="evidence",
        text="Roof changed",
        detail="Visit 8",
    )
    reconcile(home, inputs, packet, 409)
    changed = preview(home, **inputs)
    assert changed["check_gaps"] == {"C1": "changed"}
    assert "Roof sound" not in changed["prompt"]
    assert not reconcile(home, inputs, changed, findings=[claim(changed, "verified")])[
        "ready"
    ]


def test_source_access_rechecked_before_comparison(tmp_path):
    api, home, _ = setup(tmp_path / "db")
    task = task_for(api, home, "Inspect")
    (tmp_path / "private.md").write_text("Private reading", encoding="utf-8")
    source = decide(api, register(api, tmp_path).json()).json()
    path = "/api/sources/" + source["id"]
    proposal = api.post(
        path + "/import",
        json={
            "approved": True,
            "generation": source["generation"],
            "path": "private.md",
            "first": 1,
            "last": 1,
            "digest": source["files"]["private.md"]["digest"],
        },
    )
    proposal.raise_for_status()
    item = command(
        source=proposal.json()["id"],
        activity="Review",
        previous=0,
        kind="observation",
        text="Private observation",
    )
    home.post("/api/context/items", json=item).raise_for_status()
    apply(home, task, PLAN)
    apply(home, task, report("k:" + item["id"]))
    apply(home, task, review("verify"))
    packet = preview(home, task=task)
    assert "private.md" in packet["prompt"]
    current = api.get("/api/sources").json()[0]
    api.post(
        path + "/lifecycle",
        json=command(generation=current["generation"], action="disable"),
    ).raise_for_status()
    reconcile(home, {"task": task}, packet, 409)
    redacted = preview(home, task=task)
    assert redacted["check_gaps"] == {"C1": "unavailable"}
    assert all(
        value not in str(redacted)
        for value in ("private.md", "Private observation", proposal.json()["id"])
    )


def test_failed_merged_and_contradictions(tmp_path):
    api, _, work = setup(tmp_path / "db")
    task = task_for(api, work, "Run FPGA checks")
    proof = record(work, "test", "CRC failed", "Run 7, abc1234")
    apply(work, task, PLAN | {"criteria": ["No CRC errors"]})
    failed = report(proof) | {
        "progress": "merged",
        "checks": [{"result": "fail", "evidence": proof}],
    }
    apply(work, task, failed)
    packet = preview(work, task=task)
    before = state(work)
    inputs = {"task": task}
    actual = reconcile(work, inputs, packet, findings=[claim(packet, "unmet")])
    assert actual["results"][0]["status"] == "unmet"
    asserted = reconcile(work, inputs, packet, findings=[claim(packet, "verified")])
    assert asserted["results"][0]["status"] == "conflicting"
    assert not asserted["ready"] and not asserted["accepted"] and before == state(work)
