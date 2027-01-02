"""Assemble a manual request from reviewed SQLite snapshots, without file reads."""

import hashlib
import json
import re
from typing import Literal
from uuid import UUID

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


class ExchangeExcerpt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID
    # A deliberate null selects the prompt. Never default a missing reply to it.
    response_id: UUID | None
    start: int = Field(strict=True, ge=0)
    end: RecordId


class Options(Selection):
    entity: UUID | None = Field(default=None, strict=False)
    extra_packs: list[RecordId] = Field(default_factory=list, max_length=9)
    limit: int | None = Field(default=None, ge=1, le=1000000)
    output: str = Field(default="", max_length=4000)
    checkpoint: RecordId | None = None
    fields: list[SessionField] = Field(default_factory=list)
    compare: RecordId | None = None
    quotes: list[Quote] = Field(default_factory=list)
    exchanges: list[ExchangeExcerpt] = Field(default_factory=list, max_length=100)

    def snapshot_options(self):
        # Match the original option shape for pre-D snapshots and retries.
        return self.model_dump(
            mode="json",
            exclude={
                key
                for key in ("entity", "exchanges", "extra_packs")
                if not getattr(self, key)
            },
        )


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


def pack_entity_links(db, pack_id):
    return linked_pack_rows(db, [pack_id])


def linked_pack_rows(db, pack_ids, entity=None):
    if not pack_ids or not has_table(db, "capture_entity_events"):
        return []
    return db.execute(
        """SELECT DISTINCT p.pack,e.id,e.kind,e.name,e.detail,l.capture,l.seq
           FROM pack_members p JOIN knowledge_revisions k ON k.rev=p.rev
           JOIN json_each(?) allowed ON allowed.value=p.pack
           JOIN capture_entity_events l ON l.capture=k.source
           JOIN entities e ON e.id=l.entity
           WHERE (? IS NULL OR e.id=?) AND l.action<>'unlink' AND l.seq=(
               SELECT MAX(h.seq) FROM capture_entity_events h
               WHERE h.capture=l.capture AND h.entity=l.entity)
           ORDER BY e.name_key,e.kind,e.detail_key,e.id,p.pack,l.seq""",
        (json.dumps(list(pack_ids)), entity, entity),
    ).fetchall()


def extra_pack_dependencies(db):
    if not has_table(db, "ai_assemblies"):
        return {}
    return {
        row["request_id"]: set(json.loads(row["packs"]))
        for row in db.execute(
            """SELECT request_id,json_extract(snapshot,'$.manifest.options.extra_packs') AS packs
               FROM ai_assemblies WHERE packs IS NOT NULL"""
        )
    }


def pack_group(db, anchor, extra, scope):
    ids = [anchor, *sorted(extra)]
    if len(ids) > 10 or len(set(ids)) != len(ids):
        raise HTTPException(422, "invalid_pack_group")
    if not scope or not set(ids) <= scope.packs():
        raise HTTPException(404, "pack_missing")
    group = [read_pack(db, pack_id) for pack_id in ids]
    if len({pack["activity"] for pack, _ in group}) != len(ids):
        raise HTTPException(422, "one_pack_per_activity")
    return group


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
        if (
            row["origin"].startswith("Unverified AI response ")
            and " · Review " in row["origin"]
            and " · L" not in row["origin"]
        ):
            label = "Unverified AI response"
        elif row["origin"] != "quick_capture":
            path = imported_path(db, row["origin"])
            label = "Historical excerpt" + (f" · {path}" if block["path"] else "")
        parents = ", ".join(f"K{rev}" for rev in block["parents"])
        text = "".join(lines[first - 1 : last])
        rendered.append(
            f"[E{index}] {label} for {parents} · lines {first}-{last}\n{text}"
        )
    return rendered


def prior_exchanges(db, activity, selections):
    """Resolve immutable prompt or reply ranges. Never expand a previous assembly."""
    if not selections:
        return []
    if not has_table(db, "ai_requests"):
        raise HTTPException(409, "exchange_unavailable")
    rendered = []
    multi_pack = extra_pack_dependencies(db)
    seen = set()
    for part in selections:
        if str(part.request_id) in multi_pack:
            raise HTTPException(422, "multi_pack_exchange_unavailable")
        key = (part.request_id, part.response_id, part.start, part.end)
        if key in seen:
            raise HTTPException(422, "duplicate_exchange")
        seen.add(key)
        row = db.execute(
            """SELECT p.version, r.prompt, r.approved_at, a.text, a.received_at
               FROM ai_requests r JOIN context_packs p ON p.id = r.pack
               LEFT JOIN ai_responses a ON a.request_id = r.id AND a.id = ?
               WHERE r.id = ? AND p.activity = ?""",
            (
                str(part.response_id) if part.response_id else None,
                str(part.request_id),
                activity,
            ),
        ).fetchone()
        if not row or (part.response_id and row["text"] is None):
            raise HTTPException(409, "exchange_unavailable")
        if part.response_id:
            label = f"Unverified AI response · received {row['received_at']}"
            text = row["text"]
        else:
            label = f"Prior prompt · approved {row['approved_at']}"
            text = row["prompt"]
        excerpt = text[part.start : part.end]
        if part.end > len(text) or not excerpt.strip():
            raise HTTPException(422, "invalid_range")
        rendered.append(
            f"[H{len(rendered) + 1}] {label} · Version {row['version']} · quoted data\n{excerpt}"
        )
    return rendered


def assemble(db, draft: RequestText, options: Options, scope=None):
    if options.extra_packs and not options.entity:
        raise HTTPException(422, "entity_required_for_pack_group")
    group = (
        pack_group(db, draft.pack, options.extra_packs, scope)
        if options.extra_packs
        else [read_pack(db, draft.pack)]
    )
    pack = group[0][0]
    members = {rev: row for _, rows in group for rev, row in rows.items()}
    provenance = (
        {
            rev: {
                "id": p["id"],
                "activity": scope.display(p["activity"]),
                "version": p["version"],
            }
            for p, rows in group
            for rev in rows
        }
        if options.extra_packs
        else {}
    )
    links = []
    if options.entity:
        if options.checkpoint or options.fields or options.compare or options.exchanges:
            raise HTTPException(422, "entity_selection_requires_pack_evidence")
        links = [
            row
            for p, _ in group
            for row in pack_entity_links(db, p["id"])
            if row["id"] == str(options.entity)
        ]
        if not links:
            raise HTTPException(409, "entity_link_unavailable")
        sources = {row["capture"] for row in links}
        members = {rev: row for rev, row in members.items() if row["source"] in sources}
    quotes = excerpts(db, members, options)
    choices = options.model_copy(
        update={"include": options.include + [q.rev for q in options.quotes]}
    )
    ranked = rank(members, draft.prompt, choices)
    if options.entity:
        for decision in ranked:
            if decision["reason"] not in ("pinned", "included", "excluded"):
                decision["reason"] = "entity_link"
    limit = options.limit or LIMITS[options.coverage]
    activity = scope.display(pack["activity"]) if scope else pack["activity"]
    heading = (
        f"Purpose: {PURPOSES[options.purpose]} · {activity} · Version {pack['version']}"
    )
    start = [heading, session_section(db, pack, options)]
    end = [*quotes, changes(db, pack, members, options)]
    end.extend(prior_exchanges(db, pack["activity"], options.exchanges))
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
        if provenance:
            source_pack = provenance[rev]
            flag += f" · {source_pack['activity']} · v{source_pack['version']} · Pack {source_pack['id']}"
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
        "renderer": 2 if options.exchanges else 1,
        "pack": pack["id"],
        "activity": activity,
        "version": pack["version"],
        "options": options.snapshot_options(),
        "selected": selected,
        "sources": {str(r): members[r]["source"] for r in selected},
        "decisions": ranked,
        "size": len(material),
        "limit": limit,
    }
    if links:
        manifest["entity"] = {
            key: links[0][key] for key in ("id", "kind", "name", "detail")
        }
        manifest["entity_links"] = {row["capture"]: row["seq"] for row in links}
    if provenance:
        manifest["member_packs"] = {str(rev): provenance[rev] for rev in selected}
    review = {"manifest": manifest, "material": material}
    binding = dict(
        review, provider=draft.provider, model=draft.model, prompt=draft.prompt
    )
    stamp = hashlib.sha256(json.dumps(binding, sort_keys=True).encode()).hexdigest()
    return dict(
        review,
        stamp=stamp,
        blocked=len(material) > limit
        or not (selected or options.fields or options.compare or options.exchanges),
    )
