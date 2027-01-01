import os
import socket
import sqlite3
import subprocess
import sys
import time
from contextlib import contextmanager
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


@contextmanager
def server(directory):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "forest:app", "--port", str(port)],
        env={**os.environ, "FOREST_DATA_DIR": str(directory)},
    )
    try:
        for _ in range(100):
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Server startup failed")
        yield f"http://127.0.0.1:{port}"
    finally:
        process.terminate()
        process.wait(timeout=10)


def test_browser(tmp_path):
    text = "\u067e\u0631\u0648\u0698\u0647\u200c\u0647\u0627 B https://example.org 123\nTask #7"
    external = []
    with sync_playwright() as pw:
        for attempt in range(2):
            with server(tmp_path) as url:
                browser = pw.chromium.launch(
                    channel=os.getenv("FOREST_BROWSER") or None
                )
                page = browser.new_page(viewport={"width": 390, "height": 820})
                page.on(
                    "request",
                    lambda r: (
                        external.append(r.url)
                        if urlparse(r.url).hostname != "127.0.0.1"
                        else None
                    ),
                )
                page.goto(url)
                if attempt == 0:
                    expect(page.get_by_text("Your inbox is empty")).to_be_visible()
                    draft = page.get_by_role("textbox")
                    draft.fill(text)
                    db = sqlite3.connect(tmp_path / "inbox.sqlite3")
                    try:
                        db.execute("BEGIN EXCLUSIVE")
                        draft.press("Control+Enter")
                        expect(page.get_by_text("Retry save")).to_be_visible()
                        expect(draft).to_have_value(text)
                        assert (
                            db.execute("SELECT COUNT(*) FROM captures").fetchone()[0]
                            == 0
                        )
                    finally:
                        db.close()

                    def lose_response(route):
                        route.fetch()
                        route.abort()

                    page.route("**/api/captures", lose_response, times=1)
                    with page.expect_event("requestfailed"):
                        draft.press("Control+Enter")
                    expect(
                        page.get_by_text("Could not confirm", exact=False)
                    ).to_be_visible()
                    expect(draft).to_have_value(text)
                    page.get_by_text("Retry save").click()
                    expect(draft).to_have_value("")
                expect(page.locator("article")).to_have_count(1)
                page.get_by_label("Layout direction").click()
                page.get_by_label("Date format").select_option("fa")
                assert page.locator("article p").text_content() == text
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                )
                if os.getenv("FOREST_PREVIEW"):
                    page.screenshot(path=".forest/mobile.png")
                    page.set_viewport_size({"width": 1080, "height": 800})
                    page.get_by_label("Layout direction").click()
                    page.screenshot(path=".forest/desktop.png")
                browser.close()
    assert not external


def test_context(tmp_path):
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(5000)

        def click(name):
            page.get_by_role("button", name=name, exact=True).click()

        def add(kind, text):
            click("Quick capture")
            click("Add knowledge")
            page.get_by_label("Activity", exact=True).fill("FPGA")
            page.get_by_label("Knowledge type").select_option(kind)
            page.get_by_label("Statement").fill(text)
            click("Confirm knowledge")
            expect(page.get_by_text("Live preview", exact=True).first).to_be_attached()

        page.goto(url)
        original = "Test 1.5 Gbit/s. UDP? 10G?"
        page.get_by_role("textbox").fill(original)
        click("Save capture")
        page.get_by_role("button", name="Add knowledge").wait_for()
        add("proposal", "UDP")
        add("question", "10G?")
        click("Review build")
        click("Cancel")
        expect(page.get_by_label("Saved versions").locator("option")).to_have_count(1)
        click("Review build")
        click("Approve build")
        expect(page.get_by_label("Saved versions")).to_have_value("1")
        page.get_by_label("Saved versions").select_option("0")
        page.get_by_role("button", name="Revise").last.click()
        page.get_by_label("Statement").fill("Confirm interface?")
        click("Confirm revision")
        page.get_by_role("button", name="Archive", exact=True).first.click()
        click("Confirm archive")
        expect(page.get_by_role("button", name="Revise")).to_have_count(1)
        add("observation", "1.5 Gbit/s")
        click("Review build")
        click("Approve build")
        for label in ["Added", "Removed", "Revised"]:
            expect(page.locator("mark", has_text=label)).to_be_visible()
        click("Layout direction")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if os.getenv("FOREST_PREVIEW"):
            page.screenshot(path=".forest/context.png", full_page=True)
        page.reload()
        click("Knowledge & context")
        page.get_by_label("Saved versions").select_option("1")
        expect(page.locator("article").first.locator("p").first).to_have_text("UDP")
        page.locator("article summary").first.click()
        expect(page.locator("article").first.get_by_text(original)).to_be_visible()
        browser.close()


def test_sources(tmp_path):
    root = tmp_path / "vault"
    root.mkdir()
    note = root / "pilot.md"
    raw = "Do not copy\nFPGA test 1.5 Gbit/s\nSeparate note"
    note.write_bytes(raw.encode())
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(5000)

        def click(name):
            page.get_by_role("button", name=name, exact=True).click()

        page.goto(url)
        click("Sources")
        page.get_by_label("Source name").fill("Test vault")
        page.get_by_label("Source type").select_option("obsidian")
        page.get_by_label("Absolute folder path").fill(str(root))
        click("Register folder")
        click("Review scan")
        click("Postpone")
        expect(page.get_by_text("No scans yet")).to_be_visible()
        click("Review scan")
        click("Approve scan")
        click("Read note")
        page.get_by_label("First line").fill("2")
        page.get_by_label("Last line").fill("2")
        expect(page.locator("blockquote")).to_have_text("FPGA test 1.5 Gbit/s")
        click("Layout direction")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if os.getenv("FOREST_PREVIEW"):
            page.screenshot(path=".forest/sources.png", full_page=True)
        click("Approve excerpt")
        expect(page.get_by_role("status")).to_contain_text("Excerpt available")
        click("Quick capture")
        expect(page.locator("article p")).to_have_text("FPGA test 1.5 Gbit/s")
        click("Add knowledge")
        page.get_by_label("Activity", exact=True).fill("FPGA")
        click("Confirm knowledge")
        page.locator("article summary").first.click()
        expect(page.locator("article").first).to_contain_text("pilot.md")
        assert note.read_bytes() == raw.encode()
        click("Sources")
        click("Edit source")
        page.locator("article").get_by_label("Source name").fill("Updated vault")
        click("Approve change")
        expect(page.locator("article b")).to_have_text("Updated vault")
        note.rename(root / "new.md")
        click("Review scan")
        click("Approve scan")
        click("Confirm move")
        click("Approve change")
        expect(page.get_by_text("Missing", exact=True)).to_have_count(0)
        expect(page.get_by_text("Linked captures to review: 1")).to_be_visible()
        for action in ["Disable", "Archive source", "Restore disabled", "Enable"]:
            click(action)
            click("Approve change")
            expect(page.get_by_role("button", name="Read note")).to_have_count(0)
        page.reload()
        click("Sources")
        expect(page.get_by_text("Historical results", exact=False)).to_be_visible()
        click("Review scan")
        click("Approve scan")
        expect(page.get_by_role("button", name="Read note")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        browser.close()
