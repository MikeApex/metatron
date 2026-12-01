"""
tests/test_schedule_change.py — a stated change to a standing schedule reaches Logistics, by code
([DB-1128-01]).

Live 11-28: "the morning swim class no longer exists" produced only a wisdom note; the weekly
series kept 10:45 and a "leave now" fired for a class that no longer met. Precision first: a
one-off plan, a question or a reminder request is never a change.

Usage:
    python3 tests/test_schedule_change.py
"""

import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import tools.schedule_change as SC  # noqa: E402

_results: list[tuple[str, bool, str]] = []


def check(name: str):
    def wrap(fn):
        try:
            fn()
            _results.append((name, True, ""))
        except AssertionError as e:
            _results.append((name, False, f"assertion: {e}"))
        except Exception as e:  # noqa: BLE001
            _results.append((name, False, f"{type(e).__name__}: {e}"))
        return fn
    return wrap


CHANGES = [
    "The Friday morning swim class no longer exists, it's in the afternoon now.",
    "My son's swim class moved to 4:45pm on Fridays starting December 4th.",
    "My gym sessions are on Tuesday and Thursday mornings from now on.",
    "Piano lessons have been moved to Wednesdays at 5.",
    "The team meeting isn't on Monday mornings anymore.",
    # Fable verify 2026-12-01, F — standing changes the first narrowing missed:
    "Swim class has moved to Thursday at 5pm.",
    "My Tuesday yoga class has moved to Wednesday at 6pm.",
    "Choir rehearsal has changed to Wednesday evenings.",
    "My standup meeting is now at 9:30.",
    "My gym session is now at 7am instead of 6am.",
    "Football practice on Saturday mornings has been cancelled for the rest of term.",
    "Starting next Monday my class is at 6pm.",
    "As of this week, Sam's training is no longer on Monday.",
]
NOT_CHANGES = [
    "I'm going to the gym at 6 tonight.",                        # a one-off plan
    "Should we move the swim class to Friday afternoon?",         # a question
    "Remind me at 6:45 to check the swim class is in the afternoon.",
    "Swim class was great this morning.",                         # no change
    "I no longer like coffee.",                                   # nothing standing, no when
    "We moved the sofa to the other room.",                       # no when, nothing standing
    # Fable review 2026-12-01 #6 — one occurrence, a past event, or not a schedule at all:
    "This Friday's swim class is cancelled.",
    "The team meeting tomorrow morning was cancelled",
    "My dentist appointment has been moved to Friday at 3pm.",
    "I went to the gym this morning instead of working.",
    "I don't feel like going to the gym this evening anymore",
    "The service at that restaurant on Friday night was awful, we're not going there anymore.",
]


@check("the live phrasings and their kin are detected as changes")
def _():
    missed = [t for t in CHANGES if not SC.detect(t)]
    assert not missed, missed


@check("one-off plans, questions, reminder requests and non-schedule changes are not")
def _():
    wrong = [t for t in NOT_CHANGES if SC.detect(t)]
    assert not wrong, wrong


@check("the directive tells Logistics to change the series, not write a note, and carries the words")
def _():
    with mock.patch.object(SC, "_matching_habits", return_value=["`ob_1` Swimming"]):
        d = SC.directive(CHANGES[0], SC.detect(CHANGES[0]), "probe")
    assert "SCHEDULE CHANGE (from code)" in d and "update_calendar_event" in d, d
    assert "write_wisdom" in d and "ask one short question" in d, d
    assert "EVERY occurrence" in d and "change nothing in the calendar" in d, d
    assert "`ob_1` Swimming" in d and CHANGES[0] in d, d


@check("detect never raises")
def _():
    with mock.patch.object(SC, "_SPLIT_RE") as m:
        m.split.side_effect = RuntimeError("boom")
        assert SC.detect("anything") == []


@check("dispatch adds Logistics when the Coordinator listed none, and tells it when it did")
def _():
    import core.orchestrator as O
    captured: list = []

    def fake_whole(specialists, session, user_turn):
        captured.append([dict(s) for s in specialists])
        return []                      # stop before anything is run
    coord = 'SPECIALISTS_TO_CALL: ```json\n[{"agent": "diarist", "fire_and_forget": true}]\n```'
    with mock.patch.object(O, "_whole_person_specialists", side_effect=fake_whole), \
         mock.patch.object(SC, "_matching_habits", return_value=[]):
        O._dispatch_from_coordinator(coord, persona="probe", user_turn=True,
                                     user_text=CHANGES[0])
        coord2 = ('SPECIALISTS_TO_CALL: ```json\n[{"agent": "logistics", "directive": "x"}]\n```')
        O._dispatch_from_coordinator(coord2, persona="probe", user_turn=True,
                                     user_text=CHANGES[0])
        O._dispatch_from_coordinator(coord, persona="probe", user_turn=False,
                                     user_text=CHANGES[0])
    added = [s for s in captured[0] if s.get("agent") == "logistics"]
    assert added and "SCHEDULE CHANGE" in added[0]["directive"], captured[0]
    told = [s for s in captured[1] if s.get("agent") == "logistics"]
    assert len(told) == 1 and told[0]["directive"].startswith("x") and \
        "SCHEDULE CHANGE" in told[0]["directive"], captured[1]
    assert not [s for s in captured[2] if s.get("agent") == "logistics"], "no user words, no add"


if __name__ == "__main__":
    failed = 0
    for name, ok, detail in _results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}{'' if ok else '  — ' + detail}")
        failed += 0 if ok else 1
    print(f"\n{len(_results) - failed}/{len(_results)} passed")
    sys.exit(1 if failed else 0)
