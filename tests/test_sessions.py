import os
import sqlite3
from contextlib import closing
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import TEXT, client

URL = "/api/sessions"
A = {
    "objective": TEXT,
    "completed": "UDP",
    "next_action": "Run 10G",
    "stopping": "Line 17",
    "pending": "Check CRC",
    "decisions": "Use UDP",
    "problems": "Cable",
}
B = {"objective": "Budget", "next_action": "Call", "stopping": "Page 4"}


def transition(api, seq, action, activity="A", packet=None, approved=True):
    return api.post(
        URL,
        json={
            "previous": seq,
            "action": action,
            "activity": activity,
            "approved": approved,
            "packet": packet,
        },
    )


def test_guarded_pause(tmp_path):
    path = tmp_path / "local.db"
    api = client(path)
    assert api.get(URL).json() == []
    assert transition(api, 0, "start", packet=A, approved=False).status_code == 422
    assert transition(api, 0, "start", packet=A).is_success
    assert transition(api, 1, "start", "B", B).status_code == 409
    assert transition(api, 1, "pause", "B", B).status_code == 409
    assert transition(api, 1, "pause", packet={**A, "stopping": " "}).status_code == 422
    assert transition(api, 1, "save", packet=A).is_success
    assert transition(api, 1, "pause", packet=A).status_code == 409
    with closing(sqlite3.connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        assert transition(api, 2, "pause", packet=A).status_code == 503
    assert api.get(URL).json()[0]["action"] == "save"
    assert transition(api, 2, "pause", packet=A).is_success
    assert transition(api, 3, "resume", "B").status_code == 409
    assert transition(api, 3, "resume", packet=B).status_code == 409


def evidence(api):
    src = str(uuid4())
    assert api.post("/api/captures", json={"id": src, "text": "UDP"}).is_success
    approval = {"approved": True, "activity": "A", "previous": 0}
    assert api.post(
        "/api/context/items",
        json={
            **approval,
            "kind": "proposal",
            "text": "Try UDP",
            "id": str(uuid4()),
            "source": src,
        },
    ).is_success
    for previous in [0, 1]:
        assert api.post(
            "/api/context/packs",
            json={**approval, "previous": previous, "revisions": [1]},
        ).is_success


def test_packet_restart(tmp_path):
    path = tmp_path / "local.db"
    api = client(path)
    evidence(api)
    packet = {**A, "version": 1}
    assert transition(api, 0, "start", "B", packet).status_code == 409
    assert transition(api, 0, "start", packet=packet).is_success
    paused = transition(api, 1, "pause", packet=packet).json()[0]
    assert transition(api, 2, "start", "B", B).is_success
    api = client(path)
    assert api.get(URL).json()[0]["activity"] == "B"
    assert transition(api, 3, "pause", "B", B).is_success
    rows = transition(api, 4, "resume").json()
    assert rows[0]["packet"] == packet and rows[3] == paused
    assert transition(api, 4, "resume").status_code == 409


def test_session_browser(tmp_path):
    evidence(client(tmp_path / "inbox.sqlite3"))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(5000)

        def click(label):
            page.get_by_role("button", name=label, exact=True).click()

        def field(label):
            return page.get_by_role(
                "combobox" if label == "Activity" else "textbox", name=label, exact=True
            )

        with server(tmp_path) as url:
            page.goto(url)
            click("Sessions")
            for name, p in [("A", A), ("B", B)]:
                field("Activity").fill(name)
                for label, key in [
                    ("Objective", "objective"),
                    ("Next action", "next_action"),
                    ("Stopping point", "stopping"),
                ]:
                    field(label).fill(p[key])
                if name == "A":
                    page.get_by_role(
                        "combobox", name="Context pack version"
                    ).select_option("1")
                click("Start session")
                if name == "A":
                    click("Save & pause")
            expect(page.get_by_text("In progress · B", exact=True)).to_be_visible()
        with server(tmp_path) as url:
            page.goto(url)
            page.locator(".focus-line").click()
            expect(field("Objective")).to_have_value("Budget")
            click("Save & pause")
            click("Layout direction")
            page.locator("article summary").first.click()
            expect(page.locator("article").last).to_contain_text("Try UDP")
            expect(page.locator("article").last).to_contain_text(
                "Newer pack versions available"
            )
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            click("Resume · A")
            expect(field("Next action")).to_have_value("Run 10G")
            expect(field("Objective")).to_have_value(TEXT)
            expect(
                page.get_by_role("combobox", name="Context pack version")
            ).to_have_value("1")
            expect(field("Stopping point")).to_have_value("Line 17")
            page.get_by_text("Session history (5)", exact=True).click()
            expect(page.get_by_text("Paused · B", exact=False)).to_be_visible()
            page.route("**/api/context", lambda route: route.abort())
            page.reload()
            click("Sessions")
            page.locator("summary").first.click()
            expect(page.get_by_text("Could not load pack history.")).to_be_visible()
            expect(field("Next action")).to_have_value("Run 10G")
        browser.close()
