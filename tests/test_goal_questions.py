#!/usr/bin/env python3
"""
tests/test_goal_questions.py — the questions specialists ask of a new goal are kept on the goal
(tools/goal_questions.py, 2026-12-01).

Before: six specialists answered a `NEW_GOAL:` dispatch with the questions only their domain
would ask; the Synthesizer asks none for an M goal, and nothing carried the rest — the goal's
`open_questions` was never written. Now `GOAL_QUESTION:` lines are lifted into the FROM THE
SPECIALISTS block, held on the request's turn, appended to the goal created in that request, and
given to the Project Planner.

No model, no network: a temp persona tree (tests/support/stage3_fixtures.sandbox).

Run:
    python -m pytest -q tests/test_goal_questions.py
    python tests/test_goal_questions.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from support.stage3_fixtures import PERSONA, sandbox  # noqa: E402

import tools.goal_questions as GQ  # noqa: E402
import tools.goals as G  # noqa: E402
import tools.project_plan as PP  # noqa: E402
import tools.specialist_requests as SR  # noqa: E402
import tools.turn_context as TC  # noqa: E402

REL = ("Noted the anniversary in March.\n"
       "GOAL_QUESTION: Is this a surprise, or are you planning it together?\n"
       "GOAL_QUESTION: Who else needs to be free that weekend?")
FIN = ("No budget line covers this yet.\n"
       "FLAGS: BUDGET_ON_TRACK\n"
       "GOAL_QUESTION: What is the most you would want to spend on it?")

SEEDED = {
    "quarterly": [
        {"id": "q1", "title": "Run a half marathon", "status": "active"},
        {"id": "q2", "title": "Learn the cello", "status": "parked", "revisit_on": "2027-03-01"},
        {"id": "q3", "title": "Move house", "status": "declined"},
    ],
}


def _seed(sb) -> Path:
    path = sb["config"] / "goals.yaml"
    path.write_text(yaml.safe_dump(SEEDED, sort_keys=False))
    return path


def _goals(path: Path) -> dict:
    return yaml.safe_load(path.read_text()) or {}


def _goal(path: Path, title: str) -> dict:
    return next(g for g in _goals(path)["quarterly"] if g["title"] == title)


def test_lifted_into_the_block_labelled_by_domain():
    with sandbox():
        r = SR.lift({"relationships": REL, "finance": FIN,
                     "research_agent": "Venues book out early.\n"
                                       "GOAL_QUESTION: Which city do you live in?"}, PERSONA)
    assert r.outputs["relationships"] == "Noted the anniversary in March.", repr(r.outputs)
    assert "GOAL_QUESTION" not in r.outputs["finance"] and "BUDGET_ON_TRACK" in r.outputs["finance"]
    assert ("- relationships: GOAL_QUESTION: Is this a surprise, or are you planning it together?"
            in r.block), r.block
    assert "- relationships: GOAL_QUESTION: Who else needs to be free that weekend?" in r.block
    assert "- finance: GOAL_QUESTION: What is the most you would want to spend on it?" in r.block
    # Research reads the web: its output never puts a question onto a goal.
    assert "Which city" not in r.block and "GOAL_QUESTION" in r.outputs["research_agent"]
    # A turn told to raise nothing new (a sign-off note) leaves them out of the block.
    assert "GOAL_QUESTION" not in r.text(with_gap=False)


def test_attached_to_the_goal_created_in_the_same_request():
    with sandbox() as sb:
        path = _seed(sb)
        with TC.turn_scope(user_turn=True):
            SR.lift({"relationships": REL, "finance": FIN}, PERSONA)
            out = G.update_goal("add", horizon="quarterly", title="Plan the anniversary weekend",
                                due="2027-03-14", size="M")
        assert out.startswith("Added"), out
        g = _goal(path, "Plan the anniversary weekend")
        qs = g["open_questions"]
        assert [(q["domain"], q["text"]) for q in qs] == [
            ("relationships", "Is this a surprise, or are you planning it together?"),
            ("relationships", "Who else needs to be free that weekend?"),
            ("finance", "What is the most you would want to spend on it?")], qs
        assert all(q["added"] == G._today().isoformat() for q in qs)
        # The rest of the file is written back whole: parked and declined goals survive.
        titles = {x["title"]: x["status"] for x in _goals(path)["quarterly"]}
        assert titles["Learn the cello"] == "parked" and titles["Move house"] == "declined"
        assert "open_questions" not in _goal(path, "Run a half marathon")
        # ... and the Project Planner is given them as evidence.
        payload = PP._payload({"id": g["id"], "kind": "goal", "size": "M"}, PERSONA)
        assert payload["end_state"]["open_questions"] == [
            "relationships: Is this a surprise, or are you planning it together?",
            "relationships: Who else needs to be free that weekend?",
            "finance: What is the most you would want to spend on it?"], payload["end_state"]


def test_no_goal_created_means_nothing_written():
    with sandbox() as sb:
        path = _seed(sb)
        before = path.read_text()
        with TC.turn_scope(user_turn=True):
            SR.lift({"relationships": REL}, PERSONA)
            assert len(GQ.held()) == 2
            out = G.update_goal("update", goal_id="q1", context="training three times a week")
        assert out.startswith("Updated"), out
        assert "open_questions" not in _goal(path, "Run a half marathon")
        assert before != path.read_text()          # the update itself was written
        # The questions were request-scoped: a later request creating a goal gets none.
        with TC.turn_scope(user_turn=True):
            assert GQ.held() == []
            G.update_goal("add", horizon="quarterly", title="Repaint the hallway")
        assert "open_questions" not in _goal(path, "Repaint the hallway")
        # A planner payload for a goal with none carries no key.
        payload = PP._payload({"id": "q1", "kind": "goal", "size": "M"}, PERSONA)
        assert "open_questions" not in payload["end_state"]


def test_a_turn_with_no_user_words_writes_nothing():
    with sandbox() as sb:
        path = _seed(sb)
        with TC.turn_scope(user_turn=False):            # a scheduled session
            SR.lift({"relationships": REL}, PERSONA)
            assert GQ.held() == []
            G.update_goal("add", horizon="quarterly", title="Plan the anniversary weekend")
        assert "open_questions" not in _goal(path, "Plan the anniversary weekend")
        # No turn bound at all (a direct call): fail closed, nothing held, nothing written.
        SR.lift({"relationships": REL}, PERSONA)
        G.update_goal("add", horizon="quarterly", title="Book the venue")
        assert "open_questions" not in _goal(path, "Book the venue")


def test_never_overwrites_dedupes_and_caps():
    with TC.turn_scope(user_turn=True):
        GQ.bind([("finance", "What is the budget?"), ("relationships", "Who is coming?"),
                 ("finance", "what is the BUDGET")])            # same question, other spelling
        assert len(GQ.held()) == 2
        old = [{"domain": "work_vocation", "text": "Can you take the Friday off?",
                "added": "2026-11-30"}, "Who is coming?"]
        g = {"id": "q9", "title": "x", "open_questions": list(old)}
        assert GQ.attach(g) == 1                     # "Who is coming?" already there
        assert g["open_questions"][:2] == old        # existing entries untouched, in order
        assert g["open_questions"][2]["text"] == "What is the budget?"
    with TC.turn_scope(user_turn=True):
        GQ.bind([(f"d{i}", f"question number {i}") for i in range(10)])
        g = {"id": "q8", "open_questions": [{"domain": "a", "text": "already here"}]}
        assert GQ.attach(g) == GQ.CAP - 1 and len(g["open_questions"]) == GQ.CAP
        full = {"id": "q7", "open_questions": [f"q{i}" for i in range(8)]}
    with TC.turn_scope(user_turn=True):
        GQ.bind([("finance", "a new one")])
        assert GQ.attach(full) == 0 and len(full["open_questions"]) == 8
    with TC.turn_scope(user_turn=True):
        GQ.bind([("finance", "a new one")])
        hand = {"id": "q6", "open_questions": "ask about the deposit"}
        assert GQ.attach(hand) == 0 and hand["open_questions"] == "ask about the deposit"


def test_only_the_first_goal_created_in_a_request_takes_them():
    with sandbox() as sb:
        path = _seed(sb)
        with TC.turn_scope(user_turn=True):
            SR.lift({"relationships": REL}, PERSONA)
            G.update_goal("add", horizon="quarterly", title="Plan the anniversary weekend")
            G.update_goal("add", horizon="quarterly", title="Repaint the hallway")
        assert len(_goal(path, "Plan the anniversary weekend")["open_questions"]) == 2
        assert "open_questions" not in _goal(path, "Repaint the hallway")


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:  # noqa: BLE001
                import traceback
                failed += 1
                print(f"FAIL {name}: {exc!r}\n{traceback.format_exc()[-1200:]}")
    sys.exit(1 if failed else 0)
