"""Bounded lexical search of approved Markdown checkpoints."""

from pathlib import PurePosixPath
from typing import Annotated

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from selection import tokens

FILES_PER_SEARCH = 24
RESULTS_PER_SEARCH = 50
SNIPPET_LENGTH = 500


class Search(BaseModel):
    model_config = ConfigDict(extra="forbid")
    generation: Annotated[int, Field(strict=True, ge=0)]
    approved: StrictBool
    query: Annotated[str, Field(min_length=1, max_length=160)]
    path: Annotated[str, Field(min_length=1, max_length=2048)] | None = None


def search(source, item, read):
    if (
        not item.approved
        or source["state"] != "active"
        or source["needs_scan"]
        or not source.get("scanned")
        or item.generation != source["generation"]
    ):
        raise HTTPException(409, "review_again")
    words = set(tokens(item.query))
    if not words:
        raise HTTPException(422, "search_terms_required")
    if item.path is not None and item.path not in source["files"]:
        raise HTTPException(404, "file_missing")

    files = [
        (path, file)
        for path, file in sorted(source["files"].items())
        if (item.path is None or item.path == path)
        and PurePosixPath(path).suffix.lower() == ".md"
        and file.get("digest")
        and file["status"] not in ("missing", "unavailable")
    ]
    if item.path is not None and not files:
        raise HTTPException(409, "review_again")

    hits = []
    skipped = 0
    attempted = 0
    overflow = False
    for path, file in files[:FILES_PER_SEARCH]:
        attempted += 1
        try:
            lines = read(path, file["digest"])
        except HTTPException as error:
            if error.status_code not in (409, 422):
                raise
            skipped += 1
            continue
        for line_number, line in enumerate(lines, 1):
            if not words.issubset(tokens(line)):
                continue
            if len(hits) == RESULTS_PER_SEARCH:
                overflow = True
                break
            snippet = line.rstrip("\r\n")
            hits.append(
                {
                    "path": path,
                    "digest": file["digest"],
                    "line": line_number,
                    "text": snippet[:SNIPPET_LENGTH],
                    "truncated": len(snippet) > SNIPPET_LENGTH,
                }
            )
        if overflow:
            break

    return {
        "generation": item.generation,
        "matches": hits,
        "checked": attempted,
        "skipped": skipped,
        "limited": overflow or attempted < len(files),
    }
