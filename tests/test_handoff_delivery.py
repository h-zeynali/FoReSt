import os
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_execution_state import PLAN, apply, report, state, task_for
from test_handoff_preview import route, stamp
from test_linked_knowledge import link, record
from test_scope import setup
from test_sources import decide, register
from test_tasks import command


def draft(api, url, evidence=None):
    options = stamp(api, url)
    selection = {"stamp": options["stamp"], "evidence": evidence or []}
    preview = api.post(url, json=selection)
    preview.raise_for_status()
    body = preview.json()
    return command(**selection, review=body["review"]), body["text"]


def test_approval_scope_frozen_content_and_retry(tmp_path):
    path = tmp_path / "db"
    api, home, work = setup(path)
    house = task_for(api, home, "Inspect roof")
    lab = task_for(api, work, "Run lab checks")
    apply(home, house, PLAN)
    apply(work, lab, PLAN)
    home_url = route(home, house)
    work_url = route(work, lab)
    home_store = home_url + "/snapshots"
    work_store = work_url + "/snapshots"
    proof = record(home, "evidence", "Roof inspected", "Visit 7")
    link(home, proof, house)
    key = stamp(api, home_url)["evidence"][0]["id"]
    payload, text = draft(api, home_url, [key])
    assert api.get(home_store).json() == []
    before = state(home), state(work)
    lab_body, lab_text = draft(api, work_url)
    assert api.post(home_store, json=payload | {"approved": False}).status_code == 422
    for changes in ({"evidence": []}, {"review": "0" * 64}):
        assert api.post(home_store, json=payload | changes).status_code == 409
    assert api.get(home_store).json() == []
    assert api.post(work_store, json=payload).status_code == 409
    approved = api.post(home_store, json=payload)
    approved.raise_for_status()
    receipt = approved.json()
    assert receipt["recipient"] == "Lin" and receipt["version"] == 1
    assert api.post(home_store, json=payload).json() == receipt
    assert api.post(home_store, json=payload | {"review": "0" * 64}).status_code == 409
    assert (
        api.post(work_store, json=lab_body | {"id": payload["id"]}).status_code == 409
    )
    assert api.post(work_store, json=lab_body).is_success
    assert api.get(work_store + "/" + payload["id"]).status_code == 404
    assert api.get(work_store + "/" + lab_body["id"]).json()["text"] == lab_text
    assert (state(home), state(work)) == before

    api = client(path)
    packet = home_store + "/" + payload["id"]
    assert api.get(home_store).json() == [receipt]
    assert api.get(packet).json()["text"] == text
    apply(home, house, report(proof))
    older = api.get(packet).json()
    assert older["earlier"] and older["text"] == text
    new_payload, new_text = draft(api, home_url, [key])
    new = api.post(home_store, json=new_payload).json()
    assert new["version"] == 2 and new_text != text
    assert api.get(home_store + "/" + new_payload["id"]).json()["text"] == new_text
    apply(home, house, PLAN | {"worker": "New inspector"})
    assert api.get(packet).status_code == 409
    assert api.post(home_store, json=payload).json() == receipt
    assert (
        api.post(home_store, json=new_payload | {"id": str(uuid4())}).status_code == 409
    )
    assert [r["version"] for r in api.get(home_store).json()] == [2, 1]


def test_revocation_blocks_reusing_saved_text(tmp_path):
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
    payload, text = draft(api, url, ["check-1"])
    store = url + "/snapshots"
    api.post(store, json=payload).raise_for_status()
    packet = store + "/" + payload["id"]
    assert "Restricted inspection result" in text
    assert api.get(packet).json()["text"] == text
    api.post(
        path + "/lifecycle",
        json=command(generation=source["generation"], action="disable"),
    ).raise_for_status()
    assert api.post(store, json=payload | {"id": str(uuid4())}).status_code == 409
    blocked = api.get(packet)
    assert blocked.status_code == 409
    assert "Restricted inspection result" not in blocked.text + api.get(store).text


def test_manual_copy_from_dashboard(tmp_path):
    api, home, _ = setup(tmp_path / "inbox.sqlite3")
    task = task_for(api, home, "Inspect roof")
    proof = record(home, "evidence", "Roof inspected", "Visit 7")
    link(home, proof, task)
    apply(home, task, PLAN)
    before = state(home)
    store = route(home, task) + "/snapshots"
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(8000)
        page.add_init_script("""Object.defineProperty(navigator,'clipboard',{value:{
            writeText:(text)=>{window.savedCopy=text;return Promise.resolve()}
        }});""")
        page.goto(url)
        page.get_by_role("button", name="Layout direction").click()

        def open_preview():
            page.get_by_role("button", name="Dashboard", exact=True).click()
            desk = page.get_by_role("dialog", name="Dashboard")
            desk.locator(".dash-card").filter(
                has=page.get_by_role("heading", name="Home", exact=True)
            ).get_by_role("button", name="View project").click()
            desk.get_by_role("button", name="Inspect roof Pending").click()
            desk.get_by_role("button", name="Handoff preview", exact=True).click()
            return desk, desk.get_by_role("region", name="Handoff preview")

        desk, panel = open_preview()
        panel.get_by_role("checkbox", name="Roof inspected", exact=False).check()
        panel.get_by_role("button", name="Generate preview").click()
        initial = panel.locator("pre")
        expect(initial).to_contain_text("Roof inspected")
        exact = initial.inner_text()
        save = panel.get_by_role("button", name="Approve and save package")
        expect(save).to_be_disabled()
        assert api.get(store).json() == [] and page.evaluate("window.savedCopy") is None
        panel.get_by_role(
            "checkbox", name="I reviewed the exact text", exact=False
        ).check()

        def lost(response):
            response.fetch()
            response.abort()

        page.route("**/handoff/snapshots", lost, times=1)
        save.click()
        expect(panel.get_by_role("alert")).to_contain_text("Save unconfirmed")
        save.click()
        expect(panel.get_by_text("Package saved", exact=False)).to_be_visible()
        assert (
            len(api.get(store).json()) == 1
            and page.evaluate("window.savedCopy") is None
        )
        page.reload()
        desk, panel = open_preview()
        panel.get_by_role("button", name="Open package · Version 1").click()
        copied = panel.get_by_role("button", name="Copy approved text")
        copied.click()
        expect(panel.get_by_text("Copied.", exact=False)).to_be_visible()
        assert page.evaluate("window.savedCopy") == exact
        assert desk.evaluate("el=>el.scrollWidth<=el.clientWidth")
        assert before == state(home)

        def reassign_on_copy(request):
            apply(home, task, PLAN | {"worker": "Someone else"})
            request.continue_()

        page.route("**/handoff/snapshots/*", reassign_on_copy, times=1)
        page.evaluate("window.savedCopy = null")
        copied.click()
        expect(panel.get_by_role("alert")).to_contain_text("unavailable for delivery")
        expect(panel.locator("pre")).to_have_count(0)
        assert page.evaluate("window.savedCopy") is None
        assert api.get(store).json()[0]["recipient"] == "Lin"
        browser.close()
