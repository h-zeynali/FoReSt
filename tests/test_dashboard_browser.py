import os

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_dashboard import finish
from test_execution_state import PLAN, apply, report, state, task_for
from test_linked_knowledge import post, record
from test_scope import HEADER, setup
from test_sessions import A, transition

TITLE = "\u0628\u0627\u0632\u062f\u06cc\u062f Roof #7"


def test_dashboard_browser_and_live_evidence(tmp_path):
    api, home, work = setup(tmp_path / "inbox.sqlite3")
    home_id = home.headers[HEADER]
    work_id = work.headers[HEADER]
    home_task = task_for(api, home, TITLE)
    lab_task = task_for(api, work, "Run lab")
    good = record(home, "evidence", "Roof inspected", "Visit 7")
    failed = record(work, "test", "CRC failed", "Run 8")
    apply(home, home_task, PLAN)
    finish(home, home_task, good)
    apply(work, lab_task, PLAN)
    apply(
        work,
        lab_task,
        report(failed)
        | {
            "progress": "merged",
            "checks": [{"result": "fail", "evidence": failed}],
        },
    )
    transition(work, 0, "start", packet=A).raise_for_status()
    before = state(work), work.get("/api/sessions").json()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(8000)
        desk = page.get_by_role("dialog", name="Dashboard")
        page.on("dialog", lambda dialog: dialog.accept())

        def click(text):
            page.get_by_role("button", name=text, exact=True).click()

        with server(tmp_path) as url:
            page.goto(url + "?project=" + work_id)
            click("Layout direction")
            page.get_by_label("Date format").select_option("fa")
            click("Dashboard")
            expect(desk.locator(".dash-focus")).to_contain_text("Work")
            card = desk.locator(".dash-card").filter(
                has=page.get_by_role("heading", name="Home", exact=True)
            )
            expect(
                card.get_by_role("button", name="\u06f1 Accepted", exact=True)
            ).to_be_visible()
            card.get_by_role("button", name="\u06f1 Accepted", exact=True).click()
            desk.get_by_role("button", name=TITLE + " Accepted").click()
            desk.get_by_text("View evidence", exact=False).click()
            expect(desk.get_by_text("Visit 7", exact=True)).to_be_visible()
            assert desk.evaluate("el=>el.scrollWidth<=el.clientWidth")

            post(
                home,
                action="record",
                record=good,
                kind="evidence",
                text="Roof updated",
                detail="Visit 8",
            )
            expect(
                desk.get_by_role("button", name="\u06f0 Accepted", exact=True)
            ).to_be_visible(timeout=16000)
            expect(desk).to_contain_text("No tasks in this view.")
            desk.get_by_role("button", name="\u06f1 Needs review", exact=True).click()
            desk.get_by_role("button", name=TITLE + " Needs review").click()
            expect(desk.get_by_text("Evidence changed", exact=True)).to_be_visible()
            click("Back to portfolio")
            work_card = desk.locator(".dash-card").filter(
                has=page.get_by_role("heading", name="Work", exact=True)
            )
            work_card.get_by_role("button", name="View project").click()
            desk.get_by_role("button", name="Run lab Needs review").click()
            expect(desk.get_by_text("Reported progress", exact=False)).to_contain_text(
                "Merged"
            )
            click("Back to portfolio")
            card.get_by_role("button", name="View project").click()
            click("Open project workspace")
            expect(page.get_by_text("Activity scope · Home")).to_be_visible()
            assert page.url.endswith("project=" + home_id)
            assert before == (state(work), work.get("/api/sessions").json())
        browser.close()
