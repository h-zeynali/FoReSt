"""Review a local interruption separately from task acceptance and priority."""

import json
from contextlib import closing
from datetime import UTC, date, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from scope import Project, Scope
from sessions import Packet, history, validate_packet


class SessionScope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session: int = Field(strict=True, ge=1)
    previous: int = Field(strict=True, ge=0)


class Priority(SessionScope):
    id: UUID
    approved: StrictBool
    choice: Literal["priority"]
    level: Literal["low", "normal", "high", "unset"]
    reason: str = Field(max_length=500)


class Review(SessionScope):
    task: UUID
    revision: int = Field(strict=True, ge=1)
    target: str = Field(min_length=1, max_length=120)


class Decision(Review):
    id: UUID
    approved: StrictBool
    choice: Literal["continue", "later", "switch", "resume"]
    day: date
    revisit: date | None = None
    packet: Packet | None = None


def exists(db, name):
    return db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()


def log(db, scope):
    if not exists(db, "focus_log"):
        return []
    return scope.activities(
        [
            dict(json.loads(r["detail"]), seq=r["seq"], recorded=r["recorded"])
            for r in db.execute(
                "SELECT seq,recorded,detail FROM focus_log ORDER BY seq DESC"
            )
        ]
    )


def inspect(db, item, scope):
    events = log(db, scope)
    last = (
        exists(db, "activity_log")
        and db.execute(
            "SELECT * FROM activity_log ORDER BY seq DESC LIMIT 1"
        ).fetchone()
    )
    if (
        not last
        or not scope.includes(last["activity"])
        or last["action"] == "pause"
        or item.session != last["seq"]
        or item.previous != (events[0]["seq"] if events else 0)
    ):
        raise HTTPException(409, "review_again")

    def level(name):
        return next(
            (
                e["level"]
                for e in events
                if e["choice"] == "priority" and e["activity"] == name
            ),
            "unset",
        )

    activity = scope.display(last["activity"])
    result = {
        "activity": activity,
        "priority": level(activity),
        "session": item.session,
    }
    if isinstance(item, Priority):
        if not item.reason.strip() or item.level == result["priority"]:
            raise HTTPException(422, "priority_change_required")
        return result | {
            "level": item.level,
            "reason": item.reason,
            "actor": "local_user",
        }
    row = (
        exists(db, "task_events")
        and db.execute(
            "SELECT * FROM task_events WHERE task=? ORDER BY seq DESC LIMIT 1",
            (str(item.task),),
        ).fetchone()
    )
    if not row or row["seq"] != item.revision or row["status"] == "done":
        raise HTTPException(409, "stale_task")
    if dict(row).get("project_id") != scope.project:
        raise HTTPException(409, "foreign_task")
    if (
        item.target == activity
        or not item.target.strip()
        or item.target.strip() != item.target
    ):
        raise HTTPException(422, "different_activity_required")
    today = date.today().isoformat()
    target_level = level(item.target)
    rank = {"high": 2, "normal": 1, "unset": 1, "low": 0}
    difference = rank[target_level] - rank[result["priority"]]
    if row["status"] == "blocked":
        reason = "blocked"
    elif difference:
        reason = "higher" if difference > 0 else "protect"
    elif row["due"] and row["due"] <= today:
        reason = "commitment" if row["commitment"] else "due"
    else:
        reason = "focus"
    return result | {
        "target": item.target,
        "target_priority": target_level,
        "task": row["task"],
        "revision": row["seq"],
        "title": row["title"],
        "due": row["due"],
        "commitment": bool(row["commitment"]),
        "day": today,
        "reason": reason,
        "suggestion": "switch"
        if reason in ("higher", "commitment", "due")
        else "continue",
    }


def switch(db, item, review, now):
    validate_packet(db, review["activity"], item.packet, True)
    if item.choice == "resume":
        prior = db.execute(
            "SELECT packet FROM activity_log WHERE activity=? AND action='pause' ORDER BY seq DESC LIMIT 1",
            (item.target,),
        ).fetchone()
        if not prior:
            raise HTTPException(409, "missing_pause")
        packet = prior["packet"]
        action = "resume"
    else:
        packet = Packet(
            objective=review["title"], next_action=review["title"]
        ).model_dump_json()
        action = "start"
    db.executemany(
        "INSERT INTO activity_log(activity,action,recorded,packet) VALUES(?,?,?,?)",
        [
            (review["activity"], "pause", now, item.packet.model_dump_json()),
            (item.target, action, now, packet),
        ],
    )


def router(connect):
    api = APIRouter(prefix="/api/interruptions")

    @api.get("")
    def read(project: Project = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            return log(db, Scope(db, project))

    @api.post("/preview")
    def preview(item: Review, project: Project = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            return inspect(db, item, Scope(db, project))

    @api.post("")
    def decide(item: Priority | Decision, project: Project = None):
        if not item.approved:
            raise HTTPException(422, "approval_required")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS focus_log(
                seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, recorded TEXT NOT NULL,
                payload TEXT NOT NULL, detail TEXT NOT NULL)""")
            scope = Scope(db, project)
            payload = item.model_dump_json()
            if project:
                payload = str(project) + payload
            saved = db.execute(
                "SELECT payload FROM focus_log WHERE id=?", (str(item.id),)
            ).fetchone()
            if saved:
                if saved[0] != payload:
                    raise HTTPException(409, "approval_conflict")
            else:
                result = inspect(db, item, scope)
                result["activity"] = scope.key(result["activity"])
                now = datetime.now(UTC).isoformat()
                if isinstance(item, Decision):
                    if item.day.isoformat() != result["day"]:
                        raise HTTPException(409, "new_day")
                    if (item.choice == "later") != (item.revisit is not None) or (
                        item.revisit and item.revisit <= item.day
                    ):
                        raise HTTPException(422, "future_date_required")
                    if item.choice in ("switch", "resume"):
                        switch(
                            db,
                            item,
                            result | {"target": scope.key(item.target, True)},
                            now,
                        )
                    elif item.packet is not None:
                        raise HTTPException(422, "unexpected_packet")
                    result["revisit"] = (
                        item.revisit.isoformat() if item.revisit else None
                    )
                db.execute(
                    "INSERT INTO focus_log(id,recorded,payload,detail) VALUES(?,?,?,?)",
                    (
                        str(item.id),
                        now,
                        payload,
                        json.dumps(result | {"choice": item.choice}),
                    ),
                )
            return {"events": log(db, scope), "sessions": history(db, scope)}

    return api
