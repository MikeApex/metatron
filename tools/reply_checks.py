"""
tools/reply_checks.py — detection-only checks over the Synthesizer's finished reply.

Stage 5 M19 (archive/plans/instructions_to_code_stage5_one_channel_plan_2026-11-23.md § 1 M19):
`check_filler(reply)` counts a reply that opens a sentence with a listed filler phrase ("Enjoy the
museum."). The rule is the Synthesizer's (config/agents/synthesizer.md); this only counts when it
slips, because a count is what can show the rule is or is not holding. Nothing here changes what
the user sees. Called beside `check_false_action_claims` on both pipeline twins.

The list is config/modules/filler_phrases.yaml, re-read when its mtime changes. A missing or
broken file means no check — logged, never raised.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

_PATH = Path(__file__).resolve().parent.parent / "config" / "modules" / "filler_phrases.yaml"
_CACHE: dict = {"mtime": None, "re": None}
# A sentence start: the start of the text or a line, or after . ! ? (and any closing quote),
# allowing an opening quote, bullet or bracket before the first word.
_START = r"(?:^|(?<=[.!?])[\"'”’)]*\s+|\n)[\s\"'“‘(*•-]*"


def _pattern() -> re.Pattern | None:
    try:
        mtime = _PATH.stat().st_mtime
    except OSError:
        return None
    if _CACHE["mtime"] != mtime:
        try:
            data = yaml.safe_load(_PATH.read_text()) or {}
            starts = [str(s) for s in data.get("sentence_starts") or [] if str(s).strip()]
            _CACHE["re"] = (re.compile(_START + "(?P<p>" + "|".join(f"(?:{s})" for s in starts)
                                       + ")", re.I) if starts else None)
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[reply_checks] filler list unreadable: {exc}")
            _CACHE["re"] = None
        _CACHE["mtime"] = mtime
    return _CACHE["re"]


def _sentence_at(text: str, pos: int) -> str:
    end = re.search(r"[.!?\n]", text[pos:])
    s = text[pos:pos + end.end()] if end else text[pos:]
    return re.sub(r"\s+", " ", s).strip(" \"'“”‘’*•-")[:120]


def check_filler(reply: str) -> str | None:
    """The first sentence in `reply` that opens with a listed filler phrase, or None. Writes at
    most one FILLER_PHRASE quality event for the reply. Never raises; never changes `reply`."""
    try:
        pat = _pattern()
        if pat is None or not reply:
            return None
        m = pat.search(reply)
        if not m:
            return None
        sentence = _sentence_at(reply, m.start("p"))
        try:
            from tools.logger import write_quality_event
            write_quality_event(event_type="FILLER_PHRASE", source_agent="synthesizer",
                                detail=sentence)
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[reply_checks] filler event not written: {type(exc).__name__}")
        return sentence
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[reply_checks] filler check failed: {type(exc).__name__}")
        return None


# --- A reply that sends the user outside the chat must leave a backlog item (Mike, 2026-12-10) ---
#
# When a request needs a code or config change, the reply says so in fixed words — "that's noted,
# it needs a change on my side, outside our conversation" — and files a change request in the same
# turn. Both halves are instructions to the model, in the user's persona file. A scan of 45 days
# (2026-10-26 → 12-10) found 16 such replies: 15 filed in the same turn, one (10-26 12:34) filed
# nothing, and the request reached the backlog only because a later turn happened to file it. The
# sentence is an exact-matchable promise, so whether it was kept is code's to check (D3).
#
# The wording comes from the persona file, not from here: if that sentence is reworded so it no
# longer says "outside our/this/the conversation/chat", this check goes quiet. That is why the
# pattern is deliberately the shared core of every variant seen live, not the full sentence.
_HANDOFF_RE = re.compile(r"\boutside (?:of )?(?:our|this|the) (?:conversation|chat)\b", re.I)

# The event types that count as "filed". SELF_APPLIED does not: it records a change that WAS made,
# and a reply that says the change happens elsewhere has, by its own account, not made it.
HANDOFF_FILED_TYPES = frozenset({"INSTRUCTION_CHANGE_REQUEST", "FEATURE_REQUEST", "BUILD_PROPOSED"})


def find_offchat_handoff(reply: str) -> str | None:
    """The sentence in `reply` that tells the user the change happens outside the chat, or None."""
    if not reply:
        return None
    m = _HANDOFF_RE.search(reply)
    if not m:
        return None
    starts = [reply.rfind(c, 0, m.start()) for c in ".!?\n"]
    start = max(starts) + 1
    end = re.search(r"[.!?\n]", reply[m.end():])
    s = reply[start:m.end() + end.end()] if end else reply[start:]
    return re.sub(r"\s+", " ", s).strip(" \"'“”‘’*•-")[:300]


def ensure_handoff_filed(reply: str, user_text: str | None, already_filed: bool) -> str | None:
    """
    File a change request for a reply that sent the user outside the chat when the turn filed none.

    `already_filed` is the caller's knowledge of this turn: a `dev_request` in the [CONTEXT] block,
    a `write_quality_event` call of a HANDOFF_FILED_TYPES type, or a `request_build` ticket.
    `user_text` is the user's own message — None on a scheduled turn, where there is no request of
    the user's to file (and the logger refuses a change request with no user words anyway).

    Writes at most one INSTRUCTION_CHANGE_REQUEST, which reaches DEV_BACKLOG.md's Inbox through the
    existing sync. Returns the detail written, or None. Never raises; never changes `reply`.
    """
    try:
        if already_filed or not (user_text or "").strip():
            return None
        sentence = find_offchat_handoff(reply)
        if not sentence:
            return None
        said = re.sub(r"\s+", " ", user_text).strip()[:600]
        detail = (f"The reply told the user this needs a change outside the conversation, but the "
                  f"turn filed no request — filed by code. User said: \"{said}\" "
                  f"Reply said: \"{sentence}\"")
        try:
            from tools.logger import write_quality_event
            write_quality_event(event_type="INSTRUCTION_CHANGE_REQUEST",
                                source_agent="handoff_guard", detail=detail)
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[reply_checks] handoff request not written: {type(exc).__name__}")
            return None
        return detail
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[reply_checks] handoff check failed: {type(exc).__name__}")
        return None
