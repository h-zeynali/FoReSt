"""Offline, advisory review of already authorized worker returns."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Literal

from .handoff import prepare_handoff
from .models import Evidence, Scope, Target, require_id, unique_ids


@dataclass(frozen=True)
class Field:
    area: Literal["knowledge", "execution"]
    key: str

    def __post_init__(self):
        if self.area not in ("knowledge", "execution"):
            raise ValueError("Unknown change area")
        require_id(self.key)


@dataclass(frozen=True)
class Change:
    field: Field
    before: str | None
    proposed: str
    citations: tuple[str, ...]

    def __post_init__(self):
        if not isinstance(self.field, Field):
            raise TypeError("Expected a scoped field")
        if not isinstance(self.proposed, str) or not self.proposed.strip():
            raise ValueError("A proposal must supply a value")
        if self.before is not None and not isinstance(self.before, str):
            raise TypeError("Expected text or explicit absence")
        unique_ids(self.citations)


@dataclass(frozen=True, kw_only=True)
class ReturnReport:
    submission: str
    worker: str
    base: Target
    result_revision: str | None = None
    changes: tuple[Change, ...] = ()
    completed: str | None = None
    artifacts: str | None = None
    checks: str | None = None
    untested: str | None = None
    decisions: str | None = None
    assumptions: str | None = None
    documentation: str | None = None
    pending: str | None = None
    blockers: str | None = None
    next_action: str | None = None
    next_owner: str | None = None

    def __post_init__(self):
        require_id(self.submission)
        require_id(self.worker)
        if self.result_revision is not None:
            require_id(self.result_revision)
        if not isinstance(self.base, Target) or not isinstance(self.changes, tuple):
            raise TypeError("Supply one base and an ordered tuple of changes")
        if len({c.field for c in self.changes}) != len(self.changes):
            raise ValueError("Choose one proposal per field per report")


@dataclass(frozen=True)
class Receipt:
    """A caller-supplied record of an earlier final decision on one change."""

    report: ReturnReport
    field: Field
    decision: Literal["approve", "reject"]

    def __post_init__(self):
        if self.decision not in ("approve", "reject") or not any(
            c.field == self.field for c in self.report.changes
        ):
            raise ValueError("Invalid receipt")


@dataclass(frozen=True)
class Difference:
    report: ReturnReport
    change: Change
    current: str | None
    evidence: tuple[Evidence, ...]
    missing: tuple[str, ...]
    previous: str | None
    blockers: tuple[str, ...]
    competing: tuple[str, ...] = ()
    matching: tuple[str, ...] = ()


@dataclass(frozen=True)
class Preview:
    target: Target
    reports: tuple[ReturnReport, ...]
    repeated: tuple[str, ...]
    knowledge: tuple[Difference, ...]
    execution: tuple[Difference, ...]


def _difference(scope, current, report, change, records, previous):
    if change.field not in current or not set(change.citations).issubset(scope.allowed):
        raise ValueError("Proposal outside the review scope")
    value = current[change.field]
    if value is not None and not isinstance(value, str):
        raise TypeError("Expected a current text value or explicit absence")
    cited = tuple(records[k] for k in change.citations if k in records)
    missing = tuple(k for k in change.citations if k not in records)
    blockers = []
    if previous:
        blockers.append("finalized")
    if report.base != scope.target:
        blockers.append("stale_base")
    if value != change.before:
        blockers.append("changed_value")
    if value == change.proposed:
        blockers.append("already_current")
    if missing or not cited:
        blockers.append("missing_evidence")
    return Difference(report, change, value, cited, missing, previous, tuple(blockers))


def _alternatives(row, candidates):
    if row.blockers:
        return row
    competing, matching = [], []
    for other in candidates:
        if other is row:
            continue
        peers = matching if other.change.proposed == row.change.proposed else competing
        peers.append(other.report.submission)
    return replace(row, competing=tuple(competing), matching=tuple(matching))


def preview_returns(
    scope: Scope,
    current: Mapping[Field, str | None],
    reports: Iterable[ReturnReport],
    evidence: Iterable[Evidence],
    *,
    receipts: Iterable[Receipt] = (),
) -> Preview:
    """Compare with an explicit field allowlist for the supplied target."""
    draft = prepare_handoff(scope, evidence)
    records = {e.id: e for section in draft.sections for e in section.records}
    target = scope.target
    known, history = {}, {}

    def in_scope(report):
        if (report.base.project, report.base.task) != (target.project, target.task):
            return False
        if known.setdefault(report.submission, report) != report:
            raise ValueError("Submission ID reused with different content")
        return True

    for receipt in receipts:
        if in_scope(receipt.report):
            key = (receipt.report.submission, receipt.field)
            if history.setdefault(key, receipt.decision) != receipt.decision:
                raise ValueError("Conflicting receipts")

    scoped, repeated = {}, {}
    areas = {"knowledge": [], "execution": []}
    candidates = {}
    for report in reports:
        if not in_scope(report):
            continue
        sid = report.submission
        if sid in scoped:
            repeated[sid] = None
            continue
        scoped[sid] = report
        for change in report.changes:
            previous = history.get((sid, change.field))
            row = _difference(scope, current, report, change, records, previous)
            areas[change.field.area].append(row)
            if not row.blockers:
                candidates.setdefault(change.field, []).append(row)

    def compare(area):
        return tuple(
            _alternatives(row, candidates.get(row.change.field, ()))
            for row in areas[area]
        )

    return Preview(
        target,
        tuple(scoped.values()),
        tuple(repeated),
        compare("knowledge"),
        compare("execution"),
    )


Choice = Literal["approve", "reject", "postpone"]


@dataclass(frozen=True)
class Outcome:
    row: Difference
    choice: Choice | None
    projected: str | None
    blocked_by: tuple[str, ...] = ()


@dataclass(frozen=True)
class DecisionPreview:
    target: Target
    knowledge: tuple[Outcome, ...]
    execution: tuple[Outcome, ...]

    @property
    def effects(self) -> tuple[Difference, ...]:
        """Only the distinct changes that would affect the supplied values."""
        return tuple(
            outcome.row
            for outcome in self.knowledge + self.execution
            if outcome.choice == "approve" and not outcome.blocked_by
        )


def preview_decisions(
    review: Preview, choices: Iterable[tuple[Difference, Choice]]
) -> DecisionPreview:
    """Simulate choices on the original preview rows. Never issue receipts."""
    rows = review.knowledge + review.execution
    selected = {}
    for row, choice in choices:
        if not any(row is item for item in rows):
            raise ValueError("Select a row from this preview")
        if choice not in ("approve", "reject", "postpone"):
            raise ValueError("Unknown decision")
        key = (row.report.submission, row.change.field)
        if key in selected:
            raise ValueError("Choose once per change")
        selected[key] = choice

    def project(row):
        field = row.change.field
        choice = selected.get((row.report.submission, field))
        if row.previous and choice:
            return Outcome(row, choice, row.current, ("finalized",))
        if choice != "approve":
            return Outcome(row, choice, row.current)
        if row.blockers:
            return Outcome(row, choice, row.current, row.blockers)
        if any(selected.get((sid, field)) != "reject" for sid in row.competing):
            return Outcome(row, choice, row.current, ("unresolved_conflict",))
        if any(selected.get((sid, field)) == "approve" for sid in row.matching):
            return Outcome(row, choice, row.current, ("duplicate_approval",))
        return Outcome(row, choice, row.change.proposed)

    return DecisionPreview(
        review.target,
        tuple(map(project, review.knowledge)),
        tuple(map(project, review.execution)),
    )
