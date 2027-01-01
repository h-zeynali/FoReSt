"""Read-only portfolio and task drill-downs derived from scoped execution data."""

from collections import Counter
from contextlib import closing
from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter

from execution_state import snapshot
from linked_knowledge import read
from projects import history
from scope import Scope, exists
from tasks import project_columns

GROUPS = ("pending", "review", "blocked", "accepted", "unavailable")
REVIEW_GAPS = {
    "task_changed",
    "fail",
    "unknown",
    "changed",
    "dependency_changed",
    "missing",
    "unavailable",
}


def focused_session(db):
    if not exists(db, "activity_log"):
        return None
    last = db.execute(
        "SELECT seq, activity, action, recorded FROM activity_log ORDER BY seq DESC LIMIT 1"
    ).fetchone()
    if not last or last["action"] == "pause":
        return None
    project, activity = Scope(db, None).bindings.get(
        last["activity"], (None, last["activity"])
    )
    return {
        "project": project,
        "activity": activity,
        "revision": last["seq"],
        "date": last["recorded"],
    }


def task_row(db, project, key, task, titles):
    if not task:
        return {"id": key, "group": "unavailable"}
    source = task["task"]
    entry = task["current"]
    date = source["date"]
    due = db.execute(
        "SELECT due FROM task_events WHERE seq=? AND project_id=?",
        (source["rev"], project),
    ).fetchone()
    row = {
        "id": key,
        "title": source["text"],
        "task_revision": source["rev"],
        "task_status": source["detail"],
        "task_date": date,
        "due": due["due"] if due else None,
        "group": "blocked" if source["detail"] == "blocked" else "pending",
    }
    if not entry:
        return row

    action = entry["action"]
    gaps = task["gaps"]
    waiting = task["waiting"]
    if task["accepted"]:
        group = "accepted"
    elif "blocked" in gaps or waiting or source["detail"] == "blocked":
        group = "blocked"
    elif action != "assign" or REVIEW_GAPS.intersection(gaps):
        group = "review"
    else:
        group = "pending"
    history = [*task["history"], entry]
    accepted = next((e for e in reversed(history) if e["action"] == "accept"), None)
    verified = (
        next((e for e in reversed(history) if e["action"] == "verify"), None)
        if task["accepted"] or (task["ready"] and action == "verify")
        else None
    )
    row.update(
        {
            "group": group,
            "revision": entry["revision"],
            "recorded": entry["date"],
            "stage": action,
            "progress": entry.get("progress"),
            "reported_at": entry.get("reported_at"),
            "owner": entry["owner"],
            "worker": entry["worker"],
            "role": entry["role"],
            "next_step": entry["next_step"],
            "blocker": entry["blocker"],
            "gaps": gaps,
            "dependencies": [
                {"id": k, "title": titles.get(k), "waiting": k in waiting}
                for k in entry["dependencies"]
            ],
            "checks": [
                {"criterion": criterion, "check": check}
                for criterion, check in zip(
                    entry["criteria"],
                    entry.get("checks", [None] * len(entry["criteria"])),
                    strict=True,
                )
            ],
            "verified": {"revision": verified["revision"], "date": verified["date"]}
            if verified
            else None,
            "acceptance": {
                "revision": accepted["revision"],
                "date": accepted["date"],
                "current": task["accepted"],
            }
            if accepted
            else None,
        }
    )
    return row


def compact(row):
    return {
        k: row[k]
        for k in (
            "id",
            "title",
            "group",
            "due",
            "revision",
            "owner",
            "worker",
            "next_step",
            "blocker",
            "verified",
            "acceptance",
        )
        if k in row
    }


def dashboard(db, project, *, detail=False):
    graph = read(db, project)
    state = snapshot(db, project, graph=graph)
    titles = {k: t["task"]["text"] for k, t in state["tasks"].items() if t}
    rows = [
        task_row(db, state["project"], key, task, titles)
        for key, task in state["tasks"].items()
    ]
    assigned_tasks = project_columns(db)
    for key, node in graph["nodes"].items():
        if (
            key in state["tasks"]
            or node is not None
            or not key.startswith("t:")
            or not assigned_tasks
        ):
            continue
        latest = db.execute(
            "SELECT project_id FROM task_events WHERE task=? ORDER BY seq DESC LIMIT 1",
            (key[2:],),
        ).fetchone()
        if latest and latest["project_id"] == state["project"]:
            rows.append({"id": key, "group": "unavailable"})
    rows.sort(
        key=lambda r: (r.get("due") or "9999", r.get("title", "").casefold(), r["id"])
    )
    counts = Counter(r["group"] for r in rows)
    # If all remaining work is blocked, surface its blocker with its task.
    upcoming = next(
        (
            r
            for r in rows
            if r.get("next_step", "").strip() and r["group"] in ("review", "pending")
        ),
        None,
    )
    if not upcoming:
        upcoming = next((r for r in rows if r["group"] == "blocked"), None)
    deadline = next(
        (r for r in rows if r.get("due") and r["group"] != "accepted"), None
    )
    latest_verified = max(
        (r for r in rows if r.get("verified")),
        key=lambda r: r["verified"]["revision"],
        default=None,
    )
    latest_accepted = max(
        (r for r in rows if r.get("acceptance")),
        key=lambda r: r["acceptance"]["revision"],
        default=None,
    )
    summary = {
        "id": state["project"],
        "name": state["name"],
        "revision": state["revision"],
        "as_of": state["as_of"],
        "counts": {c: counts[c] for c in GROUPS},
        "next": compact(upcoming) if upcoming else None,
        "deadline": compact(deadline) if deadline else None,
        "verified": compact(latest_verified) if latest_verified else None,
        "acceptance": compact(latest_accepted) if latest_accepted else None,
    }
    if detail:
        summary["tasks"] = rows
    return summary


def router(connect):
    api = APIRouter(prefix="/api/dashboard")

    @api.get("")
    def portfolio(selected: UUID | None = None):
        with closing(connect()) as db:
            db.execute("BEGIN")
            current = {}
            for project in history(db):
                current.setdefault(project["project_id"], project["name"])
            keys = sorted(current, key=lambda key: current[key].casefold())
            return {
                "projects": [
                    dashboard(db, key, detail=key == str(selected)) for key in keys
                ],
                "focus": focused_session(db),
                "checked_at": datetime.now(UTC).isoformat(),
            }

    @api.get("/{project}")
    def project_dashboard(project: UUID):
        with closing(connect()) as db:
            db.execute("BEGIN")
            return dashboard(db, project, detail=True)

    return api
