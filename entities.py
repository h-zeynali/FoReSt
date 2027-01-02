"""User-reviewed links between original captures and local people or topics."""

import re
import unicodedata
from contextlib import closing
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from scope import exists

Kind = Literal["person", "topic"]
VARIANTS = str.maketrans({"\u064a": "\u06cc", "\u0643": "\u06a9", "\u200c": " "})
RESULT_LIMIT = 40


def match_key(text):
    return " ".join(
        unicodedata.normalize("NFC", text.casefold()).translate(VARIANTS).split()
    )


class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    approved: StrictBool
    previous: int = Field(strict=True, ge=0)


class Create(Approval):
    action: Literal["create"]
    kind: Kind
    name: str = Field(max_length=120, pattern=r"\S")
    detail: str = Field(default="", max_length=160)


class Edit(Approval):
    action: Literal["link", "unlink"]
    entity: UUID


def original(db, capture):
    row = db.execute(
        "SELECT text FROM captures WHERE id=? AND origin='quick_capture'", (capture,)
    ).fetchone()
    if row is None:
        raise HTTPException(404, "capture_missing")
    return row["text"]


def history(db, capture):
    return [
        dict(row)
        for row in db.execute(
            """SELECT l.seq,l.action,l.recorded,e.id,e.kind,e.name,e.detail
               FROM capture_entity_events l JOIN entities e ON e.id=l.entity
               WHERE l.capture=? ORDER BY l.seq DESC""",
            (capture,),
        )
    ]


def links(events):
    latest = {}
    for event in events:
        latest.setdefault(event["id"], event)
    return [event for event in latest.values() if event["action"] != "unlink"]


def router(connect):
    api = APIRouter(prefix="/api/captures/{capture_id}/entities")

    @api.get("")
    def review(capture_id: UUID, q: Annotated[str, Query(max_length=200)] = ""):
        with closing(connect()) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            text = match_key(original(db, str(capture_id)))
            if not exists(db, "entities"):
                return {
                    "revision": 0,
                    "links": [],
                    "history": [],
                    "candidates": [],
                    "more": False,
                }
            events = history(db, str(capture_id))
            confirmed = links(events)
            linked = {event["id"] for event in confirmed}
            query = match_key(q)
            candidates = []
            for row in db.execute(
                """SELECT id,kind,name,detail,name_key,detail_key FROM entities
                   ORDER BY name_key,kind,detail_key,id"""
            ):
                if row["id"] in linked:
                    continue
                name = row["name_key"]
                if query:
                    matched = query in f"{name} {row['detail_key']}"
                else:
                    matched = re.search(
                        rf"(?<![\w+#]){re.escape(name)}(?![\w+#])", text
                    )
                if matched:
                    candidates.append(
                        {key: row[key] for key in ("id", "kind", "name", "detail")}
                    )
                    if len(candidates) > RESULT_LIMIT:
                        break
            return {
                "revision": events[0]["seq"] if events else 0,
                "links": confirmed,
                "history": events,
                "candidates": candidates[:RESULT_LIMIT],
                "more": len(candidates) > RESULT_LIMIT,
            }

    @api.post("")
    def decide(capture_id: UUID, item: Create | Edit):
        if not item.approved:
            raise HTTPException(422, "approval_required")
        capture, command = str(capture_id), str(item.id)
        payload = item.model_dump_json()
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            original(db, capture)
            db.execute("""CREATE TABLE IF NOT EXISTS entities(
                id TEXT PRIMARY KEY, kind TEXT NOT NULL, name TEXT NOT NULL, detail TEXT NOT NULL,
                name_key TEXT NOT NULL, detail_key TEXT NOT NULL,
                UNIQUE(kind,name_key,detail_key))""")
            db.execute("""CREATE TABLE IF NOT EXISTS capture_entity_events(
                seq INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, capture TEXT NOT NULL REFERENCES captures(id),
                entity TEXT NOT NULL REFERENCES entities(id), action TEXT NOT NULL,
                recorded TEXT NOT NULL, payload TEXT NOT NULL)""")
            db.execute("""CREATE INDEX IF NOT EXISTS capture_entity_history
                          ON capture_entity_events(capture,seq)""")
            earlier = db.execute(
                "SELECT seq,capture,entity,payload FROM capture_entity_events WHERE id=?",
                (command,),
            ).fetchone()
            if earlier:
                if (earlier["capture"], earlier["payload"]) != (capture, payload):
                    raise HTTPException(409, "approval_conflict")
                return {"revision": earlier["seq"], "entity": earlier["entity"]}

            events = history(db, capture)
            if item.previous != (events[0]["seq"] if events else 0):
                raise HTTPException(409, "review_again")
            if isinstance(item, Create):
                name_key, detail_key = match_key(item.name), match_key(item.detail)
                if not name_key:
                    raise HTTPException(422, "blank_name")
                entity = str(uuid4())
                result = db.execute(
                    """INSERT INTO entities(id,kind,name,detail,name_key,detail_key) VALUES(?,?,?,?,?,?)
                       ON CONFLICT(kind,name_key,detail_key) DO NOTHING""",
                    (entity, item.kind, item.name, item.detail, name_key, detail_key),
                )
                if not result.rowcount:
                    raise HTTPException(409, "entity_exists")
            else:
                entity = str(item.entity)
                if not db.execute(
                    "SELECT 1 FROM entities WHERE id=?", (entity,)
                ).fetchone():
                    raise HTTPException(404, "entity_missing")
                linked = any(event["id"] == entity for event in links(events))
                if linked != (item.action == "unlink"):
                    raise HTTPException(409, "review_again")
            result = db.execute(
                """INSERT INTO capture_entity_events(id,capture,entity,action,recorded,payload)
                   VALUES(?,?,?,?,?,?)""",
                (
                    command,
                    capture,
                    entity,
                    item.action,
                    datetime.now(UTC).isoformat(),
                    payload,
                ),
            )
            return {"revision": result.lastrowid, "entity": entity}

    return api
