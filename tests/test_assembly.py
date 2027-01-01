from uuid import uuid4

from test_ai_desk import DESK, packs
from test_capture import TEXT, client
from test_sessions import transition

PREVIEW = DESK + "/preview"


def test_preview_scope_and_budget(tmp_path):
    api = client(tmp_path / "db")
    packs(api)
    assert transition(
        api,
        0,
        "start",
        "FPGA",
        {"objective": "Private objective", "next_action": "Run 10G", "version": 2},
    ).is_success
    assert transition(
        api,
        1,
        "pause",
        "FPGA",
        {"objective": "Private", "next_action": "Test", "stopping": "Stop"},
    ).is_success
    assert transition(
        api, 2, "start", "Other", {"objective": "Other", "next_action": "Test"}
    ).is_success
    quote = {"first": 1, "last": 1, "rev": 1}

    def preview(**choices):
        return api.post(
            PREVIEW, json={"pack": 1, "prompt": "Task", "selection": choices}
        )

    assert preview().json()["blocked"]
    for invalid in [
        {"pin": [2]},
        {"quotes": [dict(quote, last=8)]},
        {"exclude": [1], "quotes": [quote]},
        {"checkpoint": 3, "fields": ["objective"]},
        {"compare": 1},
        {"fields": ["version"]},
    ]:
        assert preview(**invalid).status_code == 422
    options = {
        "checkpoint": 1,
        "fields": ["next_action"],
        "compare": 2,
        "quotes": [quote, quote],
        "output": "Checklist",
    }
    result = preview(**options).json()
    assert result == preview(**options).json()
    text = result["material"]
    assert text.count("Private original") == 1 and "Private objective" not in text
    assert (
        "Run 10G" in text and "different version" in text and "Recorded after" in text
    )
    assert "Revised K2 -> K1" in text and "Checklist" in text and TEXT in text
    assert "Changed question" not in text
    assert not preview(**options, limit=len(text)).json()["blocked"]
    assert preview(**options, limit=len(text) - 1).json()["blocked"]
    small = preview(terms="B", limit=1).json()
    assert small["manifest"]["decisions"][0]["reason"] == "budget"
    assert api.get(DESK).json() == []


def sample(api, source):
    shared = {"approved": True, "activity": "FPGA", "previous": 0}
    for text in ["pcap 1.5", "UDP"]:
        item = dict(
            shared, id=str(uuid4()), source=source, kind="observation", text=text
        )
        api.post("/api/context/items", json=item).raise_for_status()
    ordered = sorted(
        api.get("/api/context").json()["items"], key=lambda item: item["id"]
    )
    api.post(
        "/api/context/packs", json=dict(shared, revisions=[r["rev"] for r in ordered])
    ).raise_for_status()


def test_excerpts_preserve_ranges(tmp_path):
    api = client(tmp_path / "db")
    source = str(uuid4())
    api.post("/api/captures", json={"id": source, "text": "Hidden\nVisible\r\nPrivate"})
    sample(api, source)
    quotes = [{"first": 2, "last": 2, "rev": n} for n in (1, 2)]
    data = {
        "pack": 1,
        "prompt": "pcap",
        "selection": {"quotes": quotes, "competing": [1, 2]},
    }
    result = api.post(PREVIEW, json=data).json()
    text = result["material"]
    assert text.count("Visible\r\n") == 1 and "K1, K2" in text
    assert text.count("Competing claim") == 2
    assert "Hidden" not in text and "Private" not in text
