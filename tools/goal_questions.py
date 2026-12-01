"""
tools/goal_questions.py — the questions a specialist asks of a new goal, kept on the goal.

When the Coordinator dispatches `NEW_GOAL:`, six specialists (finance, learning_growth,
physical_health, relationships, recreation_hobbies, work_vocation) return the one or two
questions only their domain would ask. The Synthesizer asks at most one of them (none for an M
goal); the rest were meant to "become details of the goal's plan" — and until 2026-12-01 nothing
carried them anywhere: the goal's `open_questions` field was never written, so they were
generated and thrown away.

The carry, as code:

1. A specialist writes each question on its own line as `GOAL_QUESTION: <question>`.
   `tools/specialist_requests.lift()` lifts those lines into the one FROM THE SPECIALISTS block,
   labelled by domain, and calls `bind()` — which holds them on THIS request's turn
   (`tools/turn_context`, the dict every fan-out and tool thread of the request adopts by
   reference). Memory only; nothing is written at lift time.
2. When a goal is CREATED later in the same request (`tools.goals.update_goal` action=add — the
   only creation path a request with specialist outputs has; `write_goals` belongs to the Goals
   Interviewer, whose turns never pass through the lift), `attach()` appends the held questions
   to that goal's `open_questions`: domain, text and the day, deduplicated, capped at `CAP`.
3. `tools.project_plan` passes them to the Project Planner as evidence in `end_state`.

Rules:
- Only from the six goal specialists (`GOAL_DOMAINS`), and only from one whose Coordinator
  directive THIS turn opened with `NEW_GOAL:` — recorded at dispatch by `note_dispatch()` on the
  turn (12-01 review: a GOAL_QUESTION line from any specialist, Mental Wellbeing included, was
  lifted and attached to whatever goal the request created). Any other agent's GOAL_QUESTION
  line is left in its output untouched: not lifted, not stored. A question that trips
  `tools.untrusted.contains_injection_markers` is dropped; every question is capped at 300.
- Never on a turn with no user words, and never with no turn bound (fail closed, as
  turn_context): a scheduled session's specialists cannot put questions on a goal.
- Never overwrites: existing entries are kept exactly as they are and in order; new ones are only
  appended while the list is under `CAP`. A non-list value (a hand edit) is left untouched and
  nothing is added.
- One goal per request: the first goal created takes the questions and they are then spent. A
  request that creates two goals cannot say which goal a question was about; giving every
  question to both would put a wrong question in a plan's evidence.

Closing a question is not built: an answered one stays in the list. When it is wanted, the
natural place is `update_goal`'s GOAL_DETAIL path — the Synthesizer records the user's answer
there, and an `answered` date on the matching entry would retire it from the planner's input.

PERSISTENT STATE: none of its own. The entries live in the goal record (goals.yaml) — a few
hundred bytes per goal at most (`CAP` × ~300 chars), deleted with the goal. No money; no meter.
"""
from __future__ import annotations

import re
from datetime import date

TOKEN = "GOAL_QUESTION"
CAP = 6
_TEXT_MAX = 300
_TURN_KEY = "goal_questions"
_SPENT_KEY = "goal_questions_spent_on"
# The specialists asked for a new goal's questions (coordinator.md § a newly stated goal; each
# of their agent files carries the GOAL_QUESTION instruction). No other agent's line is lifted.
GOAL_DOMAINS = frozenset({"finance", "learning_growth", "physical_health", "relationships",
                          "recreation_hobbies", "work_vocation"})
NEW_GOAL_PREFIX = "NEW_GOAL:"
# The directive's opening label in any markup a model puts on it (12-01 verification N8): bold
# or other punctuation around the label, and a colon or a dash after it — `NEW_GOAL:`,
# `**NEW_GOAL:**`, `**NEW_GOAL**:`, `NEW_GOAL —`, `NEW_GOAL -`. `NEW_GOALS:` or `NEW_GOAL_X` is
# not it (`\W` excludes letters and the underscore).
_NEW_GOAL_OPEN = re.compile(r"\W*NEW_GOAL\W*[:\u2014\u2013-]")
_ASKED_KEY = "goal_question_agents"     # on the turn: the agents dispatched NEW_GOAL this turn


def _turn() -> dict | None:
    try:
        from tools.turn_context import current
        return current()
    except Exception:  # noqa: BLE001
        return None


def _key(text) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", str(text or "").lower()))


def _entry_text(e) -> str:
    return str(e.get("text") or "") if isinstance(e, dict) else str(e or "")


def _opens_new_goal(directive) -> bool:
    """The Coordinator's own directive opens with the `NEW_GOAL` label (`_NEW_GOAL_OPEN`:
    leading whitespace, bold and a colon or dash tolerated) — checked on the directive as the
    Coordinator wrote it, before code appends any block or the quick-mode line."""
    if not isinstance(directive, str):
        return False
    return bool(_NEW_GOAL_OPEN.match(directive.lstrip()))


def note_dispatch(agent: str, directive) -> None:
    """Record, on the bound turn, that `agent` was dispatched a `NEW_GOAL:` directive this turn
    — the one thing that lets its GOAL_QUESTION lines be lifted (`may_ask`). Called by
    core/orchestrator._dispatch_from_coordinator for each Coordinator spec. Nothing when no turn
    is bound, the turn has no user words, or the agent is not a goal specialist. Never raises."""
    try:
        turn = _turn()
        if (not turn or not turn.get("user_turn") or agent not in GOAL_DOMAINS
                or not _opens_new_goal(directive)):
            return
        asked = turn.get(_ASKED_KEY)
        if not isinstance(asked, list):
            asked = turn[_ASKED_KEY] = []
        if agent not in asked:
            asked.append(agent)
    except Exception:  # noqa: BLE001 — a missed note only means its questions are not kept
        return


def may_ask(agent: str) -> bool:
    """May `agent`'s GOAL_QUESTION lines be lifted this turn: a goal specialist, dispatched
    `NEW_GOAL:` on this (user) turn. False with no turn bound — fail closed."""
    turn = _turn()
    if not turn or not turn.get("user_turn") or agent not in GOAL_DOMAINS:
        return False
    return agent in (turn.get(_ASKED_KEY) or [])


def clean(text) -> str:
    """A question as it may be shown and stored: whitespace collapsed, capped at 300; "" when
    it is empty or trips contains_injection_markers (specialist output can carry text it read
    from elsewhere — a calendar invite, a web page)."""
    text = " ".join(str(text or "").split())[:_TEXT_MAX]
    if not text:
        return ""
    try:
        from tools.untrusted import contains_injection_markers
        if contains_injection_markers(text):
            return ""
    except Exception:  # noqa: BLE001 — fail closed: an unchecked question is not kept
        return ""
    return text


def bind(questions: list[tuple[str, str]]) -> int:
    """Hold this request's lifted (domain, question) pairs on the bound turn, deduplicated —
    a second lift in the same request adds to them. Nothing when no turn is bound or the turn
    carries no user words; a pair whose domain may not ask this turn (`may_ask`), or whose
    question `clean` empties, is skipped. Returns how many are held."""
    turn = _turn()
    if not turn or not turn.get("user_turn") or not questions:
        return 0
    held = turn.setdefault(_TURN_KEY, [])
    seen = {_key(q["text"]) for q in held}
    for domain, text in questions:
        if not may_ask(str(domain)):
            continue
        text = clean(text)
        k = _key(text)
        if k and k not in seen:
            held.append({"domain": str(domain), "text": text})
            seen.add(k)
    return len(held)


def held() -> list[dict]:
    """The questions held on this request's turn (a copy); [] when none or no turn."""
    turn = _turn()
    return [dict(q) for q in (turn or {}).get(_TURN_KEY) or []]


def attach(goal: dict, today: date | None = None) -> int:
    """Append the request's held questions to `goal["open_questions"]`, in place — the caller
    writes the goals file it read, unfiltered. Returns how many were added.

    Only on a user turn, only once per request (the first goal created takes them), never
    overwriting, deduplicated against what the goal already holds, capped at `CAP` entries."""
    turn = _turn()
    if not turn or not turn.get("user_turn") or not isinstance(goal, dict):
        return 0
    qs = turn.get(_TURN_KEY) or []
    if not qs or turn.get(_SPENT_KEY):
        return 0
    cur = goal.get("open_questions")
    if cur in (None, "", []):
        cur = []
    elif not isinstance(cur, list):
        return 0                       # a hand-written value: left exactly as it is
    have = {_key(_entry_text(e)) for e in cur}
    stamp = (today or date.today()).isoformat()
    new = []
    for q in qs:
        if len(cur) + len(new) >= CAP:
            break
        if q.get("domain") not in GOAL_DOMAINS or not clean(q.get("text")):
            continue
        k = _key(q.get("text"))
        if not k or k in have:
            continue
        have.add(k)
        new.append({"domain": q.get("domain") or "", "text": q["text"], "added": stamp})
    turn[_SPENT_KEY] = str(goal.get("id") or "?")
    if not new:
        return 0
    goal["open_questions"] = cur + new
    return len(new)


def for_planner(goal: dict) -> list[str]:
    """The goal's open questions as plain lines for the planner's input — `domain: text`. An
    entry is capped at 300 and dropped when it trips the injection markers; a code-written
    entry (it has a domain) from outside `GOAL_DOMAINS` is dropped — only an unrelated
    specialist's line lifted before the 12-01 gate can carry one. A hand-written entry (no
    domain) is kept."""
    raw = goal.get("open_questions")
    out = []
    for e in raw if isinstance(raw, list) else []:
        text = clean(_entry_text(e))
        if not text:
            continue
        dom = str(e.get("domain") or "").strip() if isinstance(e, dict) else ""
        if dom and dom not in GOAL_DOMAINS:
            continue
        out.append(f"{dom}: {text}" if dom else text)
    return out[:CAP * 2]
