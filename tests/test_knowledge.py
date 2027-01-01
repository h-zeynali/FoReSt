from uuid import uuid4

from test_capture import TEXT, client


def test_history(tmp_path):
    path = tmp_path / "test.sqlite3"
    api = client(path)
    src = api.post("/api/captures", json={"id": str(uuid4()), "text": TEXT}).json()
    base = "/api/context"

    def record(x, expected=200):
        r = api.post(base + "/items", json=x)
        assert r.status_code == expected
        return r.json()

    def build(revisions, previous, expected=200, approved=True):
        r = api.post(
            base + "/packs",
            json={
                "revisions": revisions,
                "activity": "A",
                "approved": approved,
                "previous": previous,
            },
        )
        assert r.status_code == expected

    def item(**changes):
        return dict(
            {
                "id": str(uuid4()),
                "source": src["id"],
                "activity": "A",
                "previous": 0,
                "kind": "question",
                "text": "10G?",
                "approved": True,
            },
            **changes,
        )

    record(item(approved=False), 422)
    record(item(source=str(uuid4())), 404)
    assert api.get(base).json() == {"items": [], "packs": []}
    a = item()
    b = item(kind="proposal", text="UDP")
    record(a)
    record(b)
    record(item(activity="B"))
    build([2, 1], 0, 422, False)
    build([3, 2, 1], 0, 409)
    build([1, 2], 0, 409)
    build([2, 1], 0)
    build([2, 1], 0, 409)
    build([2, 1], 1)
    original = api.get(base).json()
    record(dict(a, previous=1, text="10G confirmed?"))
    record(dict(a, previous=1, text="stale"), 409)
    record(dict(b, previous=2, archived=True))
    observation = item(kind="observation", text="1.5 Gbit/s")
    record(observation)
    build([2, 1], 2, 409)
    build([6, 4], 2)
    api = client(path)
    state = api.get(base).json()
    assert state["packs"][:2] == original["packs"]
    assert state["items"][:3] == original["items"]
    assert [p["revisions"] for p in state["packs"]] == [[2, 1], [2, 1], [6, 4]]
    assert api.get("/api/captures").json() == [src]
    record(dict(observation, previous=6, archived=True))
    record(dict(a, previous=4, text="10G confirmed?", archived=True))
    build([], 3)
    assert api.get(base).json()["packs"][-1]["revisions"] == []
