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


# Negation or inability anywhere before the verb: "can't be deferred", "I haven't removed",
# "it wasn't cleared" are not claims that it happened (Fable review 2026-12-01, #1 and #2).
_NEGATED_RE = re.compile(
    r"\b(?:not|never|no|can'?t|cannot|can’t|could ?n[o'’]t|wo ?n[o'’]t be|is ?n[o'’]t|"
    r"was ?n[o'’]t|have ?n[o'’]t|has ?n[o'’]t|had ?n[o'’]t|did ?n[o'’]t|unable)\b",
    re.IGNORECASE)
# The user's own action, not Metatron's: "you deleted his number from your phone".
_USER_SUBJECT_RE = re.compile(r"\byou(?:'ve|’ve| have| had)?\s+\w*\s*(?:deleted|removed|cleared)",
                              re.IGNORECASE)


def _targets(call) -> set[str]:
    """What a write was about — a contact, a task, a goal, an event — so a retry is a retry of
    the SAME thing (Fable #3, verify #3). Every identifying argument counts: any `*_id`, plus
    uid, name, title, object. Empty when the call named nothing (a call that failed for lack of
    one), which then matches the next success of that tool."""
    args = getattr(call, "args", {}) or {}
    return {f"{str(v).strip().lower()}" for k, v in args.items()
            if v and isinstance(v, (str, int)) and (k.endswith("_id") or k in
                                                     ("uid", "id", "name", "title", "object"))}


# --- rule 1: "it failed" when the retry of that same write succeeded -------------------------

_FAILURE_CLAIM_RE = re.compile(
    r"\b(?:attempted and failed|(?:has |have |had )?failed|did ?n[o']t go through|"
    r"was ?n[o']t (?:saved|updated|recorded|able)|could ?n[o']t (?:save|update|add|record)|"
    r"was unable to (?:save|update|add|record)|not (?:saved|updated))\b", re.IGNORECASE)


def _false_failure(sentence: str, calls: list) -> str | None:
    if not _FAILURE_CLAIM_RE.search(sentence) or _NOT_A_CLAIM_RE.search(sentence):
        return None
    writes = [c for c in calls if _is_user_write(getattr(c, "name", ""))]
    if not writes or any(_failed(w) for w in writes[-1:]):
        return None
    # Each failed write must be followed by a success of the same tool on the same target (or
    # the failed call named no target). Any failure left unmatched — a different contact, a
    # different task, a refused defer beside a done — leaves the reply alone.
    unmatched = False
    retried = False
    for i, c in enumerate(writes):
        if not _failed(c):
            continue
        t = _targets(c)
        later = [d for d in writes[i + 1:] if d.name == c.name and not _failed(d)
                 and (not t or t & _targets(d))]
        if later:
            retried = True
        else:
            unmatched = True
    if retried and not unmatched:
        return "That update went through on a second try."
    return None


# --- rule 2: "the note has been cleared" when the contact write cleared nothing ---------------

# Narrowed to the live shape (Fable #2): a NOTE said to be cleared/removed by Metatron, in the
# affirmative. Other fields are removed by replacement (tags, a new phone), which this rule
# cannot tell from a no-op, so they are never judged here.
# The note must be what was removed (verify #2): "cleared the note", "the note has been
# removed" — not "removed the tag; the note is unchanged" or "the note was cleared by you".
_CLEAR_CLAIM_RE = re.compile(
    r"\b(?:cleared|removed|deleted|erased|wiped)\s+(?:the |that |this |his |her |their |your |"
    r"its )?(?:\w+(?:'s|’s) )?(?:old |stale |false )?notes?\b|"
    r"\bnotes?\s+(?:\w+ ){0,4}(?:has|have|was|were|is|are)\s+(?:now |been |all )*"
    r"(?:cleared|removed|deleted|erased|wiped)\b(?!\s+by\b)", re.IGNORECASE)
_NOTE_RE = re.compile(r"\bnotes?\b", re.IGNORECASE)


def _clear_backed(call) -> bool:
    args = getattr(call, "args", {}) or {}
    preview = str(getattr(call, "result_preview", "") or "").lower()
    cleared = args.get("clear_fields") or []
    return ("cleared" in preview or any("note" in str(f) for f in cleared)
            or bool(str(args.get("notes") or "").strip()))   # a new note replacing the old


def _false_clear(sentence: str, calls: list) -> str | None:
    m = _CLEAR_CLAIM_RE.search(sentence)
    if (not m or not _NOTE_RE.search(sentence) or _NOT_A_CLAIM_RE.search(sentence)
            or _NEGATED_RE.search(sentence[:m.start()]) or _USER_SUBJECT_RE.search(sentence)):
        return None
    ok_writes = [c for c in calls if _is_user_write(getattr(c, "name", "")) and not _failed(c)]
    contact = [c for c in ok_writes if c.name == "write_contact"]
    if not contact or any(_clear_backed(c) for c in contact):
        return None
    if any(c.name != "write_contact" for c in ok_writes):
        return None
    return "I haven't actually cleared that note yet — it is still on the record."


# --- rule 3: "deferred" when no defer happened -----------------------------------------------

# Affirmative past only (Fable #1): "I've deferred", "X is deferred", "has been deferred",
# "won't show until" — never "can't be deferred", "I'll have it deferred", "isn't deferred".
_DEFER_CLAIM_RE = re.compile(
    r"\b(?:I(?:'ve|’ve| have)? deferred|(?:is|are|'s|’s|has been|have been) (?:now )?deferred|"
    r"deferred (?:the|it|that|this|your)|(?:is|are|'s|’s) (?:now )?hidden until|"
    r"won't (?:show|appear|come up) (?:\w+ ){0,6}until|"
    r"will(?: not|n't) (?:show|appear|come up) (?:\w+ ){0,6}until)\b", re.IGNORECASE)


def _false_defer(sentence: str, calls: list) -> str | None:
    m = _DEFER_CLAIM_RE.search(sentence)
    if not m or _NOT_A_CLAIM_RE.search(sentence) or _NEGATED_RE.search(sentence[:m.start()]):
        return None
    if re.search(r"\b(?:can'?t|cannot|can’t|could ?n[o'’]t|is ?n[o'’]t|was ?n[o'’]t|"
                 r"have ?n[o'’]t|not) (?:\w+ )?(?:be )?deferred\b", sentence, re.IGNORECASE):
        return None
    defers = [c for c in calls if getattr(c, "name", "") == "update_task"
              and str((getattr(c, "args", {}) or {}).get("action") or "").lower() == "defer"]
    if not defers or any(not _failed(c) for c in defers):
        return None
    # Only the refusal this rule exists for: the words named a different task. A habit or a
    # past deadline has its own honest refusal, which the reply may well be relaying.
    if not any("do not name" in str(getattr(c, "result_preview", "")) for c in defers):
        return None
    return "I couldn't match that to a task on your list, so nothing was deferred."


# --- rule 4: "I've set December 8 as the target" when no write carries that date --------------

_MONTHS = {m: i for i, m in enumerate(
    ("january", "february", "march", "april", "may", "june", "july", "august", "september",
     "october", "november", "december"), 1)}
_DATE_SET_RE = re.compile(
    r"\bI(?:'ve|’ve| have)? set (?:(?:next |this )?\w+day,? )?(?P<m1>[A-Z][a-z]+) (?P<d1>\d{1,2})"
    r"(?:st|nd|rd|th)?,? as (?:the|a|your) (?:target|deadline|due date)|"
    r"\bI(?:'ve|’ve| have)? set (?:a|the|your) (?:target|deadline|due date)\b[^.]{0,80}?"
    r"\bby (?:(?:next |this )?\w+day,? )?(?P<m2>[A-Z][a-z]+) (?P<d2>\d{1,2})", re.IGNORECASE)


def _false_date(sentence: str, calls: list) -> str | None:
    m = _DATE_SET_RE.search(sentence)
    if not m or _NOT_A_CLAIM_RE.search(sentence):
        return None
    month = _MONTHS.get((m.group("m1") or m.group("m2") or "").lower())
    day = int(m.group("d1") or m.group("d2") or 0)
    if not month or not 1 <= day <= 31:
        return None
    mmdd = f"-{month:02d}-{day:02d}"
    ok = [c for c in calls if _is_user_write(getattr(c, "name", "")) and not _failed(c)]
    if any(mmdd in json_text(getattr(c, "args", {})) for c in ok):
        return None
    return "I haven't actually put a date on that yet."


def json_text(args) -> str:
    try:
        import json
        return json.dumps(args or {}, default=str)
    except Exception:  # noqa: BLE001
        return str(args)


# --- amend -----------------------------------------------------------------------------------

_RULES = (("false_failure", _false_failure), ("false_clear", _false_clear),
          ("false_defer", _false_defer))
# LOG-ONLY (verify 2026-12-01, B–E): a date can be written by many tools and in many formats, and
# a sentence can recap an earlier turn, so "no write this turn carries it" is too often wrong to
# rewrite a reply on. Each match is logged as UNBACKED_DATE_CLAIM for the first weekly read; the
# reply is never changed. Promote to _RULES only once that log shows it can be trusted.
_LOG_ONLY = (("unbacked_date", _false_date),)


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
            else:
                for kind, rule in _LOG_ONLY:
                    if rule(sentence, calls):
                        _log(kind, sentence, replaced=False)
        return out
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[action_receipts] not applied: {type(exc).__name__}")
        return text


def _log(kind: str, sentence: str, replaced: bool = True) -> None:
    try:
        from tools.logger import write_quality_event
        write_quality_event("FALSE_ACTION_CLAIM", "synthesizer",
                            f"{'replaced' if replaced else 'logged only'} ({kind}): "
                            f"{sentence[:300]}")
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[action_receipts] log failed: {type(exc).__name__}")
