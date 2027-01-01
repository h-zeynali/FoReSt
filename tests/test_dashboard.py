from test_execution_state import PLAN, apply, report, review, state, task_for
from test_linked_knowledge import record
from test_scope import HEADER, setup
from test_sessions import A, transition
from test_sources import decide, register
from test_tasks import command

URL = "/api/dashboard"


def portfolio(api, selected=None):
    response = api.get(URL, params={"selected": selected} if selected else None)
    response.raise_for_status()
    body = response.json()
    return body, {p["name"]: p for p in body["projects"]}


def finish(api, task, evidence):
    apply(api, task, report(evidence))
    apply(api, task, review("verify"))
    apply(api, task, review("accept"))


def test_portfolio_counts_drill_down_and_focus(tmp_path):
    api, home, work = setup(tmp_path / "db")
    for name in ("Family", "Learning"):
        api.post("/api/projects", json=command(name=name)).raise_for_status()
    home_id = home.headers[HEADER]
    work_id = work.headers[HEADER]
    transition(home, 0, "start", packet=A).raise_for_status()
    inspection = task_for(api, home, "Inspect roof")
    wiring = task_for(api, home, "Review wiring")
    lab = task_for(api, work, "Run FPGA checks")
    projects = api.get("/api/projects").json()
    project = next(p for p in projects if p["project_id"] == home_id)
    row = next(row for row in api.get("/api/tasks").json() if row["task"] == wiring[2:])
    api.post(
        "/api/tasks",
        json=command(
            action="edit",
            task=wiring[2:],
            previous=row["seq"],
            fields={
                "title": "Review wiring",
                "due": "2031-02-01",
                "project_id": home_id,
                "project_revision": project["seq"],
                "project": "Home",
            },
        ),
    ).raise_for_status()
    roof = record(home, "evidence", "Roof sound", "Visit 7")
    crc = record(work, "test", "CRC failed", "Run 8")
    apply(home, inspection, PLAN)
    apply(
        home,
        wiring,
        PLAN | {"dependencies": [inspection], "next_step": "Inspect cables"},
    )
    apply(work, lab, PLAN)
    apply(
        work,
        lab,
        report(crc)
        | {"progress": "merged", "checks": [{"result": "fail", "evidence": crc}]},
    )
    before = state(home), state(work), home.get("/api/sessions").json()
    data, summaries = portfolio(api, home_id)
    assert set(summaries) == {"Home", "Work", "Family", "Learning"}
    assert data["focus"]["project"] == home_id and data["focus"]["activity"] == "A"
    assert summaries["Home"]["counts"]["blocked"] == 1
    assert (
        summaries["Work"]["counts"]["accepted"] == 0
        and summaries["Work"]["counts"]["review"] == 1
    )
    assert all("tasks" not in p for n, p in summaries.items() if n != "Home")
    assert "CRC failed" not in str(data) and "Roof sound" not in str(data)
    detail = api.get(URL + "/" + work_id).json()
    assert detail["tasks"][0]["progress"] == "merged"
    assert detail["tasks"][0]["checks"][0]["check"]["reference"]["detail"] == "Run 8"
    assert "Inspect roof" not in str(detail)
    assert before == (state(home), state(work), home.get("/api/sessions").json())

    finish(home, inspection, roof)
    _, summaries = portfolio(api, home_id)
    detail = summaries["Home"]
    assert detail["counts"]["accepted"] == 1 and detail["counts"]["pending"] == 1
    assert detail["next"]["id"] == wiring and detail["next"]["due"] == "2031-02-01"
    assert detail["deadline"]["id"] == wiring
    assert (
        detail["verified"]["id"] == inspection
        and detail["verified"]["verified"]["date"]
    )
    assert detail["acceptance"]["acceptance"]["current"]
    assert portfolio(work)[0]["focus"]["project"] == home_id
    assert api.post(URL, json={}).status_code == 405


def test_disconnected_source_updates_dashboard_without_scan(tmp_path):
    api, home, _ = setup(tmp_path / "db")
    home_id = home.headers[HEADER]
    task = task_for(api, home, "Inspect")
    (tmp_path / "private.md").write_text("Private reading", encoding="utf-8")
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
    )
    imported.raise_for_status()
    item = command(
        source=imported.json()["id"],
        activity="Visit",
        previous=0,
        kind="observation",
        text="Private observation",
    )
    home.post("/api/context/items", json=item).raise_for_status()
    apply(home, task, PLAN)
    finish(home, task, "k:" + item["id"])
    _, projects = portfolio(api, home_id)
    assert projects["Home"]["counts"]["accepted"] == 1
    current = api.get("/api/sources").json()[0]
    api.post(
        path + "/lifecycle",
        json=command(generation=current["generation"], action="disable"),
    ).raise_for_status()
    data, projects = portfolio(api, home_id)
    summary = projects["Home"]
    assert summary["counts"]["accepted"] == 0 and summary["counts"]["review"] == 1
    assert (
        summary["verified"] is None
        and not summary["acceptance"]["acceptance"]["current"]
    )
    assert summary["tasks"][0]["checks"][0]["check"]["freshness"] == "unavailable"
    assert all(
        v not in str(data)
        for v in ("Private observation", "private.md", imported.json()["id"])
    )
