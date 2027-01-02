"""Review attributed worker returns and apply explicitly confirmed execution proposals."""

import hashlib
import json
from contextlib import closing
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from execution_state import append_event
from handoff_core.models import Evidence, Scope, Target
from handoff_core.returns import Change, Receipt, ReturnReport, preview_returns
from handoff_core.returns import Field as ReviewField
from handoff_delivery import previous
from handoff_preview import review_inputs
from scope import exists

BASE = "/{project}/tasks/{task}/handoff/returns"
FIELDS = {name: ReviewField("execution", name) for name in ("next_step", "blocker")}
Proposal = Annotated[str, Field(pattern=r"\S", max_length=2000)]


class ReturnInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    packet: UUID
    confirmed: StrictBool
    worker: Annotated[str, Field(pattern=r"\S", max_length=200)]
    report: Annotated[str, Field(pattern=r"\S", max_length=24000)]
    next_step: Proposal | None = None
    blocker: Proposal | None = None
    evidence: list[Annotated[str, Field(pattern=r"^(link|check)-[0-9]+$")]] = Field(
        default_factory=list, max_length=50
    )


class DecisionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    field: Literal["next_step", "blocker"]
    decision: Literal["approve", "reject", "postpone"]
    confirmed: StrictBool
    reason: Proposal
    stamp: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class ApplicationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: UUID
    stamp: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    confirmed: StrictBool


def decision_history(db, project, task):
    history = {}
    if exists(db, "handoff_return_decisions"):
        for row in db.execute(
            """SELECT d.id,d.submission,d.field,d.decision,d.reason,d.revision,d.recorded
               FROM handoff_return_decisions d JOIN handoff_returns r ON r.id=d.submission
               WHERE r.project=? AND r.task=? ORDER BY d.seq""",
            (str(project), task),
        ):
            history.setdefault((row["submission"], row["field"]), []).append(dict(row))
    return history


def packet_refs(packet, available):
    for choice, node, revision in json.loads(packet["evidence"]):
        ref = available.get(choice)
        current = bool(ref and ref[0] == node and ref[1]["rev"] == revision)
        yield choice, node, revision, current


def task_revision(task_revision, execution_revision):
    return f"{task_revision}:{execution_revision}"


def compare(db, project, task, item, available):
    entry = item["current"]
    current = {field: entry[key] or None for key, field in FIELDS.items()}
    target = Target(
        str(project), task, task_revision(item["task"]["rev"], entry["revision"])
    )
    packets = []
    evidence = {}
    if exists(db, "handoff_snapshots"):
        for packet in db.execute(
            "SELECT * FROM handoff_snapshots WHERE project=? AND task=? ORDER BY version DESC",
            (str(project), task),
        ):
            refs = []
            for choice, node, revision, eligible in packet_refs(packet, available):
                key = f"{packet['id']}/{choice}"
                evidence[key] = (
                    Evidence(
                        target,
                        key,
                        "Current state",
                        available[choice][1]["text"],
                        f"{node} · Revision {revision}",
                    )
                    if eligible
                    else None
                )
                refs.append(
                    {
                        "id": choice,
                        "locator": evidence[key].locator if eligible else None,
                    }
                )
            packets.append(
                {
                    "id": packet["id"],
                    "version": packet["version"],
                    "recipient": packet["recipient"],
                    "evidence": refs,
                }
            )

    reports, core_reports = [], []
    if exists(db, "handoff_returns"):
        for row in db.execute(
            "SELECT * FROM handoff_returns WHERE project=? AND task=? ORDER BY seq DESC",
            (str(project), task),
        ):
            saved = json.loads(row["payload"])
            base = Target(str(project), task, row["base"])
            fields = json.loads(row["before"])
            citations = tuple(f"{saved['packet']}/{c}" for c in saved["evidence"])
            core_reports.append(
                ReturnReport(
                    submission=row["id"],
                    worker=saved["worker"].strip(),
                    base=base,
                    changes=tuple(
                        Change(field, fields[key], saved[key], citations)
                        for key, field in FIELDS.items()
                        if saved[key] is not None
                    ),
                )
            )
            reports.append(
                {
                    "id": row["id"],
                    "packet": saved["packet"],
                    "base": row["base"],
                    "worker": saved["worker"],
                    "report": saved["report"],
                    "received_at": row["received_at"],
                    "stale": base != target,
                    "missing": [
                        c
                        for c, k in zip(saved["evidence"], citations, strict=True)
                        if evidence[k] is None
                    ],
                }
            )

    decisions = decision_history(db, project, task)
    receipts = [
        Receipt(report, change.field, history[-1]["decision"])
        for report in core_reports
        for change in report.changes
        if (history := decisions.get((report.submission, change.field.key)))
        and history[-1]["decision"] != "postpone"
    ]
    review = preview_returns(
        Scope(target, tuple(evidence)),
        current,
        core_reports,
        (ref for ref in evidence.values() if ref is not None),
        receipts=receipts,
    )
    approved_fields = {
        event["field"]
        for history in decisions.values()
        for event in history
        if event["revision"] == target.revision and event["decision"] == "approve"
    }
    applications = {
        event["handoff_application"]["decision"]: event["handoff_application"]
        for event in [*item["history"], entry]
        if "handoff_application" in event
    }
    open_proposals = {}
    for row in review.execution:
        if not row.blockers:
            open_proposals.setdefault(row.change.field, set()).add(row.change.proposed)

    differences = []
    for row in review.execution:
        field = row.change.field.key
        history = decisions.get((row.report.submission, field), [])
        approval_blockers = []
        if row.competing:
            approval_blockers.append("unresolved_conflict")
        if field in approved_fields and row.previous is None:
            approval_blockers.append("approval_exists")
        application = None
        application_blockers = []
        if row.previous == "approve":
            receipt = history[-1]
            application = applications.get(receipt["id"])
            if application is None:
                application_blockers = [b for b in row.blockers if b != "finalized"]
                if "stale_base" not in application_blockers and (
                    receipt["revision"] != target.revision
                    or "task_changed" in item["gaps"]
                ):
                    application_blockers.append("stale_base")
                if open_proposals.get(row.change.field, set()) - {row.change.proposed}:
                    application_blockers.append("unresolved_conflict")
                if entry["action"] in ("verify", "accept"):
                    application_blockers.append("outcome_reviewed")
        difference = {
            "report": row.report.submission,
            "field": field,
            "before": row.change.before,
            "current": row.current,
            "proposed": row.change.proposed,
            "blockers": row.blockers,
            "competing": row.competing,
            "matching": row.matching,
            "approval_blockers": approval_blockers,
            "decision_history": history,
            "finalized": row.previous is not None,
            "application": application,
            "application_blockers": application_blockers,
        }
        stamp = hashlib.sha256(
            json.dumps(
                [str(project), task, target.revision, row.missing, difference],
                sort_keys=True,
            ).encode()
        ).hexdigest()
        differences.append(dict(difference, stamp=stamp))
    return {
        "revision": target.revision,
        "packets": packets,
        "reports": reports,
        "differences": differences,
    }


def router(connect):
    api = APIRouter(prefix="/api/dashboard")

    @api.get(BASE)
    def preview(project: UUID, task: str):
        with closing(connect()) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            _, item, _, available, _, _ = review_inputs(
                db, project, task, allow_changed_task=True
            )
            return compare(db, project, task, item, available)

    @api.post(BASE)
    def receive(project: UUID, task: str, item: ReturnInput):
        if not item.confirmed:
            raise HTTPException(422, "confirmation_required")
        payload = item.model_dump_json()
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if exists(db, "handoff_returns"):
                saved = db.execute(
                    "SELECT * FROM handoff_returns WHERE id=?", (str(item.id),)
                ).fetchone()
                if saved:
                    if (saved["project"], saved["task"], saved["payload"]) != (
                        str(project),
                        task,
                        payload,
                    ):
                        raise HTTPException(409, "return_conflict")
                    return {"id": saved["id"], "received_at": saved["received_at"]}
            packet = previous(db, project, task, item.packet)
            if packet is None:
                raise HTTPException(404, "snapshot_missing")
            review_inputs(db, project, task, allow_changed_task=True)
            permitted = {ref[0] for ref in json.loads(packet["evidence"])}
            if (
                len(set(item.evidence)) != len(item.evidence)
                or not set(item.evidence) <= permitted
            ):
                raise HTTPException(422, "invalid_evidence")
            base = db.execute(
                "SELECT state FROM execution_events WHERE project=? AND task=? AND revision=?",
                (str(project), task, packet["execution_revision"]),
            ).fetchone()
            if base is None:
                raise HTTPException(409, "base_unavailable")
            historical = json.loads(base["state"])
            before = {key: historical[key] or None for key in FIELDS}
            received = datetime.now(UTC).isoformat()
            db.execute("""CREATE TABLE IF NOT EXISTS handoff_returns(
                seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, project TEXT NOT NULL,
                task TEXT NOT NULL, packet TEXT NOT NULL REFERENCES handoff_snapshots(id),
                base TEXT NOT NULL, before TEXT NOT NULL, received_at TEXT NOT NULL,
                payload TEXT NOT NULL)""")
            db.execute(
                """INSERT INTO handoff_returns(id,project,task,packet,base,before,received_at,payload)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (
                    str(item.id),
                    str(project),
                    task,
                    str(item.packet),
                    task_revision(
                        packet["task_revision"], packet["execution_revision"]
                    ),
                    json.dumps(before),
                    received,
                    payload,
                ),
            )
            return {"id": str(item.id), "received_at": received}

    @api.post(BASE + "/{submission}/decisions")
    def decide(project: UUID, task: str, submission: UUID, item: DecisionInput):
        if not item.confirmed:
            raise HTTPException(422, "confirmation_required")
        payload = item.model_dump_json()
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if exists(db, "handoff_return_decisions"):
                saved_decision = db.execute(
                    "SELECT * FROM handoff_return_decisions WHERE id=?",
                    (str(item.id),),
                ).fetchone()
                if saved_decision:
                    if (
                        saved_decision["project"],
                        saved_decision["task"],
                        saved_decision["submission"],
                        saved_decision["payload"],
                    ) != (
                        str(project),
                        task,
                        str(submission),
                        payload,
                    ):
                        raise HTTPException(409, "decision_conflict")
                    return {
                        "id": saved_decision["id"],
                        "recorded": saved_decision["recorded"],
                    }
            _, current, _, available, _, _ = review_inputs(
                db, project, task, allow_changed_task=True
            )
            review = compare(db, project, task, current, available)
            row = next(
                (
                    r
                    for r in review["differences"]
                    if r["report"] == str(submission) and r["field"] == item.field
                ),
                None,
            )
            if row is None:
                raise HTTPException(404, "proposal_missing")
            if row["stamp"] != item.stamp or row["finalized"]:
                raise HTTPException(409, "review_again")
            if item.decision == "approve" and (
                row["blockers"] or row["approval_blockers"]
            ):
                raise HTTPException(409, "approval_blocked")
            recorded = datetime.now(UTC).isoformat()
            db.execute("""CREATE TABLE IF NOT EXISTS handoff_return_decisions(
                seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, project TEXT NOT NULL,
                task TEXT NOT NULL, submission TEXT NOT NULL REFERENCES handoff_returns(id),
                field TEXT NOT NULL, decision TEXT NOT NULL, reason TEXT NOT NULL,
                revision TEXT NOT NULL, recorded TEXT NOT NULL, payload TEXT NOT NULL)""")
            db.execute(
                """INSERT INTO handoff_return_decisions(
                    id,project,task,submission,field,decision,reason,revision,recorded,payload)
                    VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    str(item.id),
                    str(project),
                    task,
                    str(submission),
                    item.field,
                    item.decision,
                    item.reason,
                    review["revision"],
                    recorded,
                    payload,
                ),
            )
            return {"id": str(item.id), "recorded": recorded}

    @api.post(BASE + "/{submission}/application")
    def apply(project: UUID, task: str, submission: UUID, item: ApplicationInput):
        if not item.confirmed:
            raise HTTPException(422, "confirmation_required")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            state, current, _, available, _, _ = review_inputs(
                db, project, task, allow_changed_task=True
            )
            review = compare(db, project, task, current, available)
            row = next(
                (
                    r
                    for r in review["differences"]
                    if r["report"] == str(submission)
                    and r["decision_history"]
                    and r["decision_history"][-1]["id"] == str(item.decision)
                ),
                None,
            )
            if row is None:
                raise HTTPException(404, "decision_missing")
            if row["application"]:
                return row["application"]
            if row["decision_history"][-1]["decision"] != "approve":
                raise HTTPException(409, "approval_required")
            if row["stamp"] != item.stamp or row["application_blockers"]:
                raise HTTPException(409, "application_blocked")

            now = datetime.now(UTC).isoformat()
            application = {
                "decision": str(item.decision),
                "report": str(submission),
                "field": row["field"],
                "revision": state["revision"] + 1,
                "recorded": now,
            }
            entry = {
                **current["current"],
                row["field"]: row["proposed"],
                "revision": application["revision"],
                "previous": state["revision"],
                "date": now,
                "actor": "local_owner",
                "handoff_application": application,
            }
            if "checks" in entry:
                entry["checks"] = [
                    {key: check[key] for key in ("result", "evidence", "revision")}
                    for check in entry["checks"]
                ]
            append_event(
                db,
                state["project"],
                entry,
                f"handoff:{item.decision}",
                hashlib.sha256(item.model_dump_json().encode()).hexdigest(),
            )
            return application

    return api
