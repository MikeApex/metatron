"""
tools/schedule_change.py — a user turn that changes a standing schedule reaches Logistics, by code.

`[DB-1128-01]`, built 2026-12-01. Live 11-27/28: Mike said his son's Friday swim class no longer
meets in the morning. The Coordinator wrote only a wisdom note (`write_wisdom`), dispatched no
Logistics, and replied that the change was "on my side, outside our conversation". The weekly
CalDAV series kept its 10:45 slot, and a "leave now" nudge fired for a class that no longer met.
Asked outright to *change the event*, Logistics did it at once. So the miss is the
**correction stated as a fact** ("no longer on Friday morning", "it's moved to 4:45"), which the
Coordinator's routing words do not reliably catch, and which code can detect, the way
`completion_hints` (tools/obligations.py) already detects a habit being reported done.

What this module does, and no more:
- `detect(text)` returns the clauses of a user turn that state a change to something standing — a
  recurring event, class, routine or habit — with a day, time or recurrence in the same clause.
  Precision over recall: a one-off plan ("I'm going to the gym at 6") or a question is never a
  change.
- `directive(text, clauses, persona)` is what Logistics is sent: the clause in the user's words,
  any open habit whose title shares a word with it, and the instruction to update the series or
  the habit — or ask one question — rather than write a note.

core/orchestrator.py `_dispatch_from_coordinator` adds Logistics with this directive when the
Coordinator listed none, or adds the note to Logistics' directive when it did (the Diarist-on-a-log
precedent). Never raises.
"""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

_SPLIT_RE = re.compile(r"(?<=[.!?;])\s+|\n+|\s+(?:but|and then|also)\s+", re.IGNORECASE)

# The change itself, in two strengths (Fable review 2026-12-01, #6). A STRONG word says the old
# arrangement is over for good ("no longer", "anymore", "from now on", "starting <date>", "now on
# Fridays"). A WEAK word ("moved to", "cancelled", "instead of") is as true of one occurrence as of
# a series, so it counts only beside an explicit recurrence ("every", "weekly", "Fridays").
_STRONG_CHANGE_RE = re.compile(
    r"\b(?:no longer|any ?more|from now on|going forward|"
    r"starting (?:on |from |next )?(?:\w+ )?(?:\d|mon|tue|wed|thu|fri|sat|sun|next|jan|feb|mar|"
    r"apr|may|jun|jul|aug|sep|oct|nov|dec)|now (?:on|at|every|starts|runs|meets|is on|are on)|"
    r"as of|for the rest of (?:the )?(?:term|year|season|month))\b",
    re.IGNORECASE)
_WEAK_CHANGE_RE = re.compile(
    r"\b(?:(?:has|have|'s|’s|is|are|was|were) (?:been )?(?:moved|changed|switched|shifted|"
    r"rescheduled|cancelled|canceled|dropped|stopped)|moved to|changed to|switched to|shifted to|"
    r"instead of)\b", re.IGNORECASE)
# A weak change also counts beside a thing that only exists as a series — a class, lesson,
# practice, rehearsal, standup (verify 2026-12-01, F: "Swim class has moved to Thursday at 5pm" is
# a standing change; "my dentist appointment has been moved" is not).
_RECURRENCE_RE = re.compile(
    r"\b(?:every|each|weekly|daily|fortnightly|monthly|usual|usually|regular|standing|recurring|"
    r"series|mondays|tuesdays|wednesdays|thursdays|fridays|saturdays|sundays|weekdays|weekends|"
    r"class|classes|lesson|lessons|practice|training|rehearsal|rehearsals|standup|stand-up|"
    r"club|routine|shift|shifts)\b",
    re.IGNORECASE)

# Something standing: the kind of thing that recurs. ("service" was dropped — a restaurant's
# service is not a schedule.)
_STANDING_RE = re.compile(
    r"\b(?:every|each|weekly|daily|fortnightly|monthly|regular|usual|usually|standing|recurring|"
    r"class|classes|lesson|lessons|practice|training|session|sessions|club|routine|habit|"
    r"shift|shifts|pickup|pick-up|drop-off|dropoff|appointment|appointments|meeting|meetings|"
    r"swim|swimming|gym|rehearsal)\b", re.IGNORECASE)

# When: a day, a part of day, or a clock time.
_WHEN_RE = re.compile(
    r"\b(?:mondays?|tuesdays?|wednesdays?|thursdays?|fridays?|saturdays?|sundays?|weekdays?|"
    r"weekends?|mornings?|afternoons?|evenings?|nights?|noon|midday|"
    r"\d{1,2}(?::\d{2})?\s*(?:am|pm|a\.m\.|p\.m\.)|\d{1,2}:\d{2})\b", re.IGNORECASE)

# One occurrence or something past, not a standing change: "this Friday's class is cancelled",
# "tomorrow morning", "I went to the gym this morning instead".
# Not after "starting" / "from" / "as of": "Starting next Monday my class is at 6pm" and "As of
# this week, training is no longer on Monday" are standing changes (verify F).
_ONE_OFF_RE = re.compile(
    r"(?<!starting )(?<!from )(?<!as of )\b(?:this (?:morning|afternoon|evening|week|weekend|time|one|monday|tuesday|wednesday|"
    r"thursday|friday|saturday|sunday)(?:'s|’s)?|today|tonight|tomorrow|yesterday|"
    r"last (?:\w+)|next (?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)(?:'s|’s)?|"
    r"just (?:this|once)|for once|went|didn'?t go)\b", re.IGNORECASE)

# Not a statement of change.
_NOT_A_CHANGE_RE = re.compile(
    r"\?\s*$|\b(?:should|could|can|would|shall) (?:I|we|you)\b|\bwhat if\b|\bmaybe\b|"
    r"\bthinking (?:of|about)\b|\bwondering\b|\bremind me\b|\bdon'?t feel like\b", re.IGNORECASE)


def detect(text: str) -> list[str]:
    """The clauses of a user turn that state a change to a standing schedule. Never raises."""
    try:
        out: list[str] = []
        for clause in _SPLIT_RE.split(text or ""):
            c = (clause or "").strip()
            if len(c) < 8 or _NOT_A_CHANGE_RE.search(c) or _ONE_OFF_RE.search(c):
                continue
            changed = bool(_STRONG_CHANGE_RE.search(c)) or (
                bool(_WEAK_CHANGE_RE.search(c)) and bool(_RECURRENCE_RE.search(c)))
            if changed and _STANDING_RE.search(c) and _WHEN_RE.search(c):
                out.append(c[:300])
        return out[:3]
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[schedule_change] detect failed: {type(exc).__name__}")
        return []


def _matching_habits(clauses: list[str], persona: str | None) -> list[str]:
    """Open habits whose title shares a meaningful word with a clause — named for Logistics."""
    try:
        from tools.obligations import _load, _norm, _task_tokens, _tokens_match
        toks = [_task_tokens(c) for c in clauses]
        out = []
        for t in (_norm(x) for x in _load(persona)):
            if t.get("kind") != "habit" or (t.get("status") or "open") != "open":
                continue
            tt = _task_tokens(t.get("what") or "")
            if any(_tokens_match(ct, tt, single_ok=True) for ct in toks):
                out.append(f"`{t['id']}` {t.get('what')}")
        return out[:3]
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[schedule_change] habit match failed: {type(exc).__name__}")
        return []


def directive(text: str, clauses: list[str], persona: str | None = None) -> str:
    """What Logistics is told when code detects a stated schedule change."""
    habits = _matching_habits(clauses, persona)
    said = " / ".join(f"«{c}»" for c in clauses)
    lines = [
        f"SCHEDULE CHANGE (from code): the user's message states a change to something standing: "
        f"{said}.",
        "Only if this is a standing change to something that recurs: find the recurring calendar "
        "event it is about (read_calendar over the next few weeks) and update it with "
        "update_calendar_event — that edits EVERY occurrence of the series, past ones included, "
        "so if they gave a start date or only some weeks change, ask one short question first — "
        "or change the habit below with update_task, so the calendar and the plan match what "
        "they said. A note alone (write_wisdom) does not change anything. If it is about one "
        "occurrence, something already past, or no event or habit matches (or more than one "
        "could), change nothing in the calendar and ask or answer instead. Never say it is "
        "changed unless the update returned success.",
    ]
    if habits:
        lines.append("Open habits that may be the one meant: " + "; ".join(habits) + ".")
    lines.append(f"The user said: {text}")
    return "\n".join(lines)
