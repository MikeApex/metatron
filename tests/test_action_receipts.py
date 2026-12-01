"""
tests/test_action_receipts.py — a reply may not report a write its turn's tool results contradict
([DB-1128-02]).

The three live 11-28 shapes (sent as `mike`), each replaced, and each nearby true or non-claim
sentence left alone — precision first, as for tools/goal_claims.py.

Usage:
    python3 tests/test_action_receipts.py
"""

import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.trace import ToolCallRecord  # noqa: E402
import tools.action_receipts as AR  # noqa: E402

_results: list[tuple[str, bool, str]] = []
_logged: list[str] = []
AR._log = lambda kind, sentence: _logged.append(kind)


def check(name: str):
    def wrap(fn):
        _logged.clear()
        try:
            fn()
            _results.append((name, True, ""))
        except AssertionError as e:
            _results.append((name, False, f"assertion: {e}"))
        except Exception as e:  # noqa: BLE001
            _results.append((name, False, f"{type(e).__name__}: {e}"))
        return fn
    return wrap


def call(name, args=None, result="ok", ok=True):
    return ToolCallRecord(name, args or {}, result, 1.0, ok=ok)


# --- 1. "it failed" when the retry succeeded --------------------------------------------------

@check("a reported failure is replaced when the retry succeeded (live 11-28)")
def _():
    calls = [call("write_contact", {"name": "Iva Example"}, "Error: `name` is required", ok=False),
             call("write_contact", {"name": "Iva Example", "contact_id": "c1"}, "Updated Iva")]
    text = ("The update to Iva's work email was attempted and failed. "
            "Anything else for today?")
    out = AR.amend(text, calls)
    assert "attempted and failed" not in out, out
    assert "went through on a second try" in out and "Anything else for today?" in out, out
    assert _logged == ["false_failure"], _logged


@check("a real failure (the last try also failed) is left alone")
def _():
    calls = [call("write_contact", {}, "Error: x", ok=False),
             call("write_contact", {}, "Error: x", ok=False)]
    text = "The update failed — the contact store refused it."
    assert AR.amend(text, calls) == text


@check("a failure with no earlier failed try (nothing retried) is left alone")
def _():
    calls = [call("write_contact", {}, "Updated")]
    text = "The calendar sync failed earlier this week."
    assert AR.amend(text, calls) == text


# --- 2. "cleared" when nothing was cleared ----------------------------------------------------

@check("'the note has been cleared' is replaced when the contact write cleared nothing (live 11-28)")
def _():
    calls = [call("write_contact", {"contact_id": "c2", "notes": ""}, "Updated Marcus Example")]
    text = "Done — the note has been cleared from Marcus's contact record. What's next?"
    out = AR.amend(text, calls)
    assert "has been cleared" not in out and "haven't actually cleared" in out, out
    assert "What's next?" in out, out


@check("a clear the write really made (clear_fields, or a 'cleared' result) stands")
def _():
    text = "The note has been cleared from Marcus's contact record."
    assert AR.amend(text, [call("write_contact", {"clear_fields": ["notes"]}, "Updated")]) == text
    assert AR.amend(text, [call("write_contact", {}, "Updated; cleared notes")]) == text


@check("removing something that is not a contact field, or an offer to clear, is left alone")
def _():
    calls = [call("write_contact", {"contact_id": "c2"}, "Updated")]
    for text in ("I removed milk from the shopping list.",
                 "Shall I clear the note from Marcus's record?",
                 "I'll clear that note once you confirm."):
        assert AR.amend(text, calls) == text, text


@check("another user-facing write in the turn leaves a clear claim alone (could be what it means)")
def _():
    calls = [call("write_contact", {"contact_id": "c2"}, "Updated"),
             call("remove_entry", {"log": "films"}, "Removed")]
    text = "I've removed that note."
    assert AR.amend(text, calls) == text


# --- 3. "deferred" when no defer succeeded ----------------------------------------------------

@check("'deferred X until Monday' is replaced when every defer was refused")
def _():
    calls = [call("update_task", {"action": "defer", "task_id": "ob_1"},
                  "error: the request names nothing in this task's title", ok=False)]
    text = "Deferred the spare-room cables task until Monday. Enjoy the evening."
    out = AR.amend(text, calls)
    assert "Deferred the spare-room" not in out and "nothing was deferred" in out, out
    assert "Enjoy the evening." in out, out


@check("a defer that went through, or no defer attempted, leaves the sentence alone")
def _():
    text = "Deferred the spare-room cables task until Monday."
    assert AR.amend(text, [call("update_task", {"action": "defer"}, "ob_1 deferred until "
                                                                  "2026-12-07")]) == text
    assert AR.amend(text, [call("open_task", {}, "opened")]) == text
    assert AR.amend("Want me to defer it until Monday?",
                    [call("update_task", {"action": "defer"}, "error: x", ok=False)]) == \
        "Want me to defer it until Monday?"


# --- general -----------------------------------------------------------------------------------

@check("no tool calls, or an exception inside, returns the text unchanged")
def _():
    assert AR.amend("The note has been cleared.", []) == "The note has been cleared."
    with mock.patch.object(AR, "_sentences", side_effect=RuntimeError("boom")):
        assert AR.amend("x", [call("write_contact")]) == "x"


@check("bookkeeping writes never count as the write a claim is about")
def _():
    calls = [call("write_contact", {"contact_id": "c2"}, "Updated"),
             call("write_quality_event", {}, "logged")]
    out = AR.amend("The note has been cleared.", calls)
    assert "haven't actually cleared" in out, out


@check("both pipeline twins apply the receipt check")
def _():
    src = (ROOT / "core" / "orchestrator.py").read_text()
    assert src.count("_amend_action_receipts(") >= 3, "helper defined and called in both twins"


if __name__ == "__main__":
    failed = 0
    for name, ok, detail in _results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}{'' if ok else '  — ' + detail}")
        failed += 0 if ok else 1
    print(f"\n{len(_results) - failed}/{len(_results)} passed")
    sys.exit(1 if failed else 0)
