"""Append-only knowledge revisions and deterministic, activity-scoped packs."""

from contextlib import closing
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StrictBool

from scope import Project, Scope


class Approval(BaseModel):
    approved: StrictBool
    activity: str = Field(min_length=1, max_length=120)


class Revision(Approval):
    id: UUID
    source: UUID
    previous: int = Field(ge=0)
    kind: Literal[
        "observation", "fact", "decision", "event", "proposal", "question", "assumption"
    ]
    text: str = Field(min_length=1, max_length=50000)
    archived: StrictBool = False


class Build(Approval):
    revisions: list[int]
    previous: int = Field(ge=0)


# Additive extension: the existing capture database remains readable by PR-002.
def prepare(db, item):
    if (
        not item.approved
        or not item.activity.strip()
        or item.activity != item.activity.strip()
    ):
        raise HTTPException(422, "approval_and_activity_required")
    db.execute("BEGIN IMMEDIATE")
    db.execute("""CREATE TABLE IF NOT EXISTS knowledge_revisions(
        rev INTEGER PRIMARY KEY, id TEXT NOT NULL, activity TEXT NOT NULL,
        source TEXT NOT NULL REFERENCES captures(id), kind TEXT NOT NULL,
        text TEXT NOT NULL, archived INTEGER NOT NULL, approved_at TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS context_packs(
        id INTEGER PRIMARY KEY, activity TEXT NOT NULL, version INTEGER NOT NULL,
        created_at TEXT NOT NULL, UNIQUE(activity,version))""")
    db.execute("""CREATE TABLE IF NOT EXISTS pack_members(
        pack INTEGER REFERENCES context_packs(id), rev INTEGER REFERENCES knowledge_revisions(rev),
        PRIMARY KEY(pack,rev))""")


def latest(db, activity):
    return [
        r[0]
        for r in db.execute(
            """
        SELECT rev FROM knowledge_revisions WHERE rev IN (
            SELECT MAX(rev) FROM knowledge_revisions WHERE activity=? GROUP BY id
        ) AND archived=0 ORDER BY kind,id""",
            (activity,),
        )
    ]


def router(connect):
    api = APIRouter(prefix="/api/context")

    @api.get("")
    def read(project: Project = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            scope = Scope(db, project)
            if not db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='context_packs'"
            ).fetchone():
                return {"items": [], "packs": []}
            items = [
                dict(r)
                for r in db.execute("SELECT * FROM knowledge_revisions ORDER BY rev")
            ]
            packs = [
                dict(r, revisions=[])
                for r in db.execute("SELECT * FROM context_packs ORDER BY id")
            ]
            items = scope.activities(items)
            packs = scope.activities(packs)
            by_id = {p["id"]: p for p in packs}
            for member in db.execute("""SELECT pack,rev FROM pack_members JOIN knowledge_revisions USING(rev)
                                        ORDER BY pack,kind,id"""):
                if member["pack"] in by_id:
                    by_id[member["pack"]]["revisions"].append(member["rev"])
            return {"items": items, "packs": packs}

    @api.post("/items")
    def record(item: Revision, project: Project = None):
        if not item.text.strip():
            raise HTTPException(422, "empty")
        with closing(connect()) as db, db:
            prepare(db, item)
            item.activity = Scope(db, project).key(item.activity, True)
            if not db.execute(
                "SELECT 1 FROM captures WHERE id=?", (str(item.source),)
            ).fetchone():
                raise HTTPException(404, "source_missing")
            old = db.execute(
                "SELECT * FROM knowledge_revisions WHERE id=? ORDER BY rev DESC LIMIT 1",
                (str(item.id),),
            ).fetchone()
            if old:
                if (
                    old["rev"] != item.previous
                    or old["activity"] != item.activity
                    or old["source"] != str(item.source)
                    or old["archived"]
                ):
                    raise HTTPException(409, "stale_revision")
                if item.archived and (
                    item.text != old["text"] or item.kind != old["kind"]
                ):
                    raise HTTPException(409, "archive_only")
            elif item.previous or item.archived:
                raise HTTPException(409, "missing_revision")
            result = db.execute(
                """INSERT INTO knowledge_revisions(id,activity,source,kind,text,archived,approved_at)
                VALUES(?,?,?,?,?,?,?)""",
                (
                    str(item.id),
                    item.activity,
                    str(item.source),
                    item.kind,
                    item.text,
                    item.archived,
                    datetime.now(UTC).isoformat(),
                ),
            )
            return {"rev": result.lastrowid}

    @api.post("/packs")
    def build(item: Build, project: Project = None):
        with closing(connect()) as db, db:
            prepare(db, item)
            item.activity = Scope(db, project).key(item.activity, True)
            version = db.execute(
                "SELECT COALESCE(MAX(version),0) FROM context_packs WHERE activity=?",
                (item.activity,),
            ).fetchone()[0]
            if not version and not item.revisions:
                raise HTTPException(422, "no_evidence")
            if version != item.previous or latest(db, item.activity) != item.revisions:
                raise HTTPException(409, "review_again")
            created = db.execute(
                "INSERT INTO context_packs(activity,version,created_at) VALUES(?,?,?)",
                (item.activity, version + 1, datetime.now(UTC).isoformat()),
            )
            db.executemany(
                "INSERT INTO pack_members(pack,rev) VALUES(?,?)",
                [(created.lastrowid, r) for r in item.revisions],
            )
            return {"version": version + 1}

    return api
