from dataclasses import replace

import pytest

from handoff_core import Evidence, Scope, Target
from handoff_core.returns import Change, Field, ReturnReport, preview_returns

BASE = Target("fpga", "release", "R-10")
SCOPE = Scope(BASE, ("run",))
FACT = Field("knowledge", "link")
STEP = Field("execution", "link")
STATE = {FACT: "1 Gbit/s", STEP: "Test"}
TEXT = "CRC #7 \u067e\u06cc\u200c\u06af\u06cc\u0631\u06cc e\u0301 \U0001f331"
RUN = Evidence(BASE, "run", "Current state", "Measured 10 Gbit/s", "bench:7")
RATE = Change(FACT, "1 Gbit/s", "10 Gbit/s", ("run",))
NEXT = Change(STEP, "Test", TEXT, ("run",))
A = ReturnReport(
    submission="A",
    worker="Alex",
    base=BASE,
    result_revision="build-1",
    changes=(NEXT, RATE),
    completed="Measured link",
    artifacts="bench report",
    checks="Throughput passed",
    untested="Long run",
    decisions="Retest after reset",
    assumptions="Stable clock",
    documentation="Draft",
    pending="Reset",
    next_action=TEXT,
    next_owner="Sam",
)


def test_report_and_two_areas_are_separate():
    blocked = ReturnReport(
        submission="B", worker="Sam", base=BASE, blockers="Board unavailable"
    )
    reports = (A, blocked)
    before = STATE.copy()
    review = preview_returns(SCOPE, STATE, reports, (RUN,))
    assert review == preview_returns(SCOPE, STATE, iter(reports), iter((RUN,)))
    assert review.reports == reports
    assert review.reports[1].result_revision is None
    assert review.knowledge[0].change == RATE
    (row,) = review.execution
    assert row.change.proposed == TEXT and row.current == row.change.before == "Test"
    assert row.report.worker == "Alex" and row.evidence == (RUN,)
    assert STATE == before


def test_only_scoped_data_enters_review():
    reports = [
        replace(A, base=replace(BASE, **change), worker="Private")
        for change in ({"project": "other"}, {"task": "other"})
    ]
    evidence = tuple(replace(RUN, target=r.base, text="Private") for r in reports)
    review = preview_returns(SCOPE, STATE, [*reports, A], evidence)
    assert "Private" not in repr(review)
    assert review.knowledge[0].missing == ("run",)
    with pytest.raises(ValueError, match="scope"):
        preview_returns(SCOPE, {FACT: None}, [A], ())
    with pytest.raises(ValueError, match="scope"):
        preview_returns(Scope(BASE, ()), STATE, [A], (RUN,))


def test_ambiguous_proposals_are_rejected():
    with pytest.raises(ValueError):
        replace(A, changes=(NEXT, NEXT))
    with pytest.raises(ValueError):
        replace(A, worker=" ")
    with pytest.raises(ValueError):
        replace(RATE, citations=("run", "run"))
    with pytest.raises(ValueError):
        Field("permissions", "write")
