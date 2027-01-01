"""One project graph over dated records, scoped knowledge and assigned tasks."""

import hashlib
import json
from contextlib import closing
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from assembly import imported_path
from scope import Project, Scope, exists
from tasks import project_columns


class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    approved: StrictBool
    stamp: str


class Record(Approval):
    action: Literal["record"]
    record: str | None = None
    kind: Literal[
        "goal",
        "feature",
        "requirement",
        "component",
        "decision",
        "pr",
        "deliverable",
        "test",
        "evidence",
        "criterion",
    ]
    text: str = Field(max_length=4000)
    detail: str = Field(default="", max_length=4000)


class Link(Approval):
    action: Literal["link"]
    source: str
    target: str
    relation: Literal[
        "requires", "implements", "supports", "verifies", "depends", "informs"
    ]


class Remove(Approval):
    action: Literal["remove"]
    link: int = Field(strict=True, gt=0)


def permitted(db, origin):
    if origin == "quick_capture" or (
        origin.startswith("Unverified AI response ")
        and " · Review " in origin
        and " · L" not in origin
    ):
        return True
    try:
        imported_path(db, origin)
    except HTTPException as error:
        if error.detail != "source_unavailable":
            raise
        return False
    return True


def native_records(db, scope):
    nodes = {}
    if exists(db, "knowledge_revisions"):
        for r in db.execute("""SELECT k.*, c.origin FROM knowledge_revisions k
                JOIN captures c ON c.id=k.source ORDER BY k.rev"""):
            if not scope.includes(r["activity"]):
                continue
            key = "k:" + r["id"]
            if not permitted(db, r["origin"]):
                nodes[key] = None
                continue
            node = nodes.setdefault(key, {"versions": []})
            node["archived"] = bool(r["archived"])
            node["versions"].append(
                {
                    "rev": r["rev"],
                    "kind": r["kind"],
                    "text": r["text"],
                    "date": r["approved_at"],
                    "detail": scope.display(r["activity"]),
                    "capture": r["source"],
                    "origin": r["origin"],
                }
            )
    if project_columns(db):
        # A reassigned task must disappear even if it has older in-project rows.
        rows = db.execute(
            """SELECT e.*, c.origin FROM task_events e
            LEFT JOIN captures c ON c.id=e.capture
            WHERE e.task IN (
                SELECT task FROM task_events WHERE project_id=? AND seq IN (
                    SELECT MAX(seq) FROM task_events GROUP BY task))
            ORDER BY e.seq""",
            (scope.project,),
        )
        for r in rows:
            key = "t:" + r["task"]
            if r["capture"] and (not r["origin"] or not permitted(db, r["origin"])):
                nodes[key] = None
            # Check every source, including captures attached before assignment.
            # Only expose revisions recorded in the selected project.
            if r["project_id"] != scope.project:
                continue
            node = nodes.setdefault(key, {"versions": []})
            if node is not None:
                node["versions"].append(
                    {
                        "rev": r["seq"],
                        "kind": "task",
                        "text": r["title"],
                        "date": r["recorded"],
                        "detail": r["status"],
                        "capture": r["capture"],
                    }
                )
    return nodes


def read(db, project):
    if not project:
        raise HTTPException(422, "choose_project")
    scope = Scope(db, project)
    name = db.execute(
        """SELECT name,seq FROM project_events
        WHERE project_id=? ORDER BY seq DESC LIMIT 1""",
        (scope.project,),
    ).fetchone()
    nodes = native_records(db, scope)
    links = {}
    if exists(db, "linked_events"):
        for row in db.execute(
            "SELECT * FROM linked_events WHERE project=? ORDER BY seq", (scope.project,)
        ):
            event = json.loads(row["event"])
            if event["action"] == "record":
                key = event["record"] or "r:" + event["id"]
                nodes.setdefault(key, {"versions": []})["versions"].append(
                    {
                        "rev": row["seq"],
                        "date": row["recorded"],
                        "kind": event["kind"],
                        "text": event["text"],
                        "detail": event["detail"],
                    }
                )
            elif event["action"] == "link":
                links[row["seq"]] = dict(seq=row["seq"], date=row["recorded"], **event)
            else:
                links[event["link"]]["removed"] = row["recorded"]

    for link in links.values():
        for key in (link["source"], link["target"]):
            nodes.setdefault(key, None)
    data = {
        "project": scope.project,
        "name": name["name"],
        "revision": name["seq"],
        "nodes": nodes,
        "links": list(links.values()),
    }
    stamp = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    return dict(data, stamp=stamp)


def validate(item, graph):
    nodes = graph["nodes"]
    links = graph["links"]
    if isinstance(item, Record):
        if not item.text.strip() or (
            item.kind in ("decision", "pr", "test", "evidence")
            and not item.detail.strip()
        ):
            raise HTTPException(422, "missing_text_or_reference")
        if item.record is not None:
            if not item.record.startswith("r:") or not nodes.get(item.record):
                raise HTTPException(409, "record_unavailable")
            old = nodes[item.record]["versions"][-1]
            if old["kind"] != item.kind or (old["text"], old["detail"]) == (
                item.text,
                item.detail,
            ):
                raise HTTPException(422, "invalid_revision")
        return item.model_dump(mode="json", exclude={"approved", "stamp"})
    if isinstance(item, Remove):
        if not any(
            edge["seq"] == item.link and "removed" not in edge for edge in links
        ):
            raise HTTPException(409, "link_unavailable")
        return {"action": "remove", "link": item.link}
    if item.source == item.target:
        raise HTTPException(422, "self_link")
    event = item.model_dump(mode="json", exclude={"id", "approved", "stamp"})
    for end in ("source", "target"):
        node = nodes.get(event[end])
        if not node or node.get("archived"):
            raise HTTPException(409, "record_unavailable")
        event[end + "_rev"] = node["versions"][-1]["rev"]
    if any(
        "removed" not in e
        and all(e[k] == event[k] for k in ("source", "relation", "target"))
        for e in links
    ):
        raise HTTPException(409, "duplicate_link")
    return event


def router(connect):
    api = APIRouter(prefix="/api/linked-knowledge")

    @api.get("")
    def graph(project: Project = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            return read(db, project)

    @api.post("")
    def save(item: Record | Link | Remove, project: Project = None):
        if not item.approved:
            raise HTTPException(422, "approval_required")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            current = read(db, project)
            db.execute("""CREATE TABLE IF NOT EXISTS linked_events(
                seq INTEGER PRIMARY KEY, project TEXT NOT NULL, recorded TEXT NOT NULL,
                approval TEXT UNIQUE NOT NULL, payload TEXT NOT NULL, event TEXT NOT NULL)""")
            approval = str(item.id)
            payload = hashlib.sha256(item.model_dump_json().encode()).hexdigest()
            saved = db.execute(
                "SELECT project,payload FROM linked_events WHERE approval=?",
                (approval,),
            ).fetchone()
            if saved:
                if saved["project"] != str(project) or saved["payload"] != payload:
                    raise HTTPException(409, "approval_conflict")
                return current
            if current["stamp"] != item.stamp:
                raise HTTPException(409, "review_again")
            event = validate(item, current)
            db.execute(
                """INSERT INTO linked_events(project,recorded,approval,payload,event)
                VALUES(?,?,?,?,?)""",
                (
                    str(project),
                    datetime.now(UTC).isoformat(),
                    approval,
                    payload,
                    json.dumps(event),
                ),
            )
            return read(db, project)

    return api
