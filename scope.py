"""Project-local activity identity. Existing activity keys and frozen content never change."""

from contextlib import closing
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, StrictBool

from projects import require_current

Project = Annotated[UUID | None, Header(alias="X-Forest-Project")]


def exists(db, table):
    return db.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone()


class Scope:
    def __init__(self, db, project):
        self.db = db
        self.project = str(project) if project else None
        if project and not (
            exists(db, "project_events")
            and db.execute(
                "SELECT 1 FROM project_events WHERE project_id=?", (self.project,)
            ).fetchone()
        ):
            raise HTTPException(404, "missing_project")
        self.bindings = (
            {
                r["activity"]: (r["project"], r["name"])
                for r in db.execute("SELECT * FROM activity_scope")
            }
            if exists(db, "activity_scope")
            else {}
        )

    def includes(self, key):
        return self.bindings.get(key, (None, key))[0] == self.project

    def display(self, key):
        return self.bindings.get(key, (None, key))[1]

    def key(self, name, create=False):
        if not self.project:
            if name in self.bindings:
                raise HTTPException(409, "activity_mapped")
            return name
        for key, pair in self.bindings.items():
            if pair == (self.project, name):
                return key
        if not create:
            return None
        # Longer than any valid 120-character legacy name, even for direct API callers.
        key = str(uuid4()).rjust(121, "@")
        self.bind(key, name)
        return key

    def bind(self, key, name):
        self.db.execute("""CREATE TABLE IF NOT EXISTS activity_scope(
            activity TEXT PRIMARY KEY, project TEXT NOT NULL, name TEXT NOT NULL,
            recorded TEXT NOT NULL, UNIQUE(project,name))""")
        self.db.execute(
            "INSERT INTO activity_scope VALUES(?,?,?,?)",
            (key, self.project, name, datetime.now(UTC).isoformat()),
        )
        self.bindings[key] = (self.project, name)

    def activities(self, rows):
        return [
            dict(r, activity=self.display(r["activity"]))
            for r in rows
            if self.includes(r["activity"])
        ]

    def packs(self):
        if not exists(self.db, "context_packs"):
            return set()
        return {
            r["id"]
            for r in self.db.execute("SELECT id,activity FROM context_packs")
            if self.includes(r["activity"])
        }


class Mapping(BaseModel):
    project_id: UUID
    project_revision: int
    project: str
    activity: str
    counts: dict[str, int]
    approved: StrictBool


def inventory(db):
    scope = Scope(db, None)
    rows = {}
    queries = {
        "revisions": (
            "knowledge_revisions",
            "SELECT activity FROM knowledge_revisions",
        ),
        "packs": ("context_packs", "SELECT activity FROM context_packs"),
        "sessions": ("activity_log", "SELECT activity FROM activity_log"),
        "decisions": (
            "focus_log",
            "SELECT json_extract(detail,'$.activity') AS activity FROM focus_log",
        ),
        "requests": (
            "ai_requests",
            "SELECT activity FROM ai_requests JOIN context_packs ON pack=context_packs.id",
        ),
        "responses": (
            "ai_responses",
            "SELECT activity FROM ai_responses r JOIN ai_requests a ON a.id=r.request_id JOIN context_packs c ON a.pack=c.id",
        ),
        "reviews": (
            "ai_proposals",
            "SELECT activity FROM ai_proposals p JOIN ai_responses r ON r.id=p.response_id JOIN ai_requests a ON a.id=r.request_id JOIN context_packs c ON a.pack=c.id",
        ),
    }
    for kind, (table, sql) in queries.items():
        if exists(db, table):
            for row in db.execute(sql):
                name = row["activity"]
                if scope.includes(name):
                    counts = rows.setdefault(name, {})
                    counts[kind] = counts.get(kind, 0) + 1
    return rows


def router(connect):
    api = APIRouter(prefix="/api/activity-scope")

    @api.get("/active")
    def focused():
        with closing(connect()) as db:
            db.execute("BEGIN")
            active = None
            if exists(db, "activity_log"):
                last = db.execute(
                    "SELECT activity,action FROM activity_log ORDER BY seq DESC LIMIT 1"
                ).fetchone()
                if last and last["action"] != "pause":
                    active = Scope(db, None).bindings.get(last["activity"], ("",))[0]
            return {"active": active}

    @api.get("")
    def candidates():
        with closing(connect()) as db:
            db.execute("BEGIN")
            return {"activities": inventory(db)}

    @api.post("")
    def assign(item: Mapping):
        if not item.approved:
            raise HTTPException(422, "approval_required")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            require_current(db, item.project_id, item.project_revision, item.project)
            scope = Scope(db, item.project_id)
            if (
                scope.includes(item.activity)
                and scope.display(item.activity) == item.activity
            ):
                return {"mapped": True}
            if inventory(db).get(item.activity) != item.counts or scope.key(
                item.activity
            ):
                raise HTTPException(409, "review_again")
            if exists(db, "activity_log"):
                last = db.execute(
                    "SELECT activity,action FROM activity_log ORDER BY seq DESC LIMIT 1"
                ).fetchone()
                if (
                    last
                    and last["activity"] == item.activity
                    and last["action"] != "pause"
                ):
                    raise HTTPException(409, "pause_first")
            scope.bind(item.activity, item.activity)
            return {"mapped": True}

    return api
