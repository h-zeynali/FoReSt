"""Read-only local document sources. No filesystem access on registration or listing."""

import hashlib
import json
import os
import stat
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StrictBool, model_validator

from document_formats import FORMATS, extension, selected
from document_search import Search, search

LIMIT = 512 * 1024


class Source(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    root: str = Field(min_length=1, max_length=2048)
    kind: Literal["folder", "obsidian"]
    recursive: StrictBool
    formats: list[str] | None = Field(
        default=None, min_length=1, max_length=len(FORMATS)
    )

    @model_validator(mode="after")
    def validate_formats(self):
        if self.formats is not None and (
            len(set(self.formats)) != len(self.formats)
            or any(key not in FORMATS for key in self.formats)
            or (self.kind == "obsidian" and self.formats != ["md"])
        ):
            raise ValueError("invalid document formats")
        return self


class Choice(BaseModel):
    decision: Literal["approve", "reject", "postpone", "manual"]
    generation: int


class Read(BaseModel):
    generation: int
    path: str
    digest: str
    approved: StrictBool


class Import(Read):
    first: int = Field(ge=1)
    last: int = Field(ge=1)


class Change(BaseModel):
    generation: int
    approved: StrictBool
    action: Literal["edit", "disable", "enable", "archive", "restore", "move"]
    settings: Source | None = None
    previous: str | None = None
    target: str | None = None


def decode(data):
    """PR-004 registrations and capture locators remain valid without rewriting evidence."""
    source = json.loads(data)
    source.setdefault("formats", ["md"])
    source.setdefault("state", "active")
    source.setdefault("needs_scan", False)
    for path, entry in source["files"].items():
        entry.setdefault("origins", [f"{source['name']} [{source['id']}] / {path}"])
    return source


def refresh_candidates(files):
    by_digest = {}
    for path, f in files.items():
        if f["status"] == "new" and not f.get("linked"):
            by_digest.setdefault((extension(path), f["digest"]), []).append(path)
    for path, f in files.items():
        previous = f.pop("possible", [])
        if f["status"] == "missing":
            candidates = set(by_digest.get((extension(path), f.get("digest")), []))
            for candidate in previous:
                target = files.get(candidate, {})
                if (
                    extension(path) == extension(candidate)
                    and target.get("status") == "unchanged"
                    and target["digest"] == f.get("digest")
                    and not target.get("linked")
                ):
                    candidates.add(candidate)
            f["possible"] = sorted(candidates)


def confirm_move(source, previous, target):
    files = source["files"]
    old = files.get(previous, {})
    if (
        source["needs_scan"]
        or target not in old.get("possible", [])
        or not selected(source, previous)
        or not selected(source, target)
    ):
        raise HTTPException(409, "review_again")
    root = local_root(source["root"])
    try:
        # A missing ancestor must never cause a read through a substituted link.
        try:
            directory((root / previous).parent)
            (root / previous).lstat()
        except FileNotFoundError:
            pass
        else:
            raise HTTPException(409, "old_path_present")
        _, digest = contents(root / target)
    except OSError:
        raise HTTPException(409, "review_again")
    if digest != old["digest"] or digest != files[target]["digest"]:
        raise HTTPException(409, "review_again")
    files[target]["origins"].extend(old["origins"])
    files[target]["linked"] = True
    del files[previous]
    refresh_candidates(files)
    return f"{previous} -> {target} · SHA256 {digest}"


def change_source(source, item):
    state = source["state"]
    if not item.approved or item.generation != source["generation"]:
        raise HTTPException(409, "review_again")
    action = item.action
    transitions = {
        "active": {
            "disable": "disabled",
            "archive": "archived",
            "edit": "active",
            "move": "active",
        },
        "disabled": {"enable": "active", "archive": "archived", "edit": "disabled"},
        "archived": {"restore": "disabled"},
    }
    if action not in transitions[state]:
        raise HTTPException(409, "invalid_transition")
    detail = ""
    if action == "edit":
        settings = item.settings
        if not settings or not settings.name.strip() or settings.kind != source["kind"]:
            raise HTTPException(422, "invalid_settings")
        root = str(local_root(settings.root))
        before = {k: source[k] for k in ("name", "root", "recursive", "formats")}
        after = {
            "name": settings.name,
            "root": root,
            "recursive": settings.recursive,
            "formats": sorted(settings.formats or source["formats"]),
        }
        if before == after:
            raise HTTPException(422, "no_changes")
        detail = json.dumps([before, after], ensure_ascii=False)
        if root != source["root"] or settings.recursive != source["recursive"]:
            source.update(files={}, blocked=[], needs_scan=True)
            source.pop("scanned", None)
        elif settings.name != source["name"]:
            for path, entry in source["files"].items():
                entry["origins"].insert(
                    0,
                    f"{settings.name} [{source['id']}:{source['generation']}] / {path}",
                )
        if before["formats"] != after["formats"]:
            source["needs_scan"] = True
        source.update(after)
    elif action == "move":
        detail = confirm_move(source, item.previous, item.target)
    else:
        source["needs_scan"] = True
    source["state"] = transitions[state][action]
    source["generation"] += 1
    return detail


def now():
    return datetime.now(UTC).isoformat()


def local_root(raw):
    root = Path(raw)
    if (
        not root.is_absolute()
        or raw.replace("\\", "/").startswith("//")
        or not root.name
        or ".." in root.parts
        or "\x00" in raw
        or any(":" in p or p.endswith((" ", ".")) for p in root.parts[1:])
    ):
        raise HTTPException(422, "local_folder_required")
    return root


def checked(path):
    info = path.lstat()
    if (
        stat.S_ISLNK(info.st_mode)
        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise OSError("linked path")
    return info


def directory(path):
    for part in (*reversed(path.parents), path):
        if not stat.S_ISDIR(checked(part).st_mode):
            raise OSError("not directory")


def contents(path):
    directory(path.parent)
    info = checked(path)
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_HIDDEN:
        raise OSError("hidden")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > LIMIT:
        raise OSError("unsupported file")
    with path.open("rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise OSError("file replaced")
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise OSError("file too large")
    return raw, hashlib.sha256(raw).hexdigest()


def scan(source):
    root = local_root(source["root"])
    directory(root)
    old = source["files"]
    files = {}
    pending = [root]
    blocked = []
    while pending:
        folder = pending.pop()
        try:
            directory(folder)
            children = list(folder.iterdir())
        except OSError:
            if folder == root:
                raise
            blocked.append(folder.relative_to(root).as_posix())
            continue
        for path in children:
            if path.name.startswith("."):
                continue
            key = path.relative_to(root).as_posix()
            try:
                info = checked(path)
                if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_HIDDEN:
                    raise OSError("hidden")
                if stat.S_ISDIR(info.st_mode):
                    if source["recursive"]:
                        pending.append(path)
                elif selected(source, key):
                    raw, digest = contents(path)
                    previous = old.get(key, {})
                    status = (
                        "new"
                        if not previous.get("digest")
                        else "unchanged"
                        if previous["digest"] == digest
                        else "changed"
                    )
                    files[key] = {
                        "status": status,
                        "digest": digest,
                        "size": len(raw),
                        "modified": info.st_mtime_ns,
                        "checked": now(),
                    }
            except OSError:
                blocked.append(key)
                if selected(source, key):
                    files[key] = {**old.get(key, {}), "status": "unavailable"}
    for key, prior in old.items():
        if key not in files:
            if not selected(source, key):
                files[key] = {**prior, "status": "unavailable"}
                continue
            failed = any(key == p or key.startswith(p + "/") for p in blocked)
            files[key] = {**prior, "status": "unavailable" if failed else "missing"}
    for key, f in files.items():
        previous = old.get(key, {})
        if "origins" in previous:
            f["origins"] = previous["origins"]
        else:
            f["origins"] = [
                f"{source['name']} [{source['id']}:{source['generation']}] / {key}"
            ]
        if previous.get("linked"):
            f["linked"] = True
    refresh_candidates(files)
    source.update(files=files, blocked=sorted(blocked), scanned=now(), needs_scan=False)
    return "partial" if blocked else "complete"


def review(source, item):
    file = source["files"].get(item.path)
    if (
        not item.approved
        or source["state"] != "active"
        or source["needs_scan"]
        or item.generation != source["generation"]
        or not file
        or not selected(source, item.path)
        or file["status"] in ("missing", "unavailable")
        or file["digest"] != item.digest
    ):
        raise HTTPException(409, "review_again")
    try:
        raw, digest = contents(local_root(source["root"]) / item.path)
        if item.digest != digest:
            raise HTTPException(409, "review_again")
        return FORMATS[extension(item.path)].read_lines(raw)
    except (OSError, ValueError):
        raise HTTPException(422, "unreadable")


def router(connect):
    api = APIRouter(prefix="/api/sources")

    def get(db, sid):
        row = db.execute("SELECT data FROM sources WHERE id=?", (sid,)).fetchone()
        if not row:
            raise HTTPException(404, "unknown_source")
        return decode(row[0])

    def persist(db, source, event, detail=""):
        source["history"].append({"event": event, "time": now(), "detail": detail})
        db.execute(
            "UPDATE sources SET data=? WHERE id=?", (json.dumps(source), source["id"])
        )

    def store():
        db = connect()
        db.execute(
            "CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY,data TEXT NOT NULL)"
        )
        return db

    @api.get("")
    def registry():
        with closing(store()) as db:
            return [
                decode(r[0])
                for r in db.execute("SELECT data FROM sources ORDER BY rowid DESC")
            ]

    @api.get("/formats")
    def formats():
        return {key: fmt.label for key, fmt in FORMATS.items()}

    @api.post("")
    def register(item: Source):
        root = local_root(item.root)
        if not item.name.strip():
            raise HTTPException(422, "name")
        source = dict(
            item.model_dump(),
            id=str(uuid4()),
            files={},
            blocked=[],
            generation=0,
            state="active",
            needs_scan=False,
            history=[{"event": "registered", "time": now()}],
        )
        source["root"] = str(root)
        source["formats"] = sorted(item.formats or ["md"])
        with closing(store()) as db, db:
            db.execute(
                "INSERT INTO sources VALUES(?,?)", (source["id"], json.dumps(source))
            )
        return source

    @api.post("/{sid}/lifecycle")
    def lifecycle(sid: str, item: Change):
        with closing(store()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            source = get(db, sid)
            detail = change_source(source, item)
            persist(db, source, item.action, detail)
            return source

    @api.post("/{sid}/scan")
    def decide(sid: str, item: Choice):
        with closing(store()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            source = get(db, sid)
            if source["state"] != "active" or item.generation != source["generation"]:
                raise HTTPException(409, "review_again")
            source["generation"] += 1
            event = item.decision
            if event == "approve":
                try:
                    event = scan(source)
                except OSError:
                    source["needs_scan"] = True
                    event = "failed"
            persist(db, source, event)
            return source

    @api.post("/{sid}/search")
    def find(sid: str, item: Search):
        with closing(store()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            source = get(db, sid)

            def read(path, digest):
                return review(
                    source,
                    Read(
                        generation=item.generation,
                        approved=True,
                        path=path,
                        digest=digest,
                    ),
                )

            result = search(source, item, read)
            persist(db, source, "search", f"Checked {result['checked']} files")
            return result

    @api.post("/{sid}/preview")
    def preview(sid: str, item: Read):
        with closing(store()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            source = get(db, sid)
            lines = review(source, item)
            persist(db, source, "preview", item.path)
            return lines

    @api.post("/{sid}/import")
    def save(sid: str, item: Import):
        with closing(store()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            source = get(db, sid)
            lines = review(source, item)
            if not item.first <= item.last <= len(lines):
                raise HTTPException(422, "range")
            text = "".join(lines[item.first - 1 : item.last])
            if not text.strip() or len(text) > 50000:
                raise HTTPException(422, "excerpt")
            origins = source["files"][item.path]["origins"]
            suffix = f" · L{item.first}-{item.last} · SHA256 {item.digest}"
            for locator in origins:
                existing = db.execute(
                    "SELECT id FROM captures WHERE origin=?", (locator + suffix,)
                ).fetchone()
                if existing:
                    return {"id": existing[0]}
            origin = origins[0] + suffix
            cid = str(uuid4())
            db.execute(
                "INSERT INTO captures(id,text,created_at,origin) VALUES(?,?,?,?)",
                (cid, text, now(), origin),
            )
            persist(db, source, "import", f"{item.path} · L{item.first}-{item.last}")
            return {"id": cid}

    return api
