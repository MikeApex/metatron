"""
tools/action_receipts.py — a reply may not report a write the turn's tool results contradict.

`[DB-1128-02]`, built 2026-12-01 from three replies in one 11-28 test pass (sent as `mike`):

1. **"Deferred the spare-room cables task"**: no task by that name was open, and the defer went to
   an unrelated real task. (The wrong-task write is refused upstream now, in
   `tools/obligations.py`; this module makes sure the reply cannot then say it happened.)
2. **"The note has been cleared"**, twice: `write_contact` treated `notes: ""` as "no change",
   so nothing was cleared, and the reply said it was.
3. **"The update was attempted and failed"**: the first `write_contact` errored, the retry
   succeeded, and the reply reported the failure.

`check_false_action_claims` (core/orchestrator.py) could not see any of them. It is log-only, and
it treats ANY write in the turn as backing for ANY claim, and every one of these turns wrote
something. This module checks a claim against **the call that would make it true**, and replaces
the false sentence (Mike's ruling on false action claims: "unacceptable", `[DB-0815-11]`; the goal
check in `tools/goal_claims.py`, `26042b1`, is the precedent and its rules carry over).

**Precision over recall**, as everywhere a reply is touched:
- Only a past-tense claim is checked. A question, an offer or a plan ("shall I clear it?",
  "I'll defer it") never is.
- Each rule fires only on the exact shape seen live; anything unclear leaves the reply alone.
- Only the false sentence is replaced; the rest of the reply stands.
- Every replacement is logged as `FALSE_ACTION_CLAIM` with its sentence, because a wrong
  replacement is visible nowhere else.

Never raises: any failure returns the text unchanged.
"""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# --- the turn's tool calls -------------------------------------------------------------------


def turn_calls(trace=None) -> list:
    """Every ToolCallRecord in this turn's trace, in call order, subagents included."""
    if trace is None:
        try:
            from core.trace import get_trace
            trace = get_trace()
        except Exception:  # noqa: BLE001
            return []
    out: list = []

    def walk(rec) -> None:
        for turn in getattr(rec, "turns", []) or []:
            out.extend(getattr(turn, "tool_calls", []) or [])
        for sub in getattr(rec, "subagents", []) or []:
            walk(sub)

    for rec in getattr(trace, "pipeline", []) or []:
        walk(rec)
    return out


def _failed(call) -> bool:
    preview = str(getattr(call, "result_preview", "") or "").lstrip().lower()
    return (not getattr(call, "ok", True)) or preview.startswith("error")


# Writes that are the system's own bookkeeping — never what a user-facing claim is about.
_BOOKKEEPING = frozenset({"write_quality_event", "write_log", "write_journal", "write_wisdom",
                          "write_context", "write_archive", "record_signal", "note_expectation"})
_WRITE_PREFIXES = ("write_", "update_", "create_", "merge_", "unmerge_", "delete_", "import_",
                   "log_", "teach_", "close_", "open_", "reopen_", "remove_", "amend_", "archive_")


def _is_user_write(name: str) -> bool:
    return (name.startswith(_WRITE_PREFIXES) or name == "send_email") and name not in _BOOKKEEPING


# --- sentences -------------------------------------------------------------------------------

_SPLIT_RE = re.compile(r"(?<=[.!?])\s+|\n+")
# Not a claim: a question, an offer, a plan, a conditional.
_NOT_A_CLAIM_RE = re.compile(
    r"\?\s*$|\b(?:shall|should|can|could|may) I\b|\bwant me to\b|\bwould you like\b|"
    r"\bI(?:'ll|’ll| will| can| could)\b|\blet me\b|\bif you\b|\bonce you\b", re.IGNORECASE)


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in _SPLIT_RE.split(text or "") if s and s.strip()]


def _words(text: str) -> set[str]:
    stop = {"task", "tasks", "that", "this", "with", "from", "your", "until", "monday",
            "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "today",
            "tomorrow", "week", "show", "list", "deferred", "hidden", "hide", "won't", "will"}
    return {w for w in re.findall(r"[a-z][a-z']{3,}", (text or "").lower()) if w not in stop}


# --- rule 1: "it failed" when the retry succeeded --------------------------------------------

_FAILURE_CLAIM_RE = re.compile(
    r"\b(?:attempted and failed|(?:has |have |had )?failed|did ?n[o']t go through|"
    r"was ?n[o']t (?:saved|updated|recorded|able)|could ?n[o']t (?:save|update|add|record)|"
    r"was unable to (?:save|update|add|record)|not (?:saved|updated))\b", re.IGNORECASE)


def _false_failure(sentence: str, calls: list) -> str | None:
    if not _FAILURE_CLAIM_RE.search(sentence) or _NOT_A_CLAIM_RE.search(sentence):
        return None
    writes = [c for c in calls if _is_user_write(getattr(c, "name", ""))]
    if not writes:
        return None
    last: dict[str, object] = {}
    retried = set()
    for c in writes:
        name = c.name
        if name in last and _failed(last[name]) and not _failed(c):
            retried.add(name)
        last[name] = c
    # Every user-facing write ended in success, and at least one only after a failed try: a
    # sentence saying it failed is false. Any write still failing leaves the reply alone.
    if retried and not any(_failed(c) for c in last.values()):
        return "That update went through on a second try."
    return None


# --- rule 2: "cleared" when the contact write cleared nothing --------------------------------

_CLEAR_CLAIM_RE = re.compile(
    r"\b(?:cleared|removed|deleted|erased|wiped|taken off|taken out)\b", re.IGNORECASE)
_CONTACT_FIELD_RE = re.compile(
    r"\b(?:note|notes|contact|record|email|phone|number|address|birthday)\b", re.IGNORECASE)


def _clear_backed(call) -> bool:
    args = getattr(call, "args", {}) or {}
    preview = str(getattr(call, "result_preview", "") or "").lower()
    return bool(args.get("clear_fields")) or "cleared" in preview


def _false_clear(sentence: str, calls: list) -> str | None:
    if (not _CLEAR_CLAIM_RE.search(sentence) or not _CONTACT_FIELD_RE.search(sentence)
            or _NOT_A_CLAIM_RE.search(sentence)):
        return None
    ok_writes = [c for c in calls if _is_user_write(getattr(c, "name", "")) and not _failed(c)]
    contact = [c for c in ok_writes if c.name == "write_contact"]
    # The live shape exactly: a contact write that went through and cleared nothing, and no
    # other user-facing write that could be what the sentence means.
    if not contact or any(_clear_backed(c) for c in contact):
        return None
    if any(c.name != "write_contact" for c in ok_writes):
        return None
    return "I haven't actually cleared that yet — it is still on the record."


# --- rule 3: "deferred" when no defer happened -----------------------------------------------

_DEFER_CLAIM_RE = re.compile(
    r"\b(?:deferred|(?:is|are|'s|’s) (?:now )?hidden until|won't (?:show|appear|come up) "
    r"(?:\w+ ){0,6}until|will(?: not|n't) (?:show|appear|come up) (?:\w+ ){0,6}until)\b",
    re.IGNORECASE)


def _false_defer(sentence: str, calls: list) -> str | None:
    if not _DEFER_CLAIM_RE.search(sentence) or re.search(r"\?\s*$", sentence):
        return None
    if re.search(r"\b(?:shall|should|can|could) I\b|\bwant me to\b|\bwould you like\b",
                 sentence, re.IGNORECASE):
        return None
    defers = [c for c in calls if getattr(c, "name", "") == "update_task"
              and str((getattr(c, "args", {}) or {}).get("action") or "").lower() == "defer"]
    if not defers:
        return None          # no defer attempted at all: not this rule's shape — leave it
    if any(not _failed(c) for c in defers):
        return None          # one went through; which task is checked upstream
    return "I couldn't match that to a task on your list, so nothing was deferred."


# --- amend -----------------------------------------------------------------------------------

_RULES = (("false_failure", _false_failure), ("false_clear", _false_clear),
          ("false_defer", _false_defer))


def amend(text: str, calls: list | None = None) -> str:
    """The reply with each sentence the turn's tool results contradict replaced. Never raises."""
    try:
        if not text:
            return text
        calls = turn_calls() if calls is None else calls
        if not calls:
            return text
        out = text
        for sentence in _sentences(text):
            for kind, rule in _RULES:
                replacement = rule(sentence, calls)
                if replacement:
                    out = out.replace(sentence, replacement, 1)
                    _log(kind, sentence)
                    break
        return out
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[action_receipts] not applied: {type(exc).__name__}")
        return text


def _log(kind: str, sentence: str) -> None:
    try:
        from tools.logger import write_quality_event
        write_quality_event("FALSE_ACTION_CLAIM", "synthesizer",
                            f"replaced ({kind}): {sentence[:300]}")
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[action_receipts] log failed: {type(exc).__name__}")
