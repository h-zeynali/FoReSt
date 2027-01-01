import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright
from test_browser import server
from test_capture import client
from test_interpretations import capture
from test_tasks import command

URL = "/api/projects"
TASKS = "/api/tasks"
NAME = "\u062e\u0627\u0646\u0647\u200c\u0645\u0627 2027"


def test_registry(tmp_path):
    api = client(tmp_path / "db")
    create = command(name="Cafe\u0301  One")
    for patch in [
        {"approved": False},
        {"approved": 1},
        {"name": "   "},
        {"name": "\u200c"},
        {"name": "a\nb"},
        {"name": "x" * 121},
        {"previous": 1},
    ]:
        assert api.post(URL, json=create | patch).status_code == 422
    assert api.get(URL).json() == []
    saved = api.post(URL, json=create).json()
    assert saved["events"][0]["name"] == create["name"]
    assert api.post(URL, json=create).json() == saved
    assert api.post(URL, json=create | {"name": NAME}).status_code == 409
    assert (
        api.post(URL, json=command(name=" CAF\u00c9 one ")).json()["detail"]
        == "duplicate_name"
    )
    second = api.post(URL, json=command(name=NAME)).json()
    rename = command(project_id=saved["project_id"], previous=1, name=NAME)
    assert api.post(URL, json=rename).status_code == 409
    change = rename | {"name": "Lab"}
    result = api.post(URL, json=change).json()
    assert result["project_id"] == saved["project_id"] != second["project_id"]
    assert api.post(URL, json=change).json() == result
    assert api.post(URL, json=rename | command(name="Old")).status_code == 409
    assert api.post(URL, json=create).json() == result
    assert client(tmp_path / "db").get(URL).json() == result["events"]
    assert result["events"][1:] == second["events"]


def test_duplicate_writers(tmp_path):
    path = tmp_path / "db"
    api = client(path)
    assert api.get(URL).json() == []

    def write(name):
        return client(path).post(URL, json=command(name=name)).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(write, ["Team A", "team  A"])) == [200, 409]
    assert len(api.get(URL).json()) == 1


def test_explicit_links(tmp_path):
    api = client(tmp_path / "db")
    original = capture(api, "Visit")
    fields = {"title": "Compare homes", "project": NAME}
    create = command(action="create", capture=original["id"], tasks=[fields])
    legacy = api.post(TASKS, json=create).json()[0]
    assert api.get(URL).json() == []
    project = api.post(URL, json=command(name=NAME)).json()["project_id"]
    assert api.get(TASKS).json() == [legacy]
    ref = fields | {"project_id": project, "project_revision": 1}
    for patch, status in [
        ({"project": "Other"}, 409),
        ({"project_revision": None}, 422),
        ({"project_id": str(uuid4())}, 409),
    ]:
        batch = create | command(tasks=[ref, ref | patch])
        assert api.post(TASKS, json=batch).status_code == status
    assert api.get(TASKS).json() == [legacy]
    saved = api.post(TASKS, json=create | command(tasks=[ref])).json()
    assert saved[0]["project_id"] == project and saved[1]["project_id"] is None
    assert api.post(TASKS, json=create).json() == saved
    changed = api.post(
        URL, json=command(project_id=project, previous=1, name="New house")
    ).json()
    edit = command(
        action="edit", task=saved[0]["task"], previous=saved[0]["seq"], fields=ref
    )
    assert api.post(TASKS, json=edit).status_code == 409
    assert api.post(TASKS, json=edit | {"fields": fields}).status_code == 409
    assert api.get(TASKS).json() == saved
    more = capture(api, "Visit again")
    link = command(
        action="link", task=edit["task"], previous=edit["previous"], capture=more["id"]
    )
    linked = api.post(TASKS, json=link).json()[0]
    assert linked["project_id"] == project
    current = ref | {
        "project": "New house",
        "project_revision": changed["events"][0]["seq"],
    }
    revised = api.post(
        TASKS, json=edit | {"fields": current, "previous": linked["seq"]}
    ).json()[0]
    removed = api.post(
        TASKS,
        json=edit
        | command(
            previous=revised["seq"], fields={"title": "Compare", "project_id": None}
        ),
    ).json()
    assert removed[0]["project_id"] is None and removed[1] == revised
    assert removed[-2:] == saved


def test_project_picker(tmp_path):
    api = client(tmp_path / "inbox.sqlite3")
    original = capture(api, "Housing goals")
    with server(tmp_path) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("FOREST_BROWSER") or None)
        page = browser.new_page(viewport={"width": 390, "height": 820})
        page.set_default_timeout(5000)
        page.goto(url)

        def click(text):
            page.get_by_role("button", name=text, exact=True).click()

        click("Layout direction")
        click("Create tasks")
        page.get_by_label("Task title").fill("Inspect house")
        click("Choose project")
        click("+ New project")
        page.get_by_label("Project name").fill(NAME)
        page.get_by_role("dialog", name="Choose project").get_by_role(
            "button", name="Cancel"
        ).click()
        assert api.get(URL).json() == []
        click("+ New project")
        page.get_by_label("Project name").fill(NAME)

        def lost(route):
            route.fetch()
            route.abort()

        page.route("**/api/projects", lost, times=1)
        click("Create project")
        expect(page.get_by_role("alert")).to_contain_text("unconfirmed")
        click("Create project")
        expect(page.get_by_label("Project", exact=True)).to_have_value(NAME)
        expect(page.get_by_label("Task title")).to_have_value("Inspect house")
        assert api.get(TASKS).json() == []
        click("Review changes")
        click("Approve changes")
        expect(page.locator("article .task-summary").first).to_contain_text(NAME)
        click("Close")
        click("Projects")
        dialog = page.get_by_role("dialog")
        dialog.get_by_role("button", name=NAME).click()
        expect(dialog.get_by_text("Inspect house")).to_be_visible()
        assert dialog.evaluate("e=>e.scrollWidth<=e.clientWidth")
        click("Rename project")
        page.get_by_label("Project name").fill("House 42")
        click("Save new name")
        expect(dialog.get_by_text("Name history (2)")).to_be_visible()
        click("Back to projects")
        click("+ New project")
        page.get_by_label("Project name").fill("HOUSE  42")
        click("Create project")
        expect(page.get_by_role("alert")).to_contain_text("already uses")
        page.reload()
        click("Tasks")
        expect(dialog.locator(".task-summary").first).to_contain_text("House 42")
        dialog.get_by_text("Change history (1)").click()
        expect(dialog.locator("details .task-summary")).to_contain_text(NAME)
        click("Edit task")
        click("Unassign")
        click("Choose project")
        page.get_by_label("Search projects").fill("house")
        page.get_by_role("button", name="House 42 Select").click()
        expect(page.get_by_label("Project", exact=True)).to_have_value("House 42")
        click("Review changes")
        latest = api.get(URL).json()[0]
        assert latest["seq"] == 2
        api.post(
            URL,
            json=command(
                project_id=latest["project_id"], previous=latest["seq"], name="Moved"
            ),
        ).raise_for_status()
        click("Approve changes")
        expect(dialog.get_by_role("status")).to_contain_text("Project changed")
        click("Back")
        click("Choose project")
        page.get_by_role("button", name="Moved Linked").click()
        click("Review changes")
        click("Approve changes")
        expect(dialog.locator(".task-summary").first).to_contain_text("Moved")
        assert api.get("/api/captures").json() == [original]
        assert len(api.get(URL).json()) == 3
        browser.close()
