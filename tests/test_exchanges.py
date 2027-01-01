from uuid import uuid4

from test_ai_desk import DESK, packs
from test_assembly import PREVIEW
from test_capture import client

QUOTE = "\u067e\u06cc\u200c\u06af\u06cc\u0631\u06cc e\u0301\r\nCheck CRC #7"


def create_history(api):
    packs(api)
    prompt = "Hidden question\nReview link"

    def request(pack):
        body = {
            "pack": pack,
            "id": str(uuid4()),
            "approved": True,
            "prompt": prompt,
            "provider": "Old account",
            "model": "Local label",
        }
        return api.post(DESK, json=body).json()

    first = request(1)

    def respond(text):
        return api.post(
            f"{DESK}/{first['id']}/responses", json={"id": str(uuid4()), "text": text}
        ).json()

    respond("Unrelated response")
    answer = respond("Private \U0001f331\r\n" + QUOTE + " hidden suffix")

    capture = api.get("/api/captures").json()[0]
    shared = {"approved": True, "activity": "Other", "previous": 0}
    item = dict(
        shared,
        id=str(uuid4()),
        kind="fact",
        source=capture["id"],
        text="Other activity",
    )
    rev = api.post("/api/context/items", json=item).json()["rev"]
    api.post(
        "/api/context/packs", json=dict(shared, revisions=[rev])
    ).raise_for_status()
    other = request(3)
    return first, answer, other


def test_exchange_scope_and_replay(tmp_path):
    path = tmp_path / "db"
    api = client(path)
    first, answer, other = create_history(api)
    before = api.get(DESK).json()
    knowledge = api.get("/api/context").json()
    offset = answer["text"].index(QUOTE)
    ref = {
        "request_id": first["id"],
        "response_id": answer["id"],
        "start": offset,
        "end": offset + len(QUOTE),
    }
    draft = {
        "pack": 2,
        "prompt": "Follow up",
        "provider": "New account",
        "selection": {"exchanges": [ref]},
    }
    result = api.post(PREVIEW, json=draft).json()
    text = result["material"]
    assert not result["blocked"] and QUOTE in text
    assert (
        "Unverified AI response" in text
        and answer["received_at"] in text
        and "Version 1" in text
    )
    assert all(
        value not in text
        for value in [
            "Private",
            "hidden suffix",
            "Hidden question",
            "Old account",
            "New account",
            "Local label",
            "Unrelated response",
            first["id"],
            answer["id"],
        ]
    )
    assert result["manifest"]["size"] == len(text)
    options = draft["selection"]
    oversized = api.post(
        PREVIEW, json=dict(draft, selection=dict(options, limit=len(text) - 1))
    ).json()
    assert oversized["blocked"] and QUOTE in oversized["material"]
    prompt = dict(ref, response_id=None, start=16, end=len(first["prompt"]))
    combined = api.post(
        PREVIEW, json=dict(draft, selection={"exchanges": [prompt, ref]})
    ).json()
    assert (
        "Review link" in combined["material"]
        and first["approved_at"] in combined["material"]
    )
    assert "Hidden question" not in combined["material"]
    for change in [
        {"request_id": other["id"], "response_id": None, "start": 0, "end": 3},
        {"response_id": str(uuid4())},
        {"request_id": str(uuid4())},
        {"start": -1},
        {"end": 10000},
        {"end": offset},
    ]:
        invalid = api.post(
            PREVIEW, json=dict(draft, selection={"exchanges": [ref | change]})
        )
        assert invalid.status_code in (409, 422)
    assert api.post(PREVIEW, json=dict(draft, pack=3)).status_code == 409
    assert (
        api.post(
            PREVIEW, json=dict(draft, selection={"exchanges": [ref, ref]})
        ).status_code
        == 422
    )
    save = dict(draft, id=str(uuid4()), approved=True, stamp=result["stamp"])
    for change in [
        {"provider": "Different"},
        {"selection": {"exchanges": [dict(ref, start=0)]}},
        {"stamp": oversized["stamp"]},
    ]:
        assert api.post(DESK, json=save | change).status_code == 409
    assert api.get(DESK).json() == before
    saved = api.post(DESK, json=save).json()
    assert saved["assembly"] == result
    mismatched = dict(ref, request_id=saved["id"])
    assert (
        api.post(
            PREVIEW, json=dict(draft, selection={"exchanges": [mismatched]})
        ).status_code
        == 409
    )
    restarted = client(path)
    assert restarted.post(DESK, json=save).json() == saved
    assert restarted.get(DESK).json() == [dict(saved, responses=[]), *before]
    assert restarted.get("/api/context").json() == knowledge
