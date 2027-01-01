import json
import os
import re

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_execution_state import PLAN, apply, report, review, state, task_for
from test_linked_knowledge import post, record
from test_scope import HEADER, setup

TITLE = "\u0628\u0627\u0632\u062f\u06cc\u062f Roof #7"


def test_readiness_browser(tmp_path):
    api, home, _ = setup(tmp_path / "inbox.sqlite3")
    task = task_for(api, home, TITLE)
    proof = record(home, "evidence", "Inspection notes", "Visit 7")
    apply(home, task, PLAN)
    apply(home, task, report(proof))
    apply(home, task, review("verify"))
    before = state(home)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(8000)
        desk = page.get_by_role("dialog", name="Readiness assessment")

        def click(text):
            page.get_by_role("button", name=text, exact=True).click()

        with server(tmp_path) as url:
            page.goto(url)
            expect(
                page.get_by_role("button", name="Linked knowledge", exact=True)
            ).to_be_visible()
            click("Readiness assessment")
            expect(desk).to_contain_text("Choose a project")
            page.goto(url + "?project=" + home.headers[HEADER])
            click("Layout direction")
            page.get_by_label("Date format").select_option("fa")
            click("Readiness assessment")
            click("Prepare review")
            prompt = desk.get_by_label("Editable review prompt")
            expect(prompt).to_have_value(re.compile("Visit 7"))
            prompt.fill(prompt.input_value() + "\nManual reviewer directions")
            click("Use report template")
            field = desk.get_by_label("Returned report (JSON)")
            sample = json.loads(field.input_value())
            sample["findings"][0].update(
                claim="verified", citations=["E1"], actual="Inspection reviewed"
            )
            field.fill(json.dumps(sample))
            click("Compare report")
            expect(
                desk.get_by_text("Ready for next-step review", exact=True)
            ).to_be_visible()
            expect(
                desk.get_by_text("Owner acceptance pending", exact=True)
            ).to_be_visible()
            assert desk.evaluate("el=>el.scrollWidth<=el.clientWidth")
            assert state(home) == before
            post(
                home,
                action="record",
                record=proof,
                kind="evidence",
                text="New inspection",
                detail="Visit 8",
            )
            click("Compare report")
            expect(desk.get_by_role("status")).to_contain_text("different revision")
            click("Reload")
            click("Prepare review")
            expect(desk.get_by_text("Evidence changed", exact=True)).to_be_visible()
            assert (
                "Visit 7"
                not in desk.get_by_label("Editable review prompt").input_value()
            )
        browser.close()
