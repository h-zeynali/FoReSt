import os
from urllib.parse import urlparse
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_ai_desk import DESK
from test_assembly import sample
from test_browser import server
from test_capture import TEXT, client
from test_sessions import transition


def test_selection_to_history(tmp_path):
    api = client(tmp_path / "inbox.sqlite3")
    source = str(uuid4())
    api.post("/api/captures", json={"id": source, "text": "Hidden\nVisible\nPrivate"})
    sample(api, source)
    transition(
        api,
        0,
        "start",
        "FPGA",
        {"objective": "Private objective", "next_action": "Run 10G"},
    ).raise_for_status()
    outside = []
    with sync_playwright() as pw:
        for restart in (False, True):
            with server(tmp_path) as url:
                browser = pw.chromium.launch(
                    channel=os.getenv("FOREST_BROWSER") or None
                )
                page = browser.new_page(viewport={"width": 390, "height": 820})
                page.set_default_timeout(7000)
                page.on(
                    "request",
                    lambda r: (
                        outside.append(r.url)
                        if urlparse(r.url).netloc != urlparse(url).netloc
                        else None
                    ),
                )
                page.add_init_script("""window.writes=[];
                    Object.defineProperty(navigator,'clipboard',{value:{writeText:t=>window.writes.push(t)}});""")
                page.goto(url)
                page.get_by_label("Layout direction").click()
                page.get_by_label("Date format").select_option("fa")
                page.get_by_role("button", name="AI Request Desk").click()
                desk = page.get_by_role("dialog")

                def click(label, desk=desk):
                    desk.get_by_role("button", name=label, exact=True).click()

                if not restart:
                    desk.get_by_label("Saved pack").select_option("1")
                    click("Select context")
                    click("Cancel selection")
                    assert api.get(DESK).json() == []
                    click("Select context")
                    desk.get_by_role("textbox", name="Prompt").fill(TEXT)
                    desk.get_by_label("Search terms").fill("pcap")
                    click("Preview selection")
                    output = desk.locator("pre")
                    expect(output).to_contain_text("pcap 1.5")
                    expect(output).not_to_contain_text("UDP")
                    desk.get_by_text("Optional evidence").click()
                    desk.get_by_label("Session checkpoint").select_option("1")
                    desk.get_by_role("checkbox", name="Next action").check()
                    desk.get_by_label("K2", exact=True).select_option("exclude")
                    desk.get_by_label("K1", exact=True).select_option("pin")
                    desk.get_by_text("Inspect capture").first.click()
                    click("Add quotation")
                    desk.get_by_label("First line").fill("2")
                    desk.get_by_label("Last line").fill("2")
                    desk.get_by_label("Character limit").fill("30")
                    click("Update preview")
                    expect(desk.get_by_role("alert")).to_contain_text("exceeds")
                    desk.get_by_label("Character limit").fill("6000")
                    click("Update preview")
                    expect(output).to_contain_text("Visible")
                    material = output.text_content()
                    assert "Run 10G" in material and TEXT in material
                    assert all(
                        value not in material for value in ["UDP", "Private", "Hidden"]
                    )
                    assert desk.evaluate("el=>el.scrollWidth<=el.clientWidth")

                    def lose(route):
                        route.fetch()
                        route.abort()

                    page.route("**/api/ai-desk", lose, times=1)
                    click("Approve and save locally")
                    expect(desk.get_by_role("status")).to_contain_text("unconfirmed")
                    click("Approve and save locally")
                    expect(
                        desk.get_by_text("Reviewed selection", exact=True)
                    ).to_be_visible()
                    original = desk.get_by_label("Request history").input_value()
                    desk.get_by_label("Paste response").fill(TEXT)
                    click("Save response")
                    expect(desk.locator("article p")).to_have_text(TEXT)
                else:
                    desk.get_by_label("Request history").select_option(original)
                    assert desk.locator("article p").text_content() == TEXT
                    assert desk.locator("pre").text_content() == material
                assert page.evaluate("window.writes") == []
                click("Copy reviewed material")
                assert page.evaluate("window.writes") == [material]
                click("Edit as new request")
                expect(desk.get_by_label("Search terms")).to_have_value("pcap")
                expect(desk.get_by_text("Approve and save locally")).to_have_count(0)
                click("Cancel selection")
                expect(desk.get_by_label("Request history")).to_have_value(original)
                browser.close()
    assert not outside
    assert len(api.get(DESK).json()) == 1
