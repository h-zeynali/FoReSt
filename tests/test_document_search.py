import os

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_sources import decide, register

import document_search
import sources


def search(api, source, **changes):
    return api.post(
        "/api/sources/" + source["id"] + "/search",
        json={
            "approved": True,
            "generation": source["generation"],
            "query": "10G",
            **changes,
        },
    )


def notes(tmp_path):
    root = tmp_path / "Research notes"
    root.mkdir()
    (root / "bench.md").write_bytes(
        "notes\r\n\u06a9\u0631\u06cc\u0645\u06cc 10G passed\r\nraw\r\n".encode()
    )
    return root


def test_search_uses_checkpoint_and_keeps_import_separate(tmp_path):
    root = notes(tmp_path)
    api = client(tmp_path / "db")
    source = register(api, root).json()
    assert search(api, source).status_code == 409
    (root / "bench.md").write_bytes((root / "bench.md").read_bytes() + b"10Gbps\r\n")
    source = decide(api, source).json()
    (root / "new.md").write_text("10G outside checkpoint", encoding="utf-8")
    (tmp_path / "outside.md").write_text("10G outside source", encoding="utf-8")
    before = (root / "bench.md").read_bytes()
    (hit,) = search(api, source, query="\u0643\u0631\u064a\u0645\u064a 10G").json()[
        "matches"
    ]
    assert hit == {
        "path": "bench.md",
        "digest": source["files"]["bench.md"]["digest"],
        "line": 2,
        "text": "\u06a9\u0631\u06cc\u0645\u06cc 10G passed",
        "truncated": False,
    }
    assert len(search(api, source).json()["matches"]) == 1
    assert not search(api, source, query="10G notes").json()["matches"]
    assert search(api, source, path="new.md").status_code == 404
    assert search(api, source, path="../outside.md").status_code == 404
    assert api.get("/api/captures").json() == []
    note = {
        "approved": True,
        "generation": source["generation"],
        "path": hit["path"],
        "digest": hit["digest"],
        "first": hit["line"],
        "last": hit["line"],
    }
    api.post(f"/api/sources/{source['id']}/import", json=note).raise_for_status()
    [capture] = api.get("/api/captures").json()
    assert capture["text"] == hit["text"] + "\r\n"
    assert "bench.md" in capture["origin"] and "L2-2" in capture["origin"]
    assert (root / "bench.md").read_bytes() == before


def test_stale_disabled_denied_and_bounded_reads(tmp_path, monkeypatch):
    root = notes(tmp_path)
    api = client(tmp_path / "db")
    (root / "other.md").write_text("10G", encoding="utf-8")
    source = decide(api, register(api, root).json()).json()
    calls = []
    read = sources.contents

    def track(path):
        calls.append(path.name)
        return read(path)

    monkeypatch.setattr(sources, "contents", track)
    assert search(api, source, approved=False).status_code == 409
    assert search(api, source, approved=1).status_code == 422
    assert search(api, source, generation=0).status_code == 409
    assert search(api, source, query="...").status_code == 422
    assert not calls

    monkeypatch.setattr(document_search, "FILES_PER_SEARCH", 1)
    limited = search(api, source).json()
    assert limited["limited"] and limited["checked"] == 1
    assert calls == ["bench.md"]
    assert (
        search(api, source, path="other.md").json()["matches"][0]["path"] == "other.md"
    )
    (root / "bench.md").write_text("10G replaced after scan", encoding="utf-8")
    stale = search(api, source).json()
    assert stale["matches"] == [] and stale["skipped"] == 1

    disabled = api.post(
        f"/api/sources/{source['id']}/lifecycle",
        json={
            "approved": True,
            "generation": source["generation"],
            "action": "disable",
        },
    ).json()
    calls.clear()
    assert search(api, disabled).status_code == 409
    assert calls == []
    assert api.get("/api/captures").json() == []


def test_nested_scope_and_output_limits(tmp_path, monkeypatch):
    root = notes(tmp_path)
    nested = root / "logs"
    nested.mkdir()
    (nested / "day.md").write_text(
        "Long marker " + "x" * 550 + "\nLong marker again", encoding="utf-8"
    )
    api = client(tmp_path / "db")
    shallow = decide(api, register(api, root).json()).json()
    assert (
        search(api, shallow, query="Long marker", path="logs/day.md").status_code == 404
    )
    recursive = decide(api, register(api, root, recursive=True).json()).json()

    monkeypatch.setattr(document_search, "RESULTS_PER_SEARCH", 1)
    result = search(api, recursive, query="Long marker", path="logs/day.md").json()
    assert result["limited"] and result["checked"] == 1
    [hit] = result["matches"]
    assert hit["line"] == 1 and hit["truncated"] and len(hit["text"]) == 500
    assert "Long marker" not in api.get("/api/sources").text
    assert api.get("/api/captures").json() == []


def test_search_preview_and_everything_template_through_browser(tmp_path):
    root = notes(tmp_path)
    note = root / "bench.md"
    note.write_bytes(note.read_bytes() + b"10G follow-up\r\n")
    api = client(tmp_path / "inbox.sqlite3")
    decide(api, register(api, root).json()).raise_for_status()
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        # Test the Windows query text even when the real fixture lives on Linux.
        windows_path = r"C:\Lab Notes"

        def show_windows_template(route):
            response = route.fetch()
            rows = response.json()
            if isinstance(rows, list) and rows:
                rows[0]["root"] = windows_path
            route.fulfill(response=response, json=rows)

        page.route("**/api/sources", show_windows_template)
        page.goto(url)
        page.get_by_role("button", name="Sources", exact=True).click()
        page.get_by_text("Search source text", exact=True).click()
        page.get_by_label("Search words").fill("10G")
        page.get_by_text("Everything query template", exact=True).click()
        expect(page.get_by_label("Copyable Everything query")).to_have_value(
            'parent:"C:\\Lab Notes" ext:md'
        )
        page.get_by_label("Exact relative Markdown path (optional)").fill("bench.md")
        page.get_by_role("button", name="Approve search").click()
        expect(page.get_by_text("Line 2", exact=False)).to_be_visible()
        assert api.get("/api/captures").json() == []
        matches = page.get_by_role("button", name="Review matching line")
        expect(matches).to_have_count(2)
        assert matches.first.bounding_box()["y"] < matches.last.bounding_box()["y"]
        matches.first.click()
        expect(page.get_by_label("First line")).to_have_value("2")
        expect(page.get_by_label("Last line")).to_have_value("2")
        page.get_by_role("button", name="Approve excerpt").click()
        expect(
            page.get_by_text("Excerpt available in Quick capture.", exact=False)
        ).to_be_visible()
        [capture] = api.get("/api/captures").json()
        assert capture["text"].endswith("10G passed\r\n")
        browser.close()
