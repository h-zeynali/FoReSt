"""Compare attributed claims with supplied check results, without applying them."""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from .handoff import prepare_handoff
from .models import Criterion, Evidence, Scope, Target, require_id, unique_ids

Status = Literal["verified", "unmet", "conflicting", "unknown", "inapplicable"]


@dataclass(frozen=True)
class Finding:
    target: Target
    criterion: str
    worker: str
    claim: Status
    citations: tuple[str, ...]

    def __post_init__(self):
        require_id(self.worker)
        unique_ids(self.citations)


@dataclass(frozen=True)
class Review:
    target: Target
    criterion: Criterion
    status: Status
    findings: tuple[Finding, ...]
    evidence: tuple[Evidence, ...]
    missing: tuple[str, ...]
    stale: tuple[str, ...]
    stale_report: bool
    next_check: str


def _evaluate(criterion, records, findings, missing):
    if not criterion.expected.strip():
        return "unknown", "Obtain the applicable agreement for this revision."
    results = {r.result for r in records}
    claims = {f.claim for f in findings if f.citations}
    if "dispute" in results or len(results) > 1:
        return "conflicting", "Resolve contradictory results or agreements."
    if len(claims - {"unknown"}) > 1:
        return (
            "conflicting",
            "Compare the workers' interpretations of the same criterion.",
        )
    if results == {"fail"}:
        return "unmet", "Correct the observed failure and repeat the check."
    if not criterion.required:
        return "unknown", "Specify the evidence required for this criterion."
    if missing:
        return "unknown", "Obtain the missing checks at the reviewed revision."
    if not claims:
        return "unknown", "Request a current finding citing the required evidence."
    expected = "inapplicable" if results == {"exemption"} else "verified"
    if claims - {expected, "unknown"}:
        return "conflicting", "Resolve the discrepancy between findings and records."
    cited = {k for f in findings if f.claim == expected for k in f.citations}
    if not set(criterion.required).issubset(cited):
        return "unknown", "Review the uncited evidence and confirm the finding."
    if expected == "inapplicable":
        return expected, "Review the recorded exemption rationale."
    return expected, "Review next-step readiness separately."


def reconcile_findings(
    scope: Scope, evidence: Iterable[Evidence], findings: Iterable[Finding]
) -> tuple[Review, ...]:
    """One advisory result per supplied criterion, in the agreed order."""
    draft = prepare_handoff(scope, evidence)
    target = scope.target
    reports = [
        f
        for f in findings
        if (f.target.project, f.target.task) == (target.project, target.task)
    ]
    reviews = []
    for c in scope.criteria:
        checks = tuple(
            e
            for section in draft.sections
            for e in section.records
            if e.criterion == c.id
            and (
                e.result in {"pass", "fail", "dispute"}
                or (e.result == "exemption" and e.section == "Relevant decisions")
            )
        )
        ids = {e.id for e in checks}
        missing = tuple(k for k in c.required if k not in ids)
        linked = [f for f in reports if f.criterion == c.id]
        current = tuple(
            f for f in linked if f.target == target and set(f.citations).issubset(ids)
        )
        status, action = _evaluate(c, checks, current, missing)
        reviews.append(
            Review(
                target,
                c,
                status,
                current,
                checks,
                missing,
                tuple(k for k in missing if k in draft.stale),
                any(f.target != target for f in linked),
                action,
            )
        )
    return tuple(reviews)
