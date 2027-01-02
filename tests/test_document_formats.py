import os

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_document_search import search
from test_sources import decide


def test_format_scope_recheck_and_repeat_import(tmp_path):
    api = client(tmp_path / "db")
    root = tmp_path / "Lab"
    root.mkdir()
    raw = "\ufeffLog\r\n\u06a9\u0631\u06cc\u0645\u06cc 10G passed\r\n".encode()
    note = root / "bench.TXT"
    note.write_bytes(raw)
    (root / "log.md").write_bytes(b"10G Markdown")
    (root / "bad.txt").write_bytes(b"\xff")
    (root / "ignored.pdf").write_bytes(b"10G unsupported")
    source = api.post(
        "/api/sources",
        json={"name": "Lab", "kind": "folder", "root": str(root), "recursive": False},
    ).json()
    source = decide(api, source).json()
    assert set(source["files"]) == {"log.md"}
    url = f"/api/sources/{source['id']}"

    def change(formats):
        return api.post(
            url + "/lifecycle",
            json={
                "generation": source["generation"],
                "approved": True,
                "action": "edit",
                "settings": {
                    "name": source["name"],
                    "root": str(root),
                    "kind": "folder",
                    "recursive": False,
                    "formats": formats,
                },
            },
        )

    for invalid in ([], ["pdf"], ["md", "md"]):
        assert change(invalid).status_code == 422
    source = change(["md", "txt"]).json()
    assert search(api, source).status_code == 409
    source = decide(api, source).json()
    assert set(source["files"]) == {"log.md", "bad.txt", "bench.TXT"}
    found = search(api, source).json()
    assert {hit["path"] for hit in found["matches"]} == {"bench.TXT", "log.md"}
    assert found["skipped"] == 1
    [hit] = search(api, source, query="\u0643\u0631\u064a\u0645\u064a 10G").json()[
        "matches"
    ]
    assert hit["line"] == 2

    def save():
        return api.post(
            url + "/import",
            json={
                "approved": True,
                "generation": source["generation"],
                "path": hit["path"],
                "digest": hit["digest"],
                "first": 2,
                "last": 2,
            },
        )

    note.write_bytes(raw + b"changed")
    assert save().status_code == 409
    note.write_bytes(raw)
    assert api.get("/api/captures").json() == []
    capture_id = save().json()["id"]
    assert save().json()["id"] == capture_id
    source = change(["md"]).json()
    assert save().status_code == 409
    source = decide(api, source).json()
    assert save().status_code == 409
    assert search(api, source, path="bench.TXT").status_code == 409
    source = change(["txt"]).json()
    source = decide(api, source).json()
    assert save().json()["id"] == capture_id
    [capture] = api.get("/api/captures").json()
    assert capture["text"] == hit["text"] + "\r\n"
    assert note.read_bytes() == raw


def test_browser_registers_and_imports_plain_text(tmp_path):
    root = tmp_path / "Lab"
    root.mkdir()
    (root / "bench.txt").write_bytes(b"Trial\r\n10G passed\r\n")
    (root / "log.md").write_bytes(b"10G Markdown")
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page()
        page.goto(url)
        page.get_by_role("button", name="Sources", exact=True).click()
        page.get_by_label("Source name").fill("Lab")
        page.get_by_label("Absolute folder path").fill(str(root))
        page.get_by_label("Markdown (.md)").uncheck()
        page.get_by_label("Plain text (.txt)").check()
        page.get_by_role("button", name="Register folder").click()
        page.get_by_role("button", name="Review scan").click()
        page.get_by_role("button", name="Approve scan").click()
        expect(page.get_by_text("bench.txt", exact=True)).to_be_visible()
        expect(page.get_by_text("log.md", exact=True)).to_have_count(0)
        page.get_by_text("Search source text", exact=True).click()
        page.get_by_label("Search words").fill("10G")
        page.get_by_role("button", name="Approve search").click()
        page.get_by_role("button", name="Review matching line").click()
        expect(page.get_by_label("First line")).to_have_value("2")
        page.get_by_role("button", name="Approve excerpt").click()
        expect(
            page.get_by_text("Excerpt available in Quick capture.", exact=False)
        ).to_be_visible()
        page.reload()
        page.get_by_role("button", name="Sources", exact=True).click()
        expect(page.get_by_text("Local folder · .txt", exact=False)).to_be_visible()
        browser.close()
