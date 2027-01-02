import os
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_entities import create, path
from test_entity_retrieval import link
from test_scope import setup

from evaluation.retrieval import seed_pack

BASE = "/api/ai-desk/discovery"


def test_discovery_uses_scope_current_links_and_saved_versions(tmp_path):
    api, home, work = setup(tmp_path / "db")
    hardware, rows = seed_pack(
        home, {}, "Bench", {"H": ("observation", "Check report")}
    )
    followup, supporting = seed_pack(
        home, {}, "Follow-up", {"F": ("observation", "Repeat test")}
    )
    outside, other = seed_pack(
        work, {}, "Bench", {"O": ("observation", "Other project report")}
    )
    _, same_name = seed_pack(
        home, {}, "Facilities", {"F": ("observation", "Inspect elevator")}
    )
    primary = {"id": rows["H"]["source"]}
    selected = create(api, primary, "Alex Morgan", "Hardware")
    namesake = create(
        api, {"id": same_name["F"]["source"]}, "Alex Morgan", "Facilities"
    )
    link(api, supporting["F"]["source"], selected)
    link(api, other["O"]["source"], selected)
    topic = create(api, primary, "10G", kind="topic")
    second = home.post(
        "/api/context/items",
        json={
            "id": str(uuid4()),
            "source": primary["id"],
            "activity": "Bench",
            "approved": True,
            "previous": 0,
            "kind": "question",
            "text": "Was the bench calibrated?",
        },
    )
    second.raise_for_status()
    home.post(
        "/api/context/packs",
        json={
            "activity": "Bench",
            "approved": True,
            "previous": 1,
            "revisions": [rows["H"]["rev"], second.json()["rev"]],
        },
    ).raise_for_status()
    extra_version = next(
        p["id"]
        for p in home.get("/api/context").json()["packs"]
        if p["activity"] == "Bench" and p["version"] == 2
    )
    before = home.get("/api/context").json(), home.get("/api/ai-desk").json()
    assert {e["id"] for e in home.get(BASE + "/entities").json()} == {
        selected,
        namesake,
        topic,
    }
    assert [e["id"] for e in work.get(BASE + "/entities").json()] == [selected]
    matches = home.get(BASE + "/packs", params={"entity": selected}).json()
    assert [row["id"] for row in matches] == [extra_version, hardware, followup]
    assert all(row["linked_captures"] == 1 for row in matches)
    assert all(
        set(row) == {"id", "activity", "version", "created_at", "linked_captures"}
        for row in matches
    )
    assert [
        row["id"]
        for row in work.get(BASE + "/packs", params={"entity": selected}).json()
    ] == [outside]
    assert work.get(BASE + "/packs", params={"entity": namesake}).json() == []
    assert [
        row["id"] for row in home.get(BASE + "/packs", params={"entity": topic}).json()
    ] == [extra_version, hardware]
    assert (home.get("/api/context").json(), home.get("/api/ai-desk").json()) == before
    endpoint = path(primary)
    api.post(
        endpoint,
        json={
            "id": str(uuid4()),
            "approved": True,
            "action": "unlink",
            "entity": selected,
            "previous": api.get(endpoint).json()["revision"],
        },
    ).raise_for_status()
    assert [
        row["id"]
        for row in home.get(BASE + "/packs", params={"entity": selected}).json()
    ] == [followup]


def test_discovered_pack_opens_filtered_review_without_saving(tmp_path):
    api = client(tmp_path / "inbox.sqlite3")
    _, rows = seed_pack(
        api,
        {},
        "Bench",
        {
            "H": ("observation", "Check calibration"),
            "F": ("observation", "Inspect elevator"),
        },
    )
    for label, detail in (("H", "Hardware"), ("F", "Facilities")):
        create(api, {"id": rows[label]["source"]}, "Alex Morgan", detail)
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.goto(url)
        page.get_by_role("button", name="AI Request Desk").click()
        desk = page.get_by_role("dialog")
        desk.get_by_text("Find packs by confirmed link", exact=True).click()
        desk.get_by_label("Person or topic to find").select_option(
            label="Person · Alex Morgan · Hardware"
        )
        desk.get_by_role("button", name="Find matching packs").click()
        expect(desk.get_by_text("Linked captures 1", exact=False)).to_be_visible()
        desk.get_by_role("button", name="Review pack · Bench · Version 1").click()
        expect(
            desk.get_by_label("Linked person or topic").locator("option:checked")
        ).to_have_text("Person · Alex Morgan · Hardware")
        desk.get_by_role("button", name="Preview selection").click()
        expect(desk.locator("pre")).to_contain_text("Check calibration")
        expect(desk.locator("pre")).not_to_contain_text("Inspect elevator")
        assert api.get("/api/ai-desk").json() == []
        desk.get_by_role("button", name="Cancel selection").click()
        expect(desk.get_by_label("Saved pack")).to_have_value("0")
        browser.close()
