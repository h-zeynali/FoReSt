"""Offline, advisory review of already authorized worker returns."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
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
class Difference:
    report: ReturnReport
    change: Change
    current: str | None
    evidence: tuple[Evidence, ...]
    missing: tuple[str, ...]


@dataclass(frozen=True)
class Preview:
    target: Target
    reports: tuple[ReturnReport, ...]
    knowledge: tuple[Difference, ...]
    execution: tuple[Difference, ...]


def preview_returns(
    scope: Scope,
    current: Mapping[Field, str | None],
    reports: Iterable[ReturnReport],
    evidence: Iterable[Evidence],
) -> Preview:
    """Compare with an explicit field allowlist for the supplied target."""
    draft = prepare_handoff(scope, evidence)
    records = {e.id: e for section in draft.sections for e in section.records}
    target = scope.target
    scoped = []
    areas = {"knowledge": [], "execution": []}
    for report in reports:
        if (report.base.project, report.base.task) != (target.project, target.task):
            continue
        scoped.append(report)
        for change in report.changes:
            if change.field not in current or not set(change.citations).issubset(
                scope.allowed
            ):
                raise ValueError("Proposal outside the review scope")
            value = current[change.field]
            if value is not None and not isinstance(value, str):
                raise TypeError("Expected a current text value or explicit absence")
            cited = tuple(records[k] for k in change.citations if k in records)
            missing = tuple(k for k in change.citations if k not in records)
            areas[change.field.area].append(
                Difference(report, change, value, cited, missing)
            )
    return Preview(
        target, tuple(scoped), tuple(areas["knowledge"]), tuple(areas["execution"])
    )
