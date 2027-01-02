import os
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_execution_state import PLAN, apply, report, state, task_for
from test_handoff_delivery import draft
from test_handoff_preview import route, stamp
from test_linked_knowledge import link, post, record
from test_scope import setup
from test_sources import decide, register
from test_tasks import command


def approve(api, path):
    options = stamp(api, path)
    proof = options["evidence"][0]["id"]
    payload, _ = draft(api, path, [proof])
    saved = api.post(path + "/snapshots", json=payload)
    saved.raise_for_status()
    return saved.json()["id"], proof


def returned(packet, proof, **changes):
    return {
        "id": str(uuid4()),
        "packet": packet,
        "confirmed": True,
        "worker": "Lin",
        "report": "  Roof inspected\n\u062a\u0633\u062a  ",
        "next_step": "Book repair",
        "evidence": [proof],
    } | changes


def compare(api, path):
    response = api.get(path)
    response.raise_for_status()
    return response.json()


def test_intake_history_and_competing_proposals(tmp_path):
    path = tmp_path / "db"
    api, home, work = setup(path)
    task = task_for(api, home, "Inspect roof")
    other = task_for(api, work, "Run lab checks")
    proof = record(home, "evidence", "Roof inspected", "Visit 7")
    link(home, proof, task)
    apply(home, task, PLAN)
    apply(work, other, PLAN)
    base = route(home, task)
    packet, choice = approve(api, base)
    path_returns = base + "/returns"
    before = state(home), state(work)
    body = returned(packet, choice, worker="Independent inspector")
    assert compare(api, path_returns)["reports"] == []
    assert api.post(path_returns, json=body | {"confirmed": False}).status_code == 422
    assert (
        api.post(path_returns, json=body | {"packet": str(uuid4())}).status_code == 404
    )
    assert (
        api.post(path_returns, json=body | {"evidence": ["link-900"]}).status_code
        == 422
    )
    other_returns = route(work, other) + "/returns"
    assert api.post(other_returns, json=body).status_code == 404
    first = api.post(path_returns, json=body)
    first.raise_for_status()
    api = client(path)
    assert api.post(path_returns, json=body).json() == first.json()
    assert api.post(path_returns, json=body | {"report": "Changed"}).status_code == 409
    assert api.post(other_returns, json=body).status_code == 409
    data = compare(api, path_returns)
    assert data["reports"][0]["report"] == body["report"]
    assert data["reports"][0]["worker"] == "Independent inspector"
    difference = data["differences"][0]
    assert difference["before"] == difference["current"] == "Inspect roof"
    assert difference["proposed"] == "Book repair" and not difference["blockers"]
    alternative = returned(
        packet, choice, worker="Sam", next_step="Request second opinion"
    )
    api.post(path_returns, json=alternative).raise_for_status()
    readonly = returned(
        packet, choice, next_step=None, evidence=[], report="No changes"
    )
    api.post(path_returns, json=readonly).raise_for_status()
    data = compare(api, path_returns)
    assert len(data["reports"]) == 3 and len(data["differences"]) == 2
    assert data["differences"][0]["competing"] == [body["id"]]
    assert data["differences"][1]["competing"] == [alternative["id"]]
    assert not compare(api, other_returns)["reports"]
    assert (state(home), state(work)) == before

    apply(home, task, report(proof) | {"next_step": "Await quote"})
    changed = compare(api, path_returns)
    assert all(r["stale"] for r in changed["reports"])
    assert changed["differences"][0]["current"] == "Await quote"
    assert changed["differences"][0]["blockers"] == ["stale_base", "changed_value"]
    delayed = returned(packet, choice)
    api.post(path_returns, json=delayed).raise_for_status()
    assert compare(api, path_returns)["reports"][0]["stale"]


def test_stale_evidence_and_unconfirmed_citations(tmp_path):
    api, home, _ = setup(tmp_path / "db")
    task = task_for(api, home, "Inspect")
    proof = record(home, "evidence", "Initial roof inspection", "Visit 7")
    link(home, proof, task)
    apply(home, task, PLAN)
    base = route(home, task)
    packet, choice = approve(api, base)
    url = base + "/returns"
    api.post(
        url, json=returned(packet, choice, blocker="Waiting for report")
    ).raise_for_status()
    post(
        home,
        action="record",
        record=proof,
        kind="evidence",
        text="Updated roof inspection",
        detail="Visit 8",
    )
    review = compare(api, url)
    assert review["reports"][0]["missing"] == [choice]
    assert not review["packets"][0]["evidence"][0]["locator"]
    assert "Initial roof inspection" not in str(review)
    assert all("missing_evidence" in d["blockers"] for d in review["differences"])
    api.post(url, json=returned(packet, choice, evidence=[])).raise_for_status()
    assert "missing_evidence" in compare(api, url)["differences"][0]["blockers"]


def test_return_review_from_dashboard(tmp_path):
    api, home, _ = setup(tmp_path / "inbox.sqlite3")
    task = task_for(api, home, "Inspect roof")
    proof = record(home, "evidence", "Roof inspected", "Visit 7")
    link(home, proof, task)
    apply(home, task, PLAN)
    base = route(home, task)
    packet, _ = approve(api, base)
    before = state(home)
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(8000)
        page.goto(url)
        page.get_by_role("button", name="Layout direction").click()

        def open_returns():
            page.get_by_role("button", name="Dashboard", exact=True).click()
            desk = page.get_by_role("dialog", name="Dashboard")
            desk.locator(".dash-card").filter(
                has=page.get_by_role("heading", name="Home", exact=True)
            ).get_by_role("button", name="View project").click()
            desk.get_by_role("button", name="Inspect roof Pending").click()
            desk.get_by_role("button", name="Worker returns", exact=True).click()
            return desk, desk.get_by_role("region", name="Worker returns")

        desk, panel = open_returns()
        expect(panel.get_by_label("Base package")).to_have_value(packet)
        panel.get_by_label("Reported author").fill("Lin")
        panel.get_by_label("Original report").fill("Roof inspection complete")
        panel.get_by_label("Proposed next step").fill("Book repair")
        panel.get_by_role("checkbox").check()
        panel.get_by_role("button", name="Record return", exact=True).click()
        expect(panel.get_by_text("Report recorded", exact=False)).to_be_visible()
        page.reload()
        desk, panel = open_returns()
        history = panel.get_by_role("region", name="Recorded returns")
        history.locator("summary").click()
        expect(history.locator("pre")).to_have_text("Roof inspection complete")
        expect(
            history.get_by_text("Proposed · Book repair", exact=True)
        ).to_be_visible()
        expect(
            history.get_by_text("At handoff · Inspect roof", exact=True)
        ).to_be_visible()
        assert desk.evaluate("el=>el.scrollWidth<=el.clientWidth")
        assert before == state(home)
        browser.close()


def test_revoked_source_does_not_prevent_saving_original_return(tmp_path):
    api, home, _ = setup(tmp_path / "db")
    task = task_for(api, home, "Inspect")
    (tmp_path / "private.md").write_text("Private reading", encoding="utf-8")
    source = decide(api, register(api, tmp_path).json()).json()
    path = "/api/sources/" + source["id"]
    imported = api.post(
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
    imported.raise_for_status()
    item = command(
        source=imported.json()["id"],
        activity="Review",
        previous=0,
        kind="observation",
        text="Restricted inspection result",
    )
    home.post("/api/context/items", json=item).raise_for_status()
    apply(home, task, PLAN)
    apply(home, task, report("k:" + item["id"]))
    base = route(home, task)
    packet, choice = approve(api, base)
    path_returns = base + "/returns"
    api.post(
        path + "/lifecycle",
        json=command(generation=source["generation"], action="disable"),
    ).raise_for_status()
    incoming = returned(packet, choice, report="Could not open the report")
    api.post(path_returns, json=incoming).raise_for_status()
    review = compare(api, path_returns)
    assert review["reports"][0]["report"] == "Could not open the report"
    assert review["reports"][0]["missing"] == [choice]
    assert "missing_evidence" in review["differences"][0]["blockers"]
    for secret in ("private.md", "Restricted inspection result", item["id"]):
        assert secret not in str(review)
