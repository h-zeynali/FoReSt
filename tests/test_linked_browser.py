import os
from itertools import pairwise

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_interpretations import capture
from test_linked_knowledge import create_task, graph, link, record
from test_scope import HEADER, setup

DECISION = "Use \u0641\u06cc\u0628\u0631\u200c\u0646\u0648\u0631\u06cc #7"


def test_trace_both_directions_and_replace(tmp_path):
    api, home, work = setup(tmp_path / "inbox.sqlite3")
    project = api.get("/api/projects").json()[0]
    task = create_task(api, project, capture(api, "Verify")["id"], "Run bench")
    chain = [
        record(work, "requirement", "Reach 10G"),
        record(work, "feature", "Fast transfer"),
        record(work, "component", "MAC"),
        record(work, "pr", "PR 14", "commit abc"),
        "t:" + task["task"],
        record(work, "test", "Passed", "abc, run 7"),
    ]
    for start, end in pairwise(chain):
        link(work, start, end)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(6000)
        page.on("dialog", lambda d: d.accept())
        desk = page.get_by_role("dialog")

        def click(text):
            page.get_by_role("button", name=text, exact=True).click()

        def trace(text):
            desk.locator(".lk-edge .lk-go").filter(has_text=text).click()
            expect(desk.locator(".lk-current h3")).to_have_text(text)

        with server(tmp_path) as url:
            page.goto(url)
            click("Linked knowledge")
            expect(desk).to_contain_text("Choose a project")
            click("Close")
            click("Change scope")
            click("Work Select")
            expect(page.get_by_text("Activity scope · Work")).to_be_visible()
            click("Layout direction")
            page.get_by_label("Date format").select_option("fa")
            click("Linked knowledge")
            click("Architecture")
            desk.locator(".lk-list button").filter(has_text="Reach 10G").click()
            names = ["Fast transfer", "MAC", "PR 14", "Run bench", "Passed"]
            for name in names:
                trace(name)
            expect(desk.locator(".lk-current")).to_contain_text("abc, run 7")
            for name in [*reversed(names[:-1]), "Reach 10G"]:
                trace(name)
            click("New record")
            desk.get_by_label("Record type").select_option("decision")
            desk.get_by_label("Statement").fill(DECISION)
            desk.get_by_label("Decision rationale").fill("Lower loss")
            click("Confirm record")
            expect(desk.locator(".lk-current h3")).to_have_text(DECISION)
            click("Add link")
            desk.get_by_label("Relationship").select_option("informs")
            desk.get_by_label("Related record").select_option(chain[0])
            click("Confirm link")
            expect(desk.locator(".lk-edge")).to_have_count(1)
            click("Replace decision")
            desk.get_by_label("Statement").fill("Use copper")
            desk.get_by_label("Decision rationale").fill("Short run")
            click("Confirm record")
            expect(desk.locator(".lk-current h3")).to_have_text("Use copper")
            expect(
                desk.get_by_text("Earlier revision linked", exact=False)
            ).to_be_visible()
            assert desk.evaluate("el=>el.scrollWidth<=el.clientWidth")
            key = desk.locator(".lk-current code").inner_text()
            for name in ("Product", "Architecture", "Execution", "History"):
                click(name)
                expect(desk.locator(".lk-current code")).to_have_text(key)
            desk.get_by_text("Revision history", exact=False).click()
            expect(
                desk.locator(".lk-current").get_by_text("Lower loss")
            ).to_be_visible()
            desk.locator(".lk-edge summary").click()
            expect(desk.locator(".lk-edge").get_by_text("Lower loss")).to_be_visible()
            click("Remove link")
            click("Cancel")
            expect(desk.locator(".lk-edge")).to_have_count(1)
            click("Remove link")
            click("Confirm removal")
            expect(desk.get_by_text("Removed links", exact=False)).to_be_visible()
            page.goto("about:blank")

        with server(tmp_path) as url:
            page.goto(url + "?project=" + work.headers[HEADER])
            click("Linked knowledge")
            desk.locator(".lk-list button").filter(has_text="Use copper").click()
            expect(desk.locator(".lk-current code")).to_have_text(key)
            expect(desk.get_by_text("Removed links", exact=False)).to_be_visible()
            expect(desk.locator(".lk-current")).to_contain_text("Lower loss")
            click("Close")
            click("Change scope")
            click("Home Select")
            expect(page.get_by_text("Activity scope · Home")).to_be_visible()
            click("Linked knowledge")
            click("History")
            expect(desk).not_to_contain_text("Use copper")
            assert not graph(home)["nodes"]
        browser.close()
