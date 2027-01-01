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
