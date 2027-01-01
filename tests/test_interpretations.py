import os
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import TEXT, client
from test_sessions import A, transition

BASE = "/api/interpretations"
REQUEST = "Project B's signal classification display is incorrect. Please inspect both backend and frontend and fix it soon."


def capture(api, text):
    return api.post("/api/captures", json={"id": str(uuid4()), "text": text}).json()


def test_revision_guards(tmp_path):
    path = tmp_path / "local.db"
    api = client(path)
    original = capture(api, TEXT)
    other = capture(api, "Other")
    url = BASE + "/" + original["id"]
    fields = {
        "project": TEXT,
        "topics": "FPGA",
        "action": "Inspect",
        "category": "request",
        "reporter": "",
        "timing": "soon",
    }
    decision = {
        "id": str(uuid4()),
        "previous": None,
        "outcome": "deferred",
        "fields": fields,
    }
    assert api.get(BASE).json() == []
    assert api.post(BASE + "/" + str(uuid4()), json=decision).status_code == 404
    assert api.post(url, json=decision | {"create_task": True}).status_code == 422
    assert (
        api.post(
            url,
            json=decision
            | {"outcome": "confirmed", "fields": fields | {"category": "unknown"}},
        ).status_code
        == 422
    )
    first = api.post(url, json=decision).json()
    assert first[0]["fields"] == fields and first[0]["recorded"]
    assert api.post(url, json=decision).json() == first
    assert api.post(BASE + "/" + other["id"], json=decision).status_code == 409
    assert api.post(url, json=decision | {"outcome": "rejected"}).status_code == 409
    revised = decision | {
        "id": str(uuid4()),
        "outcome": "confirmed",
        "fields": fields | {"category": "note"},
    }
    assert api.post(url, json=revised).status_code == 409
    revised["previous"] = decision["id"]
    assert api.post(BASE + "/" + other["id"], json=revised).status_code == 409
    assert api.post(url, json=revised).is_success
    third = revised | {"id": str(uuid4()), "previous": revised["id"], "fields": fields}
    assert api.post(url, json=third | {"outcome": "deferred"}).status_code == 409
    assert api.post(url, json=third).is_success
    api = client(path)
    assert [r["fields"]["category"] for r in api.get(BASE).json()] == [
        "request",
        "note",
        "request",
    ]
    assert api.get("/api/captures").json() == [other, original]


def test_manager_request(tmp_path):
    path = tmp_path / "inbox.sqlite3"
    api = client(path)
    session = transition(api, 0, "start", "Project A", A).json()
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(6000)

        def click(label):
            page.get_by_role("button", name=label, exact=True).click()

        def field(label):
            return page.get_by_label(label, exact=True)

        page.goto(url)
        field("Capture text").fill(REQUEST)
        click("Save capture")
        click("Interpret")
        original = api.get("/api/captures").json()
        assert original[0]["text"] == REQUEST
        expect(field("Category")).to_have_value("bug")
        expect(field("Project or activity")).to_have_value("Project B")
        expect(field("Topics")).to_have_value("backend, frontend")
        expect(field("Suggested action")).to_have_value("Investigate and fix")
        expect(field("Timing note")).to_have_value("soon")
        expect(field("Reported by")).to_have_value("")
        assert api.get(BASE).json() == []
        field("Reported by").fill("Manager")
        click("Layout direction")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if os.getenv("FOREST_PREVIEW"):
            page.screenshot(path=".forest/interpret.png", full_page=True)
        click("Defer")
        expect(page.get_by_text("Deferred · Unclassified")).to_be_visible()
        page.reload()
        click("Continue review")
        expect(field("Reported by")).to_have_value("Manager")
        field("Project or activity").fill("Project Beta")
        click("Reject")
        expect(page.get_by_text("Rejected · Unclassified")).to_be_visible()
        page.reload()
        page.get_by_text("Review history (2)").click()
        expect(page.get_by_text("Project Beta", exact=True)).to_be_visible()
        click("Interpret")
        expect(field("Project or activity")).to_have_value("Project B")
        field("Category").select_option("request")

        def lost(route):
            route.fetch()
            route.abort()

        page.route("**/api/interpretations/*", lost, times=1)
        click("Confirm classification")
        expect(page.get_by_role("alert")).to_contain_text("Save unconfirmed")
        click("Confirm classification")
        expect(page.locator("article small")).to_have_text("Confirmed · Work request")
        expect(page.locator(".focus-line")).to_contain_text("Project A")
        browser.close()
    api = client(path)
    assert [r["outcome"] for r in api.get(BASE).json()] == [
        "confirmed",
        "rejected",
        "deferred",
    ]
    assert api.get("/api/captures").json() == original
    assert api.get("/api/sessions").json() == session
    assert api.get("/api/context").json() == {"packs": [], "items": []}
    assert api.get("/api/ai-desk").json() == []


def test_mixed_direction_and_unknown(tmp_path):
    api = client(tmp_path / "inbox.sqlite3")
    text = "\u067e\u0631\u0648\u0698\u0647 FPGA \u0628\u0631\u0631\u0633\u06cc Ethernet \u0647\u0641\u062a\u0647 \u0622\u06cc\u0646\u062f\u0647"
    capture(api, text)
    capture(api, "10G")
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page()
        page.set_default_timeout(5000)
        page.goto(url)
        articles = page.locator("article")
        articles.first.get_by_text("Interpret", exact=True).click()
        expect(articles.first.get_by_text("Confirm classification")).to_be_disabled()
        articles.first.get_by_role("button", name="Cancel", exact=True).click()
        articles.last.get_by_text("Interpret", exact=True).click()
        expect(page.get_by_label("Topics")).to_have_value("Ethernet")
        expect(page.get_by_label("Project or activity")).to_have_value(
            text.split(" \u0628")[0]
        )
        expect(page.get_by_label("Timing note")).to_have_value(
            "\u0647\u0641\u062a\u0647 \u0622\u06cc\u0646\u062f\u0647"
        )
        page.get_by_text("Confirm classification").click()
        expect(articles.last.locator("small")).to_have_text("Confirmed · Work request")
        browser.close()
    assert len(api.get(BASE).json()) == 1
