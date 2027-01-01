import pytest
from fastapi import HTTPException

from selection import Selection, rank, tokens


def test_pilot_and_ranking():
    members = {
        2: {"text": "pcap observed 1.5 Gbit/s", "kind": "observation", "source": "A"},
        3: {"text": "10G?", "kind": "question", "source": "A"},
        4: {"text": "PS simulator", "kind": "proposal", "source": "B"},
        5: {"text": "UDP", "kind": "proposal", "source": "C"},
    }
    for term, rev in [("pcap", 2), ("simulator", 4), ("UDP", 5)]:
        result = rank(members, term, Selection(coverage="minimal"))
        assert result[0]["rev"] == rev
        assert [x["reason"] for x in result] == ["phrase"] + ["unmatched"] * 3
        assert (
            rank(dict(reversed(members.items())), term, Selection(coverage="minimal"))
            == result
        )
    assert rank(members, "pcap", Selection())[1]["reason"] == "related"
    assert all(
        x["reason"] == "unmatched"
        for x in rank(members, "missing", Selection(coverage="comprehensive"))
    )
    result = rank(members, "pcap", Selection(pin=[4], exclude=[2]))
    assert result[0]["rev"] == 4
    assert all(x["reason"] != "related" for x in result)
    for choices in [{"pin": [99]}, {"exclude": [3], "include": [3]}]:
        with pytest.raises(HTTPException):
            rank(members, "", Selection(**choices))


def test_derived_keys_and_ties():
    assert tokens("\u0643\u064a\u200c\u0647\u0627 C++ 10G 1.5 e\u0301") == tokens(
        "\u06a9\u06cc \u0647\u0627 c++ 10g 1.5 \u00e9"
    )
    members = {
        i: {"text": text, "kind": kind, "source": str(i)}
        for i, (text, kind) in enumerate(
            [
                ("UDP", "fact"),
                ("UDP and CRC", "fact"),
                ("UDP CRC", "proposal"),
                ("UDP CRC", "observation"),
                ("UDP CRC", "observation"),
            ],
            1,
        )
    }
    assert [x["rev"] for x in rank(members, "UDP CRC", Selection())] == [4, 5, 3, 2, 1]
    assert rank(members, "UDP CRC", Selection(purpose="compare"))[0]["rev"] == 3
    assert all(
        x["reason"] == "resume" for x in rank(members, "", Selection(purpose="resume"))
    )
