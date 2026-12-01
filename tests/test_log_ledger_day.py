"""
tests/test_log_ledger_day.py — a log written between midnight and the user's day start is filed
under the day they are still in (2026-12-01).

write_log / read_log defaulted to the SERVER's calendar date, so at 01:30 for a user whose day
starts at 04:00 a check-in landed in the next date's file while the task ledger, the day plan and
prefetch all still called it the day before. The default is now the persona's ledger day
(tools.logger.log_today = tools.obligations._today), and the readers that open "today's" file
agree with it. Offline: a temp persona tree, the ledger clock driven by the fixture.

    python3 tests/test_log_ledger_day.py
"""

from __future__ import annotations

import json
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
os.environ.setdefault("METATRON_AUTH_PASSWORD", "x")

import tools.obligations as O  # noqa: E402
from support.stage3_fixtures import sandbox  # noqa: E402
from tools.logger import log_today, read_log, write_log  # noqa: E402

_results: list[tuple[str, bool, str]] = []

DAY = date(2026, 11, 20)
LATE = datetime(2026, 11, 21, 1, 30)        # 01:30 on the 21st: still the 20th from 04:00


def check(name):
    def wrap(fn):
        try:
            fn()
            _results.append((name, True, ""))
        except Exception as e:  # noqa: BLE001
            import traceback
            _results.append((name, False, f"{type(e).__name__}: {e}\n{traceback.format_exc()}"))
        return fn
    return wrap


def _day_starts(data: Path, value: str) -> None:
    (data / "tasks.yaml").write_text(f"settings:\n  day_starts: \"{value}\"\ntasks: []\n")
    O._DAY_STARTS_CACHE.update(key=None)


def _files(data: Path) -> list[str]:
    return sorted(p.stem for p in (data / "logs").glob("????-??-??.json"))


@check("L1. a write at 01:30 with a 04:00 day start goes to the day the user is still in, and "
       "read_log() reads it back")
def _():
    with sandbox(clock=LATE) as s:
        _day_starts(s["data"], "04:00")
        assert log_today() == DAY.isoformat(), log_today()
        out = write_log({"notes": "late check-in"})
        assert out.startswith("Log written"), out
        assert _files(s["data"]) == [DAY.isoformat()], _files(s["data"])
        assert read_log().get("notes") == "late check-in", read_log()


@check("L2. no day start set: midnight, so 01:30 is the new date (unchanged behaviour)")
def _():
    with sandbox(clock=LATE) as s:
        write_log({"notes": "x"})
        assert _files(s["data"]) == [(DAY + timedelta(days=1)).isoformat()], _files(s["data"])


@check("L3. no persona bound: the server's calendar date, never an exception")
def _():
    assert log_today() == date.today().isoformat()


@check("L4. the ±7-day guard measures from the user's day, and an explicit date is still kept")
def _():
    with sandbox(clock=LATE) as s:
        _day_starts(s["data"], "04:00")
        out = write_log({"notes": "backfill"}, log_date=(DAY - timedelta(days=7)).isoformat())
        assert out.startswith("Log written"), out
        far = write_log({"notes": "x"}, log_date=(DAY + timedelta(days=8)).isoformat())
        assert far.startswith("Error") and DAY.isoformat() in far, far


@check("L5. the medication view and code's own dose write agree on the file: an unlinked dose "
       "reported at 01:30 counts for the day the user is still in, once")
def _():
    profile = {"medications": [{"name": "Vitamin D", "criticality": "optional"}]}
    with sandbox(clock=LATE, profile=profile) as s:
        _day_starts(s["data"], "04:00")
        assert "logged as taken" in O._log_unlinked_dose("Vitamin D")
        assert _files(s["data"]) == [DAY.isoformat()], _files(s["data"])
        again = O._log_unlinked_dose("Vitamin D")
        assert "already logged" in again, again


@check("L6. the recent-context block renders the user's day as today, field by field")
def _():
    from core.orchestrator import load_recent_context
    with sandbox(clock=LATE) as s:
        _day_starts(s["data"], "04:00")
        write_log({"notes": "late check-in"})
        text = load_recent_context(persona=None, days=2)
        # The log line itself — the clock line can name the same date (L8).
        line = next((ln for ln in text.splitlines()
                     if ln.lstrip().startswith(DAY.isoformat())), "")
        assert "(today)" in line, line or text[:600]


@check("L7. a data-object log read for today reads the user's day")
def _():
    import tools.data_objects as DO
    with sandbox(clock=LATE) as s:
        _day_starts(s["data"], "04:00")
        write_log({"notes": "late check-in"})
        rows = DO._read_log_object({"log_fields": {"notes": "notes"}}, "logistics", {"days": 1})
        assert rows == [{"date": DAY.isoformat(), "notes": "late check-in"}], rows


@check("L8. between midnight and the day start the clock line says which day logs go under; "
       "nothing when the two agree (12-01 review)")
def _():
    import tools.ambient as AMB
    real = AMB._now_local
    try:
        with sandbox(clock=LATE) as s:
            AMB._now_local = lambda: LATE
            _day_starts(s["data"], "04:00")
            line = AMB.current_clock_line()
            assert line.endswith("(still logging under Friday 2026-11-20 — the user's day has "
                                 "not turned over)"), line
            assert "Saturday, November 21, 2026" in line, line
            head = AMB.load_ambient_context().splitlines()[1]
            assert "still logging under Friday 2026-11-20" in head, head
            # The orchestrator's specialist clock line is the same text.
            from core.orchestrator import clock_line
            assert clock_line() == line, clock_line()
        with sandbox(clock=LATE) as s:                 # no day start: the days agree
            AMB._now_local = lambda: LATE
            assert "logging under" not in AMB.current_clock_line()
            assert "logging under" not in AMB.load_ambient_context()
        noon = datetime(2026, 11, 20, 12, 0)
        with sandbox(clock=noon) as s:                 # after the day start: they agree
            AMB._now_local = lambda: noon
            _day_starts(s["data"], "04:00")
            assert "logging under" not in AMB.current_clock_line()
    finally:
        AMB._now_local = real


@check("L9. a journal entry at 01:30 with a 04:00 day start goes to the same day as the log, and "
       "read_journal() reads it back")
def _():
    from tools.diarist import read_journal, write_journal
    with sandbox(clock=LATE) as s:
        _day_starts(s["data"], "04:00")
        out = write_journal("late reflection")
        assert out.startswith("Journal entry written"), out
        assert out.rstrip().endswith(f"{DAY.isoformat()}.json"), out
        got = read_journal()
        assert got.get("date") == DAY.isoformat(), got
        assert any(e.get("text") == "late reflection" for e in got.get("entries", [])), got


@check("L10. read_journal_range() with no end reads up to the user's day, not the server's date "
       "(12-01 verification N3)")
def _():
    from tools.diarist import read_journal_range, write_journal
    with sandbox(clock=LATE) as s:
        _day_starts(s["data"], "04:00")
        write_journal("late reflection")
        got = read_journal_range()
        assert got["error"] == "", got
        assert got["end"] == DAY.isoformat(), got
        assert [d["date"] for d in got["days"]] == [DAY.isoformat()], got
        # a start derived from the default end counts back from the user's day too
        assert got["start"] == (DAY - timedelta(days=89)).isoformat(), got


if __name__ == "__main__":
    for name, ok, detail in _results:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"\n        {detail}" if detail else ""))
    failed = sum(1 for _, ok, _ in _results if not ok)
    print(f"\n{len(_results) - failed} passed, {failed} failed, {len(_results)} total")
    sys.exit(1 if failed else 0)
