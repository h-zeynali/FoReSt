import os
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_interpretations import capture
from test_sessions import A, B, transition
from test_tasks import command

CONTEXT = "/api/context"
DESK = "/api/ai-desk"
MAP = "/api/activity-scope"
FOCUS = "/api/interruptions"
HEADER = "X-Forest-Project"


def setup(path):
    api = client(path)
    projects = []
    for name in ("Home", "Work"):
        event = api.post("/api/projects", json=command(name=name)).json()["events"][0]
        scoped = client(path)
        scoped.headers[HEADER] = event["project_id"]
        projects.append(scoped)
    return api, *projects


def seed(api, text):
    source = capture(api, text)
    fields = {"activity": "Review", "previous": 0, "approved": True}
    rev = api.post(
        CONTEXT + "/items",
        json=fields
        | {
            "id": str(uuid4()),
            "source": source["id"],
            "kind": "proposal",
            "text": text,
        },
    ).json()["rev"]
    assert api.post(CONTEXT + "/packs", json=fields | {"revisions": [rev]}).is_success
    pack = api.get(CONTEXT).json()["packs"][0]
    assert pack["version"] == 1 and pack["activity"] == "Review"
    request = command(pack=pack["id"], prompt=text)
    assert api.post(DESK, json=request).is_success
    return request


def test_scope_isolation(tmp_path):
    api, a, b = setup(tmp_path / "db")
    one = seed(a, "Inspect")
    two = seed(b, "Deploy")
    assert not api.get(CONTEXT).json()["items"]
    assert [r["text"] for r in b.get(CONTEXT).json()["items"]] == ["Deploy"]
    assert [r["prompt"] for r in a.get(DESK).json()] == ["Inspect"]
    preview = {"pack": two["pack"], "prompt": "Deploy", "selection": {}}
    assert a.post(DESK + "/preview", json=preview).status_code == 404
    assert a.post(DESK, json=two).status_code == 404
    assert a.post(
        DESK + "/preview",
        json=preview | {"pack": one["pack"], "selection": {"compare": two["pack"]}},
    ).is_client_error
    assert (
        b.post(DESK + "/preview", json=preview).json()["manifest"]["activity"]
        == "Review"
    )
    url = DESK + "/" + one["id"] + "/responses"
    answer = {"id": str(uuid4()), "text": "Result"}
    assert b.post(url, json=answer).status_code == 404
    assert a.post(url, json=answer).is_success
    review = {
        "id": str(uuid4()),
        "kind": "proposal",
        "statement": "Check",
        "start": 0,
        "end": 6,
    }
    route = url + "/" + answer["id"] + "/reviews"
    assert b.post(route, json=review).status_code == 404
    assert a.post(route, json=review).is_success
    assert (
        b.post(
            DESK + "/reviews/" + review["id"],
            json={"confirmed": True, "decision": "approved"},
        ).status_code
        == 404
    )
    assert b.get(DESK).json()[0]["responses"] == []
    assert transition(a, 0, "start", "Review", A | {"version": 1}).is_success
    assert b.get(MAP + "/active").json()["active"] == a.headers[HEADER]
    assert transition(b, 0, "start", "Review", B).status_code == 423
    assert b.get("/api/sessions").json() == []
    priority = command(
        session=1, previous=0, choice="priority", level="high", reason="Lab"
    )
    assert a.post(FOCUS, json=priority).is_success
    assert b.post(FOCUS, json=priority).status_code == 409
    assert transition(a, 1, "pause", "Review", A).is_success
    assert transition(b, 0, "start", "Review", B).is_success
    assert b.get(FOCUS).json() == []
    assert b.post(FOCUS, json=priority | command(session=3, level="low")).is_success
    assert transition(b, 3, "pause", "Review", B).is_success
    assert (
        transition(a, 2, "resume", "Review").json()[0]["packet"]["objective"]
        == A["objective"]
    )
    assert a.get(FOCUS).json()[0]["level"] == "high"
    assert api.get(CONTEXT, headers={HEADER: str(uuid4())}).status_code == 404


def test_mapping(tmp_path):
    api, a, b = setup(tmp_path / "db")
    seed(api, "Inspect")
    seed(b, "Other")
    baseline = api.get(CONTEXT).json()
    requests = api.get(DESK).json()

    def mapping():
        return {
            "activity": "Review",
            "project": "Home",
            "project_id": a.headers[HEADER],
            "project_revision": 1,
            "counts": api.get(MAP).json()["activities"]["Review"],
            "approved": True,
        }

    m = mapping()
    assert api.post(MAP, json=m | {"approved": False}).status_code == 422
    assert (
        api.post(
            MAP,
            json=m
            | {
                "project": "Work",
                "project_id": b.headers[HEADER],
                "project_revision": 2,
            },
        ).status_code
        == 409
    )
    assert transition(api, 0, "start", "Review", A).is_success
    assert api.post(MAP, json=mapping()).status_code == 409
    assert transition(api, 1, "pause", "Review", A).is_success
    assert api.post(MAP, json=m).status_code == 409
    m = mapping()
    for _ in range(2):
        assert api.post(MAP, json=m).is_success
    assert api.get(DESK).json() == []
    assert a.get(DESK).json() == requests
    assert a.get(CONTEXT).json() == baseline
    assert api.get(MAP).json()["activities"] == {}
    assert transition(a, 2, "resume", "Review").is_success
    assert (
        api.post(
            CONTEXT + "/packs",
            json={
                "activity": "Review",
                "approved": True,
                "previous": 1,
                "revisions": [1],
            },
        ).status_code
        == 409
    )


def test_scope_picker(tmp_path):
    api, a, b = setup(tmp_path / "inbox.sqlite3")
    seed(api, "Old decision")
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(5000)
        page.on("dialog", lambda d: d.accept())

        def click(text):
            page.get_by_role("button", name=text, exact=True).click()

        page.goto(url)
        click("Change scope")
        click("Home Select")
        expect(page.get_by_text("Activity scope · Home")).to_be_visible()
        click("Layout direction")
        click("Map existing activity")
        click("Review mapping")
        click("Cancel")
        assert api.get(CONTEXT).json()["packs"]
        click("Map existing activity")
        click("Review mapping")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        click("Confirm mapping")
        expect(page.get_by_role("button", name="Map existing activity")).to_be_visible()
        click("Knowledge & context")
        expect(page.get_by_text("Old decision", exact=True).first).to_be_visible()
        click("Change scope")
        click("Work Select")
        expect(page.get_by_text("Activity scope · Work")).to_be_visible()
        click("Knowledge & context")
        expect(page.get_by_text("Old decision", exact=True)).to_have_count(0)
        assert a.get(CONTEXT).json()["packs"]
        assert not b.get(CONTEXT).json()["packs"]
        browser.close()
