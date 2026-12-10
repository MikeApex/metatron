"""
tests/test_reply_checks.py — Stage 5 M19: a quality event when a reply opens a sentence with a
listed filler phrase (archive/plans/instructions_to_code_stage5_one_channel_plan_2026-11-23.md
§ 1 M19). Detection only. The quality-event writer is stubbed.

    python3 tests/test_reply_checks.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("METATRON_AUTH_PASSWORD", "x")

import tools.logger as LOG  # noqa: E402
import tools.reply_checks as RC  # noqa: E402

_EVENTS: list[dict] = []
LOG.write_quality_event = lambda **k: _EVENTS.append(k) or "ok"

_results: list[tuple[str, bool, str]] = []


def check(name: str):
    def deco(fn):
        _EVENTS.clear()
        try:
            fn()
            _results.append((name, True, ""))
        except Exception as exc:  # noqa: BLE001
            _results.append((name, False, f"{type(exc).__name__}: {exc}"))
        return fn
    return deco


@check("1. 'Enjoy the museum.' fires, once, with the sentence as detail")
def _():
    reply = "The V&A is open until 22:00 on Fridays. Enjoy the museum."
    assert RC.check_filler(reply) == "Enjoy the museum.", RC.check_filler(reply)
    _EVENTS.clear()
    RC.check_filler(reply)
    assert [e["event_type"] for e in _EVENTS] == ["FILLER_PHRASE"], _EVENTS
    assert _EVENTS[0]["detail"] == "Enjoy the museum." and _EVENTS[0]["source_agent"] == "synthesizer"


@check("2. 'You'd enjoy the quieter route.' does not fire — advice, not a sentence start")
def _():
    assert RC.check_filler("You'd enjoy the quieter route. It adds four minutes.") is None
    assert RC.check_filler("Take the 9:12 — you will enjoy the view.") is None
    assert not _EVENTS


@check("3. one event for two matches in one reply; a line start and the other phrases match")
def _():
    reply = "Booked for 7.\nHave a great time! Hope it goes well."
    assert RC.check_filler(reply) == "Have a great time!", RC.check_filler(reply)
    assert len(_EVENTS) == 1, _EVENTS
    assert RC.check_filler("Have fun.") and RC.check_filler('Done. "Enjoy your trip."')


@check("4. the reply text is unchanged")
def _():
    reply = "Enjoy it."
    copy = str(reply)
    RC.check_filler(reply)
    assert reply == copy


@check("the list lives in config, and the module points at the rule's home")
def _():
    text = (ROOT / "config" / "modules" / "filler_phrases.yaml").read_text()
    assert "synthesizer.md" in text and "sentence_starts" in text


@check("both pipeline twins run the detector — by behaviour (review item 14): a real twin over a "
       "scripted provider writes one FILLER_PHRASE for an 'Enjoy …' reply, and none for a clean one")
def _():
    sys.path.insert(0, str(ROOT / "tests"))
    from support.stage3_fixtures import (PERSONA, Script, collect_stream, coordinator_package,
                                         pipeline, sandbox)
    import core.orchestrator as ORC
    for stream in (False, True):
        for reply, expected in (("Booked for 7. Enjoy the museum.", 1), ("Booked for 7.", 0)):
            _EVENTS.clear()
            with sandbox():
                s = Script({"coordinator": coordinator_package([])}, synth_reply=reply)
                with pipeline(s):
                    if stream:
                        collect_stream(ORC.run_pipeline_session_stream(
                            "book the museum", persona=PERSONA, provider="openai"))
                    else:
                        ORC.run_pipeline_session("book the museum", persona=PERSONA,
                                                 provider="openai")
            got = [e for e in _EVENTS if e.get("event_type") == "FILLER_PHRASE"]
            assert len(got) == expected, (stream, reply, _EVENTS)


# --- Off-chat handoff (Mike, 2026-12-10): a reply that sends the user outside the chat files a
# change request when the turn filed none. Replies below are the live wording seen 10-26 → 12-10.

_HANDOFF = ("Mike, that's noted — it needs a change on my side, outside our conversation. "
            "Which takes priority this afternoon?")


@check("H1. every live variant of the handoff sentence is found; ordinary uses of 'outside' are not")
def _():
    for reply in (_HANDOFF,
                  "That behavior needs an adjustment outside our conversation so a blocked day "
                  "cleanly silences those prompts.",
                  "That is right, Mike—it is noted and will be handled outside our conversation.",
                  "It needs an adjustment on my side outside our conversation to clear the entry."):
        assert RC.find_offchat_handoff(reply), reply
    assert RC.find_offchat_handoff(_HANDOFF) == ("Mike, that's noted — it needs a change on my "
                                                 "side, outside our conversation.")
    for reply in ("Walk outside for ten minutes.", "Blocks outside childcare are too large.",
                  "Your time outside the office is protected.", ""):
        assert RC.find_offchat_handoff(reply) is None, reply


@check("H2. nothing filed this turn → one INSTRUCTION_CHANGE_REQUEST carrying the user's words "
       "and the reply sentence")
def _():
    d = RC.ensure_handoff_filed(_HANDOFF, "Start logging my steps, sleep and diet every day", False)
    assert [e["event_type"] for e in _EVENTS] == ["INSTRUCTION_CHANGE_REQUEST"], _EVENTS
    assert _EVENTS[0]["source_agent"] == "handoff_guard"
    assert "steps, sleep and diet" in d and "outside our conversation" in d, d


@check("H3. no event when the turn already filed, on a scheduled turn, or with no handoff")
def _():
    assert RC.ensure_handoff_filed(_HANDOFF, "do X", True) is None
    assert RC.ensure_handoff_filed(_HANDOFF, None, False) is None
    assert RC.ensure_handoff_filed(_HANDOFF, "   ", False) is None
    assert RC.ensure_handoff_filed("Booked for 7.", "do X", False) is None
    assert not _EVENTS, _EVENTS


@check("H4. a logger refusal is swallowed: None, never an exception")
def _():
    saved = LOG.write_quality_event
    def boom(**k):
        raise ValueError("refused")
    LOG.write_quality_event = boom
    try:
        assert RC.ensure_handoff_filed(_HANDOFF, "do X", False) is None
    finally:
        LOG.write_quality_event = saved


@check("H5. trace: a write_quality_event of a request type or a request_build counts as filed; "
       "a ROUTING_MISS, a SELF_APPLIED or a failed call does not; subagents are walked")
def _():
    from types import SimpleNamespace as NS
    import core.orchestrator as ORC
    def tr(*calls, sub=False):
        rec = NS(turns=[NS(tool_calls=list(calls))], subagents=[])
        top = NS(turns=[], subagents=[rec]) if sub else rec
        return NS(pipeline=[top])
    q = lambda t, ok=True: NS(name="write_quality_event", args={"event_type": t}, ok=ok)
    assert ORC._trace_filed_change_request(tr(q("INSTRUCTION_CHANGE_REQUEST")))
    assert ORC._trace_filed_change_request(tr(q("feature_request"), sub=True))
    assert ORC._trace_filed_change_request(tr(NS(name="request_build", args={}, ok=True)))
    assert not ORC._trace_filed_change_request(tr(q("ROUTING_MISS"), q("SELF_APPLIED")))
    assert not ORC._trace_filed_change_request(tr(q("FEATURE_REQUEST", ok=False)))
    assert not ORC._trace_filed_change_request(NS(pipeline=[]))


@check("H6. both pipeline twins, by behaviour: a handoff reply with no dev_request files one by "
       "code; with a dev_request in its [CONTEXT] block it files only that one")
def _():
    sys.path.insert(0, str(ROOT / "tests"))
    from support.stage3_fixtures import (PERSONA, Script, collect_stream, coordinator_package,
                                         pipeline, sandbox)
    import core.orchestrator as ORC
    ctx_with = ('\n[CONTEXT]{"open_threads": [], "patterns": [], "follow_ups": [], '
                '"dev_request": {"type": "INSTRUCTION_CHANGE_REQUEST", '
                '"detail": "log steps daily"}}[/CONTEXT]')
    for stream in (False, True):
        for reply, want in ((_HANDOFF, ["handoff_guard"]),
                            (_HANDOFF + ctx_with, ["synthesizer"]),
                            ("Booked for 7.", [])):
            _EVENTS.clear()
            with sandbox():
                s = Script({"coordinator": coordinator_package([])}, synth_reply=reply)
                with pipeline(s):
                    # The fixture stubs persist_context_block to a no-op; this turn needs its
                    # dev_request half, whose return value is what the check reads.
                    ORC.persist_context_block = (
                        lambda ctx, user_text=None: bool(ctx) and
                        ORC._persist_dev_request(ctx.get("dev_request")))
                    if stream:
                        collect_stream(ORC.run_pipeline_session_stream(
                            "log my steps every day", persona=PERSONA, provider="openai"))
                    else:
                        ORC.run_pipeline_session("log my steps every day", persona=PERSONA,
                                                 provider="openai")
            got = [e.get("source_agent") for e in _EVENTS
                   if e.get("event_type") == "INSTRUCTION_CHANGE_REQUEST"]
            assert got == want, (stream, reply[:40], _EVENTS)


if __name__ == "__main__":
    for name, ok, detail in _results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"\n      {detail}" if detail else ""))
    passed = sum(1 for _, ok, _ in _results if ok)
    print(f"\n{passed}/{len(_results)} passed")
    sys.exit(0 if passed == len(_results) else 1)
