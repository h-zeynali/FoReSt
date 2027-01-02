"""Approved project revisions with independently reviewed, source-bound task outcomes."""

import hashlib
import json
from contextlib import closing
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from linked_knowledge import Approval, read
from scope import Project, exists

Text = Annotated[str, Field(pattern=r"\S", max_length=2000)]


class Change(Approval):
    task: str
    previous: int = Field(strict=True, ge=0)


class Direction(Change):
    next_step: str = Field(default="", max_length=2000)
    blocker: str = Field(default="", max_length=2000)


class Assign(Direction):
    action: Literal["assign"]
    owner: Text
    worker: Text
    role: Literal["person", "team", "ai"]
    scope: Text
    exclusions: str = Field(default="", max_length=2000)
    deliverable: Text
    criteria: list[Text] = Field(min_length=1, max_length=50)
    dependencies: list[str] = Field(default_factory=list, max_length=100)


class Check(BaseModel):
    model_config = ConfigDict(extra="forbid")
    result: Literal["pass", "fail", "unknown"]
    evidence: str | None = None


class Report(Direction):
    action: Literal["report"]
    progress: Literal["reported", "merged"]
    checks: list[Check] = Field(max_length=50)


class Review(Change):
    action: Literal["verify", "accept", "return"]
    reason: Text


def resolve(graph, key, revision=None):
    node = graph["nodes"].get(key)
    if not node or node.get("archived"):
        return None
    if revision is None:
        return node["versions"][-1]
    return next((v for v in node["versions"] if v["rev"] == revision), None)


def inspect_checks(graph, entry):
    for check in entry.get("checks", []):
        key = check["evidence"]
        if not key:
            check["freshness"] = "missing"
            continue
        pinned = resolve(graph, key, check["revision"])
        check["reference"] = pinned
        if not pinned:
            check["freshness"] = "unavailable"
        elif pinned != resolve(graph, key):
            check["freshness"] = "changed"
        else:
            check["freshness"] = "current"


def snapshot(db, project, *, graph=None):
    if graph is None:
        graph = read(db, project)
    tasks, evidence = {}, {}
    for key in graph["nodes"]:
        v = resolve(graph, key)
        if not v:
            continue
        if key.startswith("t:"):
            tasks[key] = {
                "task": v,
                "history": [],
                "current": None,
                "accepted": False,
                "ready": False,
                "waiting": [],
                "gaps": ["unassigned"],
            }
        elif key.startswith("k:") or v["kind"] in {
            "evidence",
            "test",
            "pr",
            "deliverable",
        }:
            evidence[key] = v

    revision = 0
    recorded = None
    if exists(db, "execution_events"):
        for row in db.execute(
            "SELECT * FROM execution_events WHERE project=? ORDER BY revision",
            (graph["project"],),
        ):
            revision, recorded = row["revision"], row["recorded"]
            task = tasks.get(row["task"])
            if not task:
                # A moved or restricted task must not expose historical assignments.
                tasks[row["task"]] = None
                continue
            entry = json.loads(row["state"])
            inspect_checks(graph, entry)
            if task["current"]:
                task["history"].append(task["current"])
            task["current"] = entry

    # A verified dependency must already have been accepted in an earlier revision.
    # Process those first so invalidation propagates through the entire chain.
    ordered = sorted(
        (t for t in tasks.values() if t and t["current"]),
        key=lambda t: t["current"]["revision"],
    )
    accepted = {}
    for task in ordered:
        current = task["current"]
        gaps = []
        if current["task_revision"] != task["task"]["rev"]:
            gaps.append("task_changed")
        if current["blocker"].strip():
            gaps.append("blocked")
        if "checks" not in current:
            gaps.append("no_report")
        for check in current.get("checks", []):
            if check["result"] != "pass":
                gaps.append(check["result"])
            if check["freshness"] != "current":
                gaps.append(check["freshness"])
        for dep, pinned in current.get("verified_dependencies", {}).items():
            if accepted.get(dep) != pinned:
                gaps.append("dependency_changed")
        task["gaps"] = list(dict.fromkeys(gaps))
        if current["action"] == "accept" and not gaps:
            accepted[current["task"]] = current["revision"]

    for task in ordered:
        current = task["current"]
        task["waiting"] = [
            key for key in current["dependencies"] if key not in accepted
        ]
        task["accepted"] = current["task"] in accepted
        task["ready"] = current["action"] in ("report", "verify") and not (
            task["waiting"] or task["gaps"]
        )

    return {
        "project": graph["project"],
        "name": graph["name"],
        "revision": revision,
        "as_of": recorded,
        "stamp": graph["stamp"],
        "tasks": tasks,
        "evidence": evidence,
    }


def validate_dependencies(tasks, item):
    pending = item.dependencies.copy()
    if len(set(pending)) != len(pending) or any(not tasks.get(k) for k in pending):
        raise HTTPException(422, "invalid_dependency")
    seen = set()
    while pending:
        key = pending.pop()
        if key == item.task:
            raise HTTPException(422, "dependency_cycle")
        if key not in seen:
            seen.add(key)
            task = tasks.get(key)
            if task and task["current"]:
                pending.extend(task["current"]["dependencies"])


def advance(item, state, now):
    tasks = state["tasks"]
    task = tasks.get(item.task)
    if not task:
        raise HTTPException(409, "task_unavailable")
    current = task["current"]
    if isinstance(item, Direction) and not (
        item.next_step.strip() or item.blocker.strip()
    ):
        raise HTTPException(422, "direction_required")
    rev = state["revision"] + 1
    if isinstance(item, Assign):
        validate_dependencies(tasks, item)
        if len({c.strip() for c in item.criteria}) != len(item.criteria):
            raise HTTPException(422, "duplicate_criterion")
        updated = item.model_dump(exclude={"id", "approved", "previous", "stamp"})
        updated.update(
            assignment=rev, assigned_at=now, task_revision=task["task"]["rev"]
        )
    else:
        if not current or "task_changed" in task["gaps"]:
            raise HTTPException(409, "review_assignment")
        updated = {
            k: v
            for k, v in current.items()
            if k not in ("reason", "verified_dependencies", "handoff_application")
        }
        if isinstance(item, Report):
            if len(current["criteria"]) != len(item.checks):
                raise HTTPException(422, "check_each_criterion")
            checks = []
            for check in item.checks:
                source = state["evidence"].get(check.evidence)
                if check.evidence is not None and not source:
                    raise HTTPException(409, "evidence_unavailable")
                if check.result != "unknown" and not source:
                    raise HTTPException(422, "evidence_required")
                checks.append(
                    dict(check.model_dump(), revision=source["rev"] if source else None)
                )
            updated.update(
                progress=item.progress,
                checks=checks,
                reported_at=now,
                next_step=item.next_step,
                blocker=item.blocker,
            )
        else:
            if "checks" not in current:
                raise HTTPException(409, "report_required")
            if item.action != "return":
                expected = "report" if item.action == "verify" else "verify"
                if not task["ready"] or current["action"] != expected:
                    raise HTTPException(409, "review_required")
                updated["verified_dependencies"] = {
                    key: tasks[key]["current"]["revision"]
                    for key in current["dependencies"]
                }
            updated["reason"] = item.reason
            # Re-resolve every reference at read time. Never store evidence text.
            updated["checks"] = [
                {k: c[k] for k in ("result", "evidence", "revision")}
                for c in current["checks"]
            ]
    updated.update(
        action=item.action,
        revision=rev,
        previous=rev - 1,
        date=now,
        actor="local_owner",
    )
    return updated


def append_event(db, project, entry, approval, payload):
    db.execute(
        """INSERT INTO execution_events(project,revision,task,recorded,state,approval,payload)
           VALUES(?,?,?,?,?,?,?)""",
        (
            project,
            entry["revision"],
            entry["task"],
            entry["date"],
            json.dumps(entry),
            approval,
            payload,
        ),
    )


def router(connect):
    api = APIRouter(prefix="/api/execution-state")

    @api.get("")
    def state(project: Project = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            return snapshot(db, project)

    @api.post("")
    def save(item: Assign | Report | Review, project: Project = None):
        if not item.approved:
            raise HTTPException(422, "approval_required")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            state = snapshot(db, project)
            db.execute("""CREATE TABLE IF NOT EXISTS execution_events(
                project TEXT NOT NULL, revision INTEGER NOT NULL, task TEXT NOT NULL,
                recorded TEXT NOT NULL, state TEXT NOT NULL, approval TEXT UNIQUE NOT NULL,
                payload TEXT NOT NULL, PRIMARY KEY(project,revision))""")
            approval = str(item.id)
            payload = hashlib.sha256(item.model_dump_json().encode()).hexdigest()
            saved = db.execute(
                "SELECT project,payload FROM execution_events WHERE approval=?",
                (approval,),
            ).fetchone()
            if saved:
                if saved["project"] != state["project"] or saved["payload"] != payload:
                    raise HTTPException(409, "approval_conflict")
                return state
            if item.previous != state["revision"] or item.stamp != state["stamp"]:
                raise HTTPException(409, "review_again")
            now = datetime.now(UTC).isoformat()
            entry = advance(item, state, now)
            append_event(db, state["project"], entry, approval, payload)
            return snapshot(db, project)

    return api
