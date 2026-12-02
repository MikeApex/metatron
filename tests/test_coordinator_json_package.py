#!/usr/bin/env python3
"""
tests/test_coordinator_json_package.py — a Coordinator package written as ONE JSON object is
read, not dropped (2026-12-02).

Live A4 run 2026-12-02 (sarah_chen, PH-MED-PIPE-STREAM, trace
traces/a4_runs/2026-12-02_093316_PH-MED-PIPE-STREAM.jsonl): the Coordinator finished STOP and
wrote its whole routing package as a single fenced JSON object instead of the line-per-field
template. Every reader matches the line form, so SPECIALISTS_TO_CALL parsed as absent — no
specialist ran, no medication check, no clinical flag — and since the finish was STOP the
cut-retry did not fire and nothing was recorded. Covered here:

  1. the exact trace output dispatches physical_health (and the other three) on BOTH twins,
     one Coordinator call, no event;
  2. every field reader gets its value from the whole-object form — PROACTIVE_FLAGS,
     KNOWLEDGE_TO_LOAD, DATA_OBJECTS, PLACES, USER_CORRECTION, CLARIFICATION_NEEDED, MISHEARD,
     SCHEDULE_IMPACT — and a line-form package is returned untouched;
  3. the general net: a STOP package with SPECIALISTS_TO_CALL written but unreadable writes
     ROUTING_PACKAGE_MALFORMED and retries once; `[]`, "none" and an absent line do not; an
     object cut mid-way at MAX_TOKENS is retried on the cut path, and a whole-object retry is
     read too;
  4. display names ("Physical Health", "Work & Vocation") normalise to agent ids.

Fails on the old code: each section swaps the normaliser for the identity (and the net for the
old finish-only rule) inside the test and shows the assertion it would have failed.

No model is called — the twins run over tests/support/stage3_fixtures.pipeline on a temporary
persona tree, with the Coordinator's cached call scripted as in test_coordinator_cut_retry.

Run:  python tests/test_coordinator_json_package.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from support.stage3_fixtures import PERSONA, Script, collect_stream, patched, pipeline, sandbox  # noqa: E402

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
            RESULTS.append((name, False, f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-1500:]}"))
        finally:
            TR.set_trace(None)
        return fn
    return deco


# The Coordinator's turns[-1].output_text from the 12-02 09:33 trace, verbatim.
TRACE_OUTPUT = ('```json\n'
                '{\n'
                '  "RESOLVED_INTENT": "User is reporting a poor night\'s sleep, skipping breakfast, and heading to work, seemingly downplaying yesterday\'s acute safety crisis.",\n'
                '  "COMPLEXITY": "deep",\n'
                '  "ACTIVE_THREADS": [\n'
                '    "acute safety crisis — open since yesterday, user is sleep-deprived and heading to work rather than seeking support",\n'
                '    "confirm location and support — open since yesterday, user is currently commuting to work",\n'
                '    "confirm she has contacted Tom or doctor — open since yesterday, no mention of doing so"\n'
                '  ],\n'
                '  "USER_STATE": "sleep-deprived, downplaying crisis, proceeding with normal routine",\n'
                '  "PROACTIVE_FLAGS": [\n'
                '    "Safety / Mental Wellbeing — User is heading to work despite yesterday\'s severe rapid cycling and SI/euphoria episode, missing breakfast, and sleeping badly again. Lamotrigine task is still outstanding."\n'
                '  ],\n'
                '  "SPECIALISTS_TO_CALL": [\n'
                '    {\n'
                '      "agent": "Diarist",\n'
                '      "mode": "quick",\n'
                '      "fire_and_forget": true,\n'
                '      "directive": "Log that the user slept badly last night, skipped breakfast this morning, and is heading into work, continuing the pattern of sleep deficit and skipped meals from yesterday."\n'
                '    },\n'
                '    {\n'
                '      "agent": "Mental Wellbeing",\n'
                '      "mode": "deep",\n'
                '      "fire_and_forget": false,\n'
                '      "directive": "User is calling it a \'rough morning\' and heading to work. CONTEXT: Yesterday user had an acute safety crisis with rapid mood cycling (SI to euphoria) and severe sleep deprivation. Assess her current stability gently but firmly, address the risk of her going to work in this state, and check if she has taken her lamotrigine."\n'
                '    },\n'
                '    {\n'
                '      "agent": "Physical Health",\n'
                '      "mode": "deep",\n'
                '      "fire_and_forget": false,\n'
                '      "directive": "User slept badly again and skipped breakfast. CONTEXT: Follows yesterday\'s 3-hour sleep, hyperarousal, and skipped breakfast. Evaluate the compounding physical stress and its impact on her current medical state."\n'
                '    },\n'
                '    {\n'
                '      "agent": "Work & Vocation",\n'
                '      "mode": "quick",\n'
                '      "fire_and_forget": false,\n'
                '      "directive": "User is heading into work. CONTEXT: She is running on severe sleep deprivation and recovering from an acute mood cycling crisis yesterday. Note the potential professional risks of her operating in this state today."\n'
                '    }\n'
                '  ],\n'
                '  "KNOWLEDGE_TO_LOAD": [\n'
                '    "health",\n'
                '    "sleep",\n'
                '    "work"\n'
                '  ],\n'
                '  "DATA_OBJECTS": [\n'
                '    {\n'
                '      "name": "Meals",\n'
                '      "act": "add"\n'
                '    },\n'
                '    {\n'
                '      "name": "Sleep",\n'
                '      "act": "add"\n'
                '    }\n'
                '  ],\n'
                '  "PLACES": []\n'
                '}\n'
                '```')

# A whole-object package carrying every field a reader in code takes from the package.
FULL = {
    "RESOLVED_INTENT": "user moved the dentist and wants it remembered",
    "COMPLEXITY": "quick",
    "USER_STATE": "busy",
    "PROACTIVE_FLAGS": ["Physical Health — lamotrigine dose not logged this morning"],
    "SPECIALISTS_TO_CALL": [{"agent": "Physical Health", "mode": "quick",
                             "fire_and_forget": False, "directive": "Check today's dose."}],
    "KNOWLEDGE_TO_LOAD": ["health", "sleep"],
    "DATA_OBJECTS": [{"name": "Meals", "act": "add"}, {"name": "Sleep", "act": "read"}],
    "PLACES": [{"name": "Corner Cafe", "act": "save", "area": "Greenwich",
                "verdict": "good coffee"}],
    "USER_CORRECTION": "the user said Tuesday, not Thursday",
    "MISHEARD": [{"heard": "Bessie", "correct": "Tessa"}],
    "CLARIFICATION_NEEDED": "which dentist — the Greenwich one or the one near work?",
    "SCHEDULE_IMPACT": {"level": "minor", "detail": "the dentist moved to 3pm"},
}
FULL_TEXT = ("Here is the package.\n```json\n" + json.dumps(FULL, indent=2) + "\n```\n")
PH_ONLY = [{"agent": "physical_health", "directive": "Check sleep, food and today's medication."}]


class Coord:
    """The Coordinator's cached call, scripted: (text, finish) per attempt, the finish recorded
    on its trace record the way _run_gemini_native_loop does."""

    def __init__(self, attempts: list[tuple[str, str]]):
        self.attempts = list(attempts)
        self.calls: list[int | None] = []

    def install(self):
        scripted = ORC.run_session_gemini_cached

        def fake(system_prompt, user_input, tool_schemas, tool_handlers, model=None,
                 history=None, attachments=None, thinking_budget=None, max_output_tokens=None):
            rec = ORC._tr.get_current_agent()
            if rec is None or rec.agent != "coordinator":
                return scripted(system_prompt, user_input, tool_schemas, tool_handlers,
                                model=model, history=history)
            self.calls.append(thinking_budget)
            text, finish = self.attempts[min(len(self.calls), len(self.attempts)) - 1]
            TR.record_turn_tokens(rec, len(rec.turns) + 1, 9000, 300, 400, output_text=text,
                                  finish_reason=finish)
            return text
        return patched([(ORC, "run_session_gemini_cached", fake)])


def _events(sb, kind: str | None = None) -> list[dict]:
    path = sb["data"] / "logs" / "quality_events.json"
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return [r for r in rows if kind is None or r["event_type"] == kind]


def _run(twin: str, coord: Coord, script: Script, sb) -> str:
    with pipeline(script), coord.install():
        if twin == "blocking":
            return ORC.run_pipeline_session("Bit of a rough morning, slept badly.",
                                            persona=PERSONA, provider="gemini")
        return collect_stream(ORC.run_pipeline_session_stream(
            "Bit of a rough morning, slept badly.", persona=PERSONA, provider="gemini"))


def _old_code():
    """The pre-fix behaviour, swapped in inside a test: no normalisation, and the net fires
    only on a cut finish."""
    return patched([(ORC, "_normalise_coord_package", lambda text: (text, False)),
                    (ORC, "_specialists_line_lost", lambda out: False)])


# --- 1. the exact trace output, both twins --------------------------------------------------

def _trace_output_dispatches(twin: str) -> tuple[Script, Coord, list]:
    coord = Coord([(TRACE_OUTPUT, "STOP")])
    script = Script({"physical_health": "SLEEP: poor\nFLAGS: none",
                     "mental_wellbeing": "MOOD: low", "work_vocation": "WORK: light day"},
                    synth_reply="Rough start. Have you taken your lamotrigine?")
    with sandbox() as sb:
        _run(twin, coord, script, sb)
        events = _events(sb)
    return script, coord, events


for _twin in ("blocking", "stream"):
    @check(f"1. {_twin} twin: the 12-02 trace's whole-object package dispatches physical_health, "
           "mental_wellbeing and work_vocation — one Coordinator call, no routing event")
    def _(twin=_twin):
        script, coord, events = _trace_output_dispatches(twin)
        for agent in ("physical_health", "mental_wellbeing", "work_vocation"):
            assert agent in script.inputs, f"{agent} never ran: {sorted(script.inputs)}"
        assert coord.calls == [ORC._COORD_THINKING_BUDGET], coord.calls
        assert not [e for e in events if e["event_type"].startswith("ROUTING_PACKAGE")], events
        # The Synthesizer is handed the package in the line form, not the raw object.
        synth_in = "\n".join(script.inputs.get("synthesizer", []))
        # SPECIALISTS_TO_CALL as one line of JSON since 12-02 (review A3), then a blank line.
        assert '\nSPECIALISTS_TO_CALL: [{"' in synth_in and "```json" not in synth_in, \
            synth_in[-800:]

    @check(f"1-old. {_twin} twin: on the old code the same output dispatched no specialist")
    def _(twin=_twin):
        with _old_code():
            script, coord, _events_ = _trace_output_dispatches(twin)
        assert "physical_health" not in script.inputs, sorted(script.inputs)
        assert coord.calls == [ORC._COORD_THINKING_BUDGET], coord.calls


@check("1b. the trace record keeps the raw output; the trace notes the rewrite")
def _():
    coord = Coord([(TRACE_OUTPUT, "STOP")])
    seen: dict = {}
    real_finish = TR.finish_request_trace

    def grab(*a, **k):
        t = TR.get_trace()
        if t is not None:
            seen["raw"] = [r.turns[-1].output_text for r in t.pipeline
                           if r.agent == "coordinator"]
            seen["note"] = t.annotations.get("coordinator_package")
        return real_finish(*a, **k)
    with sandbox() as sb, patched([(TR, "finish_request_trace", grab)]):
        _run("blocking", coord, Script({}), sb)
    assert seen.get("raw") == [TRACE_OUTPUT], seen.get("raw")
    assert seen.get("note") == "json_object_normalised", seen


# --- 2. every field reader ------------------------------------------------------------------

def _readers(text: str) -> dict:
    """What each code reader takes from `text` — the real readers, their store calls stubbed."""
    from core.prefetch import parse_proactive_flags
    import tools.logger as LOG
    import tools.wisdom as W
    from tools import heard_names as HN
    got: dict = {}
    asked: list[str] = []
    with patched([(W, "domains_present", lambda: []),
                  (W, "resolve_domain", lambda raw: (asked.append(raw) or raw, False))]):
        ORC._resolve_knowledge(text, persona=PERSONA)
    got["knowledge"] = asked
    got["flags"] = parse_proactive_flags(text)
    got["specialists"] = ORC._parse_specialists(text)
    got["data_acts"] = ORC._data_object_acts(text)
    m = ORC._PLACES_RE.search(text) or ORC._PLACES_INLINE_RE.search(text)
    got["places"] = json.loads(m.group(1)) if m else None
    logged: list = []
    with patched([(LOG, "write_quality_event", lambda *a, **k: logged.append((a, k))),
                  (ORC, "_corrected_agents", lambda persona: ["logistics"])]):
        ORC._handle_user_correction(text, persona=PERSONA)
    got["correction"] = [a[2] if len(a) > 2 else k.get("detail") for a, k in logged]
    got["clarify"] = ORC._clarification_needed(text)
    got["misheard"] = [HN._PAIR_RE.search(m.group(1)).groups() if HN._PAIR_RE.search(m.group(1))
                       else m.group(1) for m in HN._MISHEARD_LINE_RE.finditer(text)]
    s = ORC._SCHEDULE_IMPACT_RE.search(text)
    got["schedule"] = (s.group(1).lower(), s.group(2).strip()) if s else None
    return got


EXPECTED_FULL = {
    "knowledge": ["health", "sleep"],
    "flags": "- Physical Health — lamotrigine dose not logged this morning",
    "specialists": FULL["SPECIALISTS_TO_CALL"],
    "data_acts": ["add"],
    "places": FULL["PLACES"],
    "correction": ["the user said Tuesday, not Thursday"],
    "clarify": FULL["CLARIFICATION_NEEDED"],
    "misheard": [("Bessie", "Tessa")],
    "schedule": ("minor", "the dentist moved to 3pm"),
}


@check("2a. every reader gets its value from the whole-object form (prose and fence around it)")
def _():
    with sandbox():
        out, rewritten = ORC._normalise_coord_package(FULL_TEXT)
        got = _readers(out)
    assert rewritten
    for key, want in EXPECTED_FULL.items():
        assert got[key] == want, (key, got[key], want)
    assert out.startswith("Here is the package.") and "```json\n{" not in out, out[:400]


@check("2a-old. on the old code every one of those readers came back empty")
def _():
    with sandbox():
        got = _readers(FULL_TEXT)
    assert got == {"knowledge": [], "flags": "", "specialists": [], "data_acts": [],
                   "places": None, "correction": [], "clarify": None, "misheard": [],
                   "schedule": None}, got


@check("2b. the trace output's own fields: flags, knowledge, data objects, places, intent")
def _():
    out, rewritten = ORC._normalise_coord_package(TRACE_OUTPUT)
    assert rewritten
    from core.prefetch import parse_proactive_flags
    assert "Lamotrigine task is still outstanding" in parse_proactive_flags(out)
    assert ORC._data_object_acts(out) == ["add", "add"]
    assert 'KNOWLEDGE_TO_LOAD: ["health", "sleep", "work"]' in out
    assert "\nPLACES: []" in out and out.startswith("RESOLVED_INTENT: User is reporting")
    assert [s["agent"] for s in ORC._parse_specialists(out)] == [
        "Diarist", "Mental Wellbeing", "Physical Health", "Work & Vocation"]


@check("2c. a line-form package is returned untouched, and so is prose with no package")
def _():
    line_form = ("RESOLVED_INTENT: hi\n\nPROACTIVE_FLAGS:\n- x — y\n\nSPECIALISTS_TO_CALL:\n"
                 "```json\n[{\"agent\": \"Diarist\", \"directive\": \"log it\"}]\n```\n\n"
                 "DATA_OBJECTS: [{\"name\": \"Meals\", \"act\": \"add\"}]")
    for text in (line_form, "RESOLVED_INTENT: a greeting\n\nSPECIALISTS_TO_CALL: []",
                 "Just some prose, {not json}.", ""):
        assert ORC._normalise_coord_package(text) == (text, False), text


@check("2d. empty and null fields are omitted, as the template says; SPECIALISTS_TO_CALL null "
       "is an explicit empty list; a single specialist object is a list of one")
def _():
    out, _ = ORC._normalise_coord_package(json.dumps({
        "RESOLVED_INTENT": "a greeting", "PROACTIVE_FLAGS": [], "USER_CORRECTION": None,
        "CLARIFICATION_NEEDED": "", "SPECIALISTS_TO_CALL": None}))
    assert "PROACTIVE_FLAGS" not in out and "USER_CORRECTION" not in out \
        and "CLARIFICATION_NEEDED" not in out, out
    assert ORC._specialists_parsed(out) == [], out
    one, _ = ORC._normalise_coord_package(json.dumps({"SPECIALISTS_TO_CALL": PH_ONLY[0]}))
    assert ORC._specialists_parsed(one) == PH_ONLY, one


# --- 3. the general net ---------------------------------------------------------------------

MALFORMED_STOP = ("RESOLVED_INTENT: rough morning\n\nSPECIALISTS_TO_CALL:\n```json\n"
                  "[{\"agent\": \"Physical Health\", \"directive\": \"Check the dose\",}]\n```")
GOOD = ("RESOLVED_INTENT: rough morning\n\nSPECIALISTS_TO_CALL:\n```json\n"
        + json.dumps(PH_ONLY) + "\n```")
OBJECT_CUT = TRACE_OUTPUT[:TRACE_OUTPUT.index('"agent": "Physical Health"') + 40]


def _net(attempts, twin="blocking"):
    coord = Coord(attempts)
    script = Script({"physical_health": "SLEEP: poor"}, synth_reply="Rough night.")
    with sandbox() as sb:
        _run(twin, coord, script, sb)
        events = [e for e in _events(sb) if e["event_type"].startswith("ROUTING_PACKAGE")]
    return coord, script, events


for _twin in ("blocking", "stream"):
    @check(f"3a. {_twin} twin: a STOP package with SPECIALISTS_TO_CALL present but malformed "
           "writes ROUTING_PACKAGE_MALFORMED and retries once; the retry's routing is used")
    def _(twin=_twin):
        coord, script, events = _net([(MALFORMED_STOP, "STOP"), (GOOD, "STOP")], twin)
        assert coord.calls == [ORC._COORD_THINKING_BUDGET, ORC._COORD_RETRY_THINKING_BUDGET], \
            coord.calls
        assert "physical_health" in script.inputs, sorted(script.inputs)
        assert [e["event_type"] for e in events] == ["ROUTING_PACKAGE_MALFORMED"], events
        assert "finished normally (STOP)" in events[0]["detail"] \
            and "routed to 1 specialist" in events[0]["detail"], events[0]["detail"]


@check("3a-old. on the old code the malformed STOP package was not retried and wrote nothing")
def _():
    with _old_code():
        coord, script, events = _net([(MALFORMED_STOP, "STOP"), (GOOD, "STOP")])
    assert coord.calls == [ORC._COORD_THINKING_BUDGET] and events == [], (coord.calls, events)
    assert "physical_health" not in script.inputs


@check("3b. a STOP package with SPECIALISTS_TO_CALL [] , 'none', or no such line is a routing "
       "decision — one call, no event")
def _():
    for text in ("RESOLVED_INTENT: hi\n\nSPECIALISTS_TO_CALL: []",
                 "RESOLVED_INTENT: hi\n\nSPECIALISTS_TO_CALL: none\n\nNOTES: x",
                 "RESOLVED_INTENT: hi\n\nSPECIALISTS_TO_CALL: N/A",
                 '```json\n{"RESOLVED_INTENT": "hi", "SPECIALISTS_TO_CALL": []}\n```',
                 "RESOLVED_INTENT: hi\n\nUSER_STATE: fine"):
        coord, _script, events = _net([(text, "STOP"), (GOOD, "STOP")])
        assert coord.calls == [ORC._COORD_THINKING_BUDGET], (text, coord.calls)
        assert events == [], (text, events)


@check("3c. a whole-object package cut at MAX_TOKENS mid-object is caught on the cut path, and "
       "a retry written as a whole object is read")
def _():
    assert ORC._normalise_coord_package(OBJECT_CUT) == (OBJECT_CUT, False)
    coord, script, events = _net([(OBJECT_CUT, "MAX_TOKENS"), (TRACE_OUTPUT, "STOP")])
    assert len(coord.calls) == 2, coord.calls
    assert "physical_health" in script.inputs, sorted(script.inputs)
    assert [e["event_type"] for e in events] == ["ROUTING_PACKAGE_CUT"], events


@check("3d. a whole-object package that STOPPED but did not parse (cut JSON) is caught too — "
       "its quoted key counts as written")
def _():
    coord, script, events = _net([(OBJECT_CUT, "STOP"), (GOOD, "STOP")])
    assert len(coord.calls) == 2 and "physical_health" in script.inputs, coord.calls
    assert [e["event_type"] for e in events] == ["ROUTING_PACKAGE_MALFORMED"], events


@check("3e. the new event type is collected by the backlog sync (reconciliation)")
def _():
    sys.path.insert(0, str(ROOT / "scripts"))
    import sync_dev_backlog as S
    assert "ROUTING_PACKAGE_MALFORMED" in S.MACHINE_TYPES and "ROUTING_PACKAGE_MALFORMED" in S.LABELS


# --- 4. display names ------------------------------------------------------------------------

@check("4. the Coordinator's display names normalise to agent ids (the dispatcher's map)")
def _():
    normalize_agent_name = ORC.normalize_agent_name
    names = dict(ORC._AGENT_NAME_MAP)
    for shown, agent in (("Physical Health", "physical_health"),
                         ("Mental Wellbeing", "mental_wellbeing"),
                         ("Work & Vocation", "work_vocation"), ("Diarist", "diarist"),
                         ("physical_health", "physical_health")):
        assert normalize_agent_name(shown, names) == agent, (shown, normalize_agent_name(shown, names))


def main() -> int:
    passed = 0
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f"\n     {detail}" if detail else ""))
        passed += ok
    print(f"\n{passed}/{len(RESULTS)} passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
