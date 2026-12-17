"""
tools/diarist.py — Diarist module tools.

Provides journal and archive tools for the Diarist agent.

Journal: freeform daily entries (one file per day, multiple entries per file).
Archive: append-only categorized records (books, films, music, experiences, ideas, places, etc.)

All data is Sensitive-tier, local-only, 600 permissions enforced at write time.
Persona-scoped. Every session belongs to exactly one persona.
"""

import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path

from core.persona import PersonaError, persona_data_dir, persona_scope, resolve_persona
from core.background import run_background
from tools.record_rules import RELATIVE_REFERENCES

_ROOT = Path(__file__).parent.parent


def _journal_dir() -> Path:
    return persona_data_dir() / "journal"


def _archive_dir() -> Path:
    return persona_data_dir() / "archive"


# ---------------------------------------------------------------------------
# Journal
# ---------------------------------------------------------------------------

def write_journal(text: str, entry_date: str = "", tags: list[str] | None = None) -> str:
    """
    Append a journal entry to the day's journal file.

    Args:
        entry_date: Date in YYYY-MM-DD format. Defaults to today if empty.
        text: Freeform journal text.
        tags: Optional list of tags (e.g. ["health", "reflection"]).

    Returns:
        Confirmation string.
    """
    if not entry_date:
        # The user's day (tools.logger.log_today), not the server's: the same file a default
        # write_log goes to, so one evening is never split across two dates.
        from tools.logger import log_today
        entry_date = log_today()
    else:
        # Same guard, same reasoning, as write_log's log_date check
        # (tools/logger.py, [DB-0809-12]) — and this is why it is here now. On
        # 2026-09-05 the Diarist filed the day's family-day entry to 2026-03-30.
        # write_log refused two hallucinated dates in the same session and the
        # third attempt landed correctly; write_journal had no guard, so the
        # journal entry went 159 days into the past and nothing said so. A
        # backfilled day or a session crossing midnight explains a few days;
        # nothing explains months.
        try:
            parsed = date.fromisoformat(entry_date)
        except ValueError:
            return (f"Error: entry_date {entry_date!r} is not a valid YYYY-MM-DD date. "
                    f"Omit it to default to today.")
        from tools.logger import log_today
        user_today = date.fromisoformat(log_today())
        drift_days = abs((parsed - user_today).days)
        if drift_days > 7:
            return (f"Error: entry_date {entry_date!r} is {drift_days} days from today "
                    f"({user_today.isoformat()}) — refused as a likely hallucinated "
                    f"date rather than a real backdate. Use the date from your clock "
                    f"line, or omit entry_date to default to today.")

    journal_dir = _journal_dir()
    journal_dir.mkdir(parents=True, exist_ok=True)
    journal_path = journal_dir / f"{entry_date}.json"

    existing: dict = {"date": entry_date, "entries": []}
    if journal_path.exists():
        with open(journal_path) as f:
            existing = json.load(f)

    existing["entries"].append({
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "text": text,
        "tags": tags or [],
    })

    with open(journal_path, "w") as f:
        json.dump(existing, f, indent=2)

    os.chmod(journal_path, 0o600)

    # See tools/logger.py — same reasoning. Persona resolved here, re-bound in
    # the worker thread, which carries no thread-local identity.
    _persona = resolve_persona()

    def _index() -> None:
        from core.memory import index_entry
        with persona_scope(_persona):
            index_entry(text=text, source="journal", entry_date=entry_date)

    run_background(_index, f"index journal {entry_date}")

    return f"Journal entry written to {journal_path}"


def read_journal(entry_date: str = "") -> dict:
    """
    Read journal entries for a given date.

    Args:
        entry_date: Date in YYYY-MM-DD format. Defaults to today if empty.

    Returns:
        Dict with 'date' and 'entries' list, or empty dict if no entry exists.
    """
    if not entry_date:
        from tools.logger import log_today
        entry_date = log_today()

    journal_path = _journal_dir() / f"{entry_date}.json"
    if not journal_path.exists():
        return {}

    with open(journal_path) as f:
        return json.load(f)


# Caps for read_journal_range. They match the read door's published caps (plan
# section 6) rather than sitting under them: a tool ceiling below the door's
# would make the door's cap a lie, and a tool with no ceiling of its own is
# unbounded the moment anything calls it directly.
#
# Unlike get_log_window's `max_entries`, 0 does NOT mean "no limit" here. That
# convention is what makes a read tool unbounded by default, and this is a
# research read over a store with no natural ceiling.
JOURNAL_RANGE_MAX_DAYS = 90
JOURNAL_RANGE_MAX_ENTRIES = 200
JOURNAL_RANGE_DEFAULT_ENTRIES = 50


def read_journal_range(start: str = "", end: str = "", max_entries: int = 0) -> dict:
    """
    Read journal entries across a date range.

    The sibling of read_journal, which takes one date. A single-date read cannot
    answer anything about how something is recorded over time — see
    `core/build/manifest.py`'s `answers` field, which marks read_journal as
    single-point for exactly that reason.

    Args:
        start: First date, YYYY-MM-DD, inclusive. Empty means as far back as the
               window ceiling allows from `end` — the widest this tool will
               serve, so a presence check finds the corpus if there is one.
        end:   Last date, YYYY-MM-DD, inclusive. Empty means the user's today
               (tools.logger.log_today — the day write_journal files under).
        max_entries: Cap on entries returned. 0 or less uses the default of 50;
               anything above 200 is capped at 200. When the window holds more,
               the MOST RECENT are kept — matching get_log_window, so the
               freshest material is the material that survives a truncation.

    Returns:
        A dict, always the same shape:
          start, end    the dates actually read, after any clamp
          days          [{date, entries}, ...] oldest first, days with no
                        journal file omitted
          day_count     days carrying entries
          entry_count   entries returned
          total_entries entries found in the window, before max_entries
          truncated     True when total_entries > entry_count
          note          "" or a sentence naming any clamp that was applied
          error         "" when the read succeeded

        A range spanning dates with no journal file is not an error — it returns
        an empty `days`. Nor is an unreadable or malformed day file: it is
        skipped, because one bad file must not cost the caller the whole window.

    Note on the argument names: `start`/`end`, not `start_date`/`end_date`.
    `core/build/manifest.py`'s `_SOURCES` table specifies this call as
    `{"start": "", "end": "", "max_entries": 40}` and the read door issues it
    verbatim; that file's own docstring records what a mismatched argument costs
    — a TypeError, `state: error`, and a source that reads as broken rather than
    as empty.
    """
    if max_entries is None or max_entries <= 0:
        max_entries = JOURNAL_RANGE_DEFAULT_ENTRIES
    max_entries = min(int(max_entries), JOURNAL_RANGE_MAX_ENTRIES)

    def _blank(resolved_start: str, resolved_end: str, error: str = "",
               note: str = "") -> dict:
        return {"start": resolved_start, "end": resolved_end, "days": [],
                "day_count": 0, "entry_count": 0, "total_entries": 0,
                "truncated": False, "note": note, "error": error}

    try:
        if end:
            last = date.fromisoformat(end)
        else:
            # The user's day (tools.logger.log_today), as write_journal files under — not the
            # server's date, which runs a day ahead between midnight and a later day start and
            # would put today's entries outside a default window's end (12-01 verification N3).
            from tools.logger import log_today
            last = date.fromisoformat(log_today())
    except ValueError:
        return _blank(start, end, error=f"end {end!r} is not an ISO date (YYYY-MM-DD).")

    note = ""
    if start:
        try:
            first = date.fromisoformat(start)
        except ValueError:
            return _blank(start, end,
                          error=f"start {start!r} is not an ISO date (YYYY-MM-DD).")
        if first > last:
            return _blank(start, last.isoformat(),
                          error=f"start {first.isoformat()} is after end {last.isoformat()}.")
    else:
        first = last - timedelta(days=JOURNAL_RANGE_MAX_DAYS - 1)

    span = (last - first).days + 1
    if span > JOURNAL_RANGE_MAX_DAYS:
        first = last - timedelta(days=JOURNAL_RANGE_MAX_DAYS - 1)
        note = (f"Window of {span} days narrowed to the most recent "
                f"{JOURNAL_RANGE_MAX_DAYS}, from {first.isoformat()}. "
                f"Call again with an earlier end date to read further back.")

    journal_dir = _journal_dir()
    days: list[dict] = []
    total = 0
    current = first
    while current <= last:
        path = journal_dir / f"{current.isoformat()}.json"
        if path.exists():
            try:
                payload = json.loads(path.read_text())
            except (OSError, ValueError):
                payload = None  # a damaged day is skipped, not fatal to the window
            if isinstance(payload, dict):
                entries = payload.get("entries")
                if isinstance(entries, list) and entries:
                    days.append({"date": current.isoformat(), "entries": entries})
                    total += len(entries)
        current += timedelta(days=1)

    if total > max_entries:
        # Keep the most recent `max_entries`, walking backwards from the newest
        # day and dropping whole days once the budget is spent.
        kept: list[dict] = []
        budget = max_entries
        for day in reversed(days):
            if budget <= 0:
                break
            entries = day["entries"]
            if len(entries) > budget:
                entries = entries[-budget:]
            kept.append({"date": day["date"], "entries": entries})
            budget -= len(entries)
        days = list(reversed(kept))
        dropped = total - max_entries
        note = (note + " " if note else "") + (
            f"{dropped} older entries not shown (showing the {max_entries} most "
            f"recent of {total}). Narrow the window or raise max_entries to see more."
        )

    returned = sum(len(day["entries"]) for day in days)
    return {
        "start": first.isoformat(),
        "end": last.isoformat(),
        "days": days,
        "day_count": len(days),
        "entry_count": returned,
        "total_entries": total,
        "truncated": total > returned,
        "note": note,
        "error": "",
    }


# ---------------------------------------------------------------------------
# Archive
# ---------------------------------------------------------------------------

def write_archive(category: str, item: dict | str | None = None) -> str:
    """
    Append an item to a category archive file.

    Args:
        category: Archive category (e.g. "books", "films", "music",
                  "experiences", "ideas", "places"). Lowercase, no spaces.
        item: Dict describing the item. Common fields vary by category:
              books — title, author, status (reading/read/abandoned), notes, rating
              films — title, director, year, notes, rating
              music — title, artist, notes
              experiences — description, date, location, notes
              ideas — text, tags
              places — name, location, visited_date, notes

    Returns:
        Confirmation string.
    """
    if item is None:
        item = {}
    elif isinstance(item, str):
        item = {"title": item}

    category = category.lower().strip().replace(" ", "_")

    # Names starting with "_" are not categories (custom-logs plan § 3.1): a store-wide file
    # there would otherwise be reachable through this tool. Nor is anything carrying a path
    # character: "../x" would write outside archive/ (Fable review, 2026-11-22).
    from tools.data_objects import safe_category
    if not safe_category(category):
        return (f"Not recorded: '{category}' is not an archive category — names starting "
                f"with '_' are reserved, and a name cannot contain a path.")

    # A category registered as one of the user's logs follows that log's identity rule
    # (tools/data_objects.py): a repeat still merges for a `thing`, every write is an entry
    # for an `occurrence` log, and a merged log writes to where its entries went. An
    # unregistered category takes the code below, unchanged.
    from tools import data_objects as _objects
    # A computed view (Medication taken today) takes no entries through this door either: a
    # dose filed here would be a second record of it, beside the ledger's (sweep ruling D11).
    view = _objects.resolve(category)
    if _objects.read_only(view):
        return _objects.read_only_refusal(view)
    registered = _objects.registered_category(category)
    if registered is not None:
        return _objects.archive_write(registered, item)

    archive_dir = _archive_dir()
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive_path = archive_dir / f"{category}.json"

    existing: list = []
    if archive_path.exists():
        with open(archive_path) as f:
            existing = json.load(f)

    # Dedup ([DB-0810-03] grants ruling, 2026-08-28): five specialists gained write_archive
    # in one pass, and an append-only store with six writers accumulates near-identical rows
    # — the same book filed at mention and again at completion. Identity is the entry's
    # natural key (title/name/text/description, case-insensitive). A match UPDATES the
    # existing row: new non-empty fields win, everything else is kept, nothing is deleted
    # (the archive-on-merge principle). An entry with no identity field appends as before.
    def _identity(d: dict) -> str:
        for k in ("title", "name", "text", "description"):
            v = d.get(k)
            if isinstance(v, str) and v.strip():
                return f"{k}:{v.strip().casefold()}"
        return ""

    key = _identity(item)
    if key:
        for row in existing:
            if isinstance(row, dict) and _identity(row) == key:
                for k, v in item.items():
                    if v not in (None, "", [], {}):
                        row[k] = v
                row["date_updated"] = date.today().isoformat()
                with open(archive_path, "w") as f:
                    json.dump(existing, f, indent=2)
                os.chmod(archive_path, 0o600)
                return (f"Updated the existing {key.split(':', 1)[0]}-matched entry in the "
                        f"{category} archive — fields merged, no duplicate added.")

    item["date_added"] = item.get("date_added") or date.today().isoformat()
    existing.append(item)

    with open(archive_path, "w") as f:
        json.dump(existing, f, indent=2)

    os.chmod(archive_path, 0o600)

    return f"Item added to {category} archive ({archive_path})"


def _read_archive_category(category: str) -> list:
    """
    Read all items in a category archive, raw.

    No longer a tool (Mike, 2026-11-22): models read through `read_data_object`, which
    applies each log's status, merge and read rule — a raw door beside it would bypass all
    four. This is that tool's reader for unregistered categories.

    Args:
        category: Archive category (e.g. "books", "films"). Lowercase.

    Returns:
        List of archive items, or empty list if category doesn't exist.

    Raises:
        ValueError for a name starting with "_" or carrying a path — not a category
        (custom-logs plan § 3.1).
    """
    category = category.lower().strip().replace(" ", "_")
    from tools.data_objects import safe_category
    if not safe_category(category):
        raise ValueError(f"'{category}' is not an archive category")
    archive_path = _archive_dir() / f"{category}.json"

    if not archive_path.exists():
        return []

    with open(archive_path) as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Tool schemas
# ---------------------------------------------------------------------------

WRITE_JOURNAL_SCHEMA = {
    "name": "write_journal",
    "description": (
        "Write a freeform journal entry. Use for reflections, thoughts, observations, "
        "or anything the user wants to record conversationally. Appends to the day's journal "
        "file — multiple entries per day are fine. Different from write_log, which captures "
        "structured check-in data."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "entry_date": {
                "type": "string",
                "description": "Date in YYYY-MM-DD format. Leave empty for today.",
            },
            "text": {
                "type": "string",
                "description": "The journal entry text. Freeform. " + RELATIVE_REFERENCES,
            },
            "tags": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional tags to categorize the entry (e.g. ['health', 'work', 'reflection']).",
            },
        },
        "required": ["text"],
    },
}

READ_JOURNAL_SCHEMA = {
    "name": "read_journal",
    "description": "Read journal entries for a given date.",
    "input_schema": {
        "type": "object",
        "properties": {
            "entry_date": {
                "type": "string",
                "description": "Date in YYYY-MM-DD format. Leave empty for today.",
            },
        },
        "required": [],
    },
}

READ_JOURNAL_RANGE_SCHEMA = {
    "name": "read_journal_range",
    "description": (
        "Read journal entries across a date range, oldest first. Use this instead of "
        "read_journal whenever the question is about how something is recorded over "
        "time rather than about one particular day — read_journal returns a single "
        "date and cannot answer that."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "start": {
                "type": "string",
                "description": (
                    "First date to read, YYYY-MM-DD, inclusive. Leave empty for the "
                    f"widest window available ({JOURNAL_RANGE_MAX_DAYS} days back)."
                ),
            },
            "end": {
                "type": "string",
                "description": "Last date to read, YYYY-MM-DD, inclusive. Leave empty for today.",
            },
            "max_entries": {
                "type": "integer",
                "description": (
                    "Maximum entries to return, keeping the most recent. Default "
                    f"{JOURNAL_RANGE_DEFAULT_ENTRIES}, maximum {JOURNAL_RANGE_MAX_ENTRIES}."
                ),
            },
        },
        "required": [],
    },
}

WRITE_ARCHIVE_SCHEMA = {
    "name": "write_archive",
    "description": (
        "Add an item to the life archive. Use for books read, films watched, music discovered, "
        "experiences had, ideas worth keeping, places visited. Each category is a separate list. "
        "The archive is append-only — a permanent record, not a to-do list."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "description": (
                    "Archive category. Use one of: books, films, music, experiences, ideas, places. "
                    "Or create a new category with a lowercase, underscore-separated name."
                ),
            },
            "item": {
                "type": "object",
                "description": (
                    "The item to archive. Fields vary by category. "
                    "books: title, author, status, notes, rating. "
                    "films: title, director, year, notes, rating. "
                    "music: title, artist, notes. "
                    "experiences: description, location, notes. "
                    "ideas: text, tags. "
                    "places: name, location, notes. " + RELATIVE_REFERENCES
                ),
                "additionalProperties": True,
            },
        },
        "required": ["category", "item"],
    },
}


# ---------------------------------------------------------------------------
# Readers for other modules — the journal day files
# ---------------------------------------------------------------------------

def _journal_dir_for(persona: str | None) -> Path:
    return _journal_dir() if persona is None else persona_data_dir(persona) / "journal"


def read_journal_day(day: str, persona: str | None = None, *, strict: bool = False):
    """One day's journal file as stored (parsed JSON, normally {"entries": [...]}); `day` is
    YYYY-MM-DD. Missing -> None. Unreadable or invalid -> None (non-strict) or raises
    OSError / ValueError (strict). persona None is the bound persona."""
    from tools.store_files import read_json_file
    return read_json_file(_journal_dir_for(persona) / f"{day}.json", strict=strict)


def journal_file_stamps(cutoff: date, persona: str | None = None) -> list[str]:
    """`journal/<name>:<size>:<mtime>` for each journal file modified on or after `cutoff`,
    sorted by name — a change fingerprint. [] when there is no directory."""
    journal = _journal_dir_for(persona)
    if not journal.is_dir():
        return []
    out = []
    for f in sorted(journal.iterdir()):
        try:
            st = f.stat()
            if date.fromtimestamp(st.st_mtime) < cutoff:
                continue
            out.append(f"journal/{f.name}:{st.st_size}:{int(st.st_mtime)}")
        except OSError:
            continue
    return out
