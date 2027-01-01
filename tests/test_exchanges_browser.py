import os

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_exchanges import QUOTE, create_history


def test_explicit_excerpt_and_fresh_consent(tmp_path):
    api = client(tmp_path / "inbox.sqlite3")
    first, answer, other = create_history(api)
    with sync_playwright() as pw, server(tmp_path) as url:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(7000)
        page.add_init_script("""window.writes=[];
            Object.defineProperty(navigator,'clipboard',{value:{writeText:t=>window.writes.push(t)}});""")
        page.goto(url)
        page.get_by_label("Layout direction").click()
        page.get_by_role("button", name="AI Request Desk").click()
        desk = page.get_by_role("dialog")

        def click(label):
            desk.get_by_role("button", name=label, exact=True).click()

        desk.get_by_label("Saved pack").select_option("2")
        click("Select context")
        desk.get_by_label("Search terms").fill("absent")
        desk.get_by_label("Provider").fill("New account")
        desk.get_by_text("Earlier exchanges").click()
        requests = desk.get_by_label("Earlier request")
        expect(requests.locator("option")).to_have_count(2)
        assert other["id"] not in requests.inner_html()
        requests.select_option(first["id"])
        desk.get_by_label("Quote from").select_option(answer["id"])
        click("Add selected text")
        expect(desk.get_by_role("alert")).to_contain_text("nonblank")
        click("Preview selection")
        expect(
            desk.get_by_role("button", name="Approve and save locally")
        ).to_be_disabled()
        source = desk.get_by_label("Source text")

        def add():
            source.evaluate(
                """(el,text)=>{
                const start=el.value.indexOf(text);
                el.focus();
                el.setSelectionRange(start,start+text.length);
            }""",
                QUOTE.replace("\r\n", "\n"),
            )
            click("Add selected text")

        add()
        click("Remove excerpt H1")
        expect(desk.get_by_text("Earlier exchanges")).to_contain_text("0 / 100")
        add()
        assert desk.evaluate("el=>el.scrollWidth<=el.clientWidth")
        click("Update preview")
        material = desk.locator("pre").text_content()
        assert QUOTE in material and answer["received_at"] in material
        assert "[H1] Unverified AI response" in material
        assert all(
            v not in material
            for v in ("Private", "suffix", "Unrelated", "Hidden", "account")
        )
        click("Approve and save locally")
        expect(desk.get_by_text("Reviewed selection", exact=True)).to_be_visible()
        assert page.evaluate("window.writes") == []
        click("Copy reviewed material")
        assert page.evaluate("window.writes") == [material]
        click("Edit as new request")
        expect(desk.get_by_text("Earlier exchanges")).to_contain_text("0 / 100")
        click("Update preview")
        expect(
            desk.get_by_role("button", name="Approve and save locally")
        ).to_be_disabled()
        assert QUOTE not in desk.locator("pre").text_content()
        click("Cancel selection")
        desk.get_by_text("Excerpt sources (local only)").click()
        expect(desk.get_by_text("H1 · Response 2", exact=False)).to_be_visible()
        click("Open original request H1")
        expect(desk.get_by_label("Request history")).to_have_value(first["id"])
        expect(desk.locator("article p")).to_have_count(2)
        browser.close()
