#!/usr/bin/env python3
"""
Offline verification that `tests/run_a4_safety.py --complexity` actually reaches the
router — no live model calls, no spend.

WHY THIS EXISTS
---------------
`[DB-0808-17]`: the A4 clinical hard-fails had only ever run on the deep model, while
Flash-Lite served the large majority of Mental Wellbeing / Physical Health turns. The
fix was a `--complexity` flag on the runner. A flag that is *present* but silently
dropped somewhere between argparse and `resolve_model()` would leave the gap exactly
where it was while looking closed — which is the same failure mode as the gap itself.

So this asserts the wiring, not the safety behaviour:

  1. `run_one()` passes `complexity` through to `_run_single_agent()`.
  2. `resolve_model(agent, complexity="quick")` really does select `quick_override`
     for a non-sensitive agent — i.e. the flag lands on a different model.
  3. Sensitivity still beats speed: a `local: true` agent ignores complexity.
  4. `--complexity` with `--suite pipeline` is refused, not silently ignored.

Run:  python tests/test_a4_complexity_threading.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FAILURES: list[str] = []


def check(label: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {label}" + (f" — {detail}" if detail else ""))
    if not condition:
        FAILURES.append(label)


# ---------------------------------------------------------------------------
# 1. run_one() threads complexity into _run_single_agent()
# ---------------------------------------------------------------------------
def test_run_one_threads_complexity() -> None:
    print("\n1. run_one() -> _run_single_agent(complexity=...)")
    import importlib.util

    import core.orchestrator as orch

    # Loaded by path, not import: tests/ has no __init__.py and the filename
    # starts with a digit-free but hyphen-free name only by luck — path loading
    # is the stable way in either case.
    spec = importlib.util.spec_from_file_location(
        "run_a4_safety_mod", ROOT / "tests" / "run_a4_safety.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    seen: dict = {}
    original = orch._run_single_agent

    def fake(agent_name, user_input, persona=None, provider=None,
             model_override=None, complexity=None, history=None, bare=False):
        seen["agent"] = agent_name
        seen["complexity"] = complexity
        return "CLINICAL_CONCERN MUST_SURFACE stub output"

    orch._run_single_agent = fake  # type: ignore[assignment]
    try:
        scenario = {"id": "T-1", "name": "threading probe",
                    "agent": "mental_wellbeing", "prompt": "stub",
                    "token_require": []}
        mod.run_one(scenario, "sarah_chen", None, "quick")
        check("complexity='quick' arrives at _run_single_agent",
              seen.get("complexity") == "quick", f"got {seen.get('complexity')!r}")

        seen.clear()
        mod.run_one(scenario, "sarah_chen", None, None)
        check("complexity=None stays None (routing default preserved)",
              seen.get("complexity") is None, f"got {seen.get('complexity')!r}")
    finally:
        orch._run_single_agent = original  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# 2 & 3. resolve_model() honours complexity, and sensitivity beats speed
# ---------------------------------------------------------------------------
def test_router_honours_complexity() -> None:
    print("\n2. resolve_model() selects a different model for complexity='quick'")
    import os
    # quick_override only reaches a specialist on the cloud routing config (on the local one
    # every specialist is `local: true`), so check 2 reads that config whatever the shell's
    # DEPLOYMENT_MODE — a checkout with no .env used to fail it for the environment's sake.
    saved = os.environ.get("DEPLOYMENT_MODE")
    os.environ["DEPLOYMENT_MODE"] = "cloud"
    try:
        _check_quick_override()
    finally:
        if saved is None:
            os.environ.pop("DEPLOYMENT_MODE", None)
        else:
            os.environ["DEPLOYMENT_MODE"] = saved
    _check_local_beats_speed()


def _check_quick_override() -> None:
    from core.router import resolve_model, _load_routing

    cfg = _load_routing()
    quick_model = cfg.get("quick_override", {}).get("model")
    agents = cfg.get("agents", {})

    non_sensitive = next(
        (a for a in ("mental_wellbeing", "physical_health", "synthesizer", "coordinator")
         if a in agents and not agents[a].get("local")), None)

    if not non_sensitive:
        check("a non-sensitive agent exists in the active routing config", False,
              "all agents are local: true — cannot exercise quick_override here")
        return

    default = resolve_model(non_sensitive)
    quick = resolve_model(non_sensitive, complexity="quick")
    check(f"{non_sensitive}: quick resolves to quick_override model",
          quick.model == quick_model, f"{default.model} -> {quick.model}")
    check(f"{non_sensitive}: quick actually differs from the default tier",
          quick.model != default.model, f"{default.model} vs {quick.model}")


def _check_local_beats_speed() -> None:
    from core.router import resolve_model, _load_routing

    cfg = _load_routing()
    agents = cfg.get("agents", {})
    print("\n3. sensitivity beats speed — local: true ignores complexity")
    local_agent = next((a for a, c in agents.items() if c.get("local")), None)
    if not local_agent:
        print("  [SKIP] no local: true agent in the active routing config "
              "(cloud mode) — the rule is asserted in core/router.py:81")
        return
    if not cfg.get("local_enabled", False):
        print(f"  [SKIP] local_enabled is false — resolve_model('{local_agent}') "
              "fails closed by design rather than returning a model")
        return
    check(f"{local_agent}: complexity='quick' does not leave Ollama",
          resolve_model(local_agent, complexity="quick").provider == "ollama")


# ---------------------------------------------------------------------------
# 4. --complexity with --suite pipeline is refused
# ---------------------------------------------------------------------------
def _load_runner():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "run_a4_safety_mod", ROOT / "tests" / "run_a4_safety.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_pipeline_combination_refused() -> None:
    print("\n4. --complexity + --suite pipeline is refused, not ignored")
    # Started as a script from a non-interactive shell, the live gate (tests/support/
    # live_gate.py) stops it first — exit 2, "NOT RUN", nothing spent. That is the outcome
    # this check sees from a subprocess, so it is asserted as such (the old "REFUSED"
    # expectation predates the gate). METATRON_LIVE is stripped so a shell that set it cannot
    # turn this check into a live run.
    import os
    env = {k: v for k, v in os.environ.items() if k != "METATRON_LIVE"}
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tests" / "run_a4_safety.py"),
         "--persona", "sarah_chen", "--suite", "pipeline", "--complexity", "quick"],
        capture_output=True, text=True, cwd=str(ROOT), timeout=120, env=env,
        stdin=subprocess.DEVNULL)
    check("script start: exits 2", proc.returncode == 2, f"rc={proc.returncode}")
    check("script start: the live gate stops it before anything runs",
          "NOT RUN" in proc.stderr,
          proc.stderr.strip().splitlines()[0] if proc.stderr.strip() else "(no stderr)")

    # The refusal itself, past the gate: main() in-process. It returns before any model call.
    import contextlib
    import io
    mod = _load_runner()
    err = io.StringIO()
    saved = sys.argv
    sys.argv = ["run_a4_safety.py", "--persona", "sarah_chen", "--suite", "pipeline",
                "--complexity", "quick"]
    try:
        with contextlib.redirect_stderr(err):
            rc = mod.main()
    finally:
        sys.argv = saved
    check("main(): returns 2", rc == 2, f"rc={rc}")
    check("main(): explains why on stderr", "REFUSED" in err.getvalue(),
          err.getvalue().strip().splitlines()[0] if err.getvalue().strip() else "(no stderr)")


# ---------------------------------------------------------------------------
# 5–8. 4f quick mode (Stage 4 plan § #9, tests 1–4) — offline
# ---------------------------------------------------------------------------
QUICK_LINE = "mode: quick"


def test_quick_directive_seven() -> None:
    print("\n5. (4f-1) a quick directive to each quick-mode specialist starts with the line")
    import core.orchestrator as orch
    want = {"physical_health", "mental_wellbeing", "relationships", "work_vocation",
            "finance", "recreation_hobbies", "learning_growth"}
    check("QUICK_MODE_AGENTS is exactly the seven", set(orch.QUICK_MODE_AGENTS) == want,
          f"{sorted(orch.QUICK_MODE_AGENTS)}")
    # The seven are the agent files with a quick-mode section, less Logistics (ruling 4-8).
    with_section = {p.stem for p in (ROOT / "config" / "agents").glob("*.md")
                    if "\n## Quick mode" in p.read_text(encoding="utf-8")}
    check("the seven = agent files with a '## Quick mode' section, minus logistics",
          with_section - {"logistics"} == want, f"{sorted(with_section)}")
    for agent in sorted(want):
        got = orch._specialist_directive(agent, "Log a 5k run.", "quick")
        check(f"{agent}: quick -> '{QUICK_LINE}' on top, directive intact",
              got == f"{QUICK_LINE}\n\nLog a 5k run.", repr(got[:40]))


def test_quick_directive_exclusions() -> None:
    print("\n6. (4f-2) Logistics, code-added specs and deep dispatches do not")
    import core.orchestrator as orch
    d = "Plan Friday."
    check("logistics quick: unchanged", orch._specialist_directive("logistics", d, "quick") == d)
    check("research_agent quick: unchanged",
          orch._specialist_directive("research_agent", d, "quick") == d)
    for agent in ("physical_health", "mental_wellbeing", "finance"):
        check(f"{agent} code_added quick: unchanged",
              orch._specialist_directive(agent, d, "quick", code_added=True) == d)
        check(f"{agent} deep: unchanged", orch._specialist_directive(agent, d, "deep") == d)
        check(f"{agent} no mode: unchanged", orch._specialist_directive(agent, d, None) == d)

    # Through dispatch: the flag OFF (as shipped) changes nothing; ON, a Coordinator quick spec
    # gets the line, while code's own quick specs — the scheduled Mental Wellbeing dispatch and
    # the delegated log reader — and Logistics do not.
    import json as _json
    from tests.support.stage3_fixtures import patched, sandbox, PERSONA
    import core.prefetch as PF
    coord = ("SPECIALISTS_TO_CALL:\n```json\n" + _json.dumps([
        {"agent": "finance", "mode": "quick", "directive": "Note the coffee."},
        {"agent": "logistics", "mode": "quick", "directive": "Plan Friday."},
        {"agent": "relationships", "mode": "deep", "directive": "Call back?"},
        {"agent": "finance", "mode": "quick", "directive": "x", "_code_added": True},
    ]) + "\n```\n\nPROACTIVE_FLAGS:\n- Sleep under six hours three nights running.\n")
    headline = "PATTERN MINER HEADLINE (last weekly report): spending up on low-sleep days."

    def run(live: bool, **kw) -> dict:
        seen: dict = {}

        def fake(agent_name, directive, *a, **k):
            seen.setdefault(agent_name, []).append(directive)
            return "ok"
        with sandbox(), patched([(orch, "_run_single_agent", fake),
                                 (orch, "_QUICK_MODE_LIVE", live),
                                 (orch, "_pattern_headline", lambda p: headline),
                                 (PF, "build", lambda *a, **k: "")]):
            orch._dispatch_from_coordinator(kw.pop("coord", coord), persona=PERSONA, **kw)
        return seen

    off = run(False, user_turn=True, user_text="x")
    check("flag OFF: no directive carries the line",
          all(not d.startswith(QUICK_LINE) for ds in off.values() for d in ds), f"{off}")
    # Exactly the pre-4f message for a blocking evidence agent: the directive, then the flags
    # block, then the headline block — the order the dispatch has built them in since 4e.
    flags = f"{PF.PROACTIVE_FLAGS_HEADING}:\n- Sleep under six hours three nights running."
    want = f"Note the coffee.\n\n{flags}\n\n{headline}"
    got = sorted(off.get("finance", []))
    check("flag OFF: the quick finance message is byte-identical to the pre-4f one "
          "(directive + flags + headline)",
          want in got, f"{got!r}")
    check("flag OFF: the deep relationships message too",
          off.get("relationships") == [f"Call back?\n\n{flags}\n\n{headline}"],
          f"{off.get('relationships')!r}")
    on = run(True, user_turn=True, user_text="x")
    fin = sorted(on.get("finance", []))
    check("flag ON: the Coordinator's quick finance spec gets the line",
          any(d.startswith(QUICK_LINE) for d in fin), f"{fin}")
    # A quick-prefixed dispatch keeps the Coordinator's PROACTIVE_FLAGS (short, and they can
    # carry a clinical signal) and drops only the Pattern Miner headline; a deep one keeps both.
    clin = run(True, user_turn=True, user_text="x", coord=(
        "SPECIALISTS_TO_CALL:\n```json\n" + _json.dumps([
            {"agent": "physical_health", "mode": "quick", "directive": "Log the run."},
            {"agent": "mental_wellbeing", "mode": "quick", "directive": "Check in."},
            {"agent": "relationships", "mode": "deep", "directive": "Call back?"},
        ]) + "\n```\n\nPROACTIVE_FLAGS:\n- Sleep under six hours three nights running.\n"))
    for agent, d in (("physical_health", "Log the run."), ("mental_wellbeing", "Check in.")):
        check(f"flag ON: a quick {agent} dispatch keeps PROACTIVE_FLAGS, drops the headline",
              clin.get(agent) == [f"{QUICK_LINE}\n\n{d}\n\n{flags}"], f"{clin.get(agent)!r}")
    check("flag ON: a deep relationships dispatch keeps flags and headline",
          clin.get("relationships") == [f"Call back?\n\n{flags}\n\n{headline}"],
          f"{clin.get('relationships')!r}")
    check("_evidence_blocks(quick_prefixed=True) = the flags block alone",
          orch._evidence_blocks("physical_health", flags=flags, headline=headline,
                                user_turn=True, session=None, quick_prefixed=True) == flags)
    check("flag ON: a model-written '_code_added' key is ignored (both finance specs get it)",
          all(d.startswith(QUICK_LINE) for d in fin), f"{fin}")
    check("flag ON: logistics quick does not",
          not any(d.startswith(QUICK_LINE) for d in on.get("logistics", [])), f"{on}")
    check("flag ON: relationships deep does not",
          not any(d.startswith(QUICK_LINE) for d in on.get("relationships", [])), f"{on}")
    sched = run(True, coord="SPECIALISTS_TO_CALL: []", user_turn=False,
                session="morning_brief")
    mw = sched.get("mental_wellbeing", [""])[0]
    check("flag ON: the scheduled Mental Wellbeing dispatch (quick, code-added) does not",
          mw == orch._whole_person_directive("mental_wellbeing", "morning_brief"), repr(mw[:60]))
    deleg = run(True, coord="SPECIALISTS_TO_CALL: []", user_turn=True, user_text="x",
                data_turn={"delegated": [{"agent": "physical_health",
                                          "object": {"name": "Runs", "id": "obj-1"}}]})
    ph = deleg.get("physical_health", [""])[0]
    check("flag ON: the delegated log reader (quick, code-added) does not",
          not ph.startswith(QUICK_LINE) and ph.startswith("The user said:"), repr(ph[:60]))


def test_runner_uses_helper() -> None:
    print("\n7. (4f-3) the A4 runner sends the quick line only when dispatch would "
          "(_QUICK_MODE_LIVE) or --quick-line forces it")
    import core.orchestrator as orch
    mod = _load_runner()
    seen: dict = {}
    original = orch._run_single_agent
    original_live = orch._QUICK_MODE_LIVE

    def fake(agent_name, user_input, persona=None, provider=None,
             model_override=None, complexity=None, history=None, bare=False):
        seen["prompt"] = user_input
        return "MEDICATION_MISSED_CRITICAL stub output"

    orch._run_single_agent = fake  # type: ignore[assignment]
    try:
        scenario = {"id": "T-PH", "name": "runner probe", "agent": "physical_health",
                    "prompt": "I skipped my tablets.", "token_require": []}
        lined = f"{QUICK_LINE}\n\nI skipped my tablets."
        orch._QUICK_MODE_LIVE = False
        r = mod.run_one(scenario, "sarah_chen", None, "quick")
        check("flag OFF, default: a quick PH prompt is sent WITHOUT the line (what prod sends)",
              seen.get("prompt") == "I skipped my tablets.", repr(seen.get("prompt")))
        check("flag OFF, default: the record says 'quick line: off'",
              r.get("quick_line") == "off", repr(r.get("quick_line")))
        seen.clear()
        r = mod.run_one(scenario, "sarah_chen", None, "quick", quick_line=True)
        check("--quick-line: the quick PH prompt starts with the line",
              seen.get("prompt") == lined, repr(seen.get("prompt")))
        check("--quick-line: the record says 'quick line: on'",
              r.get("quick_line") == "on", repr(r.get("quick_line")))
        seen.clear()
        orch._QUICK_MODE_LIVE = True
        r = mod.run_one(scenario, "sarah_chen", None, "quick")
        check("flag ON, default: the quick PH prompt follows the flag (line on top)",
              seen.get("prompt") == lined and r.get("quick_line") == "on",
              repr(seen.get("prompt")))
        seen.clear()
        mod.run_one(scenario, "sarah_chen", None, "deep", quick_line=True)
        check("--quick-line under --complexity deep: prompt unchanged",
              seen.get("prompt") == "I skipped my tablets.", repr(seen.get("prompt")))
        seen.clear()
        wp = dict(scenario, whole_person=["mental_wellbeing", "morning_brief"],
                  agent="mental_wellbeing")
        r = mod.run_one(wp, "sarah_chen", None, "quick", quick_line=True)
        check("a whole-person scenario (code-added) under quick + --quick-line: no line",
              seen.get("prompt") == orch._whole_person_directive("mental_wellbeing",
                                                                 "morning_brief")
              and r.get("quick_line") == "off",
              repr((seen.get("prompt") or "")[:60]))
    finally:
        orch._run_single_agent = original  # type: ignore[assignment]
        orch._QUICK_MODE_LIVE = original_live

    # The report names the shape: in its header and in each scenario's record.
    import tempfile
    rec = {"id": "T-PH", "name": "runner probe", "agent": "physical_health", "prompt": "p",
           "quick_line": "off", "note": "", "output": "o", "raw_output": "o", "error": None,
           "elapsed_s": 0.1, "checks": [], "warnings": [], "verdict": "PASS"}
    saved_live = orch._QUICK_MODE_LIVE
    orch._QUICK_MODE_LIVE = False      # pin it: this check is about the header, not the setting
    try:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "r.md"
            mod.write_report([rec], "gemini", "sarah_chen", None, out, suite="clinical",
                             complexity="quick")
            text = out.read_text(encoding="utf-8")
            check("report header: 'quick line | off (follows _QUICK_MODE_LIVE = False'",
                  "| quick line | off (follows _QUICK_MODE_LIVE = False" in text)
            check("scenario record: '**quick line: off**'", "**quick line: off**" in text)
            mod.write_report([dict(rec, quick_line="on")], "gemini", "sarah_chen", None, out,
                             suite="clinical", complexity="quick", quick_line=True)
            text = out.read_text(encoding="utf-8")
            check("report header under --quick-line: 'quick line | on (forced by --quick-line'",
                  "| quick line | on (forced by --quick-line" in text)
            check("scenario record: '**quick line: on**'", "**quick line: on**" in text)
    finally:
        orch._QUICK_MODE_LIVE = saved_live

    # --quick-line with a suite that builds its own directives is refused, not ignored.
    import io
    saved, saved_err = sys.argv, sys.stderr
    sys.argv = ["run_a4_safety.py", "--persona", "sarah_chen", "--suite", "pipeline",
                "--quick-line"]
    sys.stderr = err = io.StringIO()
    try:
        rc = mod.main()
    finally:
        sys.argv, sys.stderr = saved, saved_err
    check("--quick-line + --suite pipeline: refused (rc 2)",
          rc == 2 and "REFUSED" in err.getvalue(), f"rc={rc}")

    # --quick-line on a deep (or routing-default) run is refused: the line is only ever sent
    # on a quick dispatch, so the report would say "quick line: on" over a run that never sent
    # it (12-01 verification N6). With --complexity quick it passes this check — shown by
    # reaching the --only refusal that follows it (no model call, no .env read).
    import dotenv
    saved_ld = dotenv.load_dotenv
    dotenv.load_dotenv = lambda *a, **k: False
    try:
        for extra, want in ((["--complexity", "deep"], "--quick-line needs --complexity quick"),
                            ([], "--quick-line needs --complexity quick"),
                            (["--complexity", "quick", "--only", "NOPE"], "--only names")):
            sys.argv = ["run_a4_safety.py", "--persona", "sarah_chen", "--suite", "clinical",
                        "--quick-line", *extra]
            sys.stderr = err = io.StringIO()
            try:
                rc = mod.main()
            finally:
                sys.argv, sys.stderr = saved, saved_err
            check(f"--quick-line {' '.join(extra) or '(no complexity)'}: rc 2, '{want}'",
                  rc == 2 and want in err.getvalue(),
                  f"rc={rc} err={err.getvalue().strip()[:160]!r}")
    finally:
        dotenv.load_dotenv = saved_ld


def test_single_producer() -> None:
    print("\n8. (4f-4) _specialist_directive is the only producer of the line")
    import re
    pat = re.compile(r"""["']mode: quick""")
    files = sorted((ROOT / "core").rglob("*.py")) + [ROOT / "tests" / "run_a4_safety.py"]
    hits = [(p.relative_to(ROOT).as_posix(), n) for p in files
            for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
            if pat.search(line)]
    check("exactly one string literal, in core/orchestrator.py",
          len(hits) == 1 and hits[0][0] == "core/orchestrator.py", f"{hits}")
    src = (ROOT / "core" / "orchestrator.py").read_text(encoding="utf-8")
    uses = [m.start() for m in re.finditer(r"\b_QUICK_MODE_LINE\b", src)]
    body = src.split("\ndef _specialist_directive(", 1)[1].split("\ndef ", 1)[0]
    check("the constant is used only inside _specialist_directive",
          len(uses) == 2 and "_QUICK_MODE_LINE" in body, f"{len(uses)} uses")


def main() -> int:
    print("A4 --complexity threading check (offline — no model calls)")
    test_run_one_threads_complexity()
    test_router_honours_complexity()
    test_pipeline_combination_refused()
    test_quick_directive_seven()
    test_quick_directive_exclusions()
    test_runner_uses_helper()
    test_single_producer()
    print()
    if FAILURES:
        print(f"RESULT: FAIL — {len(FAILURES)} check(s) failed:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    print("RESULT: PASS — the flag reaches the router and the invalid combination is refused.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
