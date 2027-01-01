from uuid import uuid4

from test_ai_desk import DESK, packs
from test_assembly import PREVIEW, sample
from test_capture import client
from test_sources import decide, register

import sources


def test_snapshot_bound_to_approval_and_retry(tmp_path):
    path = tmp_path / "db"
    api = client(path)
    packs(api)
    context = api.get("/api/context").json()
    legacy = {"id": str(uuid4()), "pack": 1, "prompt": "Initial", "approved": True}
    old = api.post(DESK, json=legacy).json()
    draft = {
        "pack": 1,
        "provider": "Example A",
        "prompt": "Review",
        "selection": {"pin": [1]},
    }
    preview = api.post(PREVIEW, json=draft).json()
    request = dict(draft, approved=True, id=str(uuid4()), stamp=preview["stamp"])
    # A revision from the other pack fails scope validation before stamp validation.
    assert api.post(DESK, json=dict(request, pack=2)).status_code == 422
    for change in [
        {"prompt": "Changed"},
        {"pack": 2, "selection": {"pin": [2]}},
        {"provider": "B"},
        {"selection": {"include": [1]}},
        {"stamp": None},
        {"id": legacy["id"]},
    ]:
        assert api.post(DESK, json=request | change).status_code == 409
    assert api.get(DESK).json() == [dict(old, responses=[])]
    saved = api.post(DESK, json=request).json()
    assert saved["assembly"] == preview
    assert api.post(DESK, json=request).json() == saved
    assert (
        api.post(DESK, json=dict(request, selection=None, stamp=None)).status_code
        == 409
    )
    assert api.post(DESK, json=dict(request, selection={})).status_code == 409
    assert api.get("/api/context").json() == context
    assert client(path).get(DESK).json() == [
        dict(saved, responses=[]),
        dict(old, responses=[]),
    ]


def test_revoked_scope_and_frozen_copy(tmp_path, monkeypatch):
    api = client(tmp_path / "db")
    (tmp_path / "test.md").write_bytes(b"Hidden\nSelected")
    s = decide(api, register(api, tmp_path).json()).json()
    url = "/api/sources/" + s["id"]
    params = {
        "generation": s["generation"],
        "path": "test.md",
        "first": 1,
        "last": 2,
        "digest": s["files"]["test.md"]["digest"],
        "approved": True,
    }
    sample(api, api.post(url + "/import", json=params).json()["id"])

    def unexpected(*args):
        raise AssertionError("Unexpected file read")

    monkeypatch.setattr(sources, "contents", unexpected)
    quote = {"rev": 1, "first": 2, "last": 2, "path": False}
    draft = {"pack": 1, "prompt": "pcap", "selection": {"quotes": [quote]}}
    hidden = api.post(PREVIEW, json=draft).json()
    assert "test.md" not in hidden["material"]
    quote["path"] = True
    preview = api.post(PREVIEW, json=draft).json()
    assert "test.md" in preview["material"] and "Hidden" not in preview["material"]
    request = dict(draft, id=str(uuid4()), approved=True, stamp=preview["stamp"])
    saved = api.post(DESK, json=request).json()
    [current] = api.get("/api/sources").json()
    api.post(
        url + "/lifecycle",
        json={
            "generation": current["generation"],
            "action": "disable",
            "approved": True,
        },
    ).raise_for_status()
    assert api.post(DESK, json=dict(request, id=str(uuid4()))).status_code == 409
    assert api.post(DESK, json=request).json() == saved
    assert api.get(DESK).json() == [dict(saved, responses=[])]
    assert saved["assembly"] == preview
