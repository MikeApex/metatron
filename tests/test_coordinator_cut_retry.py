#!/usr/bin/env python3
"""
tests/test_coordinator_cut_retry.py — a long-thinking Coordinator must never silently route
nothing (2026-12-01).

Live A4 pipeline runs on 2026-12-01 (sarah_chen traces, 21:58:32 and 21:59:30): the Coordinator
thought 3,809 / 3,930 tokens against the flat 4,096 output ceiling it shared with thinking,
finished MAX_TOKENS, its SPECIALISTS_TO_CALL JSON was cut off, `_parse_specialists` returned []
and the turn ran with no specialist — no medication check, no clinical flag — with nothing
recorded. Covered here:

  1. the Coordinator carries a thinking budget on the cached path (its package keeps 4,096
     tokens of its own), and the compat fallbacks keep the budget and the raised ceiling;
  2. the cut-reply telemetry fires on a call with NO budget too;
  3. a cut package with no parseable list → ROUTING_PACKAGE_CUT + one retry at a small budget,
     in both pipeline twins; a normal STOP with [] never retries; a cut round that ran a write
     is not retried.

No model is called: the pipeline checks drive the REAL twins and the REAL `_run_single_agent`
over a scripted provider (tests/support/stage3_fixtures.pipeline) on a temporary persona tree,
and the Coordinator's cached call is stubbed to record a finish reason on its trace record the
way the native loop does.

Run:  python tests/test_coordinator_cut_retry.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from support.stage3_fixtures import (PERSONA, Script, collect_stream, coordinator_package,  # noqa: E402
                                     patched, pipeline, sandbox)

from core import orchestrator as ORC  # noqa: E402
from core import trace as TR  # noqa: E402
import tools.diarist as DI  # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []


def check(name):
    def deco(fn):
        try:
            with patched([(DI, "write_journal", lambda *a, **k: "Journal entry written")]):
                fn()
            RESULTS.append((name, True, ""))
        except Exception as exc:  # noqa: BLE001
            import traceback
            RESULTS.append((name, False, f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-1200:]}"))
        finally:
            TR.set_trace(None)
        return fn
    return deco


PH = [{"agent": "physical_health", "directive": "Check sleep, food and today's medication."}]
GOOD = "RESOLVED_INTENT: rough morning\n\n" + coordinator_package(PH)
# The 21:59 shape: the list opened, the first object cut mid-string by the ceiling.
CUT = ("RESOLVED_INTENT: rough morning, skipped breakfast\n\nCOMPLEXITY: deep\n\n"
       "SPECIALISTS_TO_CALL:\n```json\n[\n  {\"agent\": \"Physical Health\", \"mode\": \"deep\", "
       "\"fire_and_forget\": false, \"directive\": \"Check sleep, food and whether the lamotri")
# Cut before the line was reached at all.
CUT_EARLY = "RESOLVED_INTENT: rough morning\n\nCOMPLEXITY: deep\n\nACTIVE_THREADS:\n- sleep"
NO_ONE = "RESOLVED_INTENT: a greeting\n\nSPECIALISTS_TO_CALL: []\n\nNOTES: none"


class Coord:
    """The Coordinator's cached call, scripted: each attempt returns (text, finish) in turn and
    records the finish on its trace record the way _run_gemini_native_loop does. Every other
    agent goes to the harness's scripted provider."""

    def __init__(self, attempts: list[tuple[str, str]], tool: str | None = None):
        self.attempts = list(attempts)
        self.calls: list[int | None] = []      # the thinking_budget of each Coordinator call
        self.ceilings: list[int | None] = []   # the max_output_tokens each call was handed
        self.tool = tool

    def install(self):
        scripted = ORC.run_session_gemini_cached     # the harness's fake, already patched in

        def fake(system_prompt, user_input, tool_schemas, tool_handlers, model=None,
                 history=None, attachments=None, thinking_budget=None, max_output_tokens=None):
            rec = ORC._tr.get_current_agent()
            if rec is None or rec.agent != "coordinator":
                return scripted(system_prompt, user_input, tool_schemas, tool_handlers,
                                model=model, history=history)
            self.calls.append(thinking_budget)
            self.ceilings.append(max_output_tokens)
            text, finish = self.attempts[min(len(self.calls), len(self.attempts)) - 1]
            if self.tool and len(self.calls) == 1:
                TR.record_tool_call(rec, 1, self.tool, {"what": "x"}, "ticket BLD-1", 5)
            cut = finish == "MAX_TOKENS"
            TR.record_turn_tokens(rec, len(rec.turns) + 1, 9000, 160 if cut else 300,
                                  3930 if cut else 400, output_text=text, finish_reason=finish)
            return text
        return patched([(ORC, "run_session_gemini_cached", fake)])


def _events(sb) -> list[dict]:
    path = sb["data"] / "logs" / "quality_events.json"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _run(twin: str, coord: Coord, script: Script, sb) -> str:
    with pipeline(script), coord.install():
        if twin == "blocking":
            return ORC.run_pipeline_session("Bit of a rough morning, slept badly.",
                                            persona=PERSONA, provider="gemini")
        return collect_stream(ORC.run_pipeline_session_stream(
            "Bit of a rough morning, slept badly.", persona=PERSONA, provider="gemini"))


# --- 1. the budget ---------------------------------------------------------------------------

@check("1a. the Coordinator's cached call carries _COORD_THINKING_BUDGET (3,072): its package "
       "keeps 4,096 tokens on top — ceiling 7,168; the Synthesizer's budget is unchanged")
def _():
    assert ORC._COORD_THINKING_BUDGET == 3072
    assert ORC._max_output_tokens(ORC._COORD_THINKING_BUDGET) == 7168
    seen: dict[str, object] = {}

    def fake(system_prompt, user_input, tool_schemas, tool_handlers, model=None, history=None,
             attachments=None, thinking_budget=None, max_output_tokens=None):
        seen[ORC._tr.get_current_agent().agent] = thinking_budget
        return NO_ONE
    with sandbox(), patched([(ORC, "run_session_gemini_cached", fake),
                             (ORC, "load_recent_context", lambda *a, **k: ""),
                             (ORC, "load_config", lambda *a, **k: ""),
                             (ORC, "_data_object_manifest", lambda *a, **k: "")]):
        TR.start_request_trace("x", PERSONA)
        ORC._run_single_agent("coordinator", "hello", persona=PERSONA, provider="gemini")
        ORC._run_single_agent("synthesizer", "hello", persona=PERSONA, provider="gemini")
        # an explicit budget (the retry) wins over the agent's own
        ORC._run_single_agent("coordinator", "hello", persona=PERSONA, provider="gemini",
                              thinking_budget=512)
    assert seen == {"coordinator": 512, "synthesizer": ORC._SYNTH_THINKING_BUDGET}, seen


@check("1b. the cached path's compat fallback keeps the budget and the raised ceiling "
       "(it ran on the flat 4,096 before)")
def _():
    sent = []

    def compat(system_prompt, user_input, tool_schemas, tool_handlers, model=None, history=None,
               max_output_tokens=4096, thinking_budget=None, **k):
        sent.append((max_output_tokens, thinking_budget))
        return "ok"
    saved = os.environ.pop("GOOGLE_CLOUD_PROJECT", None)
    try:
        with patched([(ORC, "run_session_gemini", compat)]):
            ORC.run_session_gemini_cached("sys", "hi", [], {}, thinking_budget=3072)
            ORC.run_session_gemini_cached("sys", "hi", [], {})
    finally:
        if saved is not None:
            os.environ["GOOGLE_CLOUD_PROJECT"] = saved
    assert sent == [(7168, 3072), (4096, None)], sent


@check("1c. the thinking config rides the request, not the cache: the native loop's cached "
       "config carries it beside cached_content, and the cache key ignores it")
def _():
    import inspect
    src = inspect.getsource(ORC._run_gemini_native_loop)
    assert "cached_content=cached_content" in src and "**_think_kwarg" in src
    key_src = inspect.getsource(ORC._get_or_create_vertex_cache)
    assert "thinking" not in key_src, "the cache key must not depend on the thinking budget"


# --- 2. the telemetry ------------------------------------------------------------------------

@check("2. a call with NO thinking budget cut at the 4,096 ceiling records THINKING_CAP_HIT "
       "(it returned early on `not thinking_budget`, so the Coordinator's cut was invisible)")
def _():
    events = []
    import tools.logger as L
    with patched([(L, "write_quality_event", lambda kind, **k: events.append((kind, k)))]):
        ORC._note_thinking_cap_hit(None, 3930, 162, 1)       # the 21:59 Coordinator round
        assert [e[0] for e in events] == ["THINKING_CAP_HIT"], events
        assert "No thinking budget" in events[0][1]["detail"], events[0][1]
        ORC._note_thinking_cap_hit(None, 1200, 300, 1)       # a whole reply: silent
        assert len(events) == 1, events


# --- 3. detection and the one retry ----------------------------------------------------------

def _cut_then_good(twin: str, cut_text: str):
    coord = Coord([(cut_text, "MAX_TOKENS"), (GOOD, "STOP")])
    script = Script({"physical_health": "SLEEP: poor\nFLAGS: SLEEP_POOR"},
                    synth_reply="Rough night. How are you feeling now?")
    with sandbox() as sb:
        _run(twin, coord, script, sb)
        events = [e for e in _events(sb) if e["event_type"] == "ROUTING_PACKAGE_CUT"]
    assert coord.calls == [ORC._COORD_THINKING_BUDGET, ORC._COORD_RETRY_THINKING_BUDGET], coord.calls
    # The retry keeps the first attempt's 7,168 ceiling; only thinking is cut (12-02 review A4).
    assert coord.ceilings == [None, 7168], coord.ceilings
    assert "physical_health" in script.inputs, f"physical_health never ran: {list(script.inputs)}"
    assert len(events) == 1, events
    assert "routed to 1 specialist" in events[0]["detail"], events[0]["detail"]
    assert events[0]["source_agent"] == "coordinator"


for _twin in ("blocking", "stream"):
    @check(f"3a. {_twin} twin: a package cut at MAX_TOKENS mid-SPECIALISTS_TO_CALL is recorded "
           "and retried once at 512; the retry's routing dispatches physical_health")
    def _(twin=_twin):
        _cut_then_good(twin, CUT)

    @check(f"3b. {_twin} twin: cut before SPECIALISTS_TO_CALL was written at all — the same")
    def _(twin=_twin):
        _cut_then_good(twin, CUT_EARLY)

    @check(f"3c. {_twin} twin: a STOP package with SPECIALISTS_TO_CALL [] is a routing decision "
           "— one Coordinator call, no event")
    def _(twin=_twin):
        coord = Coord([(NO_ONE, "STOP")])
        script = Script({}, synth_reply="Hi there.")
        with sandbox() as sb:
            _run(twin, coord, script, sb)
            events = [e for e in _events(sb) if e["event_type"] == "ROUTING_PACKAGE_CUT"]
        assert coord.calls == [ORC._COORD_THINKING_BUDGET], coord.calls
        assert events == [], events

    @check(f"3d. {_twin} twin: a retry that is cut again goes on with no specialist, and the "
           "event says so")
    def _(twin=_twin):
        coord = Coord([(CUT, "MAX_TOKENS"), (CUT, "MAX_TOKENS")])
        script = Script({}, synth_reply="Rough night.")
        with sandbox() as sb:
            _run(twin, coord, script, sb)
            events = [e for e in _events(sb) if e["event_type"] == "ROUTING_PACKAGE_CUT"]
        assert len(coord.calls) == 2, coord.calls
        assert "physical_health" not in script.inputs
        assert len(events) == 1 and "no parseable list either" in events[0]["detail"], events


@check("3e. a cut package with a PARSEABLE list is not retried (the routing survived); a STOP "
       "package whose list is malformed is retried since 12-02, under its own event type "
       "(ROUTING_PACKAGE_MALFORMED — tests/test_coordinator_json_package.py)")
def _():
    long_but_routed = GOOD + "\n\nUSER_CORRECTION: the user said Tuesday, not Thurs"
    coord = Coord([(long_but_routed, "MAX_TOKENS")])
    with sandbox() as sb:
        _run("blocking", coord, Script({}), sb)
        events = [e for e in _events(sb) if e["event_type"].startswith("ROUTING_PACKAGE")]
    assert coord.calls == [ORC._COORD_THINKING_BUDGET], coord.calls
    assert events == [], events
    coord = Coord([(CUT, "STOP"), (GOOD, "STOP")])
    with sandbox() as sb:
        _run("blocking", coord, Script({}), sb)
        events = [e["event_type"] for e in _events(sb)
                  if e["event_type"].startswith("ROUTING_PACKAGE")]
    assert len(coord.calls) == 2 and events == ["ROUTING_PACKAGE_MALFORMED"], (coord.calls, events)


@check("3f. a cut round that already ran a write (request_build) is NOT re-run — the event "
       "says why")
def _():
    coord = Coord([(CUT, "MAX_TOKENS"), (GOOD, "STOP")], tool="request_build")
    with sandbox() as sb:
        _run("blocking", coord, Script({}), sb)
        events = [e for e in _events(sb) if e["event_type"] == "ROUTING_PACKAGE_CUT"]
    assert len(coord.calls) == 1, coord.calls
    assert len(events) == 1 and "not retried" in events[0]["detail"] \
        and "request_build" in events[0]["detail"], events


@check("3g. the compat paths' cut ('length' on the record) counts the same as MAX_TOKENS")
def _():
    rec = TR.AgentRecord(agent="coordinator", provider="gemini", model="m")
    rec.reply_finish_reason = "length"
    assert ORC._record_finish(rec).upper() in ORC._CUT_FINISH_REASONS
    rec.ensure_turn(1).finish_reason = "MAX_TOKENS"
    assert ORC._record_finish(rec) == "MAX_TOKENS"


@check("3h. _specialists_parsed tells [] from lost; _parse_specialists keeps its contract")
def _():
    assert ORC._specialists_parsed(NO_ONE) == []
    assert ORC._specialists_parsed(CUT) is None and ORC._specialists_parsed(CUT_EARLY) is None
    assert ORC._specialists_parsed(GOOD) == PH
    assert ORC._parse_specialists(CUT) == [] and ORC._parse_specialists(GOOD) == PH
    assert ORC._parse_specialists("SPECIALISTS_TO_CALL: {\"agent\": \"x\"}") == []


@check("3i. the new event type is collected by the backlog sync (reconciliation)")
def _():
    sys.path.insert(0, str(ROOT / "scripts"))
    import sync_dev_backlog as S
    assert "ROUTING_PACKAGE_CUT" in S.MACHINE_TYPES and "ROUTING_PACKAGE_CUT" in S.LABELS


def main() -> int:
    passed = 0
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f"\n     {detail}" if detail else ""))
        passed += ok
    print(f"\n{passed}/{len(RESULTS)} passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
