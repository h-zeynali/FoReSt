from dataclasses import replace

import pytest

from handoff_core import Evidence, Scope, Target
from handoff_core.returns import (
    Change,
    Field,
    Receipt,
    ReturnReport,
    preview_decisions,
    preview_returns,
)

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


B = replace(
    A, submission="B", worker="Sam", changes=(replace(RATE, proposed="9 Gbit/s"),)
)


def test_competing_and_matching_proposals_keep_attribution():
    same = replace(B, submission="C", changes=(RATE,))
    review = preview_returns(SCOPE, STATE, [A, B, same, A, B], [RUN])
    assert review.repeated == ("A", "B")
    assert review.reports == (A, B, same)
    first, second, third = review.knowledge
    assert first.competing == ("B",) and first.matching == ("C",)
    assert second.competing == ("A", "C") and third.matching == ("A",)
    assert not review.execution[0].competing


def test_stale_base_intervening_edit_and_no_op():
    newer = replace(SCOPE, target=replace(BASE, revision="R-11"))
    review = preview_returns(newer, {FACT: "2 Gbit/s", STEP: TEXT}, [A], [RUN])
    assert review.knowledge[0].blockers == (
        "stale_base",
        "changed_value",
        "missing_evidence",
    )
    assert "already_current" in review.execution[0].blockers
    assert review.execution[0].previous is None
    assert review.knowledge[0].missing == ("run",)


def test_partial_replay_and_collisions():
    receipt = Receipt(A, STEP, "reject")
    review = preview_returns(SCOPE, STATE, [A], [RUN], receipts=[receipt, receipt])
    assert review.execution[0].previous == "reject"
    assert review.execution[0].blockers == ("finalized",)
    assert not review.knowledge[0].blockers
    altered = replace(A, worker="Other")
    with pytest.raises(ValueError, match="reused"):
        preview_returns(SCOPE, STATE, [A, altered], [RUN])
    with pytest.raises(ValueError, match="reused"):
        preview_returns(SCOPE, STATE, [altered], [RUN], receipts=[receipt])
    with pytest.raises(ValueError, match="Conflicting"):
        preview_returns(
            SCOPE, STATE, [A], [RUN], receipts=[receipt, Receipt(A, STEP, "approve")]
        )


def test_choose_one_alternative_then_replay_without_changes():
    review = preview_returns(SCOPE, STATE, [A, B], [RUN])
    a, b = review.knowledge
    (step,) = review.execution
    picks = [(a, "approve"), (b, "reject"), (step, "postpone")]
    outcome = preview_decisions(review, picks)
    assert outcome == preview_decisions(review, reversed(picks))
    assert [r.projected for r in outcome.knowledge] == ["10 Gbit/s", "1 Gbit/s"]
    assert outcome.execution[0].projected == STATE[STEP]
    assert STATE[FACT] == "1 Gbit/s"
    # A future store supplies actual final decisions separately.
    history = (Receipt(A, FACT, "approve"), Receipt(B, FACT, "reject"))
    again = preview_returns(SCOPE, STATE, [A, B], [RUN], receipts=history)
    result = preview_decisions(again, [(row, "approve") for row in again.knowledge])
    assert all(
        r.blocked_by == ("finalized",) and r.projected == STATE[FACT]
        for r in result.knowledge
    )
    assert result.execution[0].choice is None and not again.execution[0].blockers
    assert outcome.effects == (a,) and not result.effects


@pytest.mark.parametrize("other", [None, "postpone", "approve"])
def test_competing_changes_require_explicit_resolution(other):
    review = preview_returns(SCOPE, STATE, [B, A], [RUN])
    b, a = review.knowledge
    picks = [(a, "approve")]
    if other:
        picks.append((b, other))
    result = preview_decisions(review, picks)
    assert result.knowledge[1].blocked_by == ("unresolved_conflict",)
    assert all(r.projected == r.row.current for r in result.knowledge)
    assert result.effects == ()


def test_matching_reports_cannot_project_two_approvals():
    same = replace(B, changes=(RATE,))
    review = preview_returns(SCOPE, STATE, [A, same], [RUN])
    result = preview_decisions(review, [(row, "approve") for row in review.knowledge])
    assert all(r.blocked_by == ("duplicate_approval",) for r in result.knowledge)


def test_choices_are_bound_to_this_review_and_fail_closed():
    review = preview_returns(SCOPE, STATE, [A], [RUN])
    (row,) = review.knowledge
    with pytest.raises(ValueError, match="once"):
        preview_decisions(review, [(row, "reject"), (row, "approve")])
    with pytest.raises(ValueError, match="Unknown"):
        preview_decisions(review, [(row, "accept_all")])
    for candidate in (
        preview_returns(SCOPE, STATE, [A], []),
        preview_returns(SCOPE, {**STATE, FACT: "2 Gbit/s"}, [A], [RUN]),
        preview_returns(
            SCOPE, STATE, [replace(A, base=replace(BASE, revision="R-9"))], [RUN]
        ),
        preview_returns(
            SCOPE, STATE, [replace(A, changes=(replace(RATE, citations=()),))], [RUN]
        ),
    ):
        with pytest.raises(ValueError, match="this preview"):
            preview_decisions(candidate, [(row, "approve")])
        (new,) = candidate.knowledge
        (projected,) = preview_decisions(candidate, [(new, "approve")]).knowledge
        assert projected.blocked_by and projected.projected == new.current


def test_home_inspection_addition_and_unselected_work():
    home = Target("home", "inspect", "visit-2")
    roof = Field("knowledge", "roof")
    follow = Field("execution", "repair")
    evidence = Evidence(home, "report", "Current state", "Leak", "inspection p4")
    report = ReturnReport(
        submission="visit",
        worker="Inspector",
        base=home,
        changes=(
            Change(roof, None, "Leak above kitchen", ("report",)),
            Change(follow, None, "Get a quote", ("report",)),
        ),
    )
    review = preview_returns(
        Scope(home, ("report",)),
        {roof: None, follow: None},
        [A, report],
        [RUN, evidence],
    )
    result = preview_decisions(review, [(review.knowledge[0], "approve")])
    assert result.knowledge[0].projected == "Leak above kitchen"
    assert result.execution[0].projected is None and result.execution[0].choice is None
    assert "fpga" not in repr(result)


def test_agreeing_reports_allow_one_effect_and_a_separate_execution_choice():
    same = replace(B, changes=(RATE,))
    review = preview_returns(SCOPE, STATE, [A, same, A], [RUN])
    a, b = review.knowledge
    (step,) = review.execution
    assert not preview_decisions(review, ()).effects
    result = preview_decisions(review, [(b, "approve"), (step, "approve")])
    assert result.effects == (b, step)
    assert a.report.worker != b.report.worker
    assert result.target == BASE


def test_repeated_receipt_from_another_task_does_not_block_local_review():
    outside = replace(A, base=replace(BASE, task="private"))
    review = preview_returns(
        SCOPE, STATE, [A], [RUN], receipts=[Receipt(outside, FACT, "approve")]
    )
    assert "private" not in repr(review)
    assert not review.knowledge[0].blockers
    with pytest.raises(ValueError, match="receipt"):
        Receipt(A, STEP, "postpone")
