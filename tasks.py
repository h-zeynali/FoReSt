"""Local task revisions. A create or link event also records a capture edge."""

from contextlib import closing
from datetime import UTC, date, datetime
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator


class Fields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(max_length=300)
    project: str = Field(default="", max_length=120)
    status: Literal["open", "doing", "blocked", "done"] = "open"
    commitment: StrictBool = False
    due: date | None = None

    @field_validator("title")
    @classmethod
    def title_required(cls, value):
        if not value.strip():
            raise ValueError("blank_title")
        return value

    @field_validator("due", mode="before")
    @classmethod
    def calendar_day(cls, value):
        if value is not None and (
            not isinstance(value, str)
            or len(value) != 10
            or date.fromisoformat(value).isoformat() != value
        ):
            raise ValueError("calendar_day_required")
        return value


class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    approved: StrictBool


class Create(Approval):
    action: Literal["create"]
    capture: UUID
    tasks: list[Fields] = Field(min_length=1, max_length=50)


class Edit(Approval):
    action: Literal["edit"]
    task: UUID
    previous: int = Field(strict=True, ge=1)
    fields: Fields


class Link(Approval):
    action: Literal["link"]
    task: UUID
    previous: int = Field(strict=True, ge=1)
    capture: UUID


def history(db):
    return [
        dict(row, commitment=bool(row["commitment"]))
        for row in db.execute("SELECT * FROM task_events ORDER BY seq DESC")
    ]


def router(connect):
    api = APIRouter(prefix="/api/tasks")

    @api.get("")
    def read():
        with closing(connect()) as db:
            if not db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='task_events'"
            ).fetchone():
                return []
            return history(db)

    @api.post("")
    def write(item: Create | Edit | Link):
        if not item.approved:
            raise HTTPException(422, "approval_required")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "CREATE TABLE IF NOT EXISTS task_approvals(id TEXT PRIMARY KEY,payload TEXT NOT NULL)"
            )
            db.execute("""CREATE TABLE IF NOT EXISTS task_events(
                seq INTEGER PRIMARY KEY, task TEXT NOT NULL, approval TEXT NOT NULL REFERENCES task_approvals(id),
                recorded TEXT NOT NULL, action TEXT NOT NULL, capture TEXT REFERENCES captures(id),
                title TEXT NOT NULL, project TEXT NOT NULL, status TEXT NOT NULL,
                commitment INTEGER NOT NULL, due TEXT, UNIQUE(task,capture))""")
            key = str(item.id)
            payload = item.model_dump_json()
            saved = db.execute(
                "SELECT payload FROM task_approvals WHERE id=?", (key,)
            ).fetchone()
            if saved:
                if saved[0] != payload:
                    raise HTTPException(409, "approval_conflict")
                return history(db)
            capture = None if isinstance(item, Edit) else str(item.capture)
            if (
                capture
                and not db.execute(
                    "SELECT 1 FROM captures WHERE id=?", (capture,)
                ).fetchone()
            ):
                raise HTTPException(404, "missing_capture")
            if isinstance(item, Create):
                batch = [(str(uuid4()), fields) for fields in item.tasks]
            else:
                task = str(item.task)
                current = db.execute(
                    "SELECT * FROM task_events WHERE task=? ORDER BY seq DESC LIMIT 1",
                    (task,),
                ).fetchone()
                if not current or current["seq"] != item.previous:
                    raise HTTPException(409, "review_again")
                if isinstance(item, Link):
                    if db.execute(
                        "SELECT 1 FROM task_events WHERE task=? AND capture=?",
                        (task, capture),
                    ).fetchone():
                        raise HTTPException(409, "already_linked")
                    fields = Fields(
                        title=current["title"],
                        project=current["project"],
                        status=current["status"],
                        commitment=bool(current["commitment"]),
                        due=current["due"],
                    )
                else:
                    fields = item.fields
                batch = [(task, fields)]
            now = datetime.now(UTC).isoformat()
            db.execute("INSERT INTO task_approvals VALUES(?,?)", (key, payload))
            db.executemany(
                """INSERT INTO task_events(task,approval,recorded,action,capture,title,project,status,commitment,due)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                [
                    (
                        task,
                        key,
                        now,
                        item.action,
                        capture,
                        f.title,
                        f.project,
                        f.status,
                        f.commitment,
                        f.due.isoformat() if f.due else None,
                    )
                    for task, f in batch
                ],
            )
            return history(db)

    return api
