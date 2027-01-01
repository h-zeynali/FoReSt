"""Local task revisions. A create or link event also records a capture edge."""

from contextlib import closing
from datetime import UTC, date, datetime
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    TypeAdapter,
    field_validator,
)

from projects import require_current


class Fields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(max_length=300)
    project: str = Field(default="", max_length=120)
    project_id: UUID | None = None
    project_revision: int | None = Field(default=None, strict=True, ge=1)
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


def project_columns(db):
    return any(
        r["name"] == "project_id" for r in db.execute("PRAGMA table_info(task_events)")
    )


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
                # Pre-registry payloads omitted the optional project identity.
                if TypeAdapter(Create | Edit | Link).validate_json(saved[0]) != item:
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
                        project_id=current["project_id"]
                        if project_columns(db)
                        else None,
                        project_revision=current["project_revision"]
                        if project_columns(db)
                        else None,
                        status=current["status"],
                        commitment=bool(current["commitment"]),
                        due=current["due"],
                    )
                else:
                    fields = item.fields
                    if (
                        project_columns(db)
                        and current["project_id"]
                        and "project_id" not in fields.model_fields_set
                    ):
                        raise HTTPException(409, "project_choice_required")
                batch = [(task, fields)]
            now = datetime.now(UTC).isoformat()
            db.execute("INSERT INTO task_approvals VALUES(?,?)", (key, payload))
            linked = project_columns(db)
            for task, f in batch:
                if bool(f.project_id) != bool(f.project_revision):
                    raise HTTPException(422, "incomplete_project")
                if f.project_id and not isinstance(item, Link):
                    require_current(db, f.project_id, f.project_revision, f.project)
                    if not linked:
                        db.execute("ALTER TABLE task_events ADD COLUMN project_id TEXT")
                        db.execute(
                            "ALTER TABLE task_events ADD COLUMN project_revision INTEGER REFERENCES project_events(seq)"
                        )
                        linked = True
                values = (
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
                columns = "task,approval,recorded,action,capture,title,project,status,commitment,due"
                if linked:
                    columns += ",project_id,project_revision"
                    values += (
                        str(f.project_id) if f.project_id else None,
                        f.project_revision,
                    )
                marks = ",".join("?" for _ in values)
                db.execute(
                    f"INSERT INTO task_events({columns}) VALUES({marks})", values
                )
            return history(db)

    return api
