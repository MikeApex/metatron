"""
tests/test_tool_permissions_enforce.py — what `METATRON_TOOL_PERMISSIONS=enforce` will do before it
is ever set ([DB-1126-09] phase 3).

Today the mode is `warn`: a call outside an agent's advertised tools is recorded (TOOL_DENIED) and
still runs. Phase 4 flips the VM to `enforce`. This pins both modes so the flip is a known change:
- enforce refuses a call outside the agent's grant, with the designed text, and never runs it;
- enforce runs a granted call exactly as warn does;
- warn records the denial and runs the call (today's behaviour, unchanged);
- a caller that supplies no grant set is unrestricted in both modes (the legacy path).

Usage:
    python3 tests/test_tool_permissions_enforce.py
"""

import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import core.orchestrator as O  # noqa: E402

_results: list[tuple[str, bool, str]] = []


def check(name: str):
    def wrap(fn):
        O._reported_denials.clear()
        try:
            fn()
            _results.append((name, True, ""))
        except AssertionError as e:
            _results.append((name, False, f"assertion: {e}"))
        except Exception as e:  # noqa: BLE001
            _results.append((name, False, f"{type(e).__name__}: {e}"))
        return fn
    return wrap


_ran: list[str] = []
HANDLERS = {
    "read_calendar": lambda **kw: (_ran.append("read_calendar"), "calendar: nothing today")[1],
    "send_email": lambda **kw: (_ran.append("send_email"), "sent")[1],
}
GRANT = {"read_calendar"}


def _call(name: str, mode: str, allowed=GRANT) -> tuple[str, list]:
    _ran.clear()
    denials: list = []
    with mock.patch.object(O, "TOOL_PERMISSION_MODE", mode), \
         mock.patch.object(O, "_record_tool_denial",
                           side_effect=lambda a, n, i: denials.append(n)):
        out = O.dispatch_tool(name, {}, HANDLERS, _allowed=allowed)
    return out, denials


@check("enforce refuses a tool outside the agent's grant, with the designed text, and never runs it")
def _():
    out, denials = _call("send_email", "enforce")
    assert out.startswith("Error: 'send_email' is not available to this agent"), out
    assert "send_email" not in _ran, _ran
    assert denials == ["send_email"], denials


@check("enforce runs a granted tool exactly as warn does")
def _():
    out_e, den_e = _call("read_calendar", "enforce")
    out_w, den_w = _call("read_calendar", "warn")
    assert out_e == out_w == "calendar: nothing today", (out_e, out_w)
    assert den_e == den_w == [], (den_e, den_w)


@check("warn (today) records the denial and still runs the call")
def _():
    out, denials = _call("send_email", "warn")
    assert out == "sent" and "send_email" in _ran, (out, _ran)
    assert denials == ["send_email"], denials


@check("no grant set supplied means unrestricted in both modes (legacy path)")
def _():
    for mode in ("warn", "enforce"):
        out, denials = _call("send_email", mode, allowed=None)
        assert out == "sent" and not denials, (mode, out, denials)


if __name__ == "__main__":
    failed = 0
    for name, ok, detail in _results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}{'' if ok else '  — ' + detail}")
        failed += 0 if ok else 1
    print(f"\n{len(_results) - failed}/{len(_results)} passed")
    sys.exit(1 if failed else 0)
