"""
tests/test_retired_agents.py — nothing dispatches to the retired Time Director (2026-12-01).

The Time Director was folded into the Synthesizer and has no routing entry, but the Coordinator's
name map still turned "time" and "Time Director" into `time_director`: a dispatch raised in the
router and the Synthesizer was told the user's schedule was unavailable. The aliases are gone, the
name itself is refused (tools.subagent.RETIRED_AGENTS) from the Coordinator's list and from
run_subagent, and the laptop voice session starts the normal pipeline. Offline: scripted
providers, a temp persona tree, no model.

    python3 tests/test_retired_agents.py
"""

from __future__ import annotations

import inspect
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
os.environ.setdefault("METATRON_AUTH_PASSWORD", "x")

import core.orchestrator as ORC  # noqa: E402
import tools.subagent as SUB  # noqa: E402
from support.stage3_fixtures import (PERSONA, Script, coordinator_package, pipeline,  # noqa: E402
                                     sandbox)

_results: list[tuple[str, bool, str]] = []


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


@check("T1. 'time' and 'time director' no longer resolve to time_director through the map")
def _():
    assert "time" not in ORC._AGENT_NAME_MAP and "time director" not in ORC._AGENT_NAME_MAP
    assert ORC.normalize_agent_name("time") != "time_director"
    assert ORC.normalize_agent_name("Time") != "time_director"
    assert "time_director" not in ORC._AGENT_NAME_MAP.values()
    assert "time_director" not in ORC._UNAVAILABLE_CONSEQUENCE
    # The other aliases are untouched.
    assert ORC.normalize_agent_name("pattern") == "pattern_miner"
    assert ORC.normalize_agent_name("Physical Health") == "physical_health"


@check("T2. run_subagent refuses the retired name in every spelling, before any model call")
def _():
    for name in ("time_director", "Time Director", "TIME_DIRECTOR", "time-director",
                 "../agents/time_director", "./time_director.md"):
        refusal = SUB._code_only_refusal(name)
        assert refusal and refusal.startswith("Error:"), (name, refusal)
    assert SUB._code_only_refusal("logistics") is None


@check("T3. a Coordinator list naming 'Time Director' dispatches nothing to it; the other "
       "specialist still runs")
def _():
    spec = [{"agent": "Time Director", "directive": "Shape the afternoon."},
            {"agent": "logistics", "directive": "Anything on the calendar?"}]
    script = Script({"coordinator": coordinator_package(spec), "logistics": "Nothing booked."},
                    synth_reply="Done.")
    with sandbox(), pipeline(script):
        ORC.run_pipeline_session("how does my afternoon look?", persona=PERSONA,
                                 provider="openai")
    assert "time_director" not in script.inputs, sorted(script.inputs)
    assert "logistics" in script.inputs, sorted(script.inputs)
    assert "UNAVAILABLE" not in script.last("synthesizer"), script.last("synthesizer")[:400]


@check("T4. the laptop voice session starts the normal pipeline, not the retired agent")
def _():
    import core.voice_pipeline as VP
    default = inspect.signature(VP.run_voice_session).parameters["agent_name"].default
    assert default == "coordinator", default
    src = Path(VP.__file__).read_text()
    assert "time_director" not in src


if __name__ == "__main__":
    for name, ok, detail in _results:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"\n        {detail}" if detail else ""))
    failed = sum(1 for _, ok, _ in _results if not ok)
    print(f"\n{len(_results) - failed} passed, {failed} failed, {len(_results)} total")
    sys.exit(1 if failed else 0)
