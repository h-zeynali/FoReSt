"""Read-only local Markdown sources. No filesystem access on registration or listing."""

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
from pydantic import BaseModel, Field, StrictBool

LIMIT = 512 * 1024


class Source(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    root: str = Field(min_length=1, max_length=2048)
    kind: Literal["folder", "obsidian"]
    recursive: StrictBool


class Choice(BaseModel):
    decision: Literal["approve", "reject", "postpone", "manual"]
    generation: int


class Read(BaseModel):
    path: str
    digest: str
    approved: StrictBool


class Import(Read):
    first: int = Field(ge=1)
    last: int = Field(ge=1)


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
                elif path.suffix.lower() == ".md":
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
                if path.suffix.lower() == ".md":
                    files[key] = {**old.get(key, {}), "status": "unavailable"}
    for key, prior in old.items():
        if key not in files:
            failed = any(key == p or key.startswith(p + "/") for p in blocked)
            files[key] = {**prior, "status": "unavailable" if failed else "missing"}
    by_digest = {}
    for key, f in files.items():
        if f["status"] == "new":
            by_digest.setdefault(f["digest"], []).append(key)
    for f in files.values():
        f.pop("possible", None)
        if f["status"] == "missing":
            f["possible"] = by_digest.get(f.get("digest"), [])
    source.update(files=files, blocked=sorted(blocked), scanned=now())
    return "partial" if blocked else "complete"


def review(source, item):
    file = source["files"].get(item.path)
    if (
        not item.approved
        or not file
        or file["status"] in ("missing", "unavailable")
        or file["digest"] != item.digest
    ):
        raise HTTPException(409, "review_again")
    try:
        raw, digest = contents(local_root(source["root"]) / item.path)
        if item.digest != digest:
            raise HTTPException(409, "review_again")
        text = raw.decode("utf-8-sig")
        if "\x00" in text:
            raise HTTPException(422, "binary_note")
        return text.splitlines(keepends=True)
    except (OSError, UnicodeError):
        raise HTTPException(422, "unreadable")


def router(connect):
    api = APIRouter(prefix="/api/sources")

    def get(db, sid):
        row = db.execute("SELECT data FROM sources WHERE id=?", (sid,)).fetchone()
        if not row:
            raise HTTPException(404, "unknown_source")
        return json.loads(row[0])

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
                json.loads(r[0])
                for r in db.execute("SELECT data FROM sources ORDER BY rowid DESC")
            ]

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
            history=[{"event": "registered", "time": now()}],
        )
        source["root"] = str(root)
        with closing(store()) as db, db:
            db.execute(
                "INSERT INTO sources VALUES(?,?)", (source["id"], json.dumps(source))
            )
        return source

    @api.post("/{sid}/scan")
    def decide(sid: str, item: Choice):
        with closing(store()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            source = get(db, sid)
            if item.generation != source["generation"]:
                raise HTTPException(409, "review_again")
            source["generation"] += 1
            event = item.decision
            if event == "approve":
                try:
                    event = scan(source)
                except OSError:
                    event = "failed"
            persist(db, source, event)
            return source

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
            origin = f"{source['name']} [{sid}] / {item.path} · L{item.first}-{item.last} · SHA256 {item.digest}"
            existing = db.execute(
                "SELECT id FROM captures WHERE origin=?", (origin,)
            ).fetchone()
            if existing:
                return {"id": existing[0]}
            cid = str(uuid4())
            db.execute(
                "INSERT INTO captures(id,text,created_at,origin) VALUES(?,?,?,?)",
                (cid, text, now(), origin),
            )
            persist(db, source, "import", f"{item.path} · L{item.first}-{item.last}")
            return {"id": cid}

    return api
