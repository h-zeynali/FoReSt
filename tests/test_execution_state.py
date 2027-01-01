from concurrent.futures import ThreadPoolExecutor

from test_capture import TEXT, client
from test_interpretations import capture
from test_linked_knowledge import create_task, post, record
from test_scope import HEADER, setup
from test_sessions import A, transition
from test_sources import decide, register
from test_tasks import command

URL = "/api/execution-state"
PLAN = {
    "action": "assign",
    "owner": "Sam",
    "worker": "Lin",
    "role": "person",
    "scope": "Inspect",
    "exclusions": "No purchase",
    "deliverable": "Report",
    "criteria": ["Safe"],
    "next_step": "Inspect roof",
}


def state(api):
    response = api.get(URL)
    response.raise_for_status()
    return response.json()


def request(api, task, **change):
    current = state(api)
    return command(
        task=task, previous=current["revision"], stamp=current["stamp"], **change
    )


def apply(api, task, change, status=200):
    response = api.post(URL, json=request(api, task, **change))
    assert response.status_code == status, response.text
    return response.json()


def task_for(api, scoped, name):
    project = next(
        p
        for p in api.get("/api/projects").json()
        if p["project_id"] == scoped.headers[HEADER]
    )
    return "t:" + create_task(api, project, capture(api, name)["id"], name)["task"]


def report(key):
    return {
        "action": "report",
        "progress": "reported",
        "checks": [{"result": "pass", "evidence": key}],
        "next_step": "Review",
    }


def review(action):
    return {"action": action, "reason": "Run 7 inspected"}


def test_offline_projects_reassignment_and_replay(tmp_path):
    path = tmp_path / "db"
    api, home, work = setup(path)
    assert api.get(URL).status_code == 422
    transition(work, 0, "start", packet=A).raise_for_status()
    focus = work.get("/api/sessions").json()
    for name in ("Family", "Learning"):
        project = api.post("/api/projects", json=command(name=name)).json()["events"][0]
        scoped = client(path)
        scoped.headers[HEADER] = project["project_id"]
        key = task_for(api, scoped, "Read")
        saved = apply(scoped, key, PLAN | {"next_step": "", "blocker": "Await book"})
        assert (
            saved["revision"] == 1
            and saved["tasks"][key]["current"]["blocker"] == "Await book"
        )
    task = task_for(api, home, "Visit")
    other = task_for(api, work, "Build")
    assert state(home)["revision"] == 0 and state(work)["revision"] == 0
    apply(work, task, PLAN, 409)
    apply(home, task, PLAN | {"dependencies": [other]}, 422)
    for patch in (
        {"approved": False},
        {"approved": 1},
        {"scope": " "},
        {"next_step": ""},
        {"criteria": ["X", " X"]},
    ):
        apply(home, task, PLAN | patch, 422)
    initial = request(home, task, **PLAN)
    first = home.post(URL, json=initial).json()
    assert first["revision"] == 1 and home.post(URL, json=initial).json() == first
    for patch in ({"worker": "Joe"}, command()):
        assert home.post(URL, json=initial | patch).status_code == 409
    updated = apply(home, task, PLAN | {"role": "team", "worker": TEXT})
    assert updated["revision"] == 2
    entry = updated["tasks"][task]
    assert entry["history"][0]["worker"] == "Lin"
    assert entry["current"]["worker"] == TEXT and entry["current"]["assignment"] == 2
    reopened = client(path)
    reopened.headers[HEADER] = home.headers[HEADER]
    assert state(reopened) == updated
    assert work.get("/api/sessions").json() == focus
    assert task not in state(work)["tasks"]
    edit = command(
        action="edit",
        task=task[2:],
        previous=entry["task"]["rev"],
        fields={"title": "New private title", "project_id": None},
    )
    api.post("/api/tasks", json=edit).raise_for_status()
    hidden = state(home)
    assert hidden["tasks"][task] is None
    assert "Lin" not in str(hidden) and "New private title" not in str(hidden)


def test_competing_assignments_and_done_task(tmp_path):
    path = tmp_path / "db"
    api, _, work = setup(path)
    task = task_for(api, work, "Build")
    evidence = record(work, "test", "Activity", "Run 7")
    first = request(work, task, **PLAN)

    def write(worker):
        scoped = client(path)
        scoped.headers[HEADER] = work.headers[HEADER]
        return scoped.post(URL, json=first | command(worker=worker)).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(write, ["A", "B"])) == [200, 409]
    saved = apply(work, task, report(evidence))
    assert saved["revision"] == 2
    project = api.get("/api/projects").json()[0]
    edited = command(
        action="edit",
        task=task[2:],
        previous=saved["tasks"][task]["task"]["rev"],
        fields={
            "title": "Build",
            "status": "done",
            "project": project["name"],
            "project_id": project["project_id"],
            "project_revision": project["seq"],
        },
    )
    api.post("/api/tasks", json=edited).raise_for_status()
    entry = state(work)["tasks"][task]
    assert entry["task"]["detail"] == "done" and not entry["accepted"]
    assert entry["gaps"] == ["task_changed"]
    apply(work, task, review("verify"), 409)
    assert apply(work, task, PLAN)["tasks"][task]["gaps"] == ["no_report"]


def test_failed_merge_partial_and_stale_checks(tmp_path):
    api, home, work = setup(tmp_path / "db")
    task = task_for(api, work, "Run")
    key = record(work, "test", "Test", "run 7")
    private = record(home, "evidence", "Private", "Visit")
    apply(work, task, PLAN | {"criteria": ["Rate", "CRC"]})
    stale = request(work, task, **PLAN)
    record(work, "pr", "PR 3", "abc")
    assert work.post(URL, json=stale).status_code == 409
    apply(work, task, report(key), 422)
    base = report(key) | {"progress": "merged"}
    for check, code in (
        ({"result": "pass"}, 422),
        ({"result": "pass", "evidence": private}, 409),
    ):
        apply(work, task, base | {"checks": [check] * 2}, code)
    failed = base | {
        "checks": [{"result": "fail", "evidence": key}, {"result": "unknown"}]
    }
    item = apply(work, task, failed)["tasks"][task]
    assert item["current"]["progress"] == "merged" and not item["accepted"]
    assert item["gaps"] == ["fail", "unknown", "missing"]
    apply(work, task, review("verify"), 409)
    apply(work, task, review("accept"), 409)
    apply(work, task, review("return"))
    passed = base | {"checks": base["checks"] * 2}
    apply(work, task, passed | {"blocker": "Stop"})
    apply(work, task, review("verify"), 409)
    apply(work, task, passed)
    apply(work, task, review("accept"), 409)
    verified = apply(work, task, review("verify"))["tasks"][task]
    assert not verified["accepted"]
    accepted = apply(work, task, review("accept"))["tasks"][task]
    assert accepted["accepted"]
    post(
        work, action="record", record=key, kind="test", text="New test", detail="run 8"
    )
    stale = state(work)["tasks"][task]
    assert stale["gaps"] == ["changed"] and not stale["accepted"]
    assert stale["current"]["checks"][0]["reference"]["detail"] == "run 7"
    assert stale["current"]["action"] == "accept"


def test_dependency_chain_and_reassignment(tmp_path):
    api, _, work = setup(tmp_path / "db")
    a, b, c = [task_for(api, work, name) for name in ("A", "B", "C")]
    proof = record(work, "evidence", "Success", "Notes")
    apply(work, c, PLAN | {"dependencies": [b]})
    apply(work, b, PLAN | {"dependencies": [a]})
    apply(work, a, PLAN | {"dependencies": [c]}, 422)
    apply(work, a, PLAN)
    apply(work, b, report(proof))
    apply(work, b, review("verify"), 409)
    for task in (a, b, c):
        apply(work, task, report(proof))
        apply(work, task, review("verify"))
        assert apply(work, task, review("accept"))["tasks"][task]["accepted"]
    items = apply(work, a, PLAN | {"worker": "Next", "role": "ai"})["tasks"]
    assert all(not t["accepted"] for t in items.values())
    assert items[b]["waiting"] == [a] and items[c]["waiting"] == [b]
    assert "dependency_changed" in items[c]["gaps"]


def test_disconnected_source_masks_review_history(tmp_path):
    api, home, _ = setup(tmp_path / "db")
    task = task_for(api, home, "Visit")
    (tmp_path / "private.md").write_text("Private", encoding="utf-8")
    source = decide(api, register(api, tmp_path).json()).json()
    path = "/api/sources/" + source["id"]
    imported = api.post(
        path + "/import",
        json={
            "approved": True,
            "generation": source["generation"],
            "path": "private.md",
            "first": 1,
            "last": 1,
            "digest": source["files"]["private.md"]["digest"],
        },
    ).json()["id"]
    body = command(
        source=imported,
        activity="Checks",
        previous=0,
        kind="observation",
        text="Private finding",
    )
    home.post("/api/context/items", json=body).raise_for_status()
    apply(home, task, PLAN)
    apply(home, task, report("k:" + body["id"]))
    apply(home, task, review("verify"))
    assert apply(home, task, review("accept"))["tasks"][task]["accepted"]
    latest = api.get("/api/sources").json()[0]
    api.post(
        path + "/lifecycle",
        json=command(generation=latest["generation"], action="disable"),
    ).raise_for_status()
    data = state(home)
    assert all(v not in str(data) for v in ("Private", "private.md", imported))
    assert not data["tasks"][task]["accepted"]
    assert data["tasks"][task]["gaps"] == ["unavailable"]
