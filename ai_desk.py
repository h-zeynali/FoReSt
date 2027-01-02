"""Local approvals and pasted replies. Pack members stay in the context store."""

import json
from collections import Counter
from contextlib import closing
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, StrictBool

from assembly import (
    Options,
    Preview,
    RequestText,
    assemble,
    extra_pack_dependencies,
    has_table,
    linked_pack_rows,
    pack_entity_links,
    pack_group,
)
from scope import Project, Scope


def scoped_requests(db, scope):
    packs = scope.packs()
    if not has_table(db, "ai_requests"):
        return set()
    dependencies = extra_pack_dependencies(db)
    return {
        r["id"]
        for r in db.execute("SELECT id,pack FROM ai_requests")
        if r["pack"] in packs and dependencies.get(r["id"], set()) <= packs
    }


class ManualRequest(RequestText):
    id: UUID
    approved: StrictBool
    selection: Options | None = None
    stamp: str | None = None


class Reply(BaseModel):
    id: UUID
    text: str = Field(max_length=50000)


class Suggestion(BaseModel):
    id: UUID
    start: int = Field(strict=True, ge=0, le=50000)
    end: int = Field(strict=True, gt=0, le=50000)
    kind: Literal["proposal", "question"]
    statement: str = Field(max_length=50000)


class Decision(BaseModel):
    decision: Literal["approved", "rejected"]
    confirmed: StrictBool


def router(connect):
    api = APIRouter(prefix="/api/ai-desk")

    @api.get("/discovery/entities")
    def discovery_entities(project: Project = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            return list(
                {
                    row["id"]: {
                        key: row[key] for key in ("id", "kind", "name", "detail")
                    }
                    for row in linked_pack_rows(db, Scope(db, project).packs())
                }.values()
            )

    @api.get("/discovery/packs")
    def discover(entity: UUID, project: Project = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            scope = Scope(db, project)
            counts = Counter(
                row["pack"] for row in linked_pack_rows(db, scope.packs(), str(entity))
            )
            if not counts:
                return []
            packs = [
                dict(
                    row,
                    activity=scope.display(row["activity"]),
                    linked_captures=counts[row["id"]],
                )
                for row in db.execute(
                    """SELECT p.id,p.activity,p.version,p.created_at FROM context_packs p
                       JOIN json_each(?) matches ON matches.value=p.id""",
                    (json.dumps(list(counts)),),
                )
            ]
            return sorted(
                packs,
                key=lambda row: (
                    row["activity"].casefold(),
                    -row["version"],
                    row["id"],
                ),
            )

    @api.get("/packs/{pack_id}/entities")
    def entities(
        pack_id: int,
        project: Project = None,
        extra: Annotated[list[int] | None, Query()] = None,
    ):
        with closing(connect()) as db:
            db.execute("BEGIN")
            group = pack_group(db, pack_id, extra or [], Scope(db, project))
            return list(
                {
                    row["id"]: {
                        key: row[key] for key in ("id", "kind", "name", "detail")
                    }
                    for pack, _ in group
                    for row in pack_entity_links(db, pack["id"])
                }.values()
            )

    @api.post("/preview")
    def preview(item: Preview, project: Project = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            scope = Scope(db, project)
            if item.pack not in scope.packs():
                raise HTTPException(404, "pack_missing")
            return assemble(db, item, item.selection, scope)

    @api.get("")
    def history(project: Project = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            scope = Scope(db, project)
            if not has_table(db, "ai_requests"):
                return []
            allowed = scoped_requests(db, scope)
            requests = {
                row["id"]: dict(row, responses=[])
                for row in db.execute("SELECT * FROM ai_requests ORDER BY rowid DESC")
                if row["id"] in allowed
            }
            if has_table(db, "ai_assemblies"):
                for row in db.execute("SELECT * FROM ai_assemblies"):
                    if row["request_id"] not in requests:
                        continue
                    requests[row["request_id"]]["assembly"] = json.loads(
                        row["snapshot"]
                    )
            responses = {}
            for row in db.execute("SELECT * FROM ai_responses ORDER BY rowid"):
                if row["request_id"] not in requests:
                    continue
                responses[row["id"]] = dict(row)
                requests[row["request_id"]]["responses"].append(responses[row["id"]])
            if has_table(db, "ai_proposals"):
                for row in db.execute("SELECT * FROM ai_proposals ORDER BY rowid"):
                    if row["response_id"] not in responses:
                        continue
                    responses[row["response_id"]].setdefault("reviews", []).append(
                        dict(row)
                    )
            return list(requests.values())

    @api.post("/{request_id}/responses/{response_id}/reviews")
    def propose(
        request_id: UUID, response_id: UUID, item: Suggestion, project: Project = None
    ):
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            scope = Scope(db, project)
            answer = (
                has_table(db, "ai_responses")
                and db.execute(
                    "SELECT text FROM ai_responses WHERE id=? AND request_id=?",
                    (str(response_id), str(request_id)),
                ).fetchone()
            )
            if not answer or str(request_id) not in scoped_requests(db, scope):
                raise HTTPException(404, "response_missing")
            if str(request_id) in extra_pack_dependencies(db):
                raise HTTPException(422, "multi_pack_review_unavailable")
            if (
                item.end > len(answer["text"])
                or not answer["text"][item.start : item.end].strip()
                or not item.statement.strip()
            ):
                raise HTTPException(422, "invalid_passage")
            db.execute("""CREATE TABLE IF NOT EXISTS ai_proposals(
                id TEXT PRIMARY KEY, response_id TEXT NOT NULL REFERENCES ai_responses(id),
                start INTEGER NOT NULL, end INTEGER NOT NULL, kind TEXT NOT NULL,
                statement TEXT NOT NULL, created TEXT NOT NULL, decision TEXT,
                decided TEXT, revision INTEGER REFERENCES knowledge_revisions(rev))""")
            values = item.model_dump(mode="json") | {"response_id": str(response_id)}
            db.execute(
                """INSERT INTO ai_proposals(id,response_id,start,end,kind,statement,created)
                VALUES(:id,:response_id,:start,:end,:kind,:statement,:created)
                ON CONFLICT(id) DO NOTHING""",
                values | {"created": datetime.now(UTC).isoformat()},
            )
            saved = db.execute(
                "SELECT * FROM ai_proposals WHERE id=?", (str(item.id),)
            ).fetchone()
            if any(saved[k] != v for k, v in values.items()):
                raise HTTPException(409, "review_changed")
            return dict(saved)

    @api.post("/reviews/{review_id}")
    def decide(review_id: UUID, item: Decision, project: Project = None):
        if not item.confirmed:
            raise HTTPException(422, "confirmation_required")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            scope = Scope(db, project)
            key = str(review_id)
            row = (
                has_table(db, "ai_proposals")
                and db.execute(
                    """
                SELECT p.*,r.text,r.request_id,c.activity,c.version
                FROM ai_proposals p JOIN ai_responses r ON p.response_id=r.id
                JOIN ai_requests a ON r.request_id=a.id JOIN context_packs c ON c.id=a.pack
                WHERE p.id=?""",
                    (key,),
                ).fetchone()
            )
            if not row or row["request_id"] not in scoped_requests(db, scope):
                raise HTTPException(404, "review_missing")
            if row["decision"] and row["decision"] != item.decision:
                raise HTTPException(409, "already_decided")
            if not row["decision"]:
                now = datetime.now(UTC).isoformat()
                rev = None
                if item.decision == "approved":
                    source = str(uuid4())
                    excerpt = row["text"][row["start"] : row["end"]]
                    origin = (
                        f"Unverified AI response {row['response_id']} · Request {row['request_id']} "
                        f"· v{row['version']} · [{row['start']},{row['end']}) · Review {key}"
                    )
                    db.execute(
                        "INSERT INTO captures(id,text,created_at,origin) VALUES(?,?,?,?)",
                        (source, excerpt, now, origin),
                    )
                    rev = db.execute(
                        """INSERT INTO knowledge_revisions(id,activity,source,kind,text,archived,approved_at)
                        VALUES(?,?,?,?,?,0,?)""",
                        (
                            str(uuid4()),
                            row["activity"],
                            source,
                            row["kind"],
                            row["statement"],
                            now,
                        ),
                    ).lastrowid
                db.execute(
                    "UPDATE ai_proposals SET decision=?,decided=?,revision=? WHERE id=?",
                    (item.decision, now, rev, key),
                )
            return dict(
                db.execute("SELECT * FROM ai_proposals WHERE id=?", (key,)).fetchone()
            )

    @api.post("")
    def approve(item: ManualRequest, project: Project = None):
        if not item.approved or not item.prompt.strip():
            raise HTTPException(422, "review_required")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            scope = Scope(db, project)
            if item.pack not in scope.packs():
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
                if str(item.id) not in scoped_requests(db, scope):
                    raise HTTPException(404, "request_missing")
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
                snapshot = assemble(db, item, item.selection, scope)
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
    def respond(request_id: UUID, item: Reply, project: Project = None):
        if not item.text.strip():
            raise HTTPException(422, "blank")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            scope = Scope(db, project)
            if str(request_id) not in scoped_requests(db, scope):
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
