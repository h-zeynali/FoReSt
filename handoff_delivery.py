"""Explicit approval and manual retrieval of an immutable local handoff."""

import json
from contextlib import closing
from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import Field, StrictBool

from handoff_preview import Selection, review_inputs, reviewed
from scope import exists


class Approval(Selection):
    id: UUID
    approved: StrictBool
    review: str = Field(pattern=r"^[a-f0-9]{64}$")


META = "id, version, approved_at, recipient, task_revision, execution_revision"
BASE = "/{project}/tasks/{task}/handoff/snapshots"


def previous(db, project, task, packet):
    if exists(db, "handoff_snapshots"):
        return db.execute(
            "SELECT * FROM handoff_snapshots WHERE project=? AND task=? AND id=?",
            (str(project), task, str(packet)),
        ).fetchone()
    return None


def metadata(row):
    return {key: row[key] for key in META.split(", ")}


def router(connect):
    api = APIRouter(prefix="/api/dashboard")

    @api.get(BASE)
    def history(project: UUID, task: str):
        with closing(connect()) as db:
            if not exists(db, "handoff_snapshots"):
                return []
            return [
                dict(row)
                for row in db.execute(
                    f"SELECT {META} FROM handoff_snapshots WHERE project=? AND task=? ORDER BY version DESC",
                    (str(project), task),
                )
            ]

    @api.post(BASE)
    def approve(project: UUID, task: str, item: Approval):
        if not item.approved:
            raise HTTPException(422, "approval_required")
        payload = item.model_dump_json()
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            saved = previous(db, project, task, item.id)
            if saved:
                if saved["payload"] != payload:
                    raise HTTPException(409, "approval_conflict")
                return metadata(saved)
            if (
                exists(db, "handoff_snapshots")
                and db.execute(
                    "SELECT 1 FROM handoff_snapshots WHERE id=?", (str(item.id),)
                ).fetchone()
            ):
                raise HTTPException(409, "approval_conflict")
            current = review_inputs(db, project, task)
            draft, selected = reviewed(current, item)
            if draft["review"] != item.review:
                raise HTTPException(409, "review_again")
            _, record, _, available, _, _ = current
            entry = record["current"]
            refs = [
                (key, available[key][0], available[key][1]["rev"]) for key in selected
            ]
            db.execute("""CREATE TABLE IF NOT EXISTS handoff_snapshots(
                id TEXT PRIMARY KEY, project TEXT NOT NULL, task TEXT NOT NULL,
                version INTEGER NOT NULL, approved_at TEXT NOT NULL, recipient TEXT NOT NULL,
                task_revision INTEGER NOT NULL, execution_revision INTEGER NOT NULL,
                assignment INTEGER NOT NULL, evidence TEXT NOT NULL, text TEXT NOT NULL,
                payload TEXT NOT NULL, UNIQUE(project,task,version))""")
            version = db.execute(
                "SELECT COALESCE(MAX(version),0)+1 FROM handoff_snapshots WHERE project=? AND task=?",
                (str(project), task),
            ).fetchone()[0]
            db.execute(
                """INSERT INTO handoff_snapshots(
                    id,project,task,version,approved_at,recipient,task_revision,
                    execution_revision,assignment,evidence,text,payload)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    str(item.id),
                    str(project),
                    task,
                    version,
                    datetime.now(UTC).isoformat(),
                    entry["worker"],
                    record["task"]["rev"],
                    entry["revision"],
                    entry["assignment"],
                    json.dumps(refs),
                    draft["text"],
                    payload,
                ),
            )
            return metadata(previous(db, project, task, item.id))

    @api.get(BASE + "/{packet}")
    def read_packet(project: UUID, task: str, packet: UUID):
        with closing(connect()) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            row = previous(db, project, task, packet)
            if row is None:
                raise HTTPException(404, "snapshot_missing")
            _, record, _, available, _, _ = review_inputs(db, project, task)
            current = record["current"]
            if (
                current["assignment"] != row["assignment"]
                or record["task"]["rev"] != row["task_revision"]
            ):
                raise HTTPException(409, "assignment_changed")
            for key, reference, revision in json.loads(row["evidence"]):
                ref = available.get(key)
                if not ref or ref[0] != reference or ref[1]["rev"] != revision:
                    raise HTTPException(409, "evidence_unavailable")
            return {
                **metadata(row),
                "text": row["text"],
                "earlier": current["revision"] != row["execution_revision"],
            }

    return api
