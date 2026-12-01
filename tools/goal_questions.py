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


def bind(questions: list[tuple[str, str]]) -> int:
    """Hold this request's lifted (domain, question) pairs on the bound turn, deduplicated —
    a second lift in the same request adds to them. Nothing when no turn is bound or the turn
    carries no user words. Returns how many are held."""
    turn = _turn()
    if not turn or not turn.get("user_turn") or not questions:
        return 0
    held = turn.setdefault(_TURN_KEY, [])
    seen = {_key(q["text"]) for q in held}
    for domain, text in questions:
        text = " ".join(str(text or "").split())[:_TEXT_MAX]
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
    """The goal's open questions as plain lines for the planner's input — `domain: text`."""
    raw = goal.get("open_questions")
    out = []
    for e in raw if isinstance(raw, list) else []:
        text = _entry_text(e).strip()
        if not text:
            continue
        dom = str(e.get("domain") or "").strip() if isinstance(e, dict) else ""
        out.append(f"{dom}: {text}" if dom else text)
    return out[:CAP * 2]
