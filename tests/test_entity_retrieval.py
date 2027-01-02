import os
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_entities import create, path
from test_scope import setup

from evaluation.retrieval import PEOPLE, seed_pack


def test_choose_one_same_name_person_from_the_desk(tmp_path):
    api = client(tmp_path / "inbox.sqlite3")
    pack, rows = seed_pack(api, {}, "Review", PEOPLE)
    for label in ("Facilities", "Hardware"):
        create(api, {"id": rows[label]["source"]}, "Alex Morgan", label)
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.goto(url)
        page.get_by_role("button", name="AI Request Desk").click()
        desk = page.get_by_role("dialog")
        desk.get_by_label("Saved pack").select_option(str(pack))
        desk.get_by_role("button", name="Select context").click()
        desk.get_by_role("textbox", name="Prompt").fill("Alex Morgan")
        chooser = desk.get_by_label("Linked person or topic")
        expect(chooser.locator("option")).to_have_count(3)
        chooser.select_option(label="Person · Alex Morgan · Hardware")
        desk.get_by_role("button", name="Preview selection").click()
        expect(desk.locator("pre")).to_contain_text("bench calibration")
        expect(desk.locator("pre")).not_to_contain_text("elevator inspection")
        expect(desk.get_by_text("Confirmed entity link")).to_be_visible()
        desk.get_by_role("button", name="Approve and save locally").click()
        expect(desk.get_by_text("Reviewed selection", exact=True)).to_be_visible()
        browser.close()


def test_link_scope_and_stale_review(tmp_path):
    api, home, work = setup(tmp_path / "db")
    pack, rows = seed_pack(home, {}, "Review", PEOPLE)
    other, foreign = seed_pack(work, {}, "Review", PEOPLE)
    primary = {"id": rows["Hardware"]["source"]}
    entity = create(api, primary, "Alex Morgan", "Hardware")
    outside = create(
        api, {"id": foreign["Hardware"]["source"]}, "Alex Morgan", "Archive"
    )
    draft = {"pack": pack, "prompt": "Alex Morgan", "selection": {"entity": entity}}
    desk = "/api/ai-desk"
    picker = f"{desk}/packs/{pack}/entities"
    assert work.get(picker).status_code == 404
    assert home.get(f"{desk}/packs/{other}/entities").status_code == 404
    assert [row["id"] for row in home.get(picker).json()] == [entity]
    preview = home.post(desk + "/preview", json=draft)
    preview.raise_for_status()
    view = preview.json()
    assert view["manifest"]["selected"] == [rows["Hardware"]["rev"]]
    for selection in (
        {"entity": outside},
        {"entity": entity, "pin": [rows["Facilities"]["rev"]]},
        {"entity": entity, "compare": other},
    ):
        assert home.post(
            desk + "/preview", json=draft | {"selection": selection}
        ).is_client_error
    original = home.post(
        desk,
        json=draft | {"approved": True, "id": str(uuid4()), "stamp": view["stamp"]},
    )
    original.raise_for_status()
    links = path(primary)
    revision = api.get(links).json()["revision"]
    for action in ("unlink", "link"):
        result = api.post(
            links,
            json={
                "id": str(uuid4()),
                "approved": True,
                "action": action,
                "entity": entity,
                "previous": revision,
            },
        )
        result.raise_for_status()
        revision = result.json()["revision"]
        if action == "unlink":
            assert home.get(picker).json() == []
            assert home.post(desk + "/preview", json=draft).status_code == 409
    assert (
        home.post(
            desk,
            json=draft | {"approved": True, "id": str(uuid4()), "stamp": view["stamp"]},
        ).status_code
        == 409
    )
    assert home.get(desk).json()[0]["assembly"] == view
