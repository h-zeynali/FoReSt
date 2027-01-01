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
