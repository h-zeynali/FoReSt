"""Readers for approved document bytes with one-based line locators."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath


@dataclass(frozen=True)
class DocumentFormat:
    label: str
    read_lines: Callable[[bytes], list[str]]


def utf8_lines(raw: bytes) -> list[str]:
    text = raw.decode("utf-8-sig")
    if "\x00" in text:
        raise ValueError("binary text")
    return text.splitlines(keepends=True)


FORMATS = {
    "md": DocumentFormat("Markdown (.md)", utf8_lines),
    "txt": DocumentFormat("Plain text (.txt)", utf8_lines),
}


def extension(path: str) -> str:
    return PurePosixPath(path).suffix.lower().removeprefix(".")


def selected(source, path: str) -> bool:
    return extension(path) in source["formats"]
