"""
tests/test_book_1_6.py — the Book, Mark 3 plan § 6 row 1.6 (archive/plans/mark3_plan_2026-12-14.md).

Covered, all offline (the real pipeline twins over tests/support/stage3_fixtures' scripted
provider, on a temporary persona tree; every model call and the spend meter stubbed):

  1. a failed turn is traced — both twins, the single-agent path, and a stream abandoned early —
     with the error class, the code step it failed in, and the raise site;
  2. a trace carries the journal id bound by its caller, a job for scheduled work, and
     background work inherits the starting input's ids;
  3. code steps are timed with design § 9's step names;
  4. translation is metered: the spend meter sees its tokens, and the trace records it;
  5. cost per user per day sums trace tokens × the spend guard's own prices;
  6. the disk-use line counts the journal, attachments and traces per persona.

Synthetic persona only (stage3_fixtures' PERSONA); no real data is read.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from support.stage3_fixtures import (PERSONA, Script, collect_stream, coordinator_package,  # noqa: E402
                                     patched, pipeline, sandbox)

from core import orchestrator as ORC  # noqa: E402
from core import spend_guard as SG  # noqa: E402
from core import trace as TR  # noqa: E402
from core import translate as XL  # noqa: E402
import tools.book as BOOK  # noqa: E402
import tools.diarist as DI  # noqa: E402

PH = [{"agent": "physical_health", "directive": "Check sleep."}]
PACKAGE = "RESOLVED_INTENT: rough morning\n\n" + coordinator_package(PH)


@pytest.fixture(autouse=True)
def _clean_thread():
    TR.set_trace(None)
    TR._set_current_agent(None)
    with patched([(DI, "write_journal", lambda *a, **k: "Journal entry written")]):
        yield
    TR.set_trace(None)
    TR._set_current_agent(None)


def _traces(sb) -> list[dict]:
    d = sb["data"] / "traces"
    out = []
    for f in sorted(d.glob("*.jsonl")) if d.is_dir() else []:
        out += [json.loads(line) for line in f.read_text().splitlines() if line.strip()]
    return out


def _coord(text: str = PACKAGE):
    return patched([(ORC, "_run_coordinator", lambda *a, **k: text)])


def _boom(*a, **k):
    raise RuntimeError("synthetic failure")


def _drain(gen) -> str:
    """Read a stream to its end, as core/server.py's producers do (`for chunk in …`), then
    render it. collect_stream alone stops at [DONE], which abandons the generator."""
    return collect_stream(list(gen))


# --- 1. failed turns are traced --------------------------------------------------------------

def test_a_blocking_turn_that_raises_writes_a_failed_trace():
    with sandbox() as sb, pipeline(Script({})), patched([(ORC, "_run_coordinator", _boom)]):
        with pytest.raises(RuntimeError):
            ORC.run_pipeline_session("How did I sleep?", persona=PERSONA, provider="gemini")
        assert TR.get_trace() is None, "the failed turn's trace is unbound"
        recs = _traces(sb)
    assert len(recs) == 1, recs
    r = recs[0]
    assert r["outcome"] == "error"
    assert r["error"]["class"] == "RuntimeError"
    assert (r["error"]["step"], r["error"]["part"]) == ("assemble", "coordinator")
    assert r["error"]["at"].startswith("tests/") is False
    assert r["user_input"] == "How did I sleep?"
    print("FAILED TRACE (blocking):", json.dumps(r["error"]), r["steps"])


def test_a_streamed_turn_that_raises_writes_a_failed_trace():
    with sandbox() as sb, pipeline(Script({})), _coord(), \
            patched([(ORC, "_dispatch_from_coordinator", _boom)]):
        with pytest.raises(RuntimeError):
            _drain(ORC.run_pipeline_session_stream(
                "How did I sleep?", persona=PERSONA, provider="gemini"))
        assert TR.get_trace() is None
        recs = _traces(sb)
    assert len(recs) == 1, recs
    r = recs[0]
    assert r["outcome"] == "error" and r["error"]["class"] == "RuntimeError"
    assert (r["error"]["step"], r["error"]["part"]) == ("assemble", "specialists")
    # The steps before the failure are timed and kept.
    assert [s["step"] + "/" + s["part"] for s in r["steps"]][:2] == [
        "assemble/context", "assemble/coordinator"]
    print("FAILED TRACE (stream):", json.dumps(r["error"]))


def test_a_stream_abandoned_mid_reply_is_traced_as_closed():
    with sandbox() as sb, pipeline(Script({}, synth_reply="A fairly long reply, in chunks.")), \
            _coord():
        gen = ORC.run_pipeline_session_stream("Hello", persona=PERSONA, provider="gemini")
        first = next(gen)
        assert first
        gen.close()
        assert TR.get_trace() is None
        recs = _traces(sb)
    assert len(recs) == 1 and recs[0]["outcome"] == "closed", recs
    assert recs[0]["error"]["step"] == "reply"


def test_a_single_agent_session_that_raises_is_traced_once_as_failed():
    with sandbox() as sb, pipeline(Script({})), patched([(ORC, "_run_single_agent", _boom)]):
        with pytest.raises(RuntimeError):
            ORC.run_session("pattern_miner", "weekly review", persona=PERSONA, proactive=True)
        recs = _traces(sb)
    assert len(recs) == 1, recs
    assert recs[0]["outcome"] == "error" and recs[0]["error"]["class"] == "RuntimeError"


def test_a_trace_that_cannot_be_written_never_fails_the_turn():
    with sandbox(), pipeline(Script({}, synth_reply="Fine.")), _coord(), \
            patched([(TR, "_write", _boom)]):
        out = ORC.run_pipeline_session("Hello", persona=PERSONA, provider="gemini")
    assert out == "Fine."
    assert TR.get_trace() is None


# --- 2. traces keyed by journal id ------------------------------------------------------------

def test_a_turn_carries_the_journal_id_and_exchange_id_bound_by_its_caller():
    with sandbox() as sb, pipeline(Script({})), _coord():
        with TR.origin_scope(journal_id="ij_" + "a" * 32, exchange_id="ex-1"):
            _drain(ORC.run_pipeline_session_stream("Hi", persona=PERSONA,
                                                           provider="gemini"))
        # Outside the scope, nothing is inherited: a pooled thread must not key the next
        # request to this one's input.
        _drain(ORC.run_pipeline_session_stream("Again", persona=PERSONA,
                                                       provider="gemini"))
        recs = _traces(sb)
    assert recs[0]["journal_id"] == "ij_" + "a" * 32 and recs[0]["exchange_id"] == "ex-1"
    assert recs[1]["journal_id"] is None and recs[1]["exchange_id"] is None
    assert all(r["outcome"] == "ok" for r in recs)


def test_a_scheduled_turn_carries_its_job_name():
    with sandbox() as sb, pipeline(Script({}), extra=[
            (ORC, "session_kind", lambda *a, **k: "morning_brief")]), _coord():
        _drain(ORC.run_pipeline_session_stream(
            "SCHEDULER: morning brief", persona=PERSONA, provider="gemini", is_proactive=True))
        ORC.run_pipeline_session("SCHEDULER: nudge", persona=PERSONA, provider="gemini",
                                 is_proactive=True, nudge=True)
        recs = _traces(sb)
    assert [r["job"] for r in recs] == ["morning_brief", "day_plan_nudge"], recs


def test_a_scheduled_single_agent_run_is_named_even_when_no_job_matches():
    with sandbox() as sb, pipeline(Script({})), \
            patched([(ORC, "scheduled_job_for", lambda *a, **k: None)]):
        ORC.run_session("physical_health", "weekly review", persona=PERSONA, proactive=True,
                        scheduled_job=True)
        with patched([(ORC, "scheduled_job_for", lambda *a, **k: "physical_review")]):
            ORC.run_session("physical_health", "weekly review", persona=PERSONA,
                            proactive=True, scheduled_job=True)
        recs = _traces(sb)
    assert [r["job"] for r in recs] == ["scheduled:physical_health", "physical_review"], recs


def test_background_work_inherits_the_inputs_of_the_turn_that_started_it():
    with sandbox():
        with TR.origin_scope(journal_id="ij_start", exchange_id="ex-9"):
            parent = TR.start_request_trace("hello", PERSONA)
            carried = TR.inherited_origin()
        TR.set_trace(None)
        with TR.origin_scope(**carried):
            child = TR.start_request_trace("diarist", PERSONA, is_proactive=True)
            data = TR.finish_request_trace("")
    assert child.journal_id == "ij_start" and child.inputs == ["ij_start"]
    assert data["parent_trace_id"] == parent.trace_id and data["inputs"] == ["ij_start"]


def test_the_fire_and_forget_thread_carries_the_parent_origin(monkeypatch):
    import threading

    import tools.subagent as SA
    seen: dict = {}
    done = threading.Event()

    def fake_run_session(agent_name, user_input, persona=None, **kw):
        seen.update(TR.current_origin())
        done.set()
        return ""

    monkeypatch.setattr(ORC, "run_session", fake_run_session)
    with sandbox():
        with TR.origin_scope(journal_id="ij_ff"):
            parent = TR.start_request_trace("hello", PERSONA)
            out = SA.run_subagent("logistics", "check the diary", fire_and_forget=True)
        TR.set_trace(None)
        assert "dispatched" in out, out
        assert done.wait(5)
    assert seen.get("journal_id") == "ij_ff" and seen.get("parent_trace_id") == parent.trace_id
    assert seen.get("inputs") == ["ij_ff"]


# --- 3. code steps timed ------------------------------------------------------------------------

def test_every_main_step_of_a_turn_is_timed_with_the_design_names():
    arrived = datetime.now(timezone.utc) - timedelta(milliseconds=250)
    with sandbox() as sb, pipeline(Script({})), _coord():
        _drain(ORC.run_pipeline_session_stream("Hello", persona=PERSONA,
                                                       provider="gemini", received_at=arrived))
        ORC.run_pipeline_session("Hello", persona=PERSONA, provider="gemini",
                                 received_at=arrived)
        recs = _traces(sb)
    expected = ["receive/queue", "assemble/context", "assemble/coordinator", "assemble/resolve",
                "assemble/specialists", "apply/specialist_outputs", "screen/after_specialists",
                "assemble/synth_input", "reply/synthesizer", "apply/after_reply",
                "check/reply_checks", "release/deliver"]
    for r in recs:
        got = [f"{s['step']}/{s['part']}" for s in r["steps"]]
        assert got == expected, got
        assert all(isinstance(s["ms"], int) and s["ms"] >= 0 for s in r["steps"])
        assert r["steps"][0]["ms"] >= 200        # the queue wait is measured from arrival


def test_a_signoff_turn_is_timed_and_closes_with_release():
    with sandbox() as sb, pipeline(Script({})), _coord(), \
            patched([(ORC, "_signoff_skip", lambda *a, **k: True)]):
        ORC.run_pipeline_session("Over and out", persona=PERSONA, provider="gemini")
        recs = _traces(sb)
    assert recs[0]["steps"][-1]["step"] == "release" and recs[0]["steps"][-1]["part"] == "signoff"


# --- 4. translation metered ---------------------------------------------------------------------

def _fake_translate_call(metered: list):
    def fake(system_prompt, user_input, tool_schemas, tool_handlers, **kw):
        # What the real compat loop does: name the model called, then record the turn's tokens
        # on the running agent's record — which is where the spend meter is reached.
        ORC._note_model_called("gemini-3.8-flash")
        TR.record_turn_tokens(TR.get_current_agent(), 1, 120, 80, output_text="Здравей")
        return "Здравей"
    return fake


def test_translation_reaches_the_spend_meter_and_its_own_trace_when_none_is_open():
    metered: list = []
    with sandbox() as sb, patched([
            (ORC, "run_session_gemini", _fake_translate_call(metered)),
            (SG, "record_tokens", lambda model, tin, tout, tokens_cached=0:
                metered.append((model, tin, tout)))]):
        out = XL.translate("Hello", "bg", "Bulgarian")
        recs = _traces(sb)
    assert out == "Здравей"
    assert metered == [("gemini-3.8-flash", 120, 80)], metered
    assert len(recs) == 1 and recs[0]["source"] == "translate" and recs[0]["is_proactive"]
    agent = recs[0]["pipeline"][0]
    assert agent["agent"] == "translator" and agent["model"] == "gemini-3.8-flash"
    assert agent["total_input_tokens"] == 120
    # Traces stay English (core/translate.py): tokens are kept, the translated text is not.
    assert "Здравей" not in json.dumps(recs[0], ensure_ascii=False)


def test_translation_inside_a_turn_is_recorded_on_that_turn():
    metered: list = []
    with sandbox() as sb, patched([
            (ORC, "run_session_gemini", _fake_translate_call(metered)),
            (SG, "record_tokens", lambda model, tin, tout, tokens_cached=0:
                metered.append((model, tin, tout)))]):
        TR.start_request_trace("Hello", PERSONA)
        XL.translate("Hello", "bg", "Bulgarian")
        TR.finish_request_trace("Hello")
        recs = _traces(sb)
    assert len(recs) == 1
    assert [a["agent"] for a in recs[0]["pipeline"]] == ["translator"]
    assert metered == [("gemini-3.8-flash", 120, 80)]


def test_a_failed_translation_still_fails_open_and_unbinds():
    with sandbox(), patched([(ORC, "run_session_gemini", _boom)]):
        assert XL.translate("Hello", "bg", "Bulgarian") == "Hello"
        assert TR.get_trace() is None and TR.get_current_agent() is None


# --- 5. cost per user per day -------------------------------------------------------------------

def _write_traces(sb, day: str, records: list[dict]) -> None:
    d = sb["data"] / "traces"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / f"{day}.jsonl", "a") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")


def _agent(name, model, turns, subagents=()):
    return {"agent": name, "model": model, "subagents": list(subagents),
            "turns": [{"input_tokens": i, "output_tokens": o, "thinking_tokens": th,
                       "cached_tokens": c} for i, o, th, c in turns]}


def test_cost_per_user_per_day_is_trace_tokens_times_the_spend_guard_prices():
    day = "2026-12-01"
    with sandbox() as sb:
        _write_traces(sb, day, [
            {"trace_id": "t1", "journal_id": "ij_1", "outcome": "ok", "pipeline": [
                _agent("coordinator", "gemini-3.8-flash", [(10_000, 500, 300, 4_000)], [
                    _agent("logistics", "gemini-3.5-flash-lite", [(2_000, 100, 0, 0)])]),
                _agent("translator", "gemini-3.8-flash", [(300, 200, 0, 0)])]},
            {"trace_id": "t2", "job": "morning_brief", "is_proactive": True, "outcome": "error",
             "pipeline": [_agent("coordinator", "gemini-3.8-flash", [(5_000, 0, 0, 0)])]},
            {"trace_id": "t3", "outcome": "closed", "pipeline": []},
        ])
        _write_traces(sb, "2026-12-02", [
            {"trace_id": "t4", "pipeline": [_agent("x", "gemini-3.8-flash", [(9, 9, 0, 0)])]}])
        c = BOOK.cost_for_day(PERSONA, day)
        rows = BOOK.matrix(day, [PERSONA])
    want = (SG.estimate_usd("gemini-3.8-flash", 10_000, 800, tokens_cached=4_000)
            + SG.estimate_usd("gemini-3.5-flash-lite", 2_000, 100)
            + SG.estimate_usd("gemini-3.8-flash", 300, 200)
            + SG.estimate_usd("gemini-3.8-flash", 5_000, 0))
    assert want > 0, "the spend guard has prices for these models"
    assert c["usd"] == pytest.approx(want, abs=1e-6)
    assert (c["traces"], c["turns"], c["failed"], c["closed"]) == (3, 4, 1, 1)
    assert c["by_model"]["gemini-3.8-flash"]["output"] == 1_000
    assert c["by_job"]["morning_brief"] == pytest.approx(
        SG.estimate_usd("gemini-3.8-flash", 5_000, 0), abs=1e-6)
    assert rows[0]["translate_usd"] == pytest.approx(
        SG.estimate_usd("gemini-3.8-flash", 300, 200), abs=1e-6)
    assert rows[0]["keyed"] == {"journal": 1, "job": 1, "background": 0, "unkeyed": 1}
    text = BOOK.format_matrix(rows)
    assert PERSONA in text and "usd" in text


def test_step_times_summarise_the_days_steps():
    with sandbox() as sb:
        _write_traces(sb, "2026-12-03", [
            {"steps": [{"step": "assemble", "part": "coordinator", "ms": ms}]}
            for ms in (100, 200, 300, 400, 5000)])
        st = BOOK.step_times(PERSONA, "2026-12-03")
    assert st["assemble/coordinator"] == {"n": 5, "p50_ms": 300, "p95_ms": 5000}


def test_the_cost_cli_runs_on_a_day_with_no_traces(capsys):
    with sandbox():
        assert BOOK.main(["--cost", "--persona", PERSONA, "--date", "2020-01-01"]) == 0
    assert "$0.0000" in capsys.readouterr().out


# --- 6. the disk-use line -----------------------------------------------------------------------

def test_disk_use_counts_journal_attachments_and_traces_per_persona():
    with sandbox() as sb:
        d = sb["data"]
        (d / "input_journal" / "blobs").mkdir(parents=True)
        (d / "input_journal" / "2026-12-01.jsonl").write_bytes(b"x" * 100)
        (d / "input_journal" / "blobs" / "abc.vcf").write_bytes(b"x" * 50)
        (d / "attachments" / "2026-12-01").mkdir(parents=True)
        (d / "attachments" / "2026-12-01" / "a.png").write_bytes(b"x" * 1000)
        (d / "traces").mkdir()
        (d / "traces" / "2026-12-01.jsonl").write_bytes(b"x" * 7)
        (d / "unrelated.json").write_bytes(b"x" * 99999)
        use = BOOK.disk_use(PERSONA)
    assert use == {"input_journal": 150, "attachments": 1000, "traces": 7, "total": 1157}


# --- 12-17 Fable review: readers of trace files keep what they saw before the Book ------------

def test_a_failed_or_abandoned_turn_is_not_the_exchange_before_this_one():
    """Before the Book a failed turn was never written, so the referent block and correction
    attribution never saw it; they must not start reading it now (review finding 1)."""
    from tools.turn_referent import is_exchange
    turn = {"pipeline": [{"agent": "coordinator"}]}
    assert is_exchange(turn) is True                          # written before the Book
    assert is_exchange({**turn, "outcome": "ok"}) is True
    assert is_exchange({**turn, "outcome": "error"}) is False
    assert is_exchange({**turn, "outcome": "closed"}) is False


def test_the_translator_is_never_the_agent_a_correction_is_attributed_to():
    assert "translator" in ORC._HEAD_AND_ROOT_AGENTS          # review finding 2


def test_translation_and_failed_turns_are_not_counted_as_sessions(tmp_path, monkeypatch):
    """A blocking-path translation's own trace, and failed or abandoned turns, were never
    sessions before the Book; counting them would move every per-session figure (finding 3)."""
    import tools.analytics as AN
    monkeypatch.setattr(AN, "_persona_dir", lambda p, *a, **k: tmp_path / p)
    d = tmp_path / "ann" / "traces"
    d.mkdir(parents=True)
    rows = [
        {"is_proactive": False, "duration_ms": 10, "pipeline": [], "outcome": "ok"},
        {"is_proactive": True, "duration_ms": 5, "pipeline": [], "source": "translate"},
        {"is_proactive": False, "duration_ms": 5, "pipeline": [], "outcome": "error"},
        {"is_proactive": False, "duration_ms": 5, "pipeline": [], "outcome": "closed"},
    ]
    (d / "2026-12-17.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    row = AN.rollup_day("2026-12-17", "ann")
    assert row["sessions"] == 1, row
    assert row["user_sessions"] == 1 and row["proactive_sessions"] == 0, row


def test_a_day_is_priced_at_its_own_dated_rates(monkeypatch):
    """estimate_usd(on=day): a day before a dated rate change keeps the old rate (Mike, 12-17);
    no `on`, every live caller, is today as before."""
    cfg = {"pricing": {"m-test": {"input": 1.0, "output": 2.0,
                                  "from": {"2027-01-01": {"input": 3.0}}}}}
    monkeypatch.setattr(SG, "_load_config", lambda: cfg)
    assert SG.estimate_usd("m-test", 1_000_000, 0, on="2026-12-31") == 1.0
    assert SG.estimate_usd("m-test", 1_000_000, 0, on="2027-01-01") == 3.0
    assert SG.estimate_usd("m-test", 0, 1_000_000, on="2026-12-31") == 2.0
