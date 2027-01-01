import os

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_execution_state import PLAN, apply, report, state, task_for
from test_linked_knowledge import link, post, record
from test_scope import HEADER, setup
from test_sources import decide, register
from test_tasks import command

from handoff_core.handoff import SECTIONS


def route(api, task):
    return f"/api/dashboard/{api.headers[HEADER]}/tasks/{task}/handoff"


def stamp(api, url):
    result = api.get(url)
    result.raise_for_status()
    return result.json()


def test_preview_selection_and_scope(tmp_path):
    api, home, work = setup(tmp_path / "db")
    house = task_for(api, home, "Inspect roof")
    lab = task_for(api, work, "Run lab checks")
    for scoped, task in ((home, house), (work, lab)):
        apply(scoped, task, PLAN)
    decision = record(home, "decision", "Cancel if leaking", "Inspection policy")
    unused = record(home, "evidence", "Unlinked note", "Other visit")
    lab_note = record(work, "test", "CRC results", "Run 7")
    link(home, decision, house)
    link(work, lab_note, lab)
    before = state(home), state(work)
    home_url, work_url = route(home, house), route(work, lab)
    home_options = stamp(api, home_url)
    work_options = stamp(api, work_url)
    selected = home_options["evidence"][0]["id"]
    payload = {"stamp": home_options["stamp"], "evidence": [selected]}
    assert api.get(route(work, house)).status_code == 409
    assert api.post(work_url, json=payload).status_code == 409
    assert (
        api.post(home_url, json=payload | {"evidence": ["link-999"]}).status_code == 409
    )
    assert (
        api.post(
            home_url, json=payload | {"evidence": [selected, selected]}
        ).status_code
        == 422
    )
    empty = api.post(home_url, json=payload | {"evidence": []}).json()
    assert "Cancel if leaking" not in empty["text"] and empty["excluded"] == 1
    preview = api.post(home_url, json=payload)
    preview.raise_for_status()
    body = preview.json()
    assert [body["text"].index(f"{s}\n") for s in SECTIONS] == sorted(
        body["text"].index(f"{s}\n") for s in SECTIONS
    )
    for included in (
        "Inspect roof",
        "Cancel if leaking",
        decision,
        "No purchase",
        "Safe",
    ):
        assert included in body["text"]
    assert all(
        value not in str(body) for value in (unused, "Unlinked note", "CRC results")
    )
    assert api.post(home_url, json=payload).json() == body
    pick_lab = {
        "stamp": work_options["stamp"],
        "evidence": [work_options["evidence"][0]["id"]],
    }
    assert "CRC results" in api.post(work_url, json=pick_lab).json()["text"]
    assert before == (state(home), state(work))

    apply(home, house, PLAN | {"worker": "New inspector"})
    assert api.post(home_url, json=payload).status_code == 409
    updated = stamp(api, home_url)
    post(
        home,
        action="record",
        record=decision,
        kind="decision",
        text="Changed decision",
        detail="Inspection policy 2",
    )
    assert (
        api.post(home_url, json=payload | {"stamp": updated["stamp"]}).status_code
        == 409
    )
    refreshed = stamp(api, home_url)
    assert refreshed["evidence"] == [
        {"id": selected, "label": "supports", "available": False}
    ]


def test_preview_rechecks_source_access(tmp_path):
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
    url = route(home, task)
    choices = stamp(api, url)
    selection = {"stamp": choices["stamp"], "evidence": ["check-1"]}
    assert (
        "Restricted inspection result" in api.post(url, json=selection).json()["text"]
    )
    api.post(
        path + "/lifecycle",
        json=command(generation=source["generation"], action="disable"),
    ).raise_for_status()
    assert api.post(url, json=selection).status_code == 409
    safe = stamp(api, url)
    body = api.post(url, json={"stamp": safe["stamp"], "evidence": []}).json()
    assert body["unavailable"] == 1
    for secret in ("private.md", "Restricted inspection result", item["id"]):
        assert secret not in str(safe) and secret not in str(body)


def test_open_handoff_from_dashboard(tmp_path):
    api, home, _ = setup(tmp_path / "inbox.sqlite3")
    task = task_for(api, home, "Inspect roof")
    evidence = record(home, "evidence", "Roof inspected", "Visit 7")
    link(home, evidence, task)
    apply(home, task, PLAN)
    before = state(home)
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(8000)
        page.goto(url)
        page.get_by_role("button", name="Layout direction").click()
        page.get_by_role("button", name="Dashboard", exact=True).click()
        desk = page.get_by_role("dialog", name="Dashboard")
        desk.locator(".dash-card").filter(
            has=page.get_by_role("heading", name="Home", exact=True)
        ).get_by_role("button", name="View project").click()
        desk.get_by_role("button", name="Inspect roof Pending").click()
        desk.get_by_role("button", name="Handoff preview", exact=True).click()
        panel = desk.get_by_role("region", name="Handoff preview")
        generate = panel.get_by_role("button", name="Generate preview")
        generate.click()
        expect(panel.locator("pre")).to_contain_text("No purchase")
        expect(panel.locator("pre")).not_to_contain_text("Roof inspected")
        panel.get_by_role("checkbox", name="Roof inspected", exact=False).check()
        expect(panel.locator("pre")).to_have_count(0)
        generate.click()
        expect(panel.locator("pre")).to_contain_text("Roof inspected")
        assert desk.evaluate("el=>el.scrollWidth<=el.clientWidth")
        assert before == state(home)
        panel.get_by_role("button", name="Close preview").click()
        expect(panel).to_have_count(0)
        browser.close()
