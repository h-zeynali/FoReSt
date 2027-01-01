"""Append-only checkpoints for one local user's focused activity."""

import json
from contextlib import closing
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StrictBool

from scope import Project, Scope


class Packet(BaseModel):
    objective: str = Field(max_length=4000)
    next_action: str = Field(max_length=4000)
    stopping: str = Field(default="", max_length=4000)
    completed: str = Field(default="", max_length=4000)
    pending: str = Field(default="", max_length=4000)
    decisions: str = Field(default="", max_length=4000)
    problems: str = Field(default="", max_length=4000)
    version: int | None = Field(default=None, ge=1)


class Transition(BaseModel):
    action: Literal["start", "save", "pause", "resume"]
    activity: str = Field(max_length=120)
    previous: int = Field(ge=0)
    approved: StrictBool
    packet: Packet | None = None


def validate_packet(db, name, p, pause):
    if (
        not p
        or not p.objective.strip()
        or not p.next_action.strip()
        or (pause and not p.stopping.strip())
    ):
        raise HTTPException(422, "incomplete_packet")
    if p.version is not None and not (
        db.execute("SELECT 1 FROM sqlite_master WHERE name='context_packs'").fetchone()
        and db.execute(
            "SELECT 1 FROM context_packs WHERE activity=? AND version=?",
            (name, p.version),
        ).fetchone()
    ):
        raise HTTPException(409, "unknown_pack")


def history(db, scope):
    return scope.activities(
        [
            dict(row, packet=json.loads(row["packet"]))
            for row in db.execute("SELECT * FROM activity_log ORDER BY seq DESC")
        ]
    )


def router(connect):
    api = APIRouter(prefix="/api/sessions")

    @api.get("")
    def read(project: Project = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            scope = Scope(db, project)
            if not db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='activity_log'"
            ).fetchone():
                return []
            return history(db, scope)

    @api.post("")
    def apply(item: Transition, project: Project = None):
        name = item.activity
        if not item.approved or not name.strip() or name.strip() != name:
            raise HTTPException(422, "approval_and_activity_required")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS activity_log(
                seq INTEGER PRIMARY KEY, activity TEXT NOT NULL, action TEXT NOT NULL,
                recorded TEXT NOT NULL, packet TEXT NOT NULL)""")
            last = db.execute(
                "SELECT * FROM activity_log ORDER BY seq DESC LIMIT 1"
            ).fetchone()
            scope = Scope(db, project)
            name = scope.key(name, True)
            prior = history(db, scope)
            active = last and last["action"] != "pause"
            if item.previous != (prior[0]["seq"] if prior else 0):
                raise HTTPException(409, "stale_session")
            if item.action in ("start", "resume"):
                if active:
                    raise HTTPException(
                        409 if scope.includes(last["activity"]) else 423, "pause_first"
                    )
            elif not active or last["activity"] != name:
                raise HTTPException(409, "inactive")
            if item.action == "resume":
                saved = db.execute(
                    "SELECT packet FROM activity_log WHERE activity=? AND action='pause' ORDER BY seq DESC LIMIT 1",
                    (name,),
                ).fetchone()
                if not saved or item.packet is not None:
                    raise HTTPException(409, "invalid_resume")
                packet = saved["packet"]
            else:
                p = item.packet
                validate_packet(db, name, p, item.action == "pause")
                packet = p.model_dump_json()
            db.execute(
                "INSERT INTO activity_log(activity,action,recorded,packet) VALUES(?,?,?,?)",
                (name, item.action, datetime.now(UTC).isoformat(), packet),
            )
            return history(db, scope)

    return api
