import os
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright
from test_ai_desk import packs
from test_browser import server
from test_capture import TEXT, client


def test_manual_copy_and_reopen(tmp_path):
    api = client(tmp_path / "inbox.sqlite3")
    packs(api)
    before = api.get("/api/context").json()
    external = []
    with sync_playwright() as pw:
        for restart in (False, True):
            with server(tmp_path) as url:
                browser = pw.chromium.launch(
                    channel=os.getenv("FOREST_BROWSER") or None
                )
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
                page.add_init_script("""window.writes = [];
                    Object.defineProperty(navigator, "clipboard", {value: {
                      writeText: text => window.writes.push(text),
                      readText: () => window.writes.push("unexpected read")
                    }});""")
                page.goto(url)
                page.get_by_label("Layout direction").click()
                page.get_by_label("Date format").select_option("fa")
                page.get_by_role("button", name="AI Request Desk").click()
                desk = page.get_by_role("dialog")
                history = desk.get_by_label("Request history")
                paste = desk.get_by_label("Paste response")
                if not restart:
                    desk.get_by_label("Saved pack").select_option("1")
                    desk.get_by_role("textbox", name="Prompt").fill("Review " + TEXT)
                    desk.get_by_label("Provider").fill("Offline example")
                    material = desk.locator("pre").text_content()
                    assert TEXT in material and material.endswith("Review " + TEXT)
                    assert (
                        "Changed question" not in material
                        and "Private original" not in material
                    )
                    approve = desk.get_by_text("Approve and save locally")
                    approve.click()
                    expect(paste).to_be_visible()
                    original = history.input_value()
                    assert page.evaluate("window.writes") == []
                    desk.get_by_text("Copy reviewed material").click()
                    assert page.evaluate("window.writes") == [material]
                    paste.fill(TEXT)
                    history.select_option("")
                    desk.get_by_label("Saved pack").select_option("2")
                    desk.get_by_role("textbox", name="Prompt").fill("Second")
                    approve.click()
                    expect(paste).to_have_value("")
                    history.select_option(original)
                    expect(paste).to_have_value(TEXT)

                    def lose_response(route):
                        route.fetch()
                        route.abort()

                    page.route("**/responses", lose_response, times=1)
                    save = desk.get_by_text("Save response", exact=True)
                    save.click()
                    expect(desk.get_by_role("status")).to_contain_text("unconfirmed")
                    expect(paste).to_have_value(TEXT)
                    save.click()
                    expect(paste).to_have_value("")
                else:
                    history.select_option(original)
                    assert page.evaluate("window.writes") == []
                    assert desk.locator("pre").text_content() == material
                    expect(desk.get_by_text("Offline example")).to_be_visible()
                expect(desk.locator("article")).to_have_count(1)
                assert desk.locator("article p").text_content() == TEXT
                assert desk.evaluate("el => el.scrollWidth <= el.clientWidth")
                browser.close()
    assert not external
    assert api.get("/api/context").json() == before
