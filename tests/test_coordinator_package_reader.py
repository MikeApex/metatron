#!/usr/bin/env python3
"""
tests/test_coordinator_package_reader.py — the 12-02 review's findings on how the Coordinator's
routing package is read (A2, A3, A4, A5 in the review of `git diff 42d582d..HEAD`).

  A2. An ordinary "route to no one" package was read as LOST — an extra Coordinator call and a
      false ROUTING_PACKAGE_MALFORMED — when written `SPECIALISTS_TO_CALL: []` with a single
      newline before the next field, in bold, as `none` / `- none` on the next line, as
      "none needed — casual greeting", in a fence tagged JSON or untagged, or when the key was
      only mentioned mid-sentence in RESOLVED_INTENT. The dispatcher also had its own regex,
      which missed a list followed by a single newline.
  A3. The JSON-object rewrite picked up an object quoted inside a field value (it dispatched),
      chose the first object over the one carrying SPECIALISTS_TO_CALL, did not unwrap
      `{"package": {...}}`, took the last of two duplicate keys even when it was empty, and
      re-rendered the list in a fence a ``` inside a directive could close.
  A4. The cut-package retry lowered the output CEILING with the thinking budget (4,608 < the
      7,168 the package had just been cut at); it must keep the first attempt's ceiling.
  A5. With no trace record of the first attempt the retry ran anyway — the write guard reads
      that record, so it was void.

Every behaviour is checked on the current code AND on the pre-fix code, swapped in inside the
test (the old functions are copied below verbatim), to show the check can fail. No model is
called; the spend meter is stubbed.

Run:  python tests/test_coordinator_package_reader.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from support.stage3_fixtures import patched  # noqa: E402

from core import orchestrator as ORC  # noqa: E402
from core import trace as TR  # noqa: E402
import core.spend_guard as SG  # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []


def check(name):
    def deco(fn):
        try:
            with patched([(SG, "record_tokens", lambda *a, **k: None)]):
                fn()
            RESULTS.append((name, True, ""))
        except Exception as exc:  # noqa: BLE001
            import traceback
            RESULTS.append((name, False, f"{type(exc).__name__}: {exc}\n"
                                         f"{traceback.format_exc()[-900:]}"))
        finally:
            TR.set_trace(None)
        return fn
    return deco


# --- the pre-fix code, verbatim (04093eb), swapped in to show each check can fail -------------

def _old_specialists_parsed(coord_output):
    match = re.search(r'SPECIALISTS_TO_CALL:\s*```json\s*(.*?)```', coord_output or "", re.DOTALL)
    if not match:
        match = re.search(r'SPECIALISTS_TO_CALL:\s*(\[.*?\])\s*(?:\n\n|\Z)', coord_output or "",
                          re.DOTALL)
    if not match:
        return None
    try:
        parsed = json.loads(match.group(1).strip())
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, list) else None


_OLD_INLINE_RE = re.compile(r'SPECIALISTS_TO_CALL"?[ \t]*:[ \t]*(\S[^\n]*)?')


def _old_line_lost(out):
    m = _OLD_INLINE_RE.search(out or "")
    if not m:
        return False
    value = (m.group(1) or "").strip().strip("`*_\"', ").strip()
    if value and value[0] not in "[{":
        from tools.logger import is_null_ish
        if is_null_ish(value):
            return False
    return True


def _old_package_object(text):
    decoder = json.JSONDecoder()
    i = text.find("{")
    while i != -1:
        try:
            obj, end = decoder.raw_decode(text, i)
        except json.JSONDecodeError:
            i = text.find("{", i + 1)
            continue
        if isinstance(obj, dict) and {ORC._package_key(k) for k in obj} & set(ORC._COORD_PACKAGE_KEYS):
            return obj, i, end
        i = text.find("{", end)
    return None


def _old_render(key, value):
    if key == "SPECIALISTS_TO_CALL" and isinstance(value, list):
        return [f"SPECIALISTS_TO_CALL:\n```json\n{json.dumps(value, indent=2, ensure_ascii=False)}\n```"]
    return ORC._render_package_field(key, value)


def _old_normalise(text):
    if not text or _old_specialists_parsed(text) is not None:
        return text, False
    found = _old_package_object(text)
    if found is None:
        return text, False
    obj, start, end = found
    fields = {}
    for k, v in obj.items():
        key = ORC._package_key(k)
        if ORC._PACKAGE_KEY_RE.match(key) and key not in fields:
            fields[key] = v
    ordered = [k for k in ORC._COORD_PACKAGE_KEYS if k in fields] + \
              [k for k in fields if k not in ORC._COORD_PACKAGE_KEYS]
    blocks = [line for k in ordered for line in _old_render(k, fields[k])]
    before = re.search(r"```[A-Za-z]*[ \t]*\n?[ \t]*$", text[:start])
    after = re.match(r"[ \t]*\n?[ \t]*```", text[end:])
    if before and after:
        start, end = before.start(), end + after.end()
    return (text[:start] + "\n\n".join(blocks) + text[end:]).strip(), True


def _old_dispatch_list(coord_output):
    """The dispatcher's own reader before 12-02 (_dispatch_specialists' head)."""
    match = re.search(r'SPECIALISTS_TO_CALL:\s*```json\s*(.*?)```', coord_output, re.DOTALL)
    if not match:
        match = re.search(r'SPECIALISTS_TO_CALL:\s*(\[.*?\])\s*(?:\n\n|\Z)', coord_output, re.DOTALL)
    if not match:
        return []
    try:
        out = json.loads(match.group(1).strip())
    except json.JSONDecodeError:
        return []
    return out if isinstance(out, list) else []


def _old_code():
    return patched([(ORC, "_specialists_parsed", _old_specialists_parsed),
                    (ORC, "_specialists_line_lost", _old_line_lost),
                    (ORC, "_normalise_coord_package", _old_normalise)])


def _old_run_coordinator():
    """The pre-fix _run_coordinator, rebuilt from the current source by removing exactly the two
    12-02 changes (the no-record branch, A5; the retry's ceiling, A4) and compiled against the
    orchestrator's own globals."""
    import inspect
    import textwrap
    src = textwrap.dedent(inspect.getsource(ORC._run_coordinator.__wrapped__
                                            if hasattr(ORC._run_coordinator, "__wrapped__")
                                            else ORC._run_coordinator))
    old, n = re.subn(r"    if first is None:\n(?:        .*\n|\s*\n)+?    elif wrote:",
                     "    if wrote:", src)
    assert n == 1, "the A5 branch was not found — update this test with the code"
    old, n = re.subn(r",\n\s*max_output_tokens=_COORD_RETRY_OUTPUT_TOKENS\)", ")", old)
    assert n == 1, "the A4 ceiling was not found — update this test with the code"
    ns: dict = {}
    exec(compile(old, "<pre-fix _run_coordinator>", "exec"), vars(ORC), ns)
    return ns["_run_coordinator"]


# --- a real _run_coordinator over a scripted first/second attempt ------------------------------

class Attempts:
    """`_run_single_agent` for the Coordinator: each call returns the next text and records its
    finish on a pushed trace record (when a trace is running), the way the provider paths do.
    Records each call's thinking budget and output ceiling."""

    def __init__(self, texts, finish="STOP"):
        self.texts = list(texts)
        self.finish = finish
        self.calls: list[dict] = []

    def __call__(self, agent, user_input, **k):
        self.calls.append({"thinking_budget": k.get("thinking_budget"),
                           "max_output_tokens": k.get("max_output_tokens")})
        text = self.texts[min(len(self.calls), len(self.texts)) - 1]
        if TR.get_trace() is not None:
            rec = TR.push_agent(agent, "gemini", "models/gemini-3.5-flash-lite")
            rec.ensure_turn(1).finish_reason = self.finish
            rec.ensure_turn(1).output_text = text
            TR.pop_agent(rec)
        return text


def _run_coord(texts, *, trace=True, finish="STOP"):
    """(final package, attempts, events)."""
    import tools.logger as LOG
    events: list[dict] = []
    att = Attempts(texts, finish)
    with patched([(ORC, "_run_single_agent", att),
                  (LOG, "write_quality_event",
                   lambda event_type, **k: events.append({"event_type": event_type, **k}))]):
        if trace:
            TR.start_request_trace("hello", "sarah_chen")
        try:
            out = ORC._run_coordinator("hello", "sarah_chen", "gemini", None, None)
        finally:
            TR.set_trace(None)
    return out, att, events


# --- A2: ordinary no-specialist packages are decisions, not losses ----------------------------

NO_ONE_CASES = {
    "[] then a single newline and the next field":
        "RESOLVED_INTENT: hi\nSPECIALISTS_TO_CALL: []\nKNOWLEDGE_TO_LOAD: []\nUSER_STATE: fine",
    "bold label": "RESOLVED_INTENT: hi\n\n**SPECIALISTS_TO_CALL:** []\n\nUSER_STATE: fine",
    "bold label, colon outside": "RESOLVED_INTENT: hi\n**SPECIALISTS_TO_CALL**: []",
    "label then none on the next line": "RESOLVED_INTENT: hi\nSPECIALISTS_TO_CALL:\nnone\n\nUSER_STATE: x",
    "label then '- none' on the next line": "RESOLVED_INTENT: hi\nSPECIALISTS_TO_CALL:\n- none\n",
    "none needed — casual greeting": "RESOLVED_INTENT: hi\nSPECIALISTS_TO_CALL: none needed — casual greeting",
    "No specialists needed.": "SPECIALISTS_TO_CALL: No specialists needed.\nUSER_STATE: fine",
    "N/A in backticks": "SPECIALISTS_TO_CALL: `N/A`",
    "a fence tagged JSON, empty": "SPECIALISTS_TO_CALL:\n```JSON\n[]\n```\nUSER_STATE: fine",
    "an untagged fence, empty": "SPECIALISTS_TO_CALL:\n```\n[]\n```",
}


@check("A2. each ordinary no-specialist package reads as a decision ([]), never lost — and the "
       "pre-fix reader called every one of them lost")
def _():
    for why, text in NO_ONE_CASES.items():
        assert ORC._specialists_parsed(text) == [], (why, ORC._specialists_field(text))
        assert ORC._specialists_line_lost(text) is False, why
        assert ORC._parse_specialists(text) == [], why
    old_lost = [why for why, text in NO_ONE_CASES.items()
                if _old_specialists_parsed(text) is None and _old_line_lost(text)]
    # "N/A in backticks" was already a decision before, and the colon-outside-bold label was not
    # seen at all (absent — so a NON-empty list written that way routed no one, silently, which
    # the dispatch check below covers); every other one was read as lost.
    assert set(NO_ONE_CASES) - set(old_lost) == {"N/A in backticks", "bold label, colon outside"}, \
        old_lost


@check("A2. a list in a fence tagged JSON or untagged, after a single newline, or in bold is "
       "read and dispatched — the pre-fix dispatcher read none of them")
def _():
    sp = [{"agent": "physical_health", "directive": "check the dose"}]
    cases = {
        "JSON tag": "SPECIALISTS_TO_CALL:\n```JSON\n" + json.dumps(sp, indent=2) + "\n```\nUSER_STATE: x",
        "untagged": "SPECIALISTS_TO_CALL:\n```\n" + json.dumps(sp) + "\n```",
        "single newline": "SPECIALISTS_TO_CALL: " + json.dumps(sp) + "\nUSER_STATE: x",
        "bold": "**SPECIALISTS_TO_CALL:** " + json.dumps(sp) + "\n\nUSER_STATE: x",
        "bold, colon outside": "**SPECIALISTS_TO_CALL**: " + json.dumps(sp) + "\n\nUSER_STATE: x",
        "multi-line, unfenced": "SPECIALISTS_TO_CALL:\n" + json.dumps(sp, indent=2) + "\nUSER_STATE: x",
    }
    for why, text in cases.items():
        assert ORC._parse_specialists(text) == sp, (why, ORC._specialists_field(text))
    assert all(_old_dispatch_list(t) == [] for t in cases.values()), \
        {w: _old_dispatch_list(t) for w, t in cases.items()}


@check("A2. only a LABEL at the start of a line counts: a mention inside RESOLVED_INTENT is not "
       "the routing (absent, not lost) — the pre-fix reader called it lost")
def _():
    text = ("RESOLVED_INTENT: a greeting, so SPECIALISTS_TO_CALL: is left out on purpose\n"
            "USER_STATE: cheerful")
    assert ORC._specialists_field(text) == ("absent", None)
    assert ORC._specialists_line_lost(text) is False
    assert _old_line_lost(text) is True


@check("A2. a list really lost is still lost: cut mid-JSON, unclosed fence, prose, a bare object, "
       "an empty label before the next field")
def _():
    for text in ("SPECIALISTS_TO_CALL:\n```json\n[\n  {\"agent\": \"Physical Health\", \"dire",
                 "SPECIALISTS_TO_CALL: [{\"agent\": \"physical_health\"",
                 "SPECIALISTS_TO_CALL: Physical Health and Mental Wellbeing",
                 "SPECIALISTS_TO_CALL: {\"agent\": \"x\"}",
                 "SPECIALISTS_TO_CALL:\nUSER_STATE: fine"):
        assert ORC._specialists_parsed(text) is None and ORC._specialists_line_lost(text), text


@check("A2. through the real _run_coordinator: a STOP package with `[]` and a single newline "
       "makes ONE Coordinator call and no event; the pre-fix code made two and wrote "
       "ROUTING_PACKAGE_MALFORMED")
def _():
    text = NO_ONE_CASES["[] then a single newline and the next field"]
    out, att, events = _run_coord([text, text])
    assert len(att.calls) == 1 and events == [], (att.calls, events)
    with _old_code():
        _out, att_old, events_old = _run_coord([text, text])
    assert len(att_old.calls) == 2, att_old.calls
    assert [e["event_type"] for e in events_old] == ["ROUTING_PACKAGE_MALFORMED"], events_old


@check("A2. through the real _run_coordinator: 'none needed — casual greeting' and the mid-sentence "
       "mention make one call each, no event")
def _():
    for text in (NO_ONE_CASES["none needed — casual greeting"],
                 "RESOLVED_INTENT: hi, SPECIALISTS_TO_CALL: not needed here\nUSER_STATE: fine"):
        _out, att, events = _run_coord([text, text])
        assert len(att.calls) == 1 and events == [], (text, att.calls, events)


# --- A3: what the JSON-object rewrite may pick up ---------------------------------------------

FIN = [{"agent": "finance", "directive": "pay the card"}]
PH = [{"agent": "physical_health", "directive": "check the dose"}]


@check("A3. an object quoted inside RESOLVED_INTENT is never the routing: nothing is dispatched "
       "— the pre-fix rewrite dispatched Finance from it")
def _():
    text = ('RESOLVED_INTENT: the user pasted {"SPECIALISTS_TO_CALL": ' + json.dumps(FIN) + '}\n'
            'USER_STATE: calm')
    out, rewritten = ORC._normalise_coord_package(text)
    assert not rewritten and out == text
    assert ORC._parse_specialists(out) == []
    old_out, old_rewritten = _old_normalise(text)
    assert old_rewritten and _old_dispatch_list(old_out) == FIN, old_out


@check("A3. an object in a reply that has another labelled field is not rewritten either, even "
       "pretty-printed on its own lines")
def _():
    text = ("RESOLVED_INTENT: hi\nUSER_STATE: calm\n```json\n"
            + json.dumps({"SPECIALISTS_TO_CALL": FIN}, indent=2) + "\n```")
    assert ORC._normalise_coord_package(text) == (text, False)


@check("A3. the whole reply as one object (fenced or bare, prose around it with no label) is "
       "rewritten; SPECIALISTS_TO_CALL comes out as ONE line of JSON with a blank line after it")
def _():
    obj = {"RESOLVED_INTENT": "rough night", "SPECIALISTS_TO_CALL": PH,
           "KNOWLEDGE_TO_LOAD": ["health"]}
    for text in ("```json\n" + json.dumps(obj, indent=2) + "\n```",
                 json.dumps(obj),
                 "Here is the package.\n```json\n" + json.dumps(obj, indent=2) + "\n```\n"):
        out, rewritten = ORC._normalise_coord_package(text)
        assert rewritten, text
        assert "SPECIALISTS_TO_CALL: " + json.dumps(PH) + "\n\n" in out, out
        assert "```" not in out and ORC._parse_specialists(out) == PH, out


@check("A3. several objects: the one carrying SPECIALISTS_TO_CALL is chosen — the pre-fix rewrite "
       "took the first and dispatched no one")
def _():
    text = ('```json\n{"USER_STATE": "tired"}\n```\n\n```json\n'
            + json.dumps({"RESOLVED_INTENT": "dose check", "SPECIALISTS_TO_CALL": PH}) + "\n```")
    out, rewritten = ORC._normalise_coord_package(text)
    assert rewritten and ORC._parse_specialists(out) == PH, out
    old_out, _ = _old_normalise(text)
    assert _old_dispatch_list(old_out) == [], old_out


@check("A3. a single {\"package\": {...}} wrapper is unwrapped — the pre-fix rewrite ignored it")
def _():
    text = json.dumps({"package": {"RESOLVED_INTENT": "x", "SPECIALISTS_TO_CALL": PH}})
    out, rewritten = ORC._normalise_coord_package(text)
    assert rewritten and ORC._parse_specialists(out) == PH and "RESOLVED_INTENT: x" in out, out
    assert _old_normalise(text) == (text, False)


@check("A3. an exact duplicate SPECIALISTS_TO_CALL key: the non-empty list wins, wherever it "
       "sits — the pre-fix decoder kept the last one, []")
def _():
    text = ('{"SPECIALISTS_TO_CALL": ' + json.dumps(PH) + ', "RESOLVED_INTENT": "x", '
            '"SPECIALISTS_TO_CALL": []}')
    out, rewritten = ORC._normalise_coord_package(text)
    assert rewritten and ORC._parse_specialists(out) == PH, out
    text2 = '{"SPECIALISTS_TO_CALL": [], "SPECIALISTS_TO_CALL": ' + json.dumps(PH) + '}'
    assert ORC._parse_specialists(ORC._normalise_coord_package(text2)[0]) == PH
    old_out, _ = _old_normalise(text)
    assert _old_dispatch_list(old_out) == [], old_out
    # a nested object's duplicate record never leaks into what is rendered
    text3 = '{"SPECIALISTS_TO_CALL": [{"agent": "finance", "agent": "logistics", "directive": "x"}]}'
    out3 = ORC._normalise_coord_package(text3)[0]
    assert "\\u0000" not in out3 and "\x00" not in out3, out3


@check("A3. a ``` inside a directive survives the rewrite (one-line JSON) — the pre-fix fenced "
       "rendering was closed by it and dispatched no one")
def _():
    sp = [{"agent": "logistics", "directive": "send it as ```code``` please"}]
    text = "```json\n" + json.dumps({"RESOLVED_INTENT": "x", "SPECIALISTS_TO_CALL": sp}) + "\n```"
    assert ORC._parse_specialists(ORC._normalise_coord_package(text)[0]) == sp
    assert _old_dispatch_list(_old_normalise(text)[0]) == []


# --- A4: the retry keeps the first ceiling -----------------------------------------------------

CUT = "RESOLVED_INTENT: x\n\nSPECIALISTS_TO_CALL:\n```json\n[\n  {\"agent\": \"Physical Health\", \"dire"
GOOD = "RESOLVED_INTENT: x\n\nSPECIALISTS_TO_CALL: " + json.dumps(PH) + "\n\nUSER_STATE: x"


@check("A4. the retry is called with thinking 512 and the first attempt's 7,168 ceiling; the "
       "pre-fix retry passed no ceiling, so the path's own (4,096 + 512 = 4,608) applied")
def _():
    _out, att, _ev = _run_coord([CUT, GOOD], finish="MAX_TOKENS")
    assert att.calls[1] == {"thinking_budget": 512, "max_output_tokens": 7168}, att.calls
    assert ORC._max_output_tokens(512) == 4608      # what a budget-only call gets


class _Models:
    def __init__(self):
        self.ceilings: list[int] = []

    def generate_content(self, model, contents, config):
        from google.genai import types
        self.ceilings.append(config.max_output_tokens)
        cand = type("C", (), {"content": types.Content(role="model", parts=[types.Part(text="ok")]),
                              "finish_reason": "STOP"})()
        return type("R", (), {"candidates": [cand], "usage_metadata": None})()


@check("A4. the ceiling reaches the request: the native loop sends max_output_tokens 7,168 with "
       "a 512 budget, and the cached path's compat fallback carries it too")
def _():
    import os
    client = type("Cl", (), {"models": _Models()})()
    ORC._run_gemini_native_loop(client, "gemini-3.5-flash-lite", "s", "u", [], {},
                                thinking_budget=512, max_output_tokens=7168)
    ORC._run_gemini_native_loop(client, "gemini-3.5-flash-lite", "s", "u", [], {},
                                thinking_budget=512)
    assert client.models.ceilings == [7168, 4608], client.models.ceilings
    seen: list[dict] = []
    saved = os.environ.pop("GOOGLE_CLOUD_PROJECT", None)
    try:
        with patched([(ORC, "run_session_gemini", lambda *a, **k: seen.append(k) or "ok")]):
            ORC.run_session_gemini_cached("s", "u", [], {}, thinking_budget=512,
                                          max_output_tokens=7168)
    finally:
        if saved is not None:
            os.environ["GOOGLE_CLOUD_PROJECT"] = saved
    assert seen[0]["max_output_tokens"] == 7168 and seen[0]["thinking_budget"] == 512, seen


@check("A4. _run_single_agent hands the ceiling to the cached call only when one is set")
def _():
    seen: list[dict] = []

    def fake(system_prompt, user_input, tool_schemas, tool_handlers, **k):
        seen.append(k)
        return "SPECIALISTS_TO_CALL: []"
    with patched([(ORC, "run_session_gemini_cached", fake),
                  (ORC, "load_recent_context", lambda *a, **k: ""),
                  (ORC, "load_config", lambda *a, **k: ""),
                  (ORC, "session_kind", lambda *a, **k: None),
                  (ORC, "_load_coordinator_context", lambda *a, **k: ""),
                  (ORC, "_data_object_manifest", lambda *a, **k: "")]):
        from core.persona import persona_scope
        import tempfile
        from core import persona as persona_mod
        with tempfile.TemporaryDirectory() as td, \
                patched([(persona_mod, "_ROOT", Path(td)), (TR, "ROOT", Path(td))]):
            (Path(td) / "config" / "personas" / "sarah_chen").mkdir(parents=True)
            (Path(td) / "data" / "personas" / "sarah_chen").mkdir(parents=True)
            with persona_scope("sarah_chen"):
                ORC._run_single_agent("coordinator", "hi", persona="sarah_chen", provider="gemini",
                                      thinking_budget=512, max_output_tokens=7168)
                ORC._run_single_agent("coordinator", "hi", persona="sarah_chen", provider="gemini")
    assert seen[0].get("max_output_tokens") == 7168 and seen[0]["thinking_budget"] == 512, seen[0]
    assert "max_output_tokens" not in seen[1], seen[1]


# --- A5: no trace record, no retry ---------------------------------------------------------------

@check("A5. with no trace record of the first attempt a lost package is NOT retried (the write "
       "guard could not be read) and the event says why — the pre-fix code retried blind")
def _():
    malformed = "RESOLVED_INTENT: x\nSPECIALISTS_TO_CALL: [{\"agent\": \"physical_health\""
    _out, att, events = _run_coord([malformed, GOOD], trace=False)
    assert len(att.calls) == 1, att.calls
    assert len(events) == 1 and "no trace record" in events[0]["detail"], events
    # with a record and no write, the retry still runs
    _o, att_t, _e = _run_coord([malformed, GOOD], trace=True)
    assert len(att_t.calls) == 2, att_t.calls
    with patched([(ORC, "_run_coordinator", _old_run_coordinator())]):
        _o, att_old, _e = _run_coord([malformed, GOOD], trace=False)
    assert len(att_old.calls) == 2, "the pre-fix guard should have retried blind"


@check("A4 on the pre-fix _run_coordinator: the retry carried no ceiling")
def _():
    with patched([(ORC, "_run_coordinator", _old_run_coordinator())]):
        _out, att, _ev = _run_coord([CUT, GOOD], finish="MAX_TOKENS")
    assert att.calls[1] == {"thinking_budget": 512, "max_output_tokens": None}, att.calls


def main() -> int:
    passed = 0
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f"\n     {detail}" if detail else ""))
        passed += ok
    print(f"\n{passed}/{len(RESULTS)} passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
