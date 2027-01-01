"""Assemble a manual request from reviewed SQLite snapshots, without file reads."""

import hashlib
import json
import re
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from selection import RecordId, Selection, rank
from sources import decode

LIMITS = {"minimal": 2000, "standard": 6000, "comprehensive": 16000}
PURPOSES = {
    "question": "Answer a question",
    "resume": "Resume work",
    "compare": "Compare decisions",
}
SessionField = Literal[
    "objective",
    "completed",
    "pending",
    "decisions",
    "problems",
    "stopping",
    "next_action",
]


class Quote(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    rev: RecordId
    first: RecordId
    last: RecordId
    path: bool = False


class Options(Selection):
    limit: int | None = Field(default=None, ge=1, le=1000000)
    output: str = Field(default="", max_length=4000)
    checkpoint: RecordId | None = None
    fields: list[SessionField] = Field(default_factory=list)
    compare: RecordId | None = None
    quotes: list[Quote] = Field(default_factory=list)


class RequestText(BaseModel):
    pack: RecordId
    prompt: str = Field(max_length=50000)
    provider: str | None = Field(default=None, max_length=120)
    model: str | None = Field(default=None, max_length=120)


class Preview(RequestText):
    model_config = ConfigDict(extra="forbid")
    selection: Options


def has_table(db, name):
    return db.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()


def read_pack(db, pack_id):
    pack = (
        has_table(db, "context_packs")
        and db.execute("SELECT * FROM context_packs WHERE id=?", (pack_id,)).fetchone()
    )
    if not pack:
        raise HTTPException(404, "pack_missing")
    rows = db.execute(
        """SELECT * FROM pack_members LEFT JOIN knowledge_revisions USING(rev)
                         WHERE pack=? ORDER BY rev""",
        (pack_id,),
    )
    members = {row["rev"]: row for row in rows}
    if any(row["activity"] != pack["activity"] for row in members.values()):
        raise HTTPException(409, "evidence_missing")
    return pack, members


def session_section(db, pack, options):
    if not options.checkpoint and not options.fields:
        return ""
    row = (
        has_table(db, "activity_log")
        and db.execute(
            "SELECT * FROM activity_log WHERE seq=? AND activity=?",
            (options.checkpoint, pack["activity"]),
        ).fetchone()
    )
    if not row or not options.fields:
        raise HTTPException(422, "invalid_checkpoint")
    packet = json.loads(row["packet"])
    lines = [f"Session #{row['seq']} · {row['recorded']}"]
    if row["recorded"] > pack["created_at"]:
        lines.append("Recorded after the selected pack.")
    if packet.get("version") and packet["version"] != pack["version"]:
        lines.append(f"Session references a different version ({packet['version']}).")
    for field in dict.fromkeys(options.fields):
        label = field.replace("_", " ").capitalize()
        lines.append(f"{label}: {packet.get(field) or '[Not recorded]'}")
    return "\n".join(lines)


def changes(db, pack, members, options):
    if not options.compare:
        return ""
    other, previous = read_pack(db, options.compare)
    if other["activity"] != pack["activity"] or other["id"] == pack["id"]:
        raise HTTPException(422, "invalid_comparison")
    before = {item["id"]: rev for rev, item in previous.items()}
    after = {item["id"]: rev for rev, item in members.items()}
    lines = []
    for key, rev in after.items():
        if rev in options.exclude:
            continue
        if key not in before:
            lines.append(f"Added K{rev}")
        elif before[key] != rev:
            lines.append(f"Revised K{before[key]} -> K{rev}")
    for key, rev in before.items():
        if key not in after:
            lines.append(f"Removed K{rev} (historical)")
    summary = "\n".join(lines) or "No visible changes"
    return f"Changes · v{other['version']} to v{pack['version']}\n{summary}"


def imported_path(db, origin):
    """Only expose the stored relative locator for a still permitted source scope."""
    locator = origin.rsplit(" · L", 1)[0]
    match = re.search(r"\[([0-9a-f-]{36})(?::\d+)?\] / (.+)$", locator)
    if match and has_table(db, "sources"):
        row = db.execute("SELECT data FROM sources WHERE id=?", (match[1],)).fetchone()
        if row:
            source = decode(row["data"])
            if source["state"] == "active" and not source["needs_scan"]:
                for entry in source["files"].values():
                    if locator in entry["origins"] and entry["status"] not in (
                        "missing",
                        "unavailable",
                    ):
                        return match[2]
    raise HTTPException(409, "source_unavailable")


def excerpts(db, members, options):
    ranges = {}
    for quote in options.quotes:
        if quote.rev not in members or quote.rev in options.exclude:
            raise HTTPException(422, "invalid_selection")
        source = members[quote.rev]["source"]
        key = (source, quote.first, quote.last)
        block = ranges.setdefault(key, {"parents": [], "path": False})
        if quote.rev not in block["parents"]:
            block["parents"].append(quote.rev)
        block["path"] |= quote.path
    rendered = []
    for index, ((source, first, last), block) in enumerate(ranges.items(), 1):
        row = db.execute(
            "SELECT text,origin FROM captures WHERE id=?", (source,)
        ).fetchone()
        if not row:
            raise HTTPException(409, "source_unavailable")
        lines = row["text"].splitlines(keepends=True)
        if not first <= last <= len(lines):
            raise HTTPException(422, "invalid_range")
        label = "Capture"
        if row["origin"] != "quick_capture":
            path = imported_path(db, row["origin"])
            label = "Historical excerpt" + (f" · {path}" if block["path"] else "")
        parents = ", ".join(f"K{rev}" for rev in block["parents"])
        text = "".join(lines[first - 1 : last])
        rendered.append(
            f"[E{index}] {label} for {parents} · lines {first}-{last}\n{text}"
        )
    return rendered


def assemble(db, draft: RequestText, options: Options):
    pack, members = read_pack(db, draft.pack)
    quotes = excerpts(db, members, options)
    choices = options.model_copy(
        update={"include": options.include + [q.rev for q in options.quotes]}
    )
    ranked = rank(members, draft.prompt, choices)
    limit = options.limit or LIMITS[options.coverage]
    heading = f"Purpose: {PURPOSES[options.purpose]} · {pack['activity']} · Version {pack['version']}"
    start = [heading, session_section(db, pack, options)]
    end = [*quotes, changes(db, pack, members, options)]
    if options.output.strip():
        end.append("Desired output\n" + options.output)
    end.append("Prompt\n" + draft.prompt)
    start = list(filter(None, start))
    end = list(filter(None, end))
    size = len("\n\n".join(start + end))
    blocks = {}
    for decision in ranked:
        rev = decision["rev"]
        item = members[rev]
        flag = " · Competing claim" if rev in options.competing else ""
        if decision["reason"] == "related":
            flag += " · Related by capture"
        blocks[rev] = f"[K{rev}] {item['kind'].capitalize()}{flag}\n{item['text']}"

    # Explicit selections reserve space first. Display in rank order after budgeting.
    chosen = set()
    for decision in sorted(ranked, key=lambda d: not d["required"]):
        rev = decision["rev"]
        if decision["reason"] in ("excluded", "unmatched"):
            continue
        cost = len(blocks[rev]) + 2
        if not decision["required"] and size + cost > limit:
            decision["reason"] = "budget"
            continue
        chosen.add(rev)
        size += cost
    selected = [d["rev"] for d in ranked if d["rev"] in chosen]
    material = "\n\n".join(start + [blocks[r] for r in selected] + end)
    manifest = {
        "rules": 1,
        "renderer": 1,
        "pack": pack["id"],
        "activity": pack["activity"],
        "version": pack["version"],
        "options": options.model_dump(),
        "selected": selected,
        "sources": {str(r): members[r]["source"] for r in selected},
        "decisions": ranked,
        "size": len(material),
        "limit": limit,
    }
    review = {"manifest": manifest, "material": material}
    binding = dict(
        review, provider=draft.provider, model=draft.model, prompt=draft.prompt
    )
    stamp = hashlib.sha256(json.dumps(binding, sort_keys=True).encode()).hexdigest()
    return dict(
        review,
        stamp=stamp,
        blocked=len(material) > limit
        or not (selected or options.fields or options.compare),
    )
