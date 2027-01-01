import json
import os

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_execution_state import state, task_for
from test_linked_knowledge import record
from test_scope import HEADER, setup

WORKER = "\u062a\u06cc\u0645\u200c\u0647\u0627 Lab #7"


def test_execution_offline_review(tmp_path):
    api, home, _ = setup(tmp_path / "inbox.sqlite3")
    key = task_for(api, home, "Arrange inspection")
    evidence = record(home, "evidence", "Inspector report", "Visit 7")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(8000)
        desk = page.get_by_role("dialog", name="Execution state")

        def click(text):
            page.get_by_role("button", name=text, exact=True).click()

        def field(text):
            return desk.get_by_label(text)

        def open_desk(url):
            page.goto(url + "?project=" + home.headers[HEADER])
            click("Layout direction")
            page.get_by_label("Date format").select_option("fa")
            click("Execution state")
            expect(
                desk.get_by_role("heading", name="Arrange inspection")
            ).to_be_visible()

        with server(tmp_path) as url:
            page.goto(url)
            click("Execution state")
            expect(desk).to_contain_text("Use Change scope")
            click("Close")
            open_desk(url)
            click("Assign work")
            for label, value in (
                ("Accountable owner", "Alex"),
                ("Assigned worker", WORKER),
                ("Scope", "Inspection only"),
                ("Exclusions", "No purchase"),
                ("Expected deliverable", "Inspection notes"),
                ("Acceptance criteria", "Roof safe\nWiring safe"),
                ("Next step", "Visit on Monday"),
            ):
                field(label).fill(value)
            field("Worker type").select_option("team")
            click("Confirm assignment")
            expect(desk.get_by_text(WORKER, exact=True)).to_be_visible()
            click("Record report")
            field("Check result").first.select_option("pass")
            field("Evidence").first.select_option(evidence)
            expect(desk.locator("blockquote")).to_contain_text("Visit 7")
            click("Confirm report")
            expect(
                desk.locator(".exec-check").get_by_text(
                    "Unknown · Missing evidence", exact=True
                )
            ).to_be_visible()
            expect(desk.get_by_role("button", name="Verify checks")).to_have_count(0)
            click("Record report")
            for i in range(2):
                field("Check result").nth(i).select_option("pass")
                field("Evidence").nth(i).select_option(evidence)
            click("Confirm report")
            desk.locator(".exec-check summary").first.click()
            expect(desk.get_by_text("Visit 7", exact=True).first).to_be_visible()
            click("Verify checks")
            field("Decision reason").fill("Both criteria covered")
            click("Confirm verification")
            expect(desk.get_by_text("Not accepted", exact=True)).to_be_visible()
            click("Accept outcome")
            field("Decision reason").fill("Visit verified")
            click("Confirm acceptance")
            expect(desk.get_by_text("Accepted", exact=True)).to_be_visible()
            click("Revise assignment")
            field("Assigned worker").fill("Second reviewer")
            click("Cancel")
            assert state(home)["revision"] == 5
            click("Revise assignment")
            field("Assigned worker").fill("Second reviewer")
            click("Confirm assignment")
            expect(desk.get_by_text("Not accepted", exact=True)).to_be_visible()
            desk.get_by_text("Machine-readable state").click()
            data = json.loads(desk.locator("pre").text_content())
            assert data == state(home)
            assert (
                data["revision"] == 6
                and data["tasks"][key]["history"][-1]["action"] == "accept"
            )
            assert desk.evaluate("el=>el.scrollWidth<=el.clientWidth")
            page.goto("about:blank")

        with server(tmp_path) as url:
            open_desk(url)
            expect(desk.get_by_text("Second reviewer", exact=True)).to_be_visible()
            desk.get_by_text("Earlier revisions", exact=False).click()
            expect(desk.get_by_text("Visit verified", exact=True)).to_be_visible()
            expect(desk.get_by_text(WORKER, exact=True).first).to_be_visible()
            click("Revise assignment")
            record(home, "evidence", "More notes", "Visit 8")
            click("Confirm assignment")
            expect(desk).to_contain_text("project or evidence changed")
            click("Reload")
            expect(desk.get_by_text("Second reviewer", exact=True)).to_be_visible()
            assert state(home)["revision"] == 6
        browser.close()
