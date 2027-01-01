from test_capture import TEXT, client
from test_interpretations import capture
from test_scope import HEADER, setup
from test_sources import decide, register
from test_tasks import command

URL = "/api/linked-knowledge"


def graph(api):
    result = api.get(URL)
    result.raise_for_status()
    return result.json()


def post(api, **params):
    body = command(stamp=graph(api)["stamp"], **params)
    result = api.post(URL, json=body)
    result.raise_for_status()
    return result.json(), "r:" + body["id"]


def record(api, kind, text, detail=""):
    return post(api, action="record", kind=kind, text=text, detail=detail)[1]


def link(api, source, target, relation="supports"):
    return post(api, action="link", source=source, target=target, relation=relation)[0]


def create_task(api, project, source, title):
    fields = {
        "title": title,
        "project": project["name"],
        "project_id": project["project_id"],
        "project_revision": project["seq"],
    }
    return api.post(
        "/api/tasks", json=command(action="create", capture=source, tasks=[fields])
    ).json()[0]


def test_trace_revisions_and_replay(tmp_path):
    path = tmp_path / "db"
    api, home, work = setup(path)
    assert api.get(URL).status_code == 422
    before = graph(work)
    body = command(
        stamp=before["stamp"],
        action="record",
        kind="decision",
        text=TEXT,
        detail="Cost",
    )
    for patch in (
        {"approved": False},
        {"approved": 1},
        {"detail": " "},
        {"text": "  "},
    ):
        assert work.post(URL, json=body | patch).status_code == 422
    assert graph(work) == before
    first = work.post(URL, json=body).json()
    decision = "r:" + body["id"]
    assert work.post(URL, json=body).json() == first
    assert work.post(URL, json=body | {"text": "other"}).status_code == 409
    assert work.post(URL, json=body | command()).status_code == 409
    requirement = record(work, "requirement", "10G")
    data = link(work, decision, requirement)
    edge = data["links"][0]
    assert edge["source_rev"] == data["nodes"][decision]["versions"][0]["rev"]
    assert edge["target_rev"] == data["nodes"][requirement]["versions"][0]["rev"]
    data, _ = post(
        work,
        action="record",
        record=decision,
        kind="decision",
        text="Use B",
        detail="Faster",
    )
    old, new = data["nodes"][decision]["versions"]
    assert old["text"] == TEXT and old["detail"] == "Cost" and new["detail"] == "Faster"
    assert old["date"] and new["date"] and data["links"] == [edge]
    removed, _ = post(work, action="remove", link=edge["seq"])
    assert removed["links"][0]["removed"]
    restored = link(work, decision, requirement)
    assert restored["links"][1]["source_rev"] == new["rev"]
    assert restored["links"][0] == removed["links"][0]
    restarted = client(path)
    restarted.headers[HEADER] = work.headers[HEADER]
    assert graph(restarted) == restored
    assert graph(home)["nodes"] == {}
    assert work.get("/api/context").json() == {"items": [], "packs": []}


def test_project_boundaries_and_moved_task(tmp_path):
    api, home, work = setup(tmp_path / "db")
    source = capture(api, "Details")["id"]
    project = api.get("/api/projects").json()[0]
    task = create_task(api, project, source, "Measure A")
    task_key = "t:" + task["task"]
    item = record(work, "feature", "Transfer")
    other = record(home, "feature", "Private")
    data = link(work, item, task_key)
    assert data["nodes"][task_key]["versions"][0]["text"] == "Measure A"
    assert task_key not in graph(home)["nodes"]
    for target, code in ((other, 409), (item, 422), (task_key, 409)):
        body = command(
            stamp=data["stamp"],
            action="link",
            source=item,
            target=target,
            relation="supports",
        )
        assert work.post(URL, json=body).status_code == code
    rename = command(
        project_id=project["project_id"], previous=project["seq"], name="Work 2"
    )
    api.post("/api/projects", json=rename).raise_for_status()
    assert graph(work)["nodes"] == data["nodes"]
    task_edit = command(
        action="edit",
        task=task["task"],
        previous=task["seq"],
        fields={"title": "Now private", "project_id": None},
    )
    api.post("/api/tasks", json=task_edit).raise_for_status()
    gap = graph(work)
    assert gap["nodes"][task_key] is None
    assert "private" not in str(gap).lower() and "Measure A" not in str(gap)


def test_revocation_masks_both_directions(tmp_path):
    api, home, work = setup(tmp_path / "db")
    (tmp_path / "secret.md").write_text("Sensitive", encoding="utf-8")
    source = decide(api, register(api, tmp_path).json()).json()
    url = "/api/sources/" + source["id"]
    imported = api.post(
        url + "/import",
        json={
            "generation": source["generation"],
            "path": "secret.md",
            "first": 1,
            "last": 1,
            "digest": source["files"]["secret.md"]["digest"],
            "approved": True,
        },
    ).json()["id"]
    body = command(
        source=imported,
        activity="Lab",
        previous=0,
        kind="observation",
        text="Private observation",
    )
    work.post("/api/context/items", json=body).raise_for_status()
    ref = "k:" + body["id"]
    item = record(work, "test", "CRC", "run 7")
    visible = link(work, item, ref)
    assert "Private observation" in str(visible)
    assert ref not in graph(home)["nodes"]
    # The source predates the task's project assignment.
    task = api.post(
        "/api/tasks",
        json=command(
            action="create", capture=imported, tasks=[{"title": "Before assignment"}]
        ),
    ).json()[0]
    project = api.get("/api/projects").json()[0]
    api.post(
        "/api/tasks",
        json=command(
            action="edit",
            task=task["task"],
            previous=task["seq"],
            fields={
                "title": "Sensitive task",
                "project_id": project["project_id"],
                "project_revision": project["seq"],
                "project": project["name"],
            },
        ),
    ).raise_for_status()
    visible = graph(work)
    assert "Before assignment" not in str(visible)
    assert "Sensitive task" in str(visible)
    latest = api.get("/api/sources").json()[0]
    api.post(
        url + "/lifecycle",
        json={
            "generation": latest["generation"],
            "action": "disable",
            "approved": True,
        },
    ).raise_for_status()
    gap = graph(work)
    assert gap["nodes"][ref] is None and len(gap["links"]) == 1
    assert all(
        value not in str(gap)
        for value in ["secret.md", "Private observation", "Sensitive", imported]
    )
    for start, end in ((item, ref), (ref, item)):
        for stamp in (visible["stamp"], gap["stamp"]):
            request = command(
                stamp=stamp, action="link", source=start, target=end, relation="informs"
            )
            assert work.post(URL, json=request).status_code == 409
