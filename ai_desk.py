"""Local approvals and pasted replies. Pack members stay in the context store."""

import json
from contextlib import closing
from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StrictBool

from assembly import Options, Preview, RequestText, assemble, has_table


class ManualRequest(RequestText):
    id: UUID
    approved: StrictBool
    selection: Options | None = None
    stamp: str | None = None


class Reply(BaseModel):
    id: UUID
    text: str = Field(max_length=50000)


def router(connect):
    api = APIRouter(prefix="/api/ai-desk")

    @api.post("/preview")
    def preview(item: Preview):
        with closing(connect()) as db:
            db.execute("BEGIN")
            return assemble(db, item, item.selection)

    @api.get("")
    def history():
        with closing(connect()) as db:
            db.execute("BEGIN")
            if not has_table(db, "ai_requests"):
                return []
            requests = {
                row["id"]: dict(row, responses=[])
                for row in db.execute("SELECT * FROM ai_requests ORDER BY rowid DESC")
            }
            if has_table(db, "ai_assemblies"):
                for row in db.execute("SELECT * FROM ai_assemblies"):
                    requests[row["request_id"]]["assembly"] = json.loads(
                        row["snapshot"]
                    )
            for row in db.execute("SELECT * FROM ai_responses ORDER BY rowid"):
                requests[row["request_id"]]["responses"].append(dict(row))
            return list(requests.values())

    @api.post("")
    def approve(item: ManualRequest):
        if not item.approved or not item.prompt.strip():
            raise HTTPException(422, "review_required")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if (
                not has_table(db, "context_packs")
                or not db.execute(
                    "SELECT 1 FROM context_packs WHERE id=?", (item.pack,)
                ).fetchone()
            ):
                raise HTTPException(404, "pack_missing")
            db.execute("""CREATE TABLE IF NOT EXISTS ai_requests(
                id TEXT PRIMARY KEY, pack INTEGER NOT NULL REFERENCES context_packs(id),
                prompt TEXT NOT NULL, provider TEXT, model TEXT, approved_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS ai_responses(
                id TEXT PRIMARY KEY, request_id TEXT NOT NULL REFERENCES ai_requests(id),
                text TEXT NOT NULL, received_at TEXT NOT NULL)""")
            values = (str(item.id), item.pack, item.prompt, item.provider, item.model)
            created = db.execute(
                """INSERT INTO ai_requests(id,pack,prompt,provider,model,approved_at)
                VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING""",
                (*values, datetime.now(UTC).isoformat()),
            )
            row = db.execute(
                "SELECT * FROM ai_requests WHERE id=?", (str(item.id),)
            ).fetchone()
            if any(
                row[key] != value
                for key, value in item.model_dump(
                    mode="json", exclude={"approved", "selection", "stamp"}
                ).items()
            ):
                raise HTTPException(409, "request_conflict")
            saved = dict(row)
            if created.rowcount == 0:
                existing = (
                    has_table(db, "ai_assemblies")
                    and db.execute(
                        "SELECT snapshot FROM ai_assemblies WHERE request_id=?",
                        (str(item.id),),
                    ).fetchone()
                )
                if existing:
                    snapshot = json.loads(existing["snapshot"])
                    if (
                        not item.selection
                        or item.stamp != snapshot["stamp"]
                        or item.selection.snapshot_options()
                        != snapshot["manifest"]["options"]
                    ):
                        raise HTTPException(409, "request_conflict")
                    saved["assembly"] = snapshot
                    return saved
                if item.selection or item.stamp is not None:
                    raise HTTPException(409, "request_conflict")
            if item.selection:
                if any(part.request_id == item.id for part in item.selection.exchanges):
                    raise HTTPException(422, "self_reference")
                snapshot = assemble(db, item, item.selection)
                if snapshot["blocked"] or item.stamp != snapshot["stamp"]:
                    raise HTTPException(409, "review_again")
                db.execute("""CREATE TABLE IF NOT EXISTS ai_assemblies(
                    request_id TEXT PRIMARY KEY REFERENCES ai_requests(id),
                    snapshot TEXT NOT NULL)""")
                db.execute(
                    "INSERT INTO ai_assemblies VALUES(?,?)",
                    (str(item.id), json.dumps(snapshot, ensure_ascii=False)),
                )
                saved["assembly"] = snapshot
            elif item.stamp is not None:
                raise HTTPException(422, "selection_required")
            return saved

    @api.post("/{request_id}/responses")
    def respond(request_id: UUID, item: Reply):
        if not item.text.strip():
            raise HTTPException(422, "blank")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if (
                not has_table(db, "ai_requests")
                or not db.execute(
                    "SELECT 1 FROM ai_requests WHERE id=?", (str(request_id),)
                ).fetchone()
            ):
                raise HTTPException(404, "request_missing")
            db.execute(
                """INSERT INTO ai_responses(id,request_id,text,received_at)
                VALUES(?,?,?,?) ON CONFLICT(id) DO NOTHING""",
                (
                    str(item.id),
                    str(request_id),
                    item.text,
                    datetime.now(UTC).isoformat(),
                ),
            )
            row = db.execute(
                "SELECT * FROM ai_responses WHERE id=?", (str(item.id),)
            ).fetchone()
            if row["request_id"] != str(request_id) or row["text"] != item.text:
                raise HTTPException(409, "response_conflict")
            return dict(row)

    return api
