from dataclasses import replace

import pytest

from handoff_core import Criterion, Evidence, Scope, Target, prepare_handoff

RELEASE = Target("software", "release", "R-18")
HOME = Target("home", "inspection", "HP-04")
MIXED = "CRC #7 \u067e\u06cc\u200c\u06af\u06cc\u0631\u06cc e\u0301 \U0001f331"
CHECK = Criterion("C", "Confirm throughput", ("bench",), "Tester")
SCOPE = Scope(RELEASE, ("goal", "bench"), (CHECK,), MIXED, "2027-01-01", "Review")
GOAL = Evidence(RELEASE, "goal", "Product context", MIXED, "spec:2")
PASS = Evidence(
    RELEASE, "bench", "Current state", "Measured 10 Gbit/s", "bench:3", "C", "pass"
)


def test_order_gaps_and_unicode():
    draft = prepare_handoff(SCOPE, (PASS, GOAL))
    assert draft == prepare_handoff(SCOPE, (GOAL, PASS))
    assert [s.title for s in draft.sections] == [
        "Product context",
        "Architecture context",
        "Relevant decisions",
        "Current state",
        "Active task",
        "Pending items",
        "Roadmap",
        "Constraints",
        "Recent changes",
        "Expected output",
    ]
    assert draft.sections[0].records[0].text == MIXED
    assert draft.sections[3].records == (PASS,)
    assert sum(bool(s.gap) for s in draft.sections) == 8
    assert draft.missing == ()
    assert all(s.gap for s in prepare_handoff(Scope(HOME, ()), ()).sections)


def excluded():
    for target in (
        HOME,
        replace(RELEASE, task="other"),
        replace(RELEASE, revision="R-17"),
    ):
        yield replace(PASS, target=target, text="Private")
    yield replace(GOAL, id="hidden", text="Private")
    yield replace(GOAL, criterion="other", text="Private")


def test_scope_and_stale_gaps():
    draft = prepare_handoff(SCOPE, excluded())
    assert "Private" not in repr(draft)
    assert draft.missing == ("goal", "bench")
    assert draft.stale == ("bench",)
    assert prepare_handoff(SCOPE, (*excluded(), PASS)).stale == ()


def test_ambiguous_scope_rejected():
    with pytest.raises(ValueError):
        Target(" ", "release", "R-18")
    with pytest.raises(ValueError):
        Target(("a", "b"), "release", "R-18")
    with pytest.raises(ValueError):
        replace(SCOPE, allowed=("bench", "bench"))
    with pytest.raises(ValueError):
        replace(SCOPE, criteria=(CHECK, CHECK))
    with pytest.raises(ValueError):
        replace(SCOPE, allowed=())
    with pytest.raises(ValueError):
        prepare_handoff(SCOPE, (PASS, replace(PASS, text="Different")))
