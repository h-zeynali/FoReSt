import os
import sqlite3
from contextlib import closing
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_ai_desk import DESK, packs
from test_browser import server
from test_capture import TEXT, client

PREFIX = "Private \U0001f331\r\n"
ANSWER = PREFIX + TEXT + "\r\nKeep out"


def seed(api):
    packs(api)
    request, reply = str(uuid4()), str(uuid4())
    api.post(
        DESK, json={"id": request, "pack": 1, "prompt": "Check", "approved": True}
    ).raise_for_status()
    api.post(
        f"{DESK}/{request}/responses", json={"id": reply, "text": ANSWER}
    ).raise_for_status()
    return request, reply


def test_independent_reviews(tmp_path):
    path = tmp_path / "db"
    api = client(path)
    request, reply = seed(api)
    before = api.get("/api/context").json()
    original = api.get("/api/captures").json()
    url = f"{DESK}/{request}/responses/{reply}/reviews"
    draft = {
        "id": str(uuid4()),
        "start": len(PREFIX),
        "end": len(PREFIX + TEXT),
        "statement": "10G support",
        "kind": "proposal",
    }
    assert api.post(url.replace(request, str(uuid4())), json=draft).status_code == 404
    for change in [
        {"kind": "fact"},
        {"start": -1},
        {"end": 5000},
        {"statement": " "},
        {"end": 1},
    ]:
        assert api.post(url, json=draft | change).status_code == 422
    pending = api.post(url, json=draft).json()
    assert pending["decision"] is None
    assert api.post(url, json=draft).json() == pending
    assert api.post(url, json=draft | {"statement": "altered"}).status_code == 409

    def decide(key, decision, confirmed=True):
        return api.post(
            f"{DESK}/reviews/{key}", json={"decision": decision, "confirmed": confirmed}
        )

    assert decide(draft["id"], "approved", False).status_code == 422
    assert decide(draft["id"], "rejected").is_success
    assert decide(draft["id"], "approved").status_code == 409
    key = str(uuid4())
    api.post(
        url, json=draft | {"id": key, "statement": "Verify 10G?", "kind": "question"}
    ).raise_for_status()
    api = client(path)
    assert api.get("/api/context").json() == before
    assert api.get("/api/captures").json() == original
    with closing(sqlite3.connect(path)) as db:
        db.execute(
            "CREATE TRIGGER stop_review BEFORE INSERT ON knowledge_revisions BEGIN SELECT RAISE(ABORT,'test'); END"
        )
        assert decide(key, "approved").status_code == 503
        assert api.get("/api/captures").json() == original
        db.execute("DROP TRIGGER stop_review")
    result = decide(key, "approved").json()
    assert result == decide(key, "approved").json()
    assert decide(key, "rejected").status_code == 409
    api = client(path)
    after = api.get("/api/context").json()
    assert after["packs"] == before["packs"] and after["items"][:-1] == before["items"]
    item = after["items"][-1]
    assert (
        item["rev"] == result["revision"] and item["approved_at"] == result["decided"]
    )
    assert (
        item["activity"] == "FPGA"
        and item["text"] == "Verify 10G?"
        and item["kind"] == "question"
    )
    capture, *rest = api.get("/api/captures").json()
    assert (
        rest == original and item["source"] == capture["id"] and capture["text"] == TEXT
    )
    assert all(value in capture["origin"] for value in (request, reply, key))
    reviews = api.get(DESK).json()[0]["responses"][0]["reviews"]
    assert [r["decision"] for r in reviews] == ["rejected", "approved"]
    api.post(
        "/api/context/packs",
        json={
            "activity": "FPGA",
            "previous": 2,
            "approved": True,
            "revisions": sorted(
                [2, item["rev"]], key=lambda rev: after["items"][rev - 1]["id"]
            ),
        },
    ).raise_for_status()
    preview = api.post(
        DESK + "/preview",
        json={
            "pack": 3,
            "prompt": "Check",
            "selection": {"quotes": [{"first": 1, "last": 1, "rev": item["rev"]}]},
        },
    )
    material = preview.json()["material"]
    assert (
        "Unverified AI response" in material
        and reply not in material
        and "Keep out" not in material
    )


def test_browser_review(tmp_path):
    api = client(tmp_path / "inbox.sqlite3")
    request, _ = seed(api)
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(6000)
        page.goto(url)

        def click(label):
            page.get_by_role("button", name=label, exact=True).click()

        def open_review():
            click("AI Request Desk")
            page.get_by_label("Request history").select_option(request)
            page.get_by_text("Review for knowledge", exact=False).click()

        click("Layout direction")
        open_review()
        passage = page.get_by_role("textbox", name="Response passage")
        passage.evaluate(
            "e=>e.setSelectionRange(e.value.indexOf('\\n')+1,e.value.lastIndexOf('\\n'))"
        )
        click("Use selection")
        statement = page.get_by_role("textbox", name="Proposed statement")
        expect(statement).to_have_value(TEXT)
        statement.fill("Inspect 10G link")
        click("Save for review")
        expect(page.get_by_text("Pending review", exact=False)).to_be_visible()
        click("Close")
        open_review()
        click("Approve addition")
        expect(page.get_by_text("Knowledge revision #3")).to_be_visible()
        assert page.locator("dialog").evaluate("el=>el.scrollWidth<=el.clientWidth")
        click("Close")
        expect(page.locator("article").first).to_contain_text("Saved AI excerpt")
        click("Knowledge & context")
        live = page.locator("article:visible").filter(has_text="Inspect 10G link")
        expect(live).to_have_count(1)
        live.locator("summary").click()
        expect(live).to_contain_text("Saved AI excerpt")
        expect(live).to_contain_text(request)
        browser.close()
