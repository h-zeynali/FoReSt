"""Deterministic, local ranking of immutable pack members."""

import re
import unicodedata
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

RecordId = Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]
PREFER = {
    "question": {"fact", "observation"},
    "resume": {"decision", "question"},
    "compare": {"decision", "proposal"},
}


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    purpose: Literal["question", "resume", "compare"] = "question"
    terms: str | None = Field(default=None, max_length=50000)
    coverage: Literal["minimal", "standard", "comprehensive"] = "standard"
    include: list[RecordId] = Field(default_factory=list)
    pin: list[RecordId] = Field(default_factory=list)
    exclude: list[RecordId] = Field(default_factory=list)
    competing: list[RecordId] = Field(default_factory=list)


def tokens(text):
    key = (
        unicodedata.normalize("NFC", text)
        .casefold()
        .translate(str.maketrans({"\u064a": "\u06cc", "\u0643": "\u06a9"}))
    )
    return re.findall(r"\w+(?:\.\w+)*(?:\+\+)?", key)


def rank(members, prompt, options: Selection):
    """Return one decision per revision. Only matches and explicit picks seed expansion."""
    terms = tokens(prompt if options.terms is None else options.terms)
    phrase = " ".join(terms)
    keywords = set(terms)
    pins = set(options.pin)
    excluded = set(options.exclude)
    required = pins | set(options.include) | set(options.competing)
    if required & excluded or not (required | excluded) <= members.keys():
        raise HTTPException(422, "invalid_selection")

    ordered = []
    for rev, item in members.items():
        words = tokens(item["text"])
        matches = sorted(keywords.intersection(words))
        exact = bool(phrase and f" {phrase} " in f" {' '.join(words)} ")
        preferred = item["kind"] in PREFER[options.purpose]
        priority = (rev not in pins, not exact, -len(matches), not preferred, rev)
        if rev in excluded:
            reason = "excluded"
        elif rev in pins:
            reason = "pinned"
        elif rev in required:
            reason = "included"
        elif matches:
            reason = "phrase" if exact else "terms"
        elif options.purpose == "resume" and not terms:
            reason = "resume"
        else:
            reason = "unmatched"
        ordered.append(
            (
                priority,
                {
                    "rev": rev,
                    "reason": reason,
                    "matches": matches,
                    "required": rev in required,
                    "preferred": preferred,
                },
            )
        )

    ranked = [decision for _, decision in sorted(ordered)]
    sources = {
        members[d["rev"]]["source"]
        for d in ranked
        if d["reason"] not in ("unmatched", "excluded")
    }
    for decision in ranked:
        if not sources or decision["reason"] != "unmatched":
            continue
        item = members[decision["rev"]]
        if options.coverage == "comprehensive":
            decision["reason"] = "coverage"
        elif (
            options.coverage == "standard"
            and item["source"] in sources
            and item["kind"] in ("decision", "question")
        ):
            decision["reason"] = "related"
    return ranked
