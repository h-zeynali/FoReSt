"""Resolve evidence once per operation, using only exact, scoped identities."""

from collections.abc import Iterable
from dataclasses import dataclass

from .models import Evidence, Scope

SECTIONS = (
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
)


@dataclass(frozen=True)
class Section:
    title: str
    records: tuple[Evidence, ...]
    gap: str | None


@dataclass(frozen=True)
class Draft:
    scope: Scope
    sections: tuple[Section, ...]
    missing: tuple[str, ...]
    stale: tuple[str, ...]


def prepare_handoff(scope: Scope, evidence: Iterable[Evidence]) -> Draft:
    """Return sections in protocol order and records in permitted ID order."""
    current = {}
    seen = set()
    older = set()
    target = scope.target
    criteria = {c.id for c in scope.criteria}
    for item in evidence:
        if (item.target.project, item.target.task) != (target.project, target.task):
            continue
        if item.id not in scope.allowed:
            continue
        if item.target.revision != target.revision:
            older.add(item.id)
            continue
        if item.id in seen:
            raise ValueError("Ambiguous evidence at the reviewed revision")
        seen.add(item.id)
        if item.criterion is not None and item.criterion not in criteria:
            continue
        if (
            item.section not in SECTIONS
            or not item.text.strip()
            or not item.locator.strip()
        ):
            continue
        current[item.id] = item

    groups = {name: [] for name in SECTIONS}
    missing = []
    for key in scope.allowed:
        if key in current:
            item = current[key]
            groups[item.section].append(item)
        else:
            missing.append(key)
    sections = tuple(
        Section(name, tuple(rows), None if rows else "Unknown: no scoped evidence")
        for name, rows in groups.items()
    )
    return Draft(
        scope, sections, tuple(missing), tuple(k for k in missing if k in older)
    )
