from uuid import uuid4

from fastapi.testclient import TestClient

from forest import create_app

TEXT = "  \u067e\u0631\u0648\u0698\u0647\u200c\u0647\u0627 B\nC:\\work 123 https://example.org e\u0301  "


def client(path):
    return TestClient(
        create_app(path), base_url="http://127.0.0.1", headers={"x-forest": "1"}
    )


def test_durability_and_retry(tmp_path):
    path = tmp_path / "test.sqlite3"
    api = client(path)
    body = {"id": str(uuid4()), "text": TEXT}
    url = "/api/captures"
    first = api.post(url, json=body).json()
    assert first["text"] == TEXT and first["origin"] == "quick_capture"
    api = client(path)
    assert api.post(url, json=body).json() == first
    assert api.post(url, json={**body, "text": "edited"}).status_code == 409
    assert api.get(url).json() == [first]
    second = api.post(url, json={**body, "id": str(uuid4())}).json()
    assert api.get(url).json() == [second, first]


def test_denials(tmp_path):
    api = client(tmp_path / "test.sqlite3")
    url = "/api/captures"
    body = {"id": str(uuid4()), "text": "test"}
    for header in [
        {"origin": "https://example.org"},
        {"x-forest": "0"},
        {"host": "example.org"},
    ]:
        assert api.post(url, headers=header, json=body).status_code in (400, 403)
    for invalid in ["  ", "a" * 50001]:
        assert api.post(url, json={**body, "text": invalid}).status_code == 422
    assert api.get(url).json() == []


def test_storage_failure(tmp_path):
    path = tmp_path / "test.sqlite3"
    path.mkdir()
    api = client(path)
    assert (
        api.post("/api/captures", json={"id": str(uuid4()), "text": "x"}).status_code
        == 503
    )
