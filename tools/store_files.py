"""
tools/store_files.py — the one way an owner module reads a store's file on behalf of a caller.

Mark 3 moves every per-user store from a file into a database, one owner module at a time.
Each owner's public readers (`read_schedules`, `read_log_day`, ...) are built on these four
functions, so their missing-file and bad-file behaviour is the same everywhere and is written in
one place. Callers never import this module; they call the owner.

The rule every reader follows: a MISSING file is not an error and gives the empty value. A file
that exists but cannot be read or parsed gives the empty value too, unless `strict=True`, in
which case the underlying OSError / ValueError / YAMLError is raised — for the callers that must
tell "nothing stored" from "stored and unreadable" (fail-closed checks, medication, finance).
"""

import json
from pathlib import Path
from typing import Any

import yaml


def read_text_file(path: Path, *, strict: bool = False) -> str | None:
    """The file's text; None when it is missing, or (non-strict) cannot be read."""
    if not path.exists():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        if strict:
            raise
        return None


def read_json_file(path: Path, *, strict: bool = False) -> Any | None:
    """The parsed JSON (any type); None when missing, or (non-strict) unreadable or invalid."""
    text = read_text_file(path, strict=strict)
    if text is None:
        return None
    try:
        return json.loads(text)
    except ValueError:
        if strict:
            raise
        return None


def read_yaml_dict(path: Path, *, strict: bool = False) -> dict:
    """The parsed YAML mapping; {} when missing, empty, not a mapping, or (non-strict) unreadable
    or invalid."""
    text = read_text_file(path, strict=strict)
    if text is None:
        return {}
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError:
        if strict:
            raise
        return {}
    return data if isinstance(data, dict) else {}


def read_lines(path: Path, *, strict: bool = False) -> list[str] | None:
    """The file's lines (str.splitlines); None when missing or (non-strict) unreadable."""
    text = read_text_file(path, strict=strict)
    return None if text is None else text.splitlines()
