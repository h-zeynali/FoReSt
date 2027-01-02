import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_interpretations import capture


def path(item):
    return "/api/captures/" + item["id"] + "/entities"


def command(action, previous=0, **fields):
    return dict(
        id=str(uuid4()), approved=True, previous=previous, action=action, **fields
    )


def create(api, item, name, detail="", kind="person"):
    endpoint = path(item)
    review = api.get(endpoint).json()
    result = api.post(
        endpoint,
        json=command("create", review["revision"], name=name, detail=detail, kind=kind),
    )
    result.raise_for_status()
    return result.json()["entity"]


def test_match_names_without_inferring_identity(tmp_path):
    db = tmp_path / "local.db"
    api = client(db)
    seed = capture(api, "Directory setup")
    karimi_name = "\u06a9\u0631\u06cc\u0645\u06cc"
    original = capture(api, "\u0643\u0631\u064a\u0645\u064a reviewed C++ with Joann.")
    endpoint = path(original)
    assert api.get(endpoint).json() == {
        "revision": 0,
        "links": [],
        "history": [],
        "candidates": [],
        "more": False,
    }
    with sqlite3.connect(db) as conn:
        assert not conn.execute(
            "SELECT 1 FROM sqlite_master WHERE name='entities'"
        ).fetchone()
    lab = create(api, seed, karimi_name, "Lab")
    home = create(api, seed, karimi_name, "Home")
    topic = create(api, seed, "C++", kind="topic")
    create(api, seed, "C", kind="topic")
    create(api, seed, "Ann")
    comparison = api.get(endpoint).json()
    assert {row["id"] for row in comparison["candidates"]} == {lab, home, topic}
    assert not comparison["links"] and not comparison["history"]
    assert [
        row["id"] for row in api.get(endpoint, params={"q": "LAB"}).json()["candidates"]
    ] == [lab]
    selection = command("link", entity=lab)
    assert api.post(endpoint, json=selection | {"approved": False}).status_code == 422
    result = api.post(endpoint, json=selection)
    result.raise_for_status()
    saved = result.json()
    assert api.post(endpoint, json=selection).json() == saved
    assert api.post(path(seed), json=selection).status_code == 409
    assert api.post(endpoint, json=command("link", entity=home)).status_code == 409
    latest = api.get(endpoint).json()
    assert [row["id"] for row in latest["links"]] == [lab]
    assert latest["links"][0]["name"] == karimi_name
    assert all(row["id"] != lab for row in latest["candidates"])
    assert api.get("/api/context").json() == {"packs": [], "items": []}
    assert api.get("/api/interpretations").json() == []
    assert api.get("/api/captures").json() == [original, seed]
    clear = command("unlink", saved["revision"], entity=lab)
    api.post(endpoint, json=clear).raise_for_status()
    assert api.post(endpoint, json=selection).json() == saved
    reopened = client(db).get(endpoint).json()
    assert reopened["links"] == []
    assert [row["action"] for row in reopened["history"]] == ["unlink", "link"]


def test_atomic_create_and_duplicate_race(tmp_path):
    db = tmp_path / "db"
    api = client(db)
    left = capture(api, "A")
    right = capture(api, "B")
    commands = [
        (path(left), command("create", name="Caf\u00e9", kind="topic")),
        (path(right), command("create", name="  CAFE\u0301  ", kind="topic")),
    ]

    def write(job):
        endpoint, body = job
        return client(db).post(endpoint, json=body)

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(write, commands))
    assert sorted(result.status_code for result in results) == [200, 409]
    for (endpoint, body), result in zip(commands, results, strict=True):
        state = api.get(endpoint).json()
        if result.is_success:
            assert api.post(endpoint, json=body).json() == result.json()
            assert [row["name"] for row in state["links"]] == [body["name"]]
        else:
            assert result.json()["detail"] == "entity_exists"
            assert state["links"] == []
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0] == 1
        assert (
            conn.execute("SELECT COUNT(*) FROM capture_entity_events").fetchone()[0]
            == 1
        )


def test_review_entities_from_rtl_inbox(tmp_path):
    api = client(tmp_path / "inbox.sqlite3")
    create(api, capture(api, "Directory setup"), "Alex Morgan", "Facilities")
    capture(api, "Alex Morgan reported a 10G issue.")
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(8000)
        page.goto(url)
        page.get_by_role("button", name="Layout direction").click()
        original = page.locator("article").filter(has_text="Alex Morgan reported")
        original.get_by_role("button", name="Review entity links").click()
        review = original.get_by_role("region", name="Review entity links")
        review.get_by_label("Entity name").fill("Alex Morgan")
        review.get_by_label("Distinguishing detail").fill("Lab")
        review.get_by_role("button", name="Create and link").click()
        expect(review.get_by_role("region", name="Confirmed links")).to_contain_text(
            "Lab"
        )
        review.get_by_label("Entity kind").select_option("topic")
        review.get_by_label("Entity name").fill("10G")
        review.get_by_role("button", name="Create and link").click()
        expect(review.get_by_role("region", name="Confirmed links")).to_contain_text(
            "10G"
        )
        second = capture(api, "Alex Morgan shared notes.")
        page.reload()
        notes = page.locator("article").filter(has_text="Alex Morgan shared")
        notes.get_by_role("button", name="Review entity links").click()
        review = notes.get_by_role("region", name="Review entity links")
        expect(review.get_by_role("region", name="Confirmed links")).to_contain_text(
            "No confirmed links"
        )
        candidate = review.get_by_role("region", name="Name matches in this capture")
        expect(candidate).to_contain_text("Alex Morgan")
        expect(candidate.get_by_role("button", name="Confirm link")).to_have_count(2)
        link = candidate.get_by_role(
            "button", name="Confirm link Person Alex Morgan Lab"
        )

        def lose_response(route):
            route.fetch()
            route.abort()

        page.route("**/api/captures/*/entities", lose_response, times=1)
        link.click()
        expect(review.get_by_role("alert")).to_contain_text("Save unconfirmed")
        link.click()
        expect(review.get_by_role("region", name="Confirmed links")).to_contain_text(
            "Lab"
        )
        review.get_by_role("button", name="Remove link").click()
        expect(review.get_by_text("Entity link history (2)")).to_be_visible()
        assert api.get(path(second)).json()["links"] == []
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        browser.close()
