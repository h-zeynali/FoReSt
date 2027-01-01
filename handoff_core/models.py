"""Provisional value objects for already authorized, synthetic records."""

from dataclasses import dataclass
from typing import Literal


def require_id(value: str) -> None:
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("Expected one nonblank, unambiguous identifier")


def unique_ids(values: tuple[str, ...]) -> None:
    if not isinstance(values, tuple):
        raise TypeError("Supply identifiers as an ordered tuple")
    for value in values:
        require_id(value)
    if len(set(values)) != len(values):
        raise ValueError("Duplicate identifier")


@dataclass(frozen=True)
class Target:
    project: str
    task: str
    revision: str

    def __post_init__(self):
        for value in (self.project, self.task, self.revision):
            require_id(value)


@dataclass(frozen=True)
class Criterion:
    id: str
    expected: str
    required: tuple[str, ...]
    owner: str | None = None


@dataclass(frozen=True)
class Scope:
    target: Target
    allowed: tuple[str, ...]
    criteria: tuple[Criterion, ...] = ()
    goal: str | None = None
    as_of: str | None = None
    next_step: str | None = None

    def __post_init__(self):
        if not isinstance(self.target, Target) or not isinstance(self.criteria, tuple):
            raise TypeError("Supply one target and an ordered tuple of criteria")
        unique_ids(self.allowed)
        unique_ids(tuple(c.id for c in self.criteria))
        for c in self.criteria:
            unique_ids(c.required)
            if not set(c.required).issubset(self.allowed):
                raise ValueError("Required evidence outside the permitted scope")


@dataclass(frozen=True)
class Evidence:
    target: Target
    id: str
    section: str
    text: str
    locator: str
    # Explicit, independently supplied check metadata. Never parsed from prose.
    criterion: str | None = None
    result: Literal["context", "pass", "fail", "exemption", "dispute"] = "context"
