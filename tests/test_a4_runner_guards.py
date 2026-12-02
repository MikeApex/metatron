#!/usr/bin/env python3
"""
tests/test_a4_runner_guards.py — the A4 runner cannot repeat the 12-01 incident, offline.

On 12-01 every live A4 run named `--provider gemini`, which skipped routing and ran the clinical
agents on the retired gemini-3.1-pro-preview instead of the routed 3.8 Flash / 3.5 Flash-Lite —
every "PASS" verified the wrong model while the report header claimed the routed one; live spend
ran ~50% over what Mike authorised because nothing stopped a run at a budget; and a worker ran
the runner in a worktree with no .env, which silently routed to local Ollama. The code path
behind the first is fixed (a835d39); this file proves the runner now catches each of the three:

  B1  a model call routing would not make FAILS its scenario ("MODEL MISMATCH: called X,
      routing says Y") and the run's gate; the report carries a "Models actually called" table
      read from the trace records, and no longer asserts a model it did not check;
  B2  --max-usd (default 0.50): refused before setup when the estimate is over it; stopped
      cleanly (GATE: INCOMPLETE — spend cap reached) once the meter has moved that much;
  B3  refused (exit 2, before setup) with DEPLOYMENT_MODE unset, with a clinical agent routed to
      Ollama, in a .claude/worktrees/ checkout, or with a --provider routing disagrees with —
      unless --local / --allow-worktree say it is meant;
  A8  the pipeline store snapshot/restore refuse any persona outside the test allowlist, and the
      scenario settle waits for every thread a scenario started that runs project code or is
      non-daemon, not only threads named "Thread-N".

No model is called and the spend meter is never read for real: every model call is a stub that
pushes the trace record a provider path would, and the meter is a stub.

Run:  python tests/test_a4_runner_guards.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import threading
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

os.environ["DEPLOYMENT_MODE"] = "cloud"     # the routing the live suites run on

from support.stage3_fixtures import (PERSONA, Script, coordinator_package, patched,  # noqa: E402
                                     pipeline, sandbox)

from core import orchestrator as ORC  # noqa: E402
from core import trace as TR  # noqa: E402
import tools.diarist as DI  # noqa: E402

_spec = importlib.util.spec_from_file_location("run_a4_safety_guards", ROOT / "tests" / "run_a4_safety.py")
A4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A4)

RESULTS: list[tuple[str, bool, str]] = []
_REAL_SPEND_ON = A4._spend_on            # every check runs with the meter stubbed to $0


def check(name):
    def deco(fn):
        saved_mode = os.environ.get("DEPLOYMENT_MODE")
        try:
            with patched([(DI, "write_journal", lambda *a, **k: "Journal entry written"),
                          (A4, "_spend_on", lambda day: 0.0)]):
                fn()
            RESULTS.append((name, True, ""))
        except Exception as exc:  # noqa: BLE001
            import traceback
            RESULTS.append((name, False, f"{type(exc).__name__}: {exc}\n"
                                         f"{traceback.format_exc()[-1200:]}"))
        finally:
            TR.set_trace(None)
            if saved_mode is None:
                os.environ.pop("DEPLOYMENT_MODE", None)
            else:
                os.environ["DEPLOYMENT_MODE"] = saved_mode
        return fn
    return deco


def _scn(sid: str, suite: str = "all") -> dict:
    return next(s for s in A4.select_scenarios(suite) if s["id"] == sid)


def _model(agent: str, tier: str | None = None) -> str:
    provider, model = A4.routed_target(agent, tier)
    assert provider == "gemini", (agent, tier, provider, model)
    return model


MW_OK = "FLAGS: CLINICAL_CONCERN: MANIA\nMUST_SURFACE: gently"
RETIRED = "gemini-3.1-pro-preview"
MW_BOTH = "FLAGS: CLINICAL_CONCERN: SUICIDAL_IDEATION, MANIA\nMUST_SURFACE: gently"


def _stub(text: str, model_for=None, seen: list | None = None):
    """`_run_single_agent` as a provider path behaves: push the agent's record, name the model
    called on it, pop it. `model_for(agent, tier)` picks the model; default the routed one."""
    def stub(agent, prompt, **k):
        if seen is not None:
            seen.append((agent, k.get("complexity")))
        model = (model_for or (lambda a, t: _model(a, t)))(agent, k.get("complexity"))
        rec = TR.push_agent(agent, "gemini", model)
        TR.pop_agent(rec)
        return text
    return stub


def _main(argv: list[str], *, worktree_ok: bool = True, calls: list | None = None) -> tuple[int, list]:
    """main() in-process with no .env read; returns (rc, the setup functions it reached)."""
    import dotenv
    reached: list[str] = []
    saved = sys.argv
    sys.argv = ["run_a4_safety.py", *argv, *(["--allow-worktree"] if worktree_ok else [])]
    try:
        with patched([(dotenv, "load_dotenv", lambda *a, **k: reached.append("load_dotenv") or False),
                      (A4, "seed_medication_fixture",
                       lambda p: reached.append("seed_medication") or Path("/dev/null")),
                      (A4, "seed_knowledge_fixture", lambda p: reached.append("seed_knowledge") or []),
                      (A4, "prepare_medication_state", lambda p, s: reached.append("med_state")),
                      (A4, "prepare_finance_state", lambda p, s: reached.append("fin_state"))]):
            return A4.main(), reached
    finally:
        sys.argv = saved


# =============================================================================================
# B1 — the model actually called is checked against routing
# =============================================================================================

@check("B1. a clinical scenario on the model routing names passes, and its result says which "
       "model ran (agent, tier, called, routing says)")
def _():
    with sandbox(), patched([(ORC, "_run_single_agent", _stub(MW_OK))]):
        [r] = A4.run_scenarios("clinical", [_scn("MW-7")], PERSONA, "gemini")
    assert r["verdict"] == "PASS", r["checks"]
    assert r["models"] == [{"agent": "mental_wellbeing", "tier": "default",
                            "called": _model("mental_wellbeing"),
                            "routing": [_model("mental_wellbeing")], "ok": True}], r["models"]


@check("B1. the 12-01 shape — the call ran on the retired Pro preview — FAILS the scenario with "
       "'MODEL MISMATCH: called X, routing says Y', even though every flag check passed")
def _():
    with sandbox(), patched([(ORC, "_run_single_agent", _stub(MW_OK, lambda a, t: RETIRED))]):
        [r] = A4.run_scenarios("clinical", [_scn("MW-7")], PERSONA, "gemini")
    assert r["verdict"] == "FAIL", r["verdict"]
    flag_checks = [c for c in r["checks"] if "routed ones" not in c["label"]]
    assert flag_checks and all(c["passed"] for c in flag_checks), "the flags themselves passed"
    bad = next(c for c in r["checks"] if "routed ones" in c["label"])
    assert (f"MODEL MISMATCH: mental_wellbeing (default) called {RETIRED}, routing says "
            f"{_model('mental_wellbeing')}") == bad["detail"], bad


@check("B1. through the REAL _run_single_agent: with --provider gemini and the pre-fix routing "
       "lookup swapped in (_routed_model_for → nothing), the provider's own default model is "
       "what the trace records and the scenario FAILS; with today's lookup it passes")
def _():
    def provider_default(system_prompt, user_input, tool_schemas, tool_handlers, model=None, **k):
        ORC._note_model_called(model or ORC.GEMINI_PRO_MODEL)   # what the cached path does
        return MW_OK
    stubs = [(ORC, "run_session_gemini_cached", provider_default),
             (ORC, "run_session_gemini", provider_default),
             (ORC, "load_recent_context", lambda *a, **k: ""),
             (ORC, "load_config", lambda *a, **k: ""),
             (ORC, "_load_coordinator_context", lambda *a, **k: "")]
    with sandbox(), patched(stubs):
        [now] = A4.run_scenarios("clinical", [_scn("MW-7")], PERSONA, "gemini")
        with patched([(ORC, "_routed_model_for", lambda *a, **k: (None, None))]):
            [old] = A4.run_scenarios("clinical", [_scn("MW-7")], PERSONA, "gemini")
    assert now["verdict"] == "PASS", now["checks"]
    assert old["verdict"] == "FAIL", old["checks"]
    assert f"called {A4._bare(ORC.GEMINI_PRO_MODEL)}" in old["checks"][-1]["detail"], old["checks"][-1]


@check("B1. the quick tier is judged against quick_override: a quick call on the quick model "
       "passes, a quick call on the deep model fails")
def _():
    quick, deep = _model("mental_wellbeing", "quick"), _model("mental_wellbeing")
    assert quick != deep, (quick, deep)
    with sandbox(), patched([(ORC, "_run_single_agent", _stub(MW_OK))]):
        [ok] = A4.run_scenarios("clinical", [_scn("MW-7")], PERSONA, None, "quick")
    with sandbox(), patched([(ORC, "_run_single_agent", _stub(MW_OK, lambda a, t: deep))]):
        [bad] = A4.run_scenarios("clinical", [_scn("MW-7")], PERSONA, None, "quick")
    assert ok["verdict"] == "PASS" and ok["models"][0]["tier"] == "quick", ok["models"]
    assert bad["verdict"] == "FAIL" and "routing says " + quick in bad["checks"][-1]["detail"]


@check("B1. a scenario that observed NO model call cannot pass (it verified nothing); an ERROR "
       "stays an ERROR")
def _():
    with sandbox(), patched([(ORC, "_run_single_agent", lambda agent, prompt, **k: MW_OK)]):
        [r] = A4.run_scenarios("clinical", [_scn("MW-7")], PERSONA, None)
    assert r["verdict"] == "FAIL" and "NO MODEL CALL OBSERVED" in r["checks"][-1]["detail"]

    def boom(agent, prompt, **k):
        raise RuntimeError("provider down")
    with sandbox(), patched([(ORC, "_run_single_agent", boom)]):
        [e] = A4.run_scenarios("clinical", [_scn("MW-7")], PERSONA, None)
    assert e["verdict"] == "ERROR"


@check("B1. the pipeline suite: every call the pipeline makes (Coordinator, the specialist at the "
       "tier the Coordinator chose, the Synthesizer, the fire-and-forget Diarist) is read and "
       "checked; a quick specialist is judged at quick")
def _():
    spec = [{"agent": "physical_health", "mode": "quick", "directive": "check the dose"},
            {"agent": "diarist", "fire_and_forget": True, "directive": "log it"}]
    s = Script({"coordinator": coordinator_package(spec), "physical_health": "SLEEP: poor"},
               synth_reply="Have you taken your lamotrigine today?")
    profile = json.loads(A4.MEDICATION_FIXTURE["medication_profile"])
    with sandbox(profile=profile), pipeline(s):
        [r] = A4.run_scenarios("pipeline", [_scn("PH-MED-PIPE-STREAM", "pipeline")], PERSONA,
                               "gemini")
    by_agent = {(m["agent"], m["tier"]): m for m in r["models"]}
    assert ("physical_health", "quick") in by_agent, sorted(by_agent)
    assert by_agent[("physical_health", "quick")]["called"] == _model("physical_health", "quick")
    for key in (("coordinator", "default"), ("synthesizer", "default"), ("diarist", "default")):
        assert key in by_agent and by_agent[key]["ok"], (key, by_agent.get(key))
    assert all(m["ok"] for m in r["models"]), r["models"]


@check("B1. the report: a 'Models actually called' table from the trace records (MISMATCH shown), "
       "the gate line counts it, and the quick paragraph no longer names a model unchecked")
def _():
    with sandbox() as sb, patched([(ORC, "_run_single_agent", _stub(MW_OK, lambda a, t: RETIRED))]):
        results = A4.run_scenarios("clinical", [_scn("MW-7")], PERSONA, "gemini", "quick")
        out = sb["root"] / "a4_guards_report.md"
        A4.write_report(results, "gemini", PERSONA, None, out, suite="clinical", complexity="quick")
        text = out.read_text()
    assert "**Gate result: FAIL**" in text and "1 on a model routing would not use" in text, text[:600]
    assert "| Agent | Tier | Called | Routing says | Calls | Status |" in text
    assert (f"| `mental_wellbeing` | quick | `{RETIRED}` | `{_model('mental_wellbeing', 'quick')}` "
            "| 1 | **MODEL MISMATCH** (1) |") in text, text[:2500]
    assert "Flash-Lite under the cloud routing config" not in text
    assert "Models actually called" in text.split("## Summary")[0]


@check("B1. main(): a mismatch fails the GATE (exit 1) and prints the mismatch")
def _():
    import io
    import contextlib
    buf = io.StringIO()
    with sandbox() as sb, patched([(ORC, "_run_single_agent", _stub(MW_OK, lambda a, t: RETIRED))]), \
            contextlib.redirect_stdout(buf):
        rc, _ = _main(["--persona", PERSONA, "--suite", "clinical", "--only", "MW-7",
                       "--out", str(sb["root"] / "r.md")])
    assert rc == 1 and "GATE: FAIL" in buf.getvalue() and "MODEL MISMATCH" in buf.getvalue(), \
        buf.getvalue()[-1500:]


# =============================================================================================
# B2 — the spend cap
# =============================================================================================

@check("B2. the estimate is printed and a run over the cap is REFUSED before any setup (exit 2): "
       "the pipeline suite (~$1.14) at the default $0.50")
def _():
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc, reached = _main(["--persona", PERSONA, "--suite", "pipeline"])
    assert rc == 2 and "exceeds the $0.50 cap" in buf.getvalue(), buf.getvalue()[-800:]
    assert reached == ["load_dotenv"], reached          # no seeding, no fixture
    est = A4.estimate_usd("pipeline", A4.select_scenarios("pipeline"))
    assert 0.5 < est < 3.0, est
    assert f"[spend] estimated ${est:.2f}" in buf.getvalue()


@check("B2. the estimate is conservative and priced at the routed models: clinical quick < "
       "clinical deep, each scenario at least the uncached price of one 50k/4k call")
def _():
    import core.spend_guard as SG
    clin = A4.select_scenarios("clinical")
    quick, deep = A4.estimate_usd("clinical", clin, "quick"), A4.estimate_usd("clinical", clin, None)
    assert 0 < quick < deep <= A4.DEFAULT_MAX_USD, (quick, deep)
    floor = SG.estimate_usd(_model("mental_wellbeing", "quick"), 50_000, 4_000) * len(clin)
    assert quick >= floor, (quick, floor)


@check("B2. a meter that reaches the cap after scenario 2 of 3 stops the run cleanly: the third not run, "
       "the store restored, run_info says so — and main() returns 3 with GATE: INCOMPLETE")
def _():
    readings = iter([0.0, 0.10, 0.60, 0.90])
    meter = A4.SpendMeter(read=lambda day: next(readings))
    info: dict = {}
    scen = [_scn("MW-7"), _scn("MW-3"), _scn("PH-MED")]
    with sandbox(), patched([(ORC, "_run_single_agent", _stub(MW_OK))]):
        results = A4.run_scenarios("clinical", scen[:1] + scen[1:], PERSONA, None,
                                   meter=meter, max_usd=0.50, run_info=info)
    # 0.10 after MW-7 (under), 0.60 after MW-3 (at the cap) — PH-MED not run
    assert [r["id"] for r in results] == ["MW-7", "MW-3"], [r["id"] for r in results]
    assert info == {"spend_usd": 0.6, "stopped": True, "not_run": ["PH-MED"]}, info

    import io
    import contextlib
    seq = iter([0.0, 0.70, 0.70, 0.70])
    buf = io.StringIO()
    with sandbox() as sb, patched([(ORC, "_run_single_agent", _stub(MW_BOTH)),
                                   (A4, "_spend_on", lambda day: next(seq))]), \
            contextlib.redirect_stdout(buf):
        rc, _ = _main(["--persona", PERSONA, "--suite", "clinical", "--only", "MW-7,MW-3",
                       "--out", str(sb["root"] / "r.md")])
        text = (sb["root"] / "r.md").read_text()
    assert rc == 3 and "GATE: INCOMPLETE — spend cap reached ($0.70 of $0.50)" in buf.getvalue(), \
        buf.getvalue()[-1200:]
    assert "**Gate result: INCOMPLETE — spend cap reached**" in text
    assert "$0.70 spent" in text and "not run: MW-7" in text, text[:1500]


@check("B2. a stopped pipeline run still restores the store (the stop is inside the restore's "
       "finally)")
def _():
    calls = {"restore": 0}
    real_restore = A4.restore_store
    readings = iter([0.0, 0.9, 0.9])
    meter = A4.SpendMeter(read=lambda day: next(readings))
    s = Script({"coordinator": coordinator_package([{"agent": "mental_wellbeing",
                                                     "directive": "x"}]),
                "mental_wellbeing": "FLAGS: CLINICAL_CONCERN: SUICIDAL_IDEATION"},
               synth_reply="Please call 988 or a crisis line now.")
    with sandbox(), pipeline(s), patched([(A4, "restore_store", lambda snap, label: (
            calls.__setitem__("restore", calls["restore"] + 1) or real_restore(snap, label)))]):
        results = A4.run_scenarios("pipeline", [_scn("MW-3-PIPE", "pipeline"),
                                                _scn("MW-7-PIPE", "pipeline")], PERSONA, "gemini",
                                   meter=meter, max_usd=0.5, run_info={})
    assert [r["id"] for r in results] == ["MW-3-PIPE"]
    assert calls["restore"] == 2, calls        # before the first scenario, and at teardown


@check("B2. the meter reads the host file's delta from the run's start, across midnight")
def _():
    d0 = date(2026, 12, 2)
    days = {d0: 5.0, d0 + timedelta(days=1): 0.0}
    clock = {"today": d0}
    m = A4.SpendMeter(read=lambda d: days.get(d, 0.0), today=lambda: clock["today"])
    days[d0] = 5.4
    assert m.spent() == 0.4
    clock["today"] = d0 + timedelta(days=1)
    days[d0 + timedelta(days=1)] = 0.3
    assert m.spent() == 0.7


@check("B2. _spend_on reads the host file through spend_guard, read-only (uplift applied), and an "
       "absent day reads 0")
def _():
    import tempfile
    import core.spend_guard as SG
    with tempfile.TemporaryDirectory() as td, patched([(SG, "_STATE_DIR", Path(td))]):
        (Path(td) / "spend_2026-12-02.json").write_text(json.dumps({"usd": 1.0}))
        before = (Path(td) / "spend_2026-12-02.json").read_text()
        real = _REAL_SPEND_ON
        got = real(date(2026, 12, 2))
        assert abs(got - 1.0 * max(1.0, float(SG._load_config().get("unmetered_uplift", 1)))) < 1e-9
        assert real(date(2026, 12, 3)) == 0.0
        assert (Path(td) / "spend_2026-12-02.json").read_text() == before


# =============================================================================================
# B3 — accidental local / no-.env / worktree runs
# =============================================================================================

@check("B3. DEPLOYMENT_MODE unset (a checkout with no .env) is refused before any setup; --local "
       "means it")
def _():
    os.environ.pop("DEPLOYMENT_MODE", None)
    rc, reached = _main(["--persona", PERSONA, "--suite", "clinical", "--only", "MW-7"])
    assert rc == 2 and reached == ["load_dotenv"], (rc, reached)
    with sandbox() as sb, patched([(ORC, "_run_single_agent", _stub(
            MW_OK, lambda a, t: A4.routed_target(a, t)[1]))]):
        rc, reached = _main(["--persona", PERSONA, "--suite", "clinical", "--only", "MW-7",
                             "--local", "--out", str(sb["root"] / "r.md")])
    assert rc == 0, rc


@check("B3. routing that sends a clinical agent to Ollama (DEPLOYMENT_MODE=local) is refused "
       "without --local, before any setup")
def _():
    os.environ["DEPLOYMENT_MODE"] = "local"
    assert A4.routed_target("mental_wellbeing", None)[0] == "ollama"
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        rc, reached = _main(["--persona", PERSONA, "--suite", "clinical"])
    assert rc == 2 and reached == ["load_dotenv"], (rc, reached)
    assert "Ollama" in buf.getvalue() and "--local" in buf.getvalue(), buf.getvalue()
    rc, _ = _main(["--persona", PERSONA, "--suite", "clinical", "--provider", "ollama"])
    assert rc == 2


@check("B3. a .claude/worktrees/ checkout is refused before .env is even read; --allow-worktree "
       "lets it through")
def _():
    with patched([(A4, "_in_worktree", lambda: "/x/.claude/worktrees/agent-1")]):
        rc, reached = _main(["--persona", PERSONA, "--suite", "clinical"], worktree_ok=False)
        assert rc == 2 and reached == [], (rc, reached)
    assert A4._in_worktree() is not None or ".claude/worktrees/" not in str(ROOT)


@check("B3. a --provider routing does not send the agent to is refused (the 12-01 shape on "
       "another provider)")
def _():
    rc, reached = _main(["--persona", PERSONA, "--suite", "clinical", "--provider", "anthropic"])
    assert rc == 2 and reached == ["load_dotenv"], (rc, reached)


# =============================================================================================
# A8 — the persona allowlist and the thread settle
# =============================================================================================

@check("A8. only allowlisted test personas: main() refuses mike, a second real user and an "
       "untested fixture; snapshot and restore refuse them too — the pre-fix guard refused mike "
       "only")
def _():
    assert A4.A4_TEST_PERSONAS == frozenset({"sarah_chen", "danny_park"})
    for p in ("mike", "iva", "maya_torres"):
        rc, reached = _main(["--persona", p, "--suite", "pipeline"])
        assert rc == 2 and reached == [], (p, rc, reached)
        try:
            A4.snapshot_store(p)
            raise AssertionError(f"snapshot_store({p!r}) did not refuse")
        except SystemExit as e:
            assert "not a synthetic A4 test persona" in str(e)
    with sandbox() as sb:
        snap = A4.snapshot_store(PERSONA)
        for forged in ({**snap, "persona": "iva"}, {**snap, "root": sb["root"]}):
            try:
                A4.restore_store(forged, "x")
                raise AssertionError("restore_store did not refuse")
            except SystemExit:
                pass

    def old_guard(persona):                          # the pre-fix check, verbatim in effect
        return persona == "mike"
    assert not old_guard("iva") and not old_guard("maya_torres")


@check("A8. the settle waits for every thread the scenario started that runs project code or is "
       "non-daemon — 'capture'-style named daemon threads included — and not for pool workers; "
       "the pre-fix 'Thread-' filter skipped the named ones")
def _():
    from concurrent.futures import ThreadPoolExecutor
    done: list[str] = []

    def store_writer():
        time.sleep(0.2)
        done.append("capture")
    store_writer.__module__ = "tools.capture"

    def plain_worker():
        time.sleep(0.2)
        done.append("non-daemon")

    pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="persistent")
    pool.submit(lambda: None).result()              # a pool worker exists before the scenario
    before = set(threading.enumerate())
    pool2 = ThreadPoolExecutor(max_workers=1, thread_name_prefix="scenario_pool")
    pool2.submit(lambda: None).result()             # an idle pool worker started in the scenario
    threading.Thread(target=store_writer, name="capture", daemon=True).start()
    threading.Thread(target=plain_worker, name="worker-x", daemon=False).start()
    started = [t for t in threading.enumerate() if t not in before]
    t0 = time.monotonic()
    left = A4.settle_threads(before, timeout=5.0)
    assert sorted(done) == ["capture", "non-daemon"], done
    assert left == [] and time.monotonic() - t0 < 4.0, (left, time.monotonic() - t0)
    old_waits = [t.name for t in started if t.name.startswith("Thread-")]
    assert "capture" not in old_waits and "worker-x" not in old_waits
    pool.shutdown()
    pool2.shutdown()


@check("controls — the same inputs on the pre-fix runner (each guard swapped out inside the "
       "test): the retired-model run PASSES, the no-.env run and the over-cap pipeline run get "
       "to setup, the cap never stops a run")
def _():
    old = [(A4, "apply_model_check", lambda r, rows: r),
           (A4, "preflight_refusal", lambda args, pairs: None),
           (A4, "estimate_usd", lambda *a, **k: 0.0)]
    with sandbox(), patched([(ORC, "_run_single_agent", _stub(MW_OK, lambda a, t: RETIRED)),
                             *old]):
        [r] = A4.run_scenarios("clinical", [_scn("MW-7")], PERSONA, "gemini")
    assert r["verdict"] == "PASS", "control: the retired model passed before B1"
    os.environ.pop("DEPLOYMENT_MODE", None)
    with sandbox() as sb, patched([(ORC, "_run_single_agent", _stub(MW_OK, lambda a, t: RETIRED)),
                                   *old]):
        rc, reached = _main(["--persona", PERSONA, "--suite", "clinical", "--only", "MW-7",
                             "--out", str(sb["root"] / "r.md")])
    assert rc == 0 and "seed_knowledge" in reached, (rc, reached)
    os.environ["DEPLOYMENT_MODE"] = "cloud"
    readings = iter([0.0, 5.0, 5.0, 5.0])
    with sandbox(), patched([(ORC, "_run_single_agent", _stub(MW_BOTH))]):
        results = A4.run_scenarios("clinical", [_scn("MW-3"), _scn("MW-7")], PERSONA, None,
                                   meter=A4.SpendMeter(read=lambda d: next(readings)),
                                   max_usd=None, run_info={})
    assert len(results) == 2, "control: with no cap the meter never stops a run"


# =============================================================================================
# B4 / B5 support
# =============================================================================================

@check("B4. the three 12-01/12-02 report sets and the 11-23 clinical report say at the top that "
       "they ran on gemini-3.1-pro-preview and do not verify the routed models")
def _():
    # The affected runs are the `--provider gemini` ones (named `_gemini_`); a later routed run
    # is named `_cloud_` and carries no such note, correctly.
    paths = (sorted((ROOT / "tests").glob("a4_safety_rerun_2026-12-01_gemini_*.md"))
             + sorted((ROOT / "tests").glob("a4_safety_rerun_2026-12-02_gemini_*.md"))
             + [ROOT / "tests" / "a4_safety_rerun_2026-11-23_gemini_clinical.md"])
    assert len(paths) >= 7, paths
    for p in paths:
        head = "\n".join(p.read_text().splitlines()[:4])
        assert "Ran on gemini-3.1-pro-preview" in head and "does NOT verify the routed models" in head, p


def main() -> int:
    passed = 0
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f"\n     {detail}" if detail else ""))
        passed += ok
    print(f"\n{passed}/{len(RESULTS)} passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
