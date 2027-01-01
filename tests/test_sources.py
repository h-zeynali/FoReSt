import json
import sqlite3
from contextlib import closing

import pytest
from test_capture import client

import sources

URL = "/api/sources"


def register(api, root, recursive=False):
    return api.post(
        URL,
        json={
            "root": str(root),
            "kind": "obsidian",
            "recursive": recursive,
            "name": "Research",
        },
    )


def decide(api, s, choice="approve"):
    return api.post(
        URL + "/" + s["id"] + "/scan",
        json={"generation": s["generation"], "decision": choice},
    )


def test_denied_operations_never_touch_folder(tmp_path, monkeypatch):
    api = client(tmp_path / "db")

    def unexpected(*args):
        pytest.fail("unexpected source access")

    monkeypatch.setattr(sources, "directory", unexpected)
    monkeypatch.setattr(sources, "contents", unexpected)
    assert register(api, "../outside").status_code == 422
    s = register(api, tmp_path / "nonexistent").json()
    for choice in ["reject", "postpone", "manual"]:
        before = s
        s = decide(api, s, choice).json()
        assert s["history"][-1]["event"] == choice
        assert decide(api, before).status_code == 409
    assert api.get(URL).json()[0]["files"] == {}
    assert api.get("/api/captures").json() == []


def test_read_only_and_excerpt(tmp_path):
    api = client(tmp_path / "db")
    vault = tmp_path / "vault"
    vault.mkdir()
    raw = "private\r\n\u0633\u0644\u0627\u0645 FPGA\r\nlast".encode()
    note = vault / "notes.md"
    note.write_bytes(raw)
    for folder in (".obsidian", "nested"):
        (vault / folder).mkdir()
        (vault / folder / "skip.md").write_text("skip")
    (vault / "ignore.txt").write_text("skip")
    before = {p: p.read_bytes() for p in vault.rglob("*") if p.is_file()}
    s = decide(api, register(api, vault).json()).json()
    assert list(s["files"]) == ["notes.md"]
    assert s["files"]["notes.md"]["status"] == "new"
    assert "private" not in api.get(URL).text
    base = URL + "/" + s["id"]
    req = {
        "generation": s["generation"],
        "path": "notes.md",
        "approved": True,
        "digest": s["files"]["notes.md"]["digest"],
    }
    for path in ["../notes.md", "nested/skip.md", str(note), "ignore.txt"]:
        assert (
            api.post(base + "/preview", json={**req, "path": path}).status_code == 409
        )
    assert (
        api.post(base + "/preview", json={**req, "approved": False}).status_code == 409
    )
    assert "".join(api.post(base + "/preview", json=req).json()).encode() == raw
    assert api.get("/api/captures").json() == []
    selected = {**req, "first": 2, "last": 2}
    assert (
        api.post(base + "/import", json={**selected, "approved": False}).status_code
        == 409
    )
    for _ in range(2):
        assert api.post(base + "/import", json=selected).is_success
    [capture] = api.get("/api/captures").json()
    assert capture["text"] == "\u0633\u0644\u0627\u0645 FPGA\r\n"
    assert "notes.md" in capture["origin"] and req["digest"] in capture["origin"]
    assert api.get("/api/context").json()["items"] == []
    assert before == {p: p.read_bytes() for p in vault.rglob("*") if p.is_file()}
    note.write_text("changed")
    assert api.post(base + "/import", json=selected).status_code == 409
    assert decide(api, s).json()["files"]["notes.md"]["status"] == "changed"
    assert len(api.get("/api/captures").json()) == 1


def test_partial_move_and_restart(tmp_path, monkeypatch):
    api = client(tmp_path / "db")
    vault = tmp_path / "vault"
    (vault / "sub").mkdir(parents=True)
    (vault / "sub" / "A.md").write_text("A")
    (vault / "B.md").write_text("B")
    s = decide(api, register(api, vault, True).json()).json()
    (vault / "sub" / "A.md").rename(vault / "C.md")
    original = sources.contents

    def fail_one(p):
        if p.name == "B.md":
            raise PermissionError
        return original(p)

    monkeypatch.setattr(sources, "contents", fail_one)
    before = s["files"]["B.md"]
    s = decide(api, s).json()
    assert s["history"][-1]["event"] == "partial"
    assert s["files"]["B.md"] == {**before, "status": "unavailable"}
    assert s["files"]["sub/A.md"]["possible"] == ["C.md"]
    vault.rename(tmp_path / "gone")
    failed = decide(api, s).json()
    assert failed["history"][-1]["event"] == "failed"
    assert failed["scanned"] == s["scanned"]
    assert client(tmp_path / "db").get(URL).json() == [failed]


def test_link_and_large_file(tmp_path):
    api = client(tmp_path / "db")
    vault = tmp_path / "vault"
    vault.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("hidden")
    (vault / "link.md").hardlink_to(outside)
    (vault / "big.md").write_bytes(b"x" * (sources.LIMIT + 1))
    s = decide(api, register(api, vault).json()).json()
    assert s["blocked"] == ["big.md", "link.md"]
    assert not any(f.get("digest") for f in s["files"].values())


def change(api, s, action, **options):
    return api.post(
        f"{URL}/{s['id']}/lifecycle",
        json={
            "generation": s["generation"],
            "approved": True,
            "action": action,
            **options,
        },
    )


def excerpt(api, s, path="A.md", operation="import"):
    return api.post(
        f"{URL}/{s['id']}/{operation}",
        json={
            "generation": s["generation"],
            "approved": True,
            "digest": s["files"][path]["digest"],
            "path": path,
            "first": 1,
            "last": 1,
        },
    )


def test_access_requires_active_fresh_generation(tmp_path, monkeypatch):
    api = client(tmp_path / "db")
    (tmp_path / "A.md").write_text("one")
    initial = decide(api, register(api, tmp_path).json()).json()
    with monkeypatch.context() as m:

        def unexpected(*args):
            pytest.fail("unapproved access")

        m.setattr(sources, "contents", unexpected)
        m.setattr(sources, "directory", unexpected)
        assert change(api, initial, "disable", approved=False).status_code == 409
        s = change(api, initial, "disable").json()
        assert change(api, initial, "archive").status_code == 409
        for action in ["archive", "restore", "enable"]:
            assert decide(api, s).status_code == 409
            assert excerpt(api, s).status_code == 409
            assert excerpt(api, s, operation="preview").status_code == 409
            s = change(api, s, action).json()
        assert s["state"] == "active" and excerpt(api, s).status_code == 409
    s = decide(api, s).json()
    assert excerpt(api, initial).status_code == 409
    assert excerpt(api, s).is_success
    other = tmp_path / "other"
    other.mkdir()
    (other / "A.md").write_text("one")
    settings = {
        "root": str(other),
        "name": "New",
        "kind": "obsidian",
        "recursive": True,
    }
    edited = change(api, s, "edit", settings=settings).json()
    assert edited["files"] == {} and "scanned" not in edited
    fresh = decide(api, edited).json()
    assert excerpt(api, s).status_code == 409
    assert excerpt(api, fresh).is_success
    assert len(api.get("/api/captures").json()) == 2
    other.rename(tmp_path / "gone")
    failed = decide(api, fresh).json()
    assert failed["needs_scan"] and excerpt(api, failed).status_code == 409


def test_move_preserves_legacy_evidence(tmp_path):
    db = tmp_path / "db"
    api = client(db)
    a, b = tmp_path / "A.md", tmp_path / "B.md"
    a.write_text("first")
    (tmp_path / "duplicate.md").write_text("first")
    s = decide(api, register(api, tmp_path).json()).json()
    del s["state"], s["needs_scan"], s["files"]["A.md"]["origins"]
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("UPDATE sources SET data=?", (json.dumps(s),))
    original = excerpt(api, s).json()
    evidence = api.get("/api/captures").json()
    assert f"[{s['id']}] / A.md" in evidence[0]["origin"]
    a.rename(b)
    s = decide(api, decide(api, s).json()).json()
    assert s["files"]["A.md"]["possible"] == ["B.md"]

    def confirm():
        return change(api, s, "move", previous="A.md", target="B.md")

    b.write_text("changed")
    assert confirm().status_code == 409
    b.write_text("first")
    a.write_text("returned")
    assert confirm().status_code == 409
    a.unlink()
    moved = confirm().json()
    assert set(moved["files"]) == {"B.md", "duplicate.md"}
    api = client(db)
    assert excerpt(api, decide(api, moved).json(), "B.md").json() == original
    assert api.get("/api/captures").json() == evidence
    assert b.read_text() == "first" and not a.exists()
