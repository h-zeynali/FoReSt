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
    extra, notes = seed_pack(
        api, {}, "Follow-up", {"Check": ("observation", "Bench follow-up confirmed.")}
    )
    person = api.get(f"/api/ai-desk/packs/{pack}/entities").json()
    hardware = next(e["id"] for e in person if e["detail"] == "Hardware")
    link(api, notes["Check"]["source"], hardware)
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
        desk.get_by_text("Additional activity packs", exact=True).click()
        desk.get_by_role("checkbox", name=f"Follow-up · v1 · Pack {extra}").check()
        desk.get_by_role("button", name="Preview selection").click()
        expect(desk.locator("pre")).to_contain_text("Bench follow-up confirmed.")
        expect(desk.locator("pre")).to_contain_text(f"Follow-up · v1 · Pack {extra}")
        expect(desk.locator("pre")).not_to_contain_text("elevator inspection")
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


def link(api, source, entity):
    endpoint = path({"id": source})
    result = api.post(
        endpoint,
        json={
            "id": str(uuid4()),
            "approved": True,
            "action": "link",
            "entity": entity,
            "previous": api.get(endpoint).json()["revision"],
        },
    )
    result.raise_for_status()


def test_additional_pack_scope_rechecked_on_save_and_reopen(tmp_path):
    api, home, work = setup(tmp_path / "db")
    anchor, anchor_rows = seed_pack(api, {}, "Review", PEOPLE)
    extra, extra_rows = seed_pack(
        api, {}, "Results", {"R": ("observation", "10G result")}
    )
    _, ignored_rows = seed_pack(
        api, {}, "Unselected", {"U": ("observation", "Unselected 10G")}
    )
    foreign, _ = seed_pack(home, {}, "Results", {"F": ("observation", "Foreign 10G")})
    topic = create(api, {"id": anchor_rows["Hardware"]["source"]}, "10G", kind="topic")
    link(api, extra_rows["R"]["source"], topic)
    link(api, ignored_rows["U"]["source"], topic)
    desk = "/api/ai-desk"
    ids = {"extra_packs": [extra], "entity": topic}
    draft = {"pack": anchor, "prompt": "10G", "selection": ids}
    result = api.post(desk + "/preview", json=draft)
    result.raise_for_status()
    review = result.json()
    assert {row["id"] for row in review["manifest"]["member_packs"].values()} == {
        anchor,
        extra,
    }
    assert "Unselected 10G" not in review["material"]
    assert (
        api.get(
            f"{desk}/packs/{anchor}/entities", params={"extra": foreign}
        ).status_code
        == 404
    )
    for selection, status in (
        (ids | {"extra_packs": [foreign]}, 404),
        (ids | {"extra_packs": [extra, extra]}, 422),
        (ids | {"extra_packs": [anchor]}, 422),
        ({"extra_packs": [extra]}, 422),
    ):
        assert (
            api.post(
                desk + "/preview", json=draft | {"selection": selection}
            ).status_code
            == status
        )
    command = draft | {"approved": True, "id": str(uuid4()), "stamp": review["stamp"]}
    api.post(desk, json=command).raise_for_status()
    assert api.post(desk, json=command).json()["assembly"] == review
    reply = {"id": str(uuid4()), "text": "Based on both activities."}
    api.post(f"{desk}/{command['id']}/responses", json=reply).raise_for_status()
    assert (
        api.post(
            f"{desk}/{command['id']}/responses/{reply['id']}/reviews",
            json={
                "id": str(uuid4()),
                "start": 0,
                "end": 5,
                "kind": "proposal",
                "statement": "Based",
            },
        ).status_code
        == 422
    )
    counts = api.get("/api/activity-scope").json()["activities"]["Results"]
    moved = api.post(
        "/api/activity-scope",
        json={
            "activity": "Results",
            "project": "Work",
            "project_id": work.headers["X-Forest-Project"],
            "project_revision": 2,
            "counts": counts,
            "approved": True,
        },
    )
    moved.raise_for_status()
    assert api.get(desk).json() == []
    assert work.get(desk).json() == []
    assert api.post(desk, json=command).status_code == 404
    assert api.post(desk, json=command | {"id": str(uuid4())}).status_code == 404
