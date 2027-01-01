import os
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_interpretations import capture
from test_sessions import A, B, evidence, transition
from test_tasks import command

URL = "/api/interruptions"
TODAY = date.today().isoformat()
LATER = (date.today() + timedelta(days=2)).isoformat()


def setup_work(path, **values):
    api = client(path)
    active = transition(api, 0, "start", "A", A).json()
    incoming = capture(api, "B needs review")
    task = {
        "title": "Test backend",
        "project": "B",
        "commitment": True,
        "due": TODAY,
    } | values
    row = api.post(
        "/api/tasks",
        json=command(action="create", capture=incoming["id"], tasks=[task]),
    ).json()[0]
    return (
        api,
        active,
        {
            "task": row["task"],
            "revision": row["seq"],
            "target": "B",
            "session": 1,
            "previous": 0,
        },
    )


def test_decline_and_revisit(tmp_path):
    path = tmp_path / "local.db"
    api, active, review = setup_work(path)
    tasks = api.get("/api/tasks").json()
    assert api.get("/api/sessions").json() == active
    assert api.get(URL).json() == []
    priority = command(
        session=1,
        previous=0,
        choice="priority",
        level="normal",
        reason="Finish the current run",
    )
    assert api.post(URL, json=priority | {"approved": False}).status_code == 422
    record = api.post(URL, json=priority).json()["events"][0]
    assert record["priority"] == "unset" and record["actor"] == "local_user"
    assert api.post(URL + "/preview", json=review).status_code == 409
    review["previous"] = record["seq"]
    preview = api.post(URL + "/preview", json=review).json()
    assert preview["suggestion"] == "switch" and preview["reason"] == "commitment"
    decline = command(**review, choice="continue", day=TODAY)
    assert api.post(URL, json=decline | {"packet": B}).status_code == 422
    state = api.post(URL, json=decline).json()
    assert state["sessions"] == active
    assert state["events"][0]["choice"] == "continue"
    assert state["events"][0]["suggestion"] == "switch"
    assert state["events"][0]["priority"] == "normal"
    assert state["events"][1] == record
    assert api.post(URL, json=decline).json() == state
    assert (
        api.post(URL, json=decline | {"choice": "switch", "packet": A}).status_code
        == 409
    )
    assert api.post(URL, json=decline | {"id": str(uuid4())}).status_code == 409
    review["previous"] = 2
    postpone = command(**review, choice="later", day=TODAY, revisit=LATER)
    assert api.post(URL, json=postpone | {"revisit": TODAY}).status_code == 422
    assert api.post(URL, json=postpone).is_success
    api = client(path)
    assert api.get(URL).json()[0]["revisit"] == LATER
    assert api.get("/api/sessions").json() == active
    assert api.get("/api/tasks").json() == tasks
    assert api.post(
        URL, json=priority | command(previous=3, level="high", reason="Lab slot")
    ).is_success
    assert (
        api.post(URL + "/preview", json=review | {"previous": 4}).json()["reason"]
        == "protect"
    )


def test_atomic_switch_and_resume(tmp_path):
    path = tmp_path / "db"
    api, active, review = setup_work(path)
    evidence(api)
    action = command(
        **review,
        day=TODAY,
        choice="switch",
        packet=A | {"pending": "Updated draft", "version": 1},
    )
    for patch, code in [
        ({"approved": False}, 422),
        ({"target": "A"}, 422),
        ({"revision": 2}, 409),
        ({"session": 2}, 409),
        ({"day": LATER}, 409),
        ({"choice": "resume"}, 409),
        ({"packet": A | {"stopping": " "}}, 422),
        ({"packet": A | {"version": 4}}, 409),
    ]:
        assert api.post(URL, json=action | patch).status_code == code
    with closing(sqlite3.connect(path)) as db:
        db.execute("""CREATE TRIGGER stop_b BEFORE INSERT ON activity_log WHEN NEW.activity='B'
          BEGIN SELECT RAISE(ABORT,'rollback'); END""")
        assert api.post(URL, json=action).status_code == 503
        db.execute("DROP TRIGGER stop_b")
    assert api.get("/api/sessions").json() == active and api.get(URL).json() == []
    saved = api.post(URL, json=action).json()
    assert saved["sessions"][1]["packet"] == action["packet"]
    assert saved["sessions"][0]["packet"]["next_action"] == "Test backend"
    assert api.post(URL, json=action).json() == saved
    assert transition(api, 3, "pause", "B", B).is_success
    assert transition(api, 4, "resume", "A").json()[0]["packet"] == action["packet"]
    resume = action | command(choice="resume", session=5, previous=1)
    assert (
        api.post(URL, json=resume).json()["sessions"][0]["packet"]["objective"]
        == B["objective"]
    )


def test_changed_task_and_blocker(tmp_path):
    api, active, review = setup_work(tmp_path / "db", status="blocked")
    assert api.post(URL + "/preview", json=review).json()["reason"] == "blocked"
    change = command(
        action="edit",
        task=review["task"],
        previous=review["revision"],
        fields={"title": "Resolved", "status": "done"},
    )
    assert api.post("/api/tasks", json=change).is_success
    assert (
        api.post(
            URL, json=command(**review, choice="switch", packet=A, day=TODAY)
        ).status_code
        == 409
    )
    assert api.post(URL + "/preview", json=review | {"revision": 2}).status_code == 409
    assert api.get("/api/sessions").json() == active


def test_browser_interruption(tmp_path):
    api, active, _ = setup_work(tmp_path / "inbox.sqlite3")
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(6000)

        def click(label):
            page.get_by_role("button", name=label, exact=True).click()

        def field(label):
            return page.get_by_role("textbox", name=label, exact=True)

        page.goto(url)
        click("Tasks")
        click("Review switch")
        click("Review priorities")
        page.get_by_label("Activity priority").select_option("normal")
        field("Reason for change").fill("Test before shipment")
        click("Confirm priority")
        expect(page.get_by_text("Confirmed priority · Normal")).to_be_visible()
        click("Compare activities")
        expect(
            page.get_by_text("Recommendation · Consider switching", exact=True)
        ).to_be_visible()
        click("Continue current activity")
        expect(page.get_by_text("Decision saved", exact=False)).to_be_visible()
        assert api.get("/api/sessions").json() == active
        expect(field("Next action")).to_have_value(A["next_action"])
        page.get_by_label("Incoming task").select_option(index=1)
        click("Compare activities")
        click("Schedule for later")
        page.get_by_label("Review again on").fill(LATER)
        click("Save review date")
        expect(page.get_by_text("Scheduled reviews")).to_be_visible()
        page.reload()
        click("Sessions")
        expect(page.get_by_text("Scheduled reviews")).to_be_visible()
        click("Layout direction")
        page.get_by_label("Incoming task").select_option(index=1)
        click("Compare activities")
        click("Switch now")
        field("Stopping point").fill("")
        expect(page.get_by_role("button", name="Approve switch")).to_be_disabled()
        field("Stopping point").fill("Bench 12")
        field("Next action").fill("Restart 10G")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        click("Approve switch")
        expect(field("Objective")).to_have_value("Test backend")
        field("Stopping point").fill("Done")
        click("Save & pause")
        click("Resume · A")
        expect(field("Next action")).to_have_value("Restart 10G")
        expect(field("Stopping point")).to_have_value("Bench 12")
        expect(page.get_by_text("Confirmed priority · Normal")).to_be_visible()
        browser.close()
