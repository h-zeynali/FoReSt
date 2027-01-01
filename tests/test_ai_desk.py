from uuid import uuid4

from test_capture import TEXT, client

DESK = "/api/ai-desk"


def packs(api):
    source = str(uuid4())
    api.post("/api/captures", json={"id": source, "text": "Private original"})
    item = {
        "activity": "FPGA",
        "approved": True,
        "id": str(uuid4()),
        "kind": "question",
        "source": source,
    }
    for previous, text in enumerate([TEXT, "Changed question"]):
        rev = api.post(
            "/api/context/items", json=dict(item, text=text, previous=previous)
        ).json()["rev"]
        api.post(
            "/api/context/packs",
            json={
                "activity": "FPGA",
                "approved": True,
                "previous": previous,
                "revisions": [rev],
            },
        ).raise_for_status()


def test_manual_history(tmp_path):
    path = tmp_path / "inbox.sqlite3"
    api = client(path)
    first = {"id": str(uuid4()), "approved": True, "pack": 1, "prompt": TEXT}
    assert api.get(DESK).json() == []
    assert api.post(DESK, json=first).status_code == 404
    packs(api)
    context = api.get("/api/context").json()
    for change in [{"approved": False}, {"approved": 1}, {"prompt": "  "}]:
        assert api.post(DESK, json=first | change).status_code == 422
    assert api.get(DESK).json() == []
    saved = api.post(DESK, json=first).json()
    assert saved["approved_at"] and saved["provider"] is saved["model"] is None
    assert api.post(DESK, json=first).json() == saved
    for change in [{"pack": 2}, {"provider": TEXT}, {"prompt": "edited"}]:
        assert api.post(DESK, json=first | change).status_code == 409
    second = api.post(
        DESK, json=dict(first, id=str(uuid4()), pack=2, provider=TEXT, model="test")
    ).json()
    reply = {"id": str(uuid4()), "text": TEXT}

    def respond(target, body=reply):
        return api.post(f"{DESK}/{target}/responses", json=body)

    assert respond(uuid4()).status_code == 404
    assert respond(first["id"], dict(reply, text=" ")).status_code == 422
    result = respond(first["id"]).json()
    assert result["received_at"] and result["text"] == TEXT
    assert respond(first["id"]).json() == result
    assert respond(second["id"]).status_code == 409
    assert respond(first["id"], dict(reply, text="edit")).status_code == 409
    extra = respond(first["id"], dict(reply, id=str(uuid4()), text="Another")).json()
    restarted = client(path)
    assert restarted.get(DESK).json() == [
        dict(second, responses=[]),
        dict(saved, responses=[result, extra]),
    ]
    assert restarted.get("/api/context").json() == context
