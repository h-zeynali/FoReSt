"""Read-only assessment over a selected P4 assignment and permitted P3 evidence."""

import hashlib
import json
from contextlib import closing
from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from execution_state import snapshot
from handoff_core.models import Criterion, Evidence, Scope, Target
from handoff_core.prompt import render_health_prompt
from handoff_core.reconciliation import Finding, Status, reconcile_findings
from linked_knowledge import read
from scope import Project

Identifier = Annotated[str, Field(min_length=1, max_length=150)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task: Identifier
    decisions: list[Identifier] = Field(default_factory=list, max_length=25)
    handoff_revision: str | None = Field(
        default=None, pattern=r"^p[0-9]+-[0-9a-f]{64}$"
    )


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    criterion: Identifier
    claim: Status
    severity: Literal["critical", "high", "medium", "low"]
    citations: list[Identifier] = Field(default_factory=list, max_length=8)
    actual: Annotated[str, Field(pattern=r"\S", max_length=2000)]
    correction: str = Field(default="", max_length=2000)


class Report(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project: Identifier
    task: Identifier
    revision: Identifier
    reviewer: Annotated[str, Field(pattern=r"\S", max_length=200)]
    findings: list[Claim] = Field(max_length=100)


class Comparison(Input):
    report: Report


def prepare(state, graph, item):
    task = state["tasks"].get(item.task)
    if not task or not task["current"]:
        raise HTTPException(409, "assignment_unavailable")
    if len(set(item.decisions)) != len(item.decisions):
        raise HTTPException(422, "duplicate_decision")

    entry = task["current"]
    digest = hashlib.sha256(
        json.dumps([state["stamp"], item.decisions], separators=(",", ":")).encode()
    ).hexdigest()
    revision = f"p{state['revision']}-{digest}"
    target = Target(state["project"], item.task, revision)
    evidence = [
        Evidence(
            target,
            "assignment",
            "Active task",
            json.dumps(
                {
                    k: entry[k]
                    for k in (
                        "owner",
                        "worker",
                        "scope",
                        "exclusions",
                        "deliverable",
                        "next_step",
                        "blocker",
                    )
                },
                ensure_ascii=False,
            ),
            f"{item.task} assignment #{entry['assignment']}",
        )
    ]
    criteria = []
    check_gaps = {}
    for i, expected in enumerate(entry["criteria"], 1):
        key = f"C{i}"
        handle = f"E{i}"
        criteria.append(Criterion(key, expected, (handle,), entry["owner"]))
        checks = entry.get("checks")
        if not checks:
            check_gaps[key] = "no_report"
            continue
        check = checks[i - 1]
        ref = check.get("reference")
        if "task_changed" in task["gaps"]:
            check_gaps[key] = "task_changed"
            continue
        if not ref or check["freshness"] != "current":
            check_gaps[key] = check["freshness"]
            continue
        result = "context"
        if check["result"] == "fail":
            result = "fail"
        elif check["result"] == "pass" and entry["action"] in ("verify", "accept"):
            result = "pass"
        if result == "context":
            check_gaps[key] = "unverified"
        evidence.append(
            Evidence(
                target,
                handle,
                "Expected output",
                json.dumps(
                    {
                        "statement": ref["text"],
                        "reference": ref["detail"],
                        "recorded": ref["date"],
                        "recorded_result": check["result"],
                        "review_action": entry["action"],
                    },
                    ensure_ascii=False,
                ),
                f"{check['evidence']} #{ref['rev']}"
                + (f" · {ref['origin']}" if ref.get("origin") else ""),
                key,
                result,
            )
        )

    for i, key in enumerate(item.decisions, 1):
        node = graph["nodes"].get(key)
        if (
            not node
            or node.get("archived")
            or node["versions"][-1]["kind"] != "decision"
        ):
            raise HTTPException(409, "decision_unavailable")
        version = node["versions"][-1]
        evidence.append(
            Evidence(
                target,
                f"D{i}",
                "Relevant decisions",
                json.dumps(
                    {
                        "decision": version["text"],
                        "reason": version["detail"],
                        "recorded": version["date"],
                    },
                    ensure_ascii=False,
                ),
                f"{key} #{version['rev']}",
            )
        )

    handoff = (
        "unknown"
        if not item.handoff_revision
        else "current"
        if item.handoff_revision == revision
        else "stale"
    )
    evidence.append(
        Evidence(
            target,
            "handoff",
            "Recent changes",
            handoff,
            "Supplied handoff revision comparison",
        )
    )
    scope = Scope(
        target,
        tuple(
            dict.fromkeys(
                [e.id for e in evidence] + [k for c in criteria for k in c.required]
            )
        ),
        tuple(criteria),
        as_of=entry["date"],
        next_step=entry["next_step"] or None,
    )
    return (
        scope,
        evidence,
        {
            "target": asdict(target),
            "as_of": entry["date"],
            "criteria": [asdict(c) for c in criteria],
            "evidence": [
                asdict(e) for e in evidence if e.id not in {"assignment", "handoff"}
            ],
            "handoff": handoff,
            "decisions_missing": not item.decisions,
            "gaps": task["gaps"],
            "check_gaps": check_gaps,
            "waiting": task["waiting"],
            "accepted": task["accepted"],
        },
    )


def compare(scope, evidence, report):
    if (report.project, report.task, report.revision) != (
        scope.target.project,
        scope.target.task,
        scope.target.revision,
    ):
        raise HTTPException(409, "report_target_changed")
    criteria = {c.id: c for c in scope.criteria}
    decisions = {e.id for e in evidence if e.section == "Relevant decisions"}
    findings = []
    for claim in report.findings:
        criterion = criteria.get(claim.criterion)
        if (
            not criterion
            or not set(claim.citations).issubset(decisions.union(criterion.required))
            or len(set(claim.citations)) != len(claim.citations)
        ):
            raise HTTPException(422, "invalid_citation_or_criterion")
        findings.append(
            Finding(
                scope.target,
                claim.criterion,
                report.reviewer.strip(),
                claim.claim,
                tuple(key for key in claim.citations if key not in decisions),
            )
        )
    results = []
    for review in reconcile_findings(scope, evidence, findings):
        claims = [
            c.model_dump()
            for c in report.findings
            if c.criterion == review.criterion.id
        ]
        status, next_check = review.status, review.next_check
        if any(
            c["claim"] == "conflicting" and decisions.intersection(c["citations"])
            for c in claims
        ):
            status, next_check = (
                "conflicting",
                "Review the cited decision against the applicable criterion.",
            )
        elif status == "unmet" and any(
            c["claim"] in ("verified", "inapplicable") for c in claims
        ):
            status, next_check = (
                "conflicting",
                "Resolve the claim against the recorded failure and repeat the check.",
            )
        results.append(
            {
                "criterion": asdict(review.criterion),
                "status": status,
                "next_check": next_check,
                "missing": review.missing,
                "claims": claims,
            }
        )
    return results


def router(connect):
    api = APIRouter(prefix="/api/readiness")

    def get_inputs(item, project):
        with closing(connect()) as db:
            db.execute("BEGIN")
            graph = read(db, project)
            return prepare(snapshot(db, project, graph=graph), graph, item)

    @api.get("")
    def options(project: Project = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            graph = read(db, project)
            state = snapshot(db, project, graph=graph)
            return {
                "tasks": {
                    k: t["task"]["text"]
                    for k, t in state["tasks"].items()
                    if t and t["current"]
                },
                "decisions": {
                    k: n["versions"][-1]["text"]
                    for k, n in graph["nodes"].items()
                    if n
                    and not n.get("archived")
                    and n["versions"][-1]["kind"] == "decision"
                },
            }

    @api.post("/preview")
    def preview(item: Input, project: Project = None):
        scope, evidence, review = get_inputs(item, project)
        sample = dict(
            review["target"],
            reviewer="Independent reviewer",
            findings=[
                {
                    "criterion": c.id,
                    "claim": "unknown",
                    "severity": "medium",
                    "citations": [],
                    "actual": "Enter the actual result or gap",
                    "correction": "Enter the next check",
                }
                for c in scope.criteria
            ],
        )
        prompt = (
            render_health_prompt(scope, evidence)
            + """
For reconciliation, provide a separate JSON object in this format.
Use listed criterion IDs. Cite the criterion's own supplied E reference, plus
any supplied D decisions that explain a contradiction. Keep the exact project,
task and revision. Allowed claims are verified, unmet,
conflicting, unknown and inapplicable. Use lowercase severity values.
"""
        )
        review.update(
            prompt=prompt + json.dumps(sample, ensure_ascii=False, indent=2),
            sample=sample,
        )
        return review

    @api.post("/compare")
    def reconcile(item: Comparison, project: Project = None):
        scope, evidence, review = get_inputs(item, project)
        results = compare(scope, evidence, item.report)
        ready = all(r["status"] in ("verified", "inapplicable") for r in results)
        review.update(
            results=results,
            reviewer=item.report.reviewer,
            ready=ready
            and not (
                review["gaps"] or review["waiting"] or review["handoff"] == "stale"
            ),
        )
        return review

    return api
