import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_execution_state import PLAN, apply, report, state, task_for
from test_handoff_preview import route
from test_handoff_return_review import approve, compare, returned
from test_linked_knowledge import graph, link, post, record
from test_scope import setup


def scenario(path):
    api, home, work = setup(path)
    task = task_for(api, home, "Inspect roof")
    other = task_for(api, work, "Run lab")
    apply(home, task, PLAN)
    apply(work, other, PLAN)
    proof = record(home, "evidence", "Roof inspected", "Visit 7")
    link(home, proof, task)
    path_prefix = route(home, task)
    packet, citation = approve(api, path_prefix)
    path_returns = path_prefix + "/returns"
    incoming = returned(packet, citation, blocker="Waiting for report")
    api.post(path_returns, json=incoming).raise_for_status()
    return (
        api,
        home,
        work,
        task,
        other,
        proof,
        packet,
        citation,
        path_returns,
        incoming["id"],
    )


def decision(api, path, submission, action, field="next_step"):
    comparison = compare(api, path)
    row = next(
        r
        for r in comparison["differences"]
        if (r["report"], r["field"]) == (submission, field)
    )
    return {
        "id": str(uuid4()),
        "field": field,
        "decision": action,
        "confirmed": True,
        "reason": "Reviewed separately",
        "stamp": row["stamp"],
    }


def save(api, path, submission, action, field="next_step"):
    return api.post(
        path + "/" + submission + "/decisions",
        json=decision(api, path, submission, action, field),
    )


def test_separate_decision_history_and_retry(tmp_path):
    path = tmp_path / "db"
    api, home, work, _, other, _, _, _, returns, first = scenario(path)
    before = state(home), graph(home), state(work), home.get("/api/sessions").json()
    endpoint = returns + "/" + first + "/decisions"
    postpone = decision(api, returns, first, "postpone", "blocker")
    assert api.post(endpoint, json=postpone | {"confirmed": False}).status_code == 422
    assert api.post(endpoint, json=postpone | {"reason": "  "}).status_code == 422
    delayed = api.post(endpoint, json=postpone)
    delayed.raise_for_status()
    assert api.post(endpoint, json=postpone).json() == delayed.json()
    assert (
        api.post(endpoint, json=postpone | {"reason": "Different"}).status_code == 409
    )
    assert (
        api.post(
            route(work, other) + "/returns/" + first + "/decisions",
            json=postpone | {"id": str(uuid4())},
        ).status_code
        == 404
    )
    assert save(api, returns, first, "approve").is_success
    assert save(api, returns, first, "reject", "blocker").is_success
    assert save(api, returns, first, "postpone", "blocker").status_code == 409
    data = compare(client(path), returns)
    histories = {r["field"]: r["decision_history"] for r in data["differences"]}
    assert [r["decision"] for r in histories["next_step"]] == ["approve"]
    assert [r["decision"] for r in histories["blocker"]] == ["postpone", "reject"]
    assert all(r["finalized"] for r in data["differences"])
    assert before == (
        state(home),
        graph(home),
        state(work),
        home.get("/api/sessions").json(),
    )


def test_competitors_and_simultaneous_matching_approvals(tmp_path):
    path = tmp_path / "db"
    api, _, _, _, _, _, packet, citation, returns, first = scenario(path)
    outdated = decision(api, returns, first, "approve")
    competing = returned(packet, citation, worker="Sam", next_step="Reinspect")
    matching = returned(packet, citation, worker="Jo")
    for item in (competing, matching):
        api.post(returns, json=item).raise_for_status()
    assert (
        api.post(returns + "/" + first + "/decisions", json=outdated).status_code == 409
    )
    assert save(api, returns, first, "approve").status_code == 409
    assert save(api, returns, competing["id"], "postpone").is_success
    assert save(api, returns, first, "approve").status_code == 409
    assert save(api, returns, competing["id"], "reject").is_success
    jobs = [
        (item, decision(api, returns, item, "approve"))
        for item in (first, matching["id"])
    ]

    def write(job):
        item, body = job
        return (
            client(path)
            .post(returns + "/" + item + "/decisions", json=body)
            .status_code
        )

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(write, jobs)) == [200, 409]
    rows = [
        r for r in compare(api, returns)["differences"] if r["field"] == "next_step"
    ]
    assert (
        len(
            [
                r
                for r in rows
                if r["decision_history"]
                and r["decision_history"][-1]["decision"] == "approve"
            ]
        )
        == 1
    )
    pending = next(r for r in rows if not r["finalized"])
    assert "approval_exists" in pending["approval_blockers"]
    assert save(api, returns, pending["report"], "approve").status_code == 409


def test_stale_base_and_missing_evidence_block_approval(tmp_path):
    api, home, _, task, _, proof, _, _, returns, first = scenario(tmp_path / "db")
    original = decision(api, returns, first, "approve")
    apply(home, task, report(proof) | {"next_step": "Wait"})
    endpoint = returns + "/" + first + "/decisions"
    assert api.post(endpoint, json=original).status_code == 409
    assert save(api, returns, first, "approve").status_code == 409
    assert save(api, returns, first, "reject").is_success
    base = route(home, task)
    packet, choice = approve(api, base)
    new = returned(packet, choice, next_step="Review invoice")
    api.post(returns, json=new).raise_for_status()
    expect_old = decision(api, returns, new["id"], "approve")
    post(
        home,
        action="record",
        record=proof,
        kind="evidence",
        text="Updated report",
        detail="Visit 8",
    )
    assert (
        api.post(returns + "/" + new["id"] + "/decisions", json=expect_old).status_code
        == 409
    )
    assert save(api, returns, new["id"], "approve").status_code == 409
    assert save(api, returns, new["id"], "postpone").is_success
    assert state(home)["tasks"][task]["current"]["next_step"] == "Wait"


def test_decide_from_dashboard_and_reopen(tmp_path):
    _, home, _, task, _, _, _, _, _, _ = scenario(tmp_path / "inbox.sqlite3")
    before = state(home)
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(8000)
        page.goto(url)
        page.get_by_role("button", name="Layout direction").click()

        def open_differences():
            page.get_by_role("button", name="Dashboard", exact=True).click()
            desk = page.get_by_role("dialog", name="Dashboard")
            desk.locator(".dash-card").filter(
                has=page.get_by_role("heading", name="Home", exact=True)
            ).get_by_role("button", name="View project").click()
            desk.get_by_role("button", name="Inspect roof Pending").click()
            desk.get_by_role("button", name="Worker returns", exact=True).click()
            desk.get_by_role("region", name="Recorded returns").locator(
                ":scope > details > summary"
            ).click()
            return desk, desk.get_by_role("region", name="Proposed differences")

        desk, diffs = open_differences()
        next_step = diffs.filter(has_text="Proposed next step")
        blocker = diffs.filter(has_text="Proposed blocker")
        next_step.get_by_role("button", name="Review proposal").click()
        next_step.get_by_label("Decision", exact=True).select_option("approve")
        save_button = next_step.get_by_role("button", name="Record decision")
        expect(save_button).to_be_disabled()
        next_step.get_by_label("Decision reason").fill("Bench verified")
        save_button.click()
        expect(
            next_step.get_by_text("Approved · awaiting application", exact=True)
        ).to_be_visible()
        expect(blocker.get_by_role("button", name="Review proposal")).to_be_visible()
        blocker.get_by_role("button", name="Review proposal").click()
        blocker.get_by_label("Decision", exact=True).select_option("postpone")
        blocker.get_by_label("Decision reason").fill("Ask inspector")
        blocker.get_by_role("button", name="Record decision").click()
        expect(blocker.get_by_text("Postponed", exact=True)).to_be_visible()
        page.reload()
        desk, diffs = open_differences()
        expect(
            diffs.get_by_text("Approved · awaiting application", exact=True)
        ).to_be_visible()
        expect(diffs.get_by_text("Postponed", exact=True)).to_be_visible()
        assert desk.evaluate("el=>el.scrollWidth<=el.clientWidth")
        assert before == state(home)
        next_step = diffs.filter(has_text="Proposed next step")
        next_step.get_by_role("button", name="Apply approved change").click()
        next_step.get_by_role("button", name="Cancel application").click()
        assert before == state(home)
        next_step.get_by_role("button", name="Apply approved change").click()
        next_step.get_by_role("button", name="Confirm application").click()
        expect(next_step.get_by_text("Applied", exact=True)).to_be_visible()
        page.reload()
        _, diffs = open_differences()
        expect(diffs.get_by_text("Applied", exact=True)).to_be_visible()
        assert state(home)["tasks"][task]["current"]["handoff_application"]
        browser.close()
