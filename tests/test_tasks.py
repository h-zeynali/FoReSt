import os
import sqlite3
from contextlib import closing
from urllib.parse import urlparse
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import TEXT, client
from test_interpretations import REQUEST, capture
from test_sessions import A, transition

URL = "/api/tasks"
FIRST = "Investigate backend classification"
SECOND = "Correct frontend display"


def command(**changes):
    return {"id": str(uuid4()), "approved": True, **changes}


def test_task_decisions(tmp_path):
    path = tmp_path / "local.db"
    api = client(path)
    original = capture(api, REQUEST)
    other = capture(api, TEXT)
    fields = {
        "title": FIRST,
        "project": "Project B",
        "commitment": True,
        "due": "2028-02-29",
    }
    batch = command(
        action="create", capture=original["id"], tasks=[fields, {"title": SECOND}]
    )
    for change in [
        {"approved": False},
        {"approved": 1},
        {"tasks": []},
        {"tasks": [fields, {"title": "  "}]},
        {"tasks": [fields | {"due": "2027-02-29"}]},
        {"priority": "urgent"},
    ]:
        assert api.post(URL, json=batch | change).status_code == 422
    assert api.post(URL, json=batch | {"capture": str(uuid4())}).status_code == 404
    assert api.get(URL).json() == []
    rows = api.post(URL, json=batch).json()
    assert len(rows) == 2 and len({r["task"] for r in rows}) == 2
    assert api.post(URL, json=batch).json() == rows
    assert api.post(URL, json=batch | {"capture": other["id"]}).status_code == 409
    second, first = rows
    assert second["due"] is None and not second["commitment"]
    link = command(
        action="link", capture=other["id"], task=first["task"], previous=first["seq"]
    )
    linked = api.post(URL, json=link).json()
    assert linked[0]["due"] == fields["due"] and linked[0]["commitment"]
    assert api.post(URL, json=link).json() == linked
    assert (
        api.post(URL, json=link | command(previous=linked[0]["seq"])).status_code == 409
    )
    edit = command(
        action="edit",
        task=first["task"],
        previous=first["seq"],
        fields=fields | {"title": TEXT, "status": "done"},
    )
    assert api.post(URL, json=edit).status_code == 409
    edit["previous"] = linked[0]["seq"]
    result = api.post(URL, json=edit).json()
    assert result[1:] == linked
    assert result[0]["title"] == TEXT and result[0]["status"] == "done"
    api = client(path)
    assert api.get(URL).json() == result
    assert api.get("/api/captures").json() == [other, original]
    assert api.get("/api/context").json() == {"packs": [], "items": []}
    with closing(sqlite3.connect(path)) as db:
        db.execute("""CREATE TRIGGER fail_second BEFORE INSERT ON task_events WHEN NEW.title='Stop'
                    BEGIN SELECT RAISE(ABORT,'rollback'); END""")
        fail = batch | command(tasks=[fields, {"title": "Stop"}])
        assert api.post(URL, json=fail).status_code == 503
        assert api.get(URL).json() == result
        assert not db.execute(
            "SELECT id FROM task_approvals WHERE id=?", (fail["id"],)
        ).fetchone()


def test_ac04_browser(tmp_path):
    path = tmp_path / "inbox.sqlite3"
    api = client(path)
    active = transition(api, 0, "start", "Project A", A).json()
    first = capture(api, REQUEST)
    external = []
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(6000)
        page.on(
            "request",
            lambda r: (
                external.append(r.url)
                if urlparse(r.url).netloc != urlparse(url).netloc
                else None
            ),
        )
        page.goto(url)
        dialog = page.get_by_role("dialog")

        def click(label):
            page.get_by_role("button", name=label, exact=True).click()

        click("Interpret")
        click("Confirm classification")
        expect(page.get_by_text("Revise classification")).to_be_visible()
        assert api.get(URL).json() == []
        click("Layout direction")
        click("Create tasks")
        expect(dialog.get_by_label("Project")).to_have_value("Project B")
        dialog.get_by_label("Task title").fill(FIRST)
        dialog.get_by_label("Commitment").check()
        dialog.get_by_label("Due date").fill("2020-06-03")
        click("Add another task")
        dialog.get_by_label("Task title").last.fill(SECOND)
        assert dialog.evaluate("e=>e.scrollWidth<=e.clientWidth")
        if os.getenv("FOREST_PREVIEW"):
            page.screenshot(path=".forest/task-create.png")
        click("Review changes")
        assert api.get(URL).json() == []
        click("Back")
        click("Review changes")

        def lost(route):
            route.fetch()
            route.abort()

        page.route("**/api/tasks", lost, times=1)
        click("Approve changes")
        expect(dialog.get_by_role("status")).to_contain_text("unconfirmed")
        click("Approve changes")
        expect(dialog.locator("article")).to_have_count(2)
        expect(dialog.locator("article em")).to_have_text("Overdue")
        assert len(api.get(URL).json()) == 2
        click("Close")
        page.get_by_label("Capture text").fill(TEXT)
        click("Save capture")
        click("Link task")
        task = next(row["task"] for row in api.get(URL).json() if row["title"] == FIRST)
        dialog.get_by_label("Existing task").select_option(task)
        click("Review changes")
        click("Approve changes")
        dialog.get_by_text("Linked captures (2)").click()
        expect(dialog.locator("blockquote")).to_have_count(2)
        expect(dialog.locator("blockquote").last).to_have_text(REQUEST)
        expect(dialog.locator("blockquote").first).to_have_text(TEXT)
        assert dialog.evaluate("e=>e.scrollWidth<=e.clientWidth")
        click("Edit task")
        dialog.get_by_label("Status", exact=True).select_option("done")
        click("Review changes")
        click("Approve changes")
        expect(dialog.get_by_text("Change history (3)")).to_be_visible()
        click("Close")
        page.reload()
        expect(page.get_by_role("button", name=FIRST)).to_have_count(2)
        expect(page.get_by_role("button", name=SECOND)).to_have_count(1)
        page.get_by_role("button", name=FIRST).first.click()
        expect(dialog.get_by_text("Linked captures (2)")).to_be_visible()
        expect(dialog.get_by_text("Change history (3)")).to_be_visible()
        click("Close")
        click("Tasks")
        dialog.get_by_label("Show tasks").select_option("commitment")
        expect(dialog.locator("article")).to_have_count(1)
        expect(dialog.locator("article .task-summary").first).to_contain_text("Done")
        dialog.get_by_label("Show tasks").select_option("overdue")
        expect(dialog.locator("article")).to_have_count(0)
        browser.close()
    assert not external
    assert api.get("/api/sessions").json() == active
    assert api.get("/api/captures").json()[1] == first
    assert len(api.get("/api/interpretations").json()) == 1
