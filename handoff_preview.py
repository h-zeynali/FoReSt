"""Read-only dashboard handoff for one project task and selected evidence."""

import hashlib
import json
from contextlib import closing, contextmanager
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from execution_state import resolve, snapshot
from handoff_core.handoff import prepare_handoff
from handoff_core.models import Evidence, Scope, Target
from linked_knowledge import read

SECTIONS = {
    "goal": "Product context",
    "feature": "Product context",
    "requirement": "Architecture context",
    "component": "Architecture context",
    "decision": "Relevant decisions",
    "pr": "Recent changes",
    "deliverable": "Expected output",
    "test": "Expected output",
    "criterion": "Expected output",
}


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stamp: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    evidence: list[Annotated[str, Field(pattern=r"^(link|check)-[0-9]+$")]] = Field(
        max_length=50
    )


def candidates(graph, task, entry):
    rows = {}
    for edge in graph["links"]:
        if edge.get("removed"):
            continue
        if edge["source"] == task:
            end = "target"
        elif edge["target"] == task:
            end = "source"
        else:
            continue
        key = edge[end]
        if key.startswith("t:"):
            continue
        rows[f"link-{edge['seq']}"] = (key, edge[end + "_rev"], edge["relation"])
    for index, check in enumerate(entry.get("checks", []), 1):
        if check["evidence"]:
            rows[f"check-{index}"] = (
                check["evidence"],
                check["revision"],
                f"Criterion {index}",
            )
    return rows


def render(state, task, selection, stamp, available, missing):
    entry = task["current"]
    target = Target(state["project"], entry["task"], stamp)
    base = [
        (
            "project",
            "Current state",
            (
                f"{state['name']} · Execution revision {state['revision']}\n"
                f"Project ID {state['project']}\nAs of {state['as_of']}\n"
                f"Reported progress {entry.get('progress') or 'Unknown'}\n"
                f"Current acceptance {'Recorded' if task['accepted'] else 'Pending'}"
            ),
        ),
        (
            "assignment",
            "Active task",
            (
                f"{task['task']['text']}\nOwner {entry['owner']}\n"
                f"Assigned worker {entry['worker']} ({entry['role']})\nScope {entry['scope']}"
            ),
        ),
        (
            "pending",
            "Pending items",
            (
                f"Next action {entry['next_step'] or 'Unknown'}\n"
                f"Blocker {entry['blocker'] or 'None recorded'}\n"
                f"Outstanding prerequisites {len(task['waiting'])}"
            ),
        ),
        (
            "constraints",
            "Constraints",
            entry["exclusions"] or "No additional exclusions recorded",
        ),
        (
            "change",
            "Recent changes",
            (
                f"Assignment {entry['assignment']} · "
                f"Revision {entry['revision']} · {entry['date']} · {entry['action']}"
            ),
        ),
        (
            "output",
            "Expected output",
            entry["deliverable"]
            + "\nAcceptance criteria\n"
            + "\n".join(f"{n}. {c}" for n, c in enumerate(entry["criteria"], 1)),
        ),
    ]
    locator = f"{entry['task']} · Task revision {task['task']['rev']} · Execution revision {entry['revision']}"
    records = [
        Evidence(target, key, section, value, locator) for key, section, value in base
    ]
    for key in selection:
        if key not in available:
            continue
        ref, version = available[key]
        records.append(
            Evidence(
                target,
                key,
                SECTIONS.get(version["kind"], "Current state"),
                version["text"]
                + (f"\n{version['detail']}" if version["detail"] else ""),
                f"{ref} · Revision {version['rev']} · {version['date']}",
            )
        )
    draft = prepare_handoff(
        Scope(target, tuple(key for key, _, _ in base) + tuple(selection)), records
    )
    sections = []
    for section in draft.sections:
        content = "\n\n".join(f"{r.text}\n[{r.locator}]" for r in section.records)
        sections.append(f"{section.title}\n{content or section.gap}")
    return {
        "text": "\n\n".join(sections),
        "excluded": sum(key not in selection for key in available),
        "unavailable": len(missing),
    }


def review_inputs(db, project, task, *, allow_changed_task=False):
    graph = read(db, project)
    state = snapshot(db, project, graph=graph)
    item = state["tasks"].get(task)
    if (
        not item
        or not item["current"]
        or (not allow_changed_task and "task_changed" in item["gaps"])
    ):
        raise HTTPException(409, "assignment_unavailable")
    available, missing, options = {}, [], []
    for key, (ref, rev, label) in candidates(graph, task, item["current"]).items():
        version = resolve(graph, ref, rev)
        if rev is None or not version or version != resolve(graph, ref):
            missing.append(key)
            options.append({"id": key, "label": label, "available": False})
        else:
            available[key] = (ref, version)
            options.append(
                {
                    "id": key,
                    "label": label,
                    "title": version["text"],
                    "revision": version["rev"],
                    "date": version["date"],
                    "available": True,
                }
            )
    stamp = hashlib.sha256(
        json.dumps([graph["stamp"], state["revision"], task]).encode()
    ).hexdigest()
    return state, item, stamp, available, missing, options


def reviewed(inputs, selection):
    state, item, stamp, available, missing, _ = inputs
    if selection.stamp != stamp or any(
        key not in available for key in selection.evidence
    ):
        raise HTTPException(409, "review_again")
    if len(set(selection.evidence)) != len(selection.evidence):
        raise HTTPException(422, "duplicate_evidence")
    # Server order keeps the same selected records reproducible.
    selected = [key for key in available if key in selection.evidence]
    draft = render(state, item, selected, stamp, available, missing)
    approval_stamp = hashlib.sha256(
        json.dumps([stamp, selected, draft], sort_keys=True).encode()
    ).hexdigest()
    return dict(draft, review=approval_stamp), selected


def router(connect):
    api = APIRouter(prefix="/api/dashboard")

    @contextmanager
    def inputs(project, task):
        with closing(connect()) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            yield review_inputs(db, project, task)

    @api.get("/{project}/tasks/{task}/handoff")
    def options(project: UUID, task: str):
        with inputs(project, task) as (state, item, stamp, _, _, evidence):
            return {
                "stamp": stamp,
                "evidence": evidence,
                "project": state["name"],
                "task": item["task"]["text"],
                "worker": item["current"]["worker"],
                "revision": item["current"]["revision"],
            }

    @api.post("/{project}/tasks/{task}/handoff")
    def preview(project: UUID, task: str, selection: Selection):
        with inputs(project, task) as current:
            return reviewed(current, selection)[0]

    return api
