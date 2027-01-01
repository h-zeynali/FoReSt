"""Append-only inbox decisions. Originals, tasks and session state stay separate."""

import json
from contextlib import closing
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field


class Classification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: Literal["unknown", "bug", "request", "question", "note", "idea"]
    project: str = Field(max_length=120)
    topics: str = Field(max_length=500)
    action: str = Field(max_length=1000)
    reporter: str = Field(max_length=120)
    timing: str = Field(max_length=200)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    previous: UUID | None
    outcome: Literal["confirmed", "deferred", "rejected"]
    fields: Classification


def records(db, capture=None):
    query = "SELECT * FROM interpretations"
    args = ()
    if capture is not None:
        query += " WHERE capture=?"
        args = (capture,)
    return [
        dict(row, fields=json.loads(row["fields"]))
        for row in db.execute(query + " ORDER BY rowid DESC", args)
    ]


def router(connect):
    api = APIRouter(prefix="/api/interpretations")

    @api.get("")
    def history():
        with closing(connect()) as db:
            if not db.execute(
                "SELECT 1 FROM sqlite_master WHERE name='interpretations'"
            ).fetchone():
                return []
            return records(db)

    @api.post("/{capture_id}")
    def decide(capture_id: UUID, item: Decision):
        capture = str(capture_id)
        if item.outcome == "confirmed" and item.fields.category == "unknown":
            raise HTTPException(422, "category_required")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute(
                "SELECT 1 FROM captures WHERE id=? AND origin='quick_capture'",
                (capture,),
            ).fetchone():
                raise HTTPException(404, "capture_missing")
            db.execute("""CREATE TABLE IF NOT EXISTS interpretations(
                id TEXT PRIMARY KEY, capture TEXT NOT NULL REFERENCES captures(id),
                previous TEXT REFERENCES interpretations(id), outcome TEXT NOT NULL,
                fields TEXT NOT NULL, recorded TEXT NOT NULL)""")
            existing = db.execute(
                "SELECT * FROM interpretations WHERE id=?", (str(item.id),)
            ).fetchone()
            if existing:
                if (
                    existing["capture"] != capture
                    or any(
                        existing[k] != v
                        for k, v in item.model_dump(
                            mode="json", exclude={"fields"}
                        ).items()
                    )
                    or json.loads(existing["fields"]) != item.fields.model_dump()
                ):
                    raise HTTPException(409, "decision_conflict")
                return records(db, capture)
            last = db.execute(
                "SELECT id,outcome FROM interpretations WHERE capture=? ORDER BY rowid DESC LIMIT 1",
                (capture,),
            ).fetchone()
            previous = str(item.previous) if item.previous else None
            if previous != (last["id"] if last else None):
                raise HTTPException(409, "review_again")
            if last and last["outcome"] == "confirmed" and item.outcome != "confirmed":
                raise HTTPException(409, "confirmed_revision_required")
            db.execute(
                """INSERT INTO interpretations(id,capture,previous,outcome,fields,recorded)
                VALUES(?,?,?,?,?,?)""",
                (
                    str(item.id),
                    capture,
                    previous,
                    item.outcome,
                    item.fields.model_dump_json(),
                    datetime.now(UTC).isoformat(),
                ),
            )
            return records(db, capture)

    return api
