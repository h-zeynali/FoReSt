"""Local project identities and their approved name history."""

import unicodedata
from contextlib import closing
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    approved: StrictBool
    name: str = Field(min_length=1, max_length=120)
    project_id: UUID | None = None
    previous: int = Field(default=0, strict=True, ge=0)


def name_key(name):
    spaced = " ".join(name.split())
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", spaced).casefold())


def history(db):
    if not db.execute(
        "SELECT 1 FROM sqlite_master WHERE name='project_events'"
    ).fetchone():
        return []
    return [
        dict(row)
        for row in db.execute(
            "SELECT seq,project_id,name,recorded FROM project_events ORDER BY seq DESC"
        )
    ]


def require_current(db, project_id, revision, name):
    current = (
        db.execute("SELECT 1 FROM sqlite_master WHERE name='project_events'").fetchone()
        and db.execute(
            "SELECT seq,name FROM project_events WHERE project_id=? ORDER BY seq DESC LIMIT 1",
            (str(project_id),),
        ).fetchone()
    )
    if not current or revision != current["seq"] or name != current["name"]:
        raise HTTPException(409, "stale_project")


def router(connect):
    api = APIRouter(prefix="/api/projects")

    @api.get("")
    def read():
        with closing(connect()) as db:
            return history(db)

    @api.post("")
    def save(item: Change):
        if not item.approved:
            raise HTTPException(422, "approval_required")
        key = name_key(item.name)
        if not any(unicodedata.category(c)[0] not in "CZ" for c in key) or any(
            unicodedata.category(c) == "Cc" for c in item.name
        ):
            raise HTTPException(422, "invalid_name")
        if bool(item.project_id) != bool(item.previous):
            raise HTTPException(422, "invalid_revision")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS project_events(
                seq INTEGER PRIMARY KEY, project_id TEXT NOT NULL, name TEXT NOT NULL,
                recorded TEXT NOT NULL, approval TEXT UNIQUE NOT NULL, payload TEXT NOT NULL)""")
            approval, payload = str(item.id), item.model_dump_json()
            saved = db.execute(
                "SELECT payload, project_id FROM project_events WHERE approval=?",
                (approval,),
            ).fetchone()
            if saved:
                if saved["payload"] != payload:
                    raise HTTPException(409, "approval_conflict")
                project = saved["project_id"]
            else:
                project = str(item.project_id or uuid4())
                # Check all current names under the same writer lock as the append.
                # Historical spellings remain evidence, never automatic aliases.
                latest = {r["project_id"]: r for r in reversed(history(db))}
                if item.project_id:
                    old = latest.get(project)
                    if not old or old["seq"] != item.previous:
                        raise HTTPException(409, "stale_project")
                    if old["name"] == item.name:
                        raise HTTPException(422, "unchanged")
                if any(
                    k != project and name_key(r["name"]) == key
                    for k, r in latest.items()
                ):
                    raise HTTPException(409, "duplicate_name")
                db.execute(
                    "INSERT INTO project_events(project_id,name,recorded,approval,payload) VALUES(?,?,?,?,?)",
                    (
                        project,
                        item.name,
                        datetime.now(UTC).isoformat(),
                        approval,
                        payload,
                    ),
                )
            return {"project_id": project, "events": history(db)}

    return api
