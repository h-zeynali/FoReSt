from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from test_capture import client
from test_execution_state import apply, report, review, state
from test_handoff_preview import route
from test_handoff_return_decisions import save, scenario
from test_handoff_return_review import approve, compare, returned
from test_linked_knowledge import graph, post


def application(api, path, submission, field="next_step"):
    row = next(
        r
        for r in compare(api, path)["differences"]
        if (r["report"], r["field"]) == (submission, field)
    )
    return {
        "confirmed": True,
        "decision": row["decision_history"][-1]["id"],
        "stamp": row["stamp"],
    }


def test_apply_once_with_attribution_and_isolation(tmp_path):
    db = tmp_path / "db"
    api, home, work, task, other, proof, _, _, path, _ = scenario(db)
    apply(home, task, report(proof))
    # Use a fresh handoff after an execution report, with checks to preserve.
    packet, citation = approve(api, route(home, task))
    incoming = returned(packet, citation, blocker="Waiting for report")
    first = incoming["id"]
    api.post(path, json=incoming).raise_for_status()
    before = state(home)["tasks"][task]["current"]
    unrelated = graph(home), state(work), api.get("/api/sessions").json()
    save(api, path, first, "approve").raise_for_status()
    save(api, path, first, "approve", "blocker").raise_for_status()
    body = application(api, path, first)
    blocker = application(api, path, first, "blocker")
    endpoint = path + "/" + first + "/application"
    assert state(home)["tasks"][task]["current"] == before
    assert api.post(endpoint, json=body | {"confirmed": False}).status_code == 422
    assert api.post(endpoint, json=body | {"decision": str(uuid4())}).status_code == 404
    assert (
        api.post(
            route(work, other) + "/returns/" + first + "/application", json=body
        ).status_code
        == 404
    )

    with ThreadPoolExecutor(2) as pool:
        results = list(
            pool.map(lambda _: client(db).post(endpoint, json=body), range(2))
        )
    assert [r.status_code for r in results] == [200, 200]
    saved = results[0].json()
    assert results[1].json() == saved
    assert api.post(endpoint, json=blocker).status_code == 409
    details = state(home)["tasks"][task]
    current = details["current"]
    assert current["next_step"] == incoming["next_step"]
    assert current["handoff_application"] == saved
    for key in ("action", "checks", "assignment", "blocker", "criteria"):
        assert current[key] == before[key]
    assert current["revision"] == before["revision"] + 1
    assert details["history"][-1] == before
    assert not details["accepted"]
    assert (graph(home), state(work), api.get("/api/sessions").json()) == unrelated
    assert client(db).post(endpoint, json=body).json() == saved
    apply(home, task, report(proof) | {"next_step": "Read updated inspection"})
    assert "handoff_application" not in state(home)["tasks"][task]["current"]
    assert client(db).post(endpoint, json=body).json() == saved


def test_recheck_competing_returns_and_citations(tmp_path):
    api, home, _, task, _, proof, packet, citation, path, first = scenario(
        tmp_path / "db"
    )
    save(api, path, first, "approve").raise_for_status()
    save(api, path, first, "reject", "blocker").raise_for_status()
    endpoint = path + "/" + first + "/application"
    body = application(api, path, first)
    assert (
        api.post(endpoint, json=application(api, path, first, "blocker")).status_code
        == 409
    )
    before = state(home)

    other = returned(packet, citation, worker="Inspector", next_step="Recheck roof")
    api.post(path, json=other).raise_for_status()
    assert api.post(endpoint, json=application(api, path, first)).status_code == 409
    save(api, path, other["id"], "postpone").raise_for_status()
    assert api.post(endpoint, json=body).status_code == 409
    save(api, path, other["id"], "reject").raise_for_status()
    post(
        home,
        action="record",
        record=proof,
        kind="evidence",
        text="New roof photos",
        detail="Visit 8",
    )
    assert api.post(endpoint, json=application(api, path, first)).status_code == 409
    after = state(home)
    assert (after["revision"], after["tasks"]) == (before["revision"], before["tasks"])
    apply(home, task, report(proof) | {"next_step": "Read new photos"})
    assert api.post(endpoint, json=application(api, path, first)).status_code == 409


def test_blocker_application_and_verified_outcome_guard(tmp_path):
    api, home, _, task, _, proof, _, _, path, first = scenario(tmp_path / "db")
    save(api, path, first, "approve", "blocker").raise_for_status()
    endpoint = path + "/" + first + "/application"
    api.post(endpoint, json=application(api, path, first, "blocker")).raise_for_status()
    entry = state(home)["tasks"][task]
    assert entry["current"]["blocker"] == "Waiting for report"
    assert entry["current"]["next_step"] == entry["history"][-1]["next_step"]
    assert "blocked" in entry["gaps"]

    apply(home, task, report(proof))
    apply(home, task, review("verify"))
    packet, citation = approve(api, route(home, task))
    incoming = returned(packet, citation)
    api.post(path, json=incoming).raise_for_status()
    submission = incoming["id"]
    save(api, path, submission, "approve").raise_for_status()
    before = state(home)
    result = api.post(
        path + "/" + submission + "/application",
        json=application(api, path, submission),
    )
    assert result.status_code == 409
    assert before == state(home)
