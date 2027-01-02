"""Store attributed worker returns and compare them without applying changes."""

import json
from contextlib import closing
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from handoff_core.models import Evidence, Scope, Target
from handoff_core.returns import Change, ReturnReport, preview_returns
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

    review = preview_returns(
        Scope(target, tuple(evidence)),
        current,
        core_reports,
        (ref for ref in evidence.values() if ref is not None),
    )
    return {
        "revision": target.revision,
        "packets": packets,
        "reports": reports,
        "differences": [
            {
                "report": row.report.submission,
                "field": row.change.field.key,
                "before": row.change.before,
                "current": row.current,
                "proposed": row.change.proposed,
                "blockers": row.blockers,
                "competing": row.competing,
                "matching": row.matching,
            }
            for row in review.execution
        ],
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

    return api
