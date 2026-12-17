"""
core/orchestrator.py — the runtime brain.

Loads config files (constitution → prime_directive → mission → goals → agent),
builds the system prompt, calls the model API, and handles tool dispatch.

This is the RUNTIME system. It is separate from Claude Code (the development assistant).
CLAUDE.md is for the development context; this file is what runs the life manager.

Usage:
    python core/orchestrator.py                                    # interactive, coordinator agent (pipeline)
    python core/orchestrator.py --agent diarist                    # use a specific agent
    python core/orchestrator.py --provider openai                  # use OpenAI instead of Anthropic
    python core/orchestrator.py --persona mike                     # interactive REPL
    python core/orchestrator.py --persona mike --input "how am I doing?"   # single-shot
"""

import argparse
import atexit
import inspect
import json
import logging
import os
import re
import sys
import threading
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from functools import lru_cache
from pathlib import Path

# Must precede any `core.*` / `tools.*` import. Running `python core/orchestrator.py`
# puts core/ on sys.path[0], not the project root, so `import core.trace` fails
# without this. core/server.py has always done the same thing before its imports.
ROOT = Path(__file__).parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import core.trace as _tr

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)

# ---------------------------------------------------------------------------
# Trace helper — set AI_TRACE=1 to enable terminal progress output; off by default
# ---------------------------------------------------------------------------

def _trace(msg: str) -> None:
    if not os.environ.get("AI_TRACE"):
        return
    from datetime import datetime as _dt
    ts = _dt.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"[{ts}] {msg}", file=sys.stderr, flush=True)

import anthropic
import openai
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

CONFIG_DIR = ROOT / "config"
AGENTS_DIR = CONFIG_DIR / "agents"

from contextlib import nullcontext
from core import attachments as attachments_mod
from core.persona import (
    PersonaError,
    current_persona,
    persona_config_dir,
    persona_data_dir,
    persona_md,
    persona_scope,
    resolve_persona,
)
from tools import turn_context as _turn

ANTHROPIC_MODEL = "claude-sonnet-5"
_PARALLEL_TOOLS = {"run_subagent", "run_model_conference"}

# Vertex context cache registry — in-process singleton, keyed by content hash.
# Populated on first request; survives for the process lifetime.
#
# Caches carry a SLIDING _VERTEX_CACHE_TTL_MINUTES expiry, pushed back lazily
# while a burst of calls is in flight and left to lapse once it stops. Cache
# STORAGE is billed per wall-clock hour ($4.50/1M tokens/hour on Pro) whether or
# not anything reads it, so a long expiry buys idle time nobody uses: the
# previous midnight-UTC scheme billed a 06:19 cache for 17.7 hours to serve a
# median 2-minute burst. Vertex deleting the cache at expire_time is what
# reaps orphans — a process that dies takes its registry with it, and nothing
# else on this machine knows the cache exists.
_vertex_native_client: object | None = None
# sha256[:16] of (model+prompt+tools) → (CachedContent.name, expire_time).
# The expiry is stored because Vertex deletes the cache at that moment; without
# it the registry keeps handing out a dead name and every call 404s.
_vertex_cache_registry: dict[str, tuple[str, "datetime.datetime"]] = {}
# Guards get-or-create, refresh and evict. Mutated from FastAPI request threads
# and from the parallel-tool ThreadPoolExecutor: without it two concurrent first
# turns both create a cache, and the loser's registry write is clobbered while
# its cache object keeps billing with no handle left to delete it.
_vertex_cache_lock = threading.RLock()
OPENAI_MODEL = "o3"
OLLAMA_BASE_URL = "http://localhost:11434/v1"
OLLAMA_MODEL = "qwen3:14b"
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_MODEL = "models/gemini-3.1-flash-lite"   # flash default; use GEMINI_PRO_MODEL for full Pro
GEMINI_PRO_MODEL = "models/gemini-3.1-pro-preview"


# ---------------------------------------------------------------------------
# Config loading
# ---------------------------------------------------------------------------

def _knowledge_manifest(persona: str | None = None) -> str:
    """
    Name the wisdom-store subjects that hold at least one entry — and nothing more.

    ~20 tokens standing in for a store that would cost thousands to broadcast. The whole
    design of the knowledge layer rests on this: an agent that knows a subject EXISTS will
    fetch it when the conversation turns that way, and will not invent it or ask the user to
    repeat something they already said. Contents never appear here.

    DERIVED BY ENUMERATION, NEVER HAND-WRITTEN. A second hand-maintained list of domains
    would drift from the store the first time one was added — which is precisely how
    `_PROMPT_EXCLUDED` came to document an exclusion it did not enforce (fixed 2026-08-15,
    `f9ffd2a`). There is no list to drift: `domains_present()` reads the file.

    HOW TO REACH IT IS DELIBERATELY ABSENT. The Coordinator selects domains via
    KNOWLEDGE_TO_LOAD and the Synthesizer calls `read_wisdom`; those are two mechanisms for
    two agents, and stating either here would put procedure in a string both of them load
    (.claude/rules/agent-files.md § One Home Per Rule Class). The manifest states a fact; the
    agent files state what to do about it.

    CACHE NOTE: this lands in the head-layer *system* prompt, so the first write into a
    previously-empty domain changes the cached prefix and invalidates both head-layer Vertex
    caches. Bounded at 11 occurrences ever per persona — acceptable, but not surprising when
    it shows up as a one-off cache miss.

    Never raises: a knowledge layer that can break a session is worse than no manifest.
    """
    try:
        from tools.wisdom import domains_present

        with persona_scope(resolve_persona(persona)):
            present = domains_present()
    except Exception as exc:
        logger.warning(f"[knowledge] manifest unavailable: {exc}")
        return ""

    if not present:
        return ""

    return (
        "## What you have on file about the user\n\n"
        f"Standing knowledge — facts and habits that stay true past today — is recorded "
        f"under these subjects: {', '.join(present)}.\n"
        "You are not shown the contents. Do not guess at what they contain, and do not "
        "assume a subject is empty because you cannot see it here."
    )


def _data_object_manifest(agent: str, persona: str | None = None) -> str:
    """
    Name the user's logs and lists `agent` may read — names and one-line descriptions, never
    entries (custom-logs plan § 3.5). The sibling of `_knowledge_manifest()`.

    PER-TURN, NEVER THE CACHED PREFIX (R30). `_knowledge_manifest()` lands in the head-layer
    system prompt and its note above accepts a bounded cache miss; this one changes every
    time a log is started, so it goes in the user message `_run_single_agent()` builds, and
    the 4,096-token Vertex floor on the cached prefix is untouched by it
    (tests/test_data_objects.py asserts the system prompt is unchanged by creating a log).

    DERIVED FROM THE REGISTRY, NEVER HAND-WRITTEN; HOW TO REACH IT IS ABSENT for the same
    reason as the knowledge manifest's — the agent files state what to do about it.

    A8: moves to core/config.py with `_knowledge_manifest()`. Never raises.
    """
    try:
        from tools.data_objects import manifest_for

        with persona_scope(resolve_persona(persona)):
            return manifest_for(agent)
    except Exception as exc:
        logger.warning(f"[data_objects] manifest unavailable: {exc}")
        return ""


def load_profile(persona: str | None = None) -> str:
    """
    Load config/profile.yaml (or persona override) and format as a system prompt section,
    followed by the knowledge-store manifest.

    Sensitive-tier: injected only into agents that run on local/sensitive-routed models.
    In practice that is the head layer (via load_config) and the Coordinator — exactly the
    two that need the manifest. Specialists get load_goals() only: they receive the knowledge
    payload in their directive, so a manifest would tell them about a store they are not the
    ones selecting from.

    Returns the manifest alone when there is no profile, and "" when there is neither.
    """
    import yaml as _yaml

    manifest = _knowledge_manifest(persona)

    # No root fallback. A persona without a profile gets no profile — inheriting
    # another persona's name, city and timezone is worse than having none, and
    # that fallback was silently telling every persona it was the real user.
    profile_path = persona_config_dir(persona) / "profile.yaml"

    if not profile_path.exists():
        return manifest

    try:
        profile = _yaml.safe_load(profile_path.read_text()) or {}
    except Exception:
        return manifest

    # Fields tools/profile.py marks as retrieved-on-demand are skipped here rather than being
    # excluded by this function happening not to mention them. Until 2026-08-15 _PROMPT_EXCLUDED
    # was documentary only and this list was the real, unstated policy — so the two could drift
    # silently, and a new render line was all it took to leak a contact detail into every
    # head-layer prompt. `_show()` is the enforcement.
    from tools.profile import _PROMPT_EXCLUDED

    def _show(field: str):
        return None if field in _PROMPT_EXCLUDED else profile.get(field)

    lines = []

    if _show("name"):
        lines.append(f"Name: {profile['name']}")

    loc = profile.get("location") or {}
    loc_parts = [v for v in [loc.get("city"), loc.get("country")] if v]
    if loc_parts:
        lines.append(f"Home location: {', '.join(loc_parts)}")
    if loc.get("timezone"):
        lines.append(f"Timezone: {loc['timezone']}")

    age = _show("age")
    birth_year = _show("birth_year")
    if age:
        lines.append(f"Age: {age}")
    elif birth_year:
        from datetime import date as _date
        computed_age = _date.today().year - int(birth_year)
        lines.append(f"Age: ~{computed_age} (born {birth_year})")

    # [DB-0810-15]: rendered separately, and only when set, because the two are independent —
    # a persona may be written to in one language and answered in another, so collapsing them
    # into one "Language:" line would state something false for exactly the asymmetric case
    # this feature exists to serve. Unset renders nothing at all rather than defaulting to
    # English: no preference must stay distinguishable from a preference for English.
    from tools.profile import language_name

    if _show("input_language"):
        lines.append(f"The user writes and speaks to you in: {language_name(profile['input_language'])}")
    if _show("output_language"):
        lines.append(f"Respond to the user in: {language_name(profile['output_language'])}")

    if _show("occupation"):
        lines.append(f"Occupation: {profile['occupation']}")
    if _show("household"):
        lines.append(f"Household: {profile['household']}")

    for item in (profile.get("other") or []):
        if item:
            lines.append(str(item))

    # Passions (ranking § 4.8): stated ones as facts; an inferred one only as a reason to ask.
    pas = [p for p in (profile.get("passions") or []) if isinstance(p, dict) and p.get("what")]
    if pas:
        lines.append("Passions: " + ", ".join(
            str(p["what"]) if p.get("source") == "stated"
            else f"{p['what']} (inferred — ask before treating it as one)" for p in pas))

    if not lines:
        return manifest

    profile_section = "## User Profile\n\n" + "\n".join(lines)
    return f"{profile_section}\n\n{manifest}" if manifest else profile_section


def _spend_gate() -> str | None:
    """
    Check the runaway guards before starting a session.

    Returns a user-facing message if the session must be refused, else None.
    A refusal is returned as ordinary text rather than raised: the user should
    see a plain explanation, not a stack trace, and the surrounding machinery
    should not treat a deliberate stop as a crash.
    """
    try:
        from core.spend_guard import SpendLimitExceeded, check_before_session, note_session_start
        try:
            check_before_session()
        except SpendLimitExceeded as exc:
            logger.warning(f"[spend_guard] session refused: {exc}")
            return (
                "I've paused myself for now — I've hit the daily usage limit set to "
                "catch runaway activity. Nothing is broken, and this resets tomorrow.\n\n"
                f"Detail: {exc}"
            )
        note_session_start()
    except Exception as exc:
        # Fail open — the guard must never be the reason a session cannot run.
        logger.warning(f"[spend_guard] gate error, allowing session: {exc}")
    return None


def _titled(label: str, content: str) -> str:
    """
    Wrap content in a '## {label}' heading, unless it already opens with one.

    The Goals Interviewer writes prime_directive.md and mission.md through
    write_config(), which stores the model's text verbatim — and the model
    includes its own '## Prime Directive' heading. Without this check the
    system prompt carries the heading twice with an empty section between.
    """
    first = content.lstrip().splitlines()[0].strip().lower() if content.strip() else ""
    if first == f"## {label}".lower():
        return content
    return f"## {label}\n\n{content}"


def session_kind(user_input: str, persona: str | None = None) -> str | None:
    """
    Which scheduled session, if any, opened this turn — the matching key from the
    persona's scheduler.yaml `schedules:` (e.g. "evening_close", "morning_brief"),
    or None for a user-typed turn.

    [DB-0822-10]. The evening ritual was injected into every session's system prompt
    unconditionally, and on 2026-08-21 the full 13-item virtue list went out at 16:27,
    18:24, 19:28 and 20:00; only 20:00 was the evening job. The single thing standing
    between the injected text and recital was one line of prose in
    config/agents/synthesizer.md, which already scopes the ritual correctly and was
    simply not followed. A second copy of an ignored instruction is not a fix, so the
    injection is gated here instead — recital becomes structurally impossible rather
    than discouraged. Generalised 2026-08-27 from evening_close-only to every
    configured schedule, so scheduled-session conduct can ride the same gate
    (_synth_conditional_sections below) instead of every interactive turn's prompt.

    Matched against the persona's OWN configured prompts rather than against
    hard-coded prose: the wording lives in scheduler.yaml, the VM owns the live
    copy, and a literal here would go stale the first time Mike reworded it — silently,
    by un-gating the ritual again. Whitespace- and case-insensitive, because the prompt
    makes a round trip through the scheduler and the app before it arrives. Where two
    prompts both appear in the turn, the longest match wins. Prompts under 20
    normalised characters never match: a short one ("Check in.") is a substring of
    ordinary user speech, and a false positive here silently changes the prompt.

    Returns None for every user-typed turn, which is the common case and the one the
    2026-08-21 recitals were polluting.
    """
    if not user_input:
        return None
    try:
        import yaml
        path = persona_config_dir(persona) / "scheduler.yaml"
        cfg = {}
        if path.exists():
            with open(path) as f:
                cfg = yaml.safe_load(f) or {}
    except (OSError, ValueError, yaml.YAMLError):
        # A missing or malformed schedule must not take the session down. Returning
        # None fails toward the quieter prompt — the ritual is omitted, not recited.
        return None

    norm = lambda s: " ".join(str(s).split()).casefold()
    turn = norm(user_input)
    best: tuple[str, int] | None = None
    entries = list((cfg.get("schedules") or {}).items())
    # A weekly review the user asked for in chat (ranking Part B phase 3, Mike 2026-11-23: the
    # priorities conversation rides the weekly review) is an agent-written job in
    # data/personas/{p}/schedules.yaml carrying `session: weekly_review` — the ONE agent-written
    # shape that is a scheduled session. Other agent-written jobs stay unrecognised, as before.
    try:
        agent_path = persona_data_dir(persona) / "schedules.yaml"
        if agent_path.exists():
            with open(agent_path) as f:
                agent_jobs = yaml.safe_load(f) or {}
            entries += [("weekly_review", e) for e in agent_jobs.values()
                        if isinstance(e, dict) and e.get("session") == "weekly_review"]
    except (OSError, ValueError, yaml.YAMLError):
        pass
    for key, entry in entries:
        prompt = norm((entry or {}).get("prompt") or "")
        if not prompt:
            continue
        # Substring match needs the 20-char floor; a turn that IS the configured
        # prompt, verbatim, is the scheduler at any length ("Check in." — mike's
        # companion_checkin is 9 chars and would otherwise never match).
        if prompt == turn or (len(prompt) >= 20 and prompt in turn):
            if best is None or len(prompt) > best[1]:
                best = (str(key), len(prompt))
    return best[0] if best else None


def scheduled_job_for(agent: str, user_input: str, persona: str | None = None) -> str | None:
    """The scheduler.yaml job key this single-agent run is, or None — the prompt must match a
    configured job (`session_kind`) whose `agent` is this agent (Stage 4 #20, Fable review B)."""
    kind = session_kind(user_input, persona)
    if not kind:
        return None
    try:
        import yaml
        path = persona_config_dir(persona) / "scheduler.yaml"
        cfg = (yaml.safe_load(path.read_text()) or {}) if path.exists() else {}
        entry = (cfg.get("schedules") or {}).get(kind) or {}
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[scheduled_job] scheduler.yaml unreadable: {exc}")
        return None
    return kind if isinstance(entry, dict) and entry.get("agent") == agent else None


def carries_weekly_review(kind: str | None, persona: str | None = None) -> bool:
    """Whether THIS session should also carry the week-ahead horizon digest.

    Two ways to say yes, and the second is the point (Mike, 2026-09-05):

    1. **A dedicated session** whose key is `weekly_review`. Its own time, its own slot.
    2. **`weekly_review_on: <weekday>` on any other schedule entry** — so the weekly can ride
       a brief the user already has rather than adding a proactive session to their week.
       `morning_brief` with `weekly_review_on: monday` gives them the week's shape inside
       Monday's brief and changes nothing on the other six days.

    Mike asked for the second because a separate session is a real cost to the user — another
    interruption, on a product whose core metric is *absorbed* work against attention spent.
    Being able to fold it into a fixed point they already have is the cheaper answer, and
    which one to take is a per-user choice rather than something this code should decide.

    Read from the persona's own `scheduler.yaml`, never from a literal here — the same
    standing objection that keeps schedule names out of `session_kind()` above. The weekday is
    matched against `strftime("%A").lower()`, identical to `core/scheduler.py`'s own day
    comparison, so a mistyped name behaves the same way there as here.
    """
    if not kind:
        return False
    if kind == "weekly_review":
        return True
    try:
        import yaml
        path = persona_config_dir(persona) / "scheduler.yaml"
        if not path.exists():
            return False
        with open(path) as f:
            cfg = yaml.safe_load(f) or {}
    except (OSError, ValueError, yaml.YAMLError):
        # Same failure posture as session_kind(): a malformed schedule must not take the
        # session down, and it fails toward the quieter prompt.
        return False
    entry = (cfg.get("schedules") or {}).get(kind) or {}
    want = str(entry.get("weekly_review_on") or "").strip().lower()
    return bool(want) and want == datetime.now().strftime("%A").lower()


def _synth_conditional_sections(kind: str | None, package_text: str) -> str:
    """
    Prompt sections the Synthesizer gets only when their trigger is present this
    turn, so ordinary turns do not carry them — the same structural gate as the
    evening ritual above ([DB-0822-10]): text that is not injected cannot leak into
    a session it does not belong to, whatever the model decides.

    Delivered by code, not by a model-initiated tool call, deliberately: the model
    cannot forget to load what it never has to ask for, and no extra model round is
    spent (2026-08-27 audit — read_agent_config reads the per-persona data store
    and has never read config/modules/; this injection is the mechanism ROADMAP
    § D2's context-file pattern assumed existed).
    """
    parts = []
    modules_dir = CONFIG_DIR / "modules"
    triggers = [
        # Scheduled-session conduct: any scheduler-originated turn.
        (kind is not None, "synthesizer_scheduled_sessions.md"),
        # Baseline-interview conduct: a specialist flagged an empty domain baseline.
        ("BASELINE_INCOMPLETE" in (package_text or ""), "synthesizer_onboarding.md"),
        # Day-plan conduct: whenever the plan block is in the package (archive/plans/
        # day_planner_plan_2026-10-24.md § 6.2) — which happens only while the planner's
        # `synth_reads_plan` flag is on. Keyed on the block's own marker so the two cannot drift.
        (_DAY_PLAN_MARKER in (package_text or ""), "synthesizer_day_plan.md"),
    ]
    for fired, filename in triggers:
        if not fired:
            continue
        path = modules_dir / filename
        if path.exists():
            content = path.read_text().strip()
            if content:
                parts.append(content)
    return "\n\n---\n\n".join(parts)


_QUIET_CHECKIN_DIRECTIVE = (
    "NOTHING NEW SINCE THE LAST SCHEDULED RUN{since}. Nothing has come in — no new logs, no "
    "new threads, no change to what was already open. This run is a light check-in: open on "
    "not having heard from him for a while and leave the floor to him. Do not re-open the "
    "day, do not re-list what is already open, and do not manufacture a topic out of "
    "unchanged context."
)

_SCHEDULED_FOCUS_HEADER = "SCHEDULED RUN — FOCUS FOR THIS RUN"

_FIXED_SESSION_KINDS = frozenset({"morning_brief", "evening_close"})

_RITUAL_OWNERSHIP_LINE = (
    "This is the `{kind}` run. Any ritual it owns is in your context above; if none is, this "
    "run has none. Do not continue or complete a ritual belonging to another scheduled job, "
    "however visible its earlier output is in the context you have been given."
)


def _scheduled_focus_block(kind: str | None) -> str:
    """
    The code-computed directive for one scheduled run: ritual ownership, whether anything is
    actually new, and which already-asked questions are off limits. Empty string for every
    user-typed turn, so ordinary conversation is untouched.

    [DB-0809-02] Measured 2026-08-27: four scheduled jobs each re-asked the same unanswered
    question — five asks, no answer — the 13-virtue list went out four times, and the runs with
    the least new information were the LONGEST. Two of those three are conditions no instruction
    can evaluate, because the model cannot see what a previous job asked or whether anything has
    changed since. So the condition is computed in Python and the conclusion is injected, the
    same structural gate as _synth_conditional_sections() above: a question whose text is never
    put in front of the model cannot be re-asked from context.

    NOT A LENGTH CAP. The rejected proposal was "scheduled runs are at most two sentences",
    which would truncate the run that genuinely has something to say. What is capped is the
    *occasion*: a run with nothing new becomes a check-in. A run with something new is as long
    as it needs to be.

    No persona argument: the asked-state lives in the persona-scoped tracker, resolved from the
    thread-local binding the caller already holds — the same way persist_context_block() reaches
    it. Passing one here would be a second, ignorable source of truth for identity.

    Fails open and silent: any error here costs the run its focus directive, never its response.

    A8 placement: this is pipeline conduct and stays in core/orchestrator.py beside
    _synth_conditional_sections(); _owned_rituals() below is config loading and travels with
    load_config() into core/config.py.
    """
    if not kind:
        return ""
    lines = [_SCHEDULED_FOCUS_HEADER, "", _RITUAL_OWNERSHIP_LINE.format(kind=kind)]
    # Routines the user paused, and any check-back now due (tools/routines.py). On every
    # scheduled run, not only the owner's: the morning catch-up rule and earlier days' logs
    # would otherwise bring a paused evening ritual back at breakfast.
    try:
        from tools.routines import focus_lines
        paused_lines = focus_lines(kind)
        if paused_lines:
            lines += [""] + paused_lines
    except Exception as exc:
        logger.warning(f"[routines] focus lines unavailable: {exc}")
    # A paused first interview: scheduled runs go ahead (D2) but invite her to finish it,
    # once a day at most (core/interview.py resume_invitation).
    try:
        from core.interview import resume_invitation
        from core.persona import resolve_persona
        invite = resume_invitation(resolve_persona())
        if invite:
            lines += ["", invite]
    except Exception as exc:
        logger.warning(f"[interview] resume invitation unavailable: {exc}")
    try:
        from tools.context_tracker import note_scheduled_run
        state = note_scheduled_run(kind)
    except Exception as exc:
        logger.warning(f"[scheduled_focus] asked-state unavailable: {exc}")
        return "\n".join(lines)

    # Never on the morning brief or the evening close (day planner plan § 7.2, review R1-2):
    # they are the fixed points the module calls "not interruptible", and one shared "last
    # scheduled run" stamp let a quiet check-in an hour earlier turn either into a light one.
    if state.get("nothing_new") and kind not in _FIXED_SESSION_KINDS:
        hours = state.get("hours_since")
        since = f" ({hours}h ago)" if hours is not None else ""
        lines += ["", _QUIET_CHECKIN_DIRECTIVE.format(since=since)]

    open_qs = state.get("open_questions") or []
    if open_qs:
        may = set(state.get("may_reask") or [])
        held = [q for q in open_qs if q["text"] not in may]
        if held:
            lines += ["", "ALREADY ASKED AND STILL UNANSWERED — DO NOT ASK THESE AGAIN:"]
            lines += [
                f"  - \"{q['text']}\" (first asked {q.get('first_asked', 'unknown')}, "
                f"asked {q.get('ask_count', 1)}×)"
                for q in held
            ]
            lines += [
                "These are open items, not obligations. Carry them silently; pick one up only "
                "if the user's own words this turn lead there."
            ]
        if may:
            lines += ["", "MAY BE RAISED ONCE MORE, IF IT IS GENUINELY PRESSING — otherwise "
                          "leave it alone:"]
            lines += [f"  - \"{text}\"" for text in state["may_reask"]]
    return "\n".join(lines)


def _owned_rituals(config_dir: Path, kind: str | None,
                   paused: frozenset[str] = frozenset()) -> list[tuple[str, str]]:
    """
    The ritual sections this session owns, as (heading, text). Empty for every session that
    owns none — which is every user-typed turn and every scheduled job but one.

    [DB-0809-02] A scheduled job does not continue a ritual that is not its own. The evening
    gate ([DB-0822-10]) proved the mechanism on one file with the owning key written into the
    code; this generalises it so a second ritual cannot arrive un-gated, and so the ownership is
    declared where the content is — by the filename.

    OWNERSHIP RULE: `X_ritual.md` belongs to the schedule key `X`, or to any key that starts
    `X_`. So `evening_ritual.md` is owned by `evening_close`, exactly as before, and a persona
    that adds `morning_ritual.md` gets it in `morning_brief` and nowhere else. Matching the
    filename against the key needs no read of scheduler.yaml and nothing hard-coded here, so
    there is no second copy of the schedule names to go stale — the standing objection to
    literals in session_kind() above.

    The rituals still live in config/personas/{p}/ rather than config/agents/synthesizer.md,
    because the content belongs to one user and that file is loaded by every persona
    (.claude/rules/agent-files.md § One Home Per Rule Class).

    `paused` holds the file stems the user has paused (tools/routines.py, 2026-10-26): a paused
    ritual is not injected at all, so there is nothing for the model to recite.
    """
    if not kind:
        return []
    out: list[tuple[str, str]] = []
    try:
        paths = sorted(config_dir.glob("*_ritual.md"))
    except OSError:
        return []
    for path in paths:
        owner = path.name[: -len("_ritual.md")]
        if not (kind == owner or kind.startswith(f"{owner}_")) or path.stem in paused:
            continue
        text = path.read_text().strip()
        if text:
            out.append((f"{owner.replace('_', ' ').capitalize()} ritual", text))
    return out


def load_config(persona: str | None = None, kind: str | None = None) -> str:
    """
    Build the system prompt from the four-tier config hierarchy for one persona.
    Loads: constitution -> identity -> prime_directive -> mission -> goals -> profile.

    Tier 0 (the Constitution) is shared by every persona. Tiers 1-3 and the
    profile are per-persona, under config/personas/{persona}/. There is no
    root-level fallback: a session always belongs to exactly one persona.

    `kind` is the session kind from session_kind() above. A ritual is injected only
    into the scheduled job that owns it (`_owned_rituals`); every other session gets
    a prompt ~2KB shorter and no virtue list to recite. Defaults to None — a caller
    that does not know the session kind gets the quieter prompt, not the ritual.
    """
    resolved = resolve_persona(persona)
    sections = []

    constitution_path = CONFIG_DIR / "constitution.md"
    if constitution_path.exists():
        content = constitution_path.read_text().strip()
        if content:
            sections.append(f"## Tool Constitution\n\n{content}")

    identity_path = persona_md(resolved)
    if not identity_path.exists():
        raise FileNotFoundError(f"Persona not found: {identity_path}")
    sections.append(f"## User\n\n{identity_path.read_text().strip()}")

    config_dir = persona_config_dir(resolved)
    for label, filename in (
        ("Prime Directive", "prime_directive.md"),
        ("Mission", "mission.md"),
    ):
        path = config_dir / filename
        if path.exists():
            content = path.read_text().strip()
            if content:
                sections.append(_titled(label, content))

    goals_block = _goals_section(config_dir / "goals.yaml")
    if goals_block:
        sections.append(goals_block)

    # Optional, per-persona: how to handle a request to change the tool itself.
    # Present only for personas whose user is also building Metatron — absent
    # for everyone else, so no other persona's behaviour changes.
    self_dev_path = config_dir / "self_development.md"
    if self_dev_path.exists():
        self_dev = self_dev_path.read_text().strip()
        if self_dev:
            sections.append(_titled("Working on Metatron", self_dev))

    # Optional, per-persona: a structured evening reflection ritual — the virtue
    # review, its delivery format, and what gets logged. The content belongs to
    # one user, so it must not sit in config/agents/synthesizer.md, which every
    # persona loads (.claude/rules/agent-files.md § One Home Per Rule Class).
    # Moving it here in 2026-08 was token-neutral for the persona that has one
    # and a saving for every persona that does not.
    #
    # [DB-0822-10] Injected ONLY into the evening_close session. Until 2026-08-26 this
    # was unconditional, and the full virtue list was recited at 16:27, 18:24, 19:28
    # and 20:00 on 08-21 — three of the four being ordinary turns that had no business
    # carrying it. See session_kind() for why this is gated in code rather than by
    # another line of instruction.
    #
    # [DB-0809-02] Generalised 2026-08-28 from evening_ritual.md alone to every `*_ritual.md`
    # in the persona's config, each owned by the schedule its filename names — see
    # `_owned_rituals()`. A scheduled job does not continue a ritual that is not its own.
    paused: frozenset[str] = frozenset()
    if kind:
        try:
            from tools.routines import paused_routines
            paused = paused_routines(resolved)
        except Exception as exc:
            logger.warning(f"[routines] pause state unavailable: {exc}")
    for label, text in _owned_rituals(config_dir, kind, paused):
        sections.append(_titled(label, text))

    profile = load_profile(persona=resolved)
    if profile:
        sections.append(profile)

    return "\n\n---\n\n".join(sections)


def _goals_section(goals_path: Path) -> str:
    """goals.yaml as every prompt sees it — through ONE filter (goal–task network plan § 10 R6):
    current goals as YAML, proposed ones under "being considered", parked and declined never,
    vetting records never. Until 2026-11-21 the raw file was pasted, so a declined goal read as
    current to every agent. An unparseable file falls back to the raw text, as before — losing
    the goals from every prompt would be the worse failure."""
    if not goals_path.exists():
        return ""
    raw = goals_path.read_text().strip()
    if not raw:
        return ""
    try:
        import yaml as _yaml
        from tools.goals import prompt_view
        data = _yaml.safe_load(raw)
        body = prompt_view(data) if isinstance(data, dict) else f"```yaml\n{raw}\n```"
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[goals] filter failed, raw file used: {exc}")
        body = f"```yaml\n{raw}\n```"
    return f"## Current Goals\n\n{body}" if body else ""


def load_goals(persona: str | None = None) -> str:
    """Load only goals.yaml — for specialist agents that don't need full config."""
    return _goals_section(persona_config_dir(persona) / "goals.yaml")


def _load_coordinator_context(persona: str | None = None) -> str:
    """Pre-load Pattern Miner insights — the one context source not already in the system prompt.

    Under the same age rule as the Synthesizer's headline (core/prefetch.report_is_current:
    dated, at most HEADLINE_MAX_AGE_DAYS old by the persona's local date). Until 2026-12-01 the
    latest report was pasted however old it was, so a report from a stopped weekly job read to
    the Coordinator as this week's patterns. A stale, undated or future-dated report is omitted,
    as the headline omits it."""
    persona_str = resolve_persona(persona)
    try:
        from core.prefetch import local_today, report_is_current
        from tools.pattern_miner import read_recent_insights
        insights = read_recent_insights(n=1, persona=persona_str)
        if insights and report_is_current(insights[0], local_today(persona_str)):
            return f"## Pattern Miner Report (most recent)\n{json.dumps(insights[0], indent=2, ensure_ascii=False)}"
    except PersonaError:
        raise
    except Exception as e:
        logger.warning(f"[PIPELINE] Failed to pre-load Pattern Miner insights: {e}")
    return ""


# Not specialists: the head layer, Build's own tick root, and the Diarist, which
# is write-only and fire-and-forget — it never answers the user, so it can never
# be what the user is correcting.
_HEAD_AND_ROOT_AGENTS = frozenset({"coordinator", "synthesizer", "build", "diarist"})


def _corrected_agents(persona: str | None = None) -> list[str]:
    """
    The specialist(s) that ran on the PREVIOUS turn — who a correction is about.

    WHY THIS IS CODE AND NOT A MODEL FIELD (build plan section 3). `source_agent` on
    `write_quality_event` is model-filled, and only the Coordinator and Synthesizer
    hold that grant — so a specialist that answered wrongly emits NOTHING about
    itself, and every correction was attributed to whichever head-layer agent
    happened to notice it. Counting those events per agent therefore measured
    "who reads the user's complaint", not "who caused it", which is the wrong
    number for the one thing it feeds: Build's REPAIR trigger fires at three
    recurrences for a named capability, and an attribution that always says
    `coordinator` can never reach three for anything else.

    The previous turn is the right turn by construction: a correction is about
    what already happened, and core/trace.py writes at finish_request_trace(),
    so the newest record on disk is the exchange being corrected.

    Returns [] when nothing can be determined — the caller then keeps the old
    behaviour rather than inventing an attribution.
    """
    try:
        # THE NEWEST RECORD IS OFTEN NOT THE EXCHANGE — a `build_tick` and the
        # fire-and-forget Diarist both write their own traces, and the Diarist's
        # finishes AFTER the turn it followed, so it is routinely the record on
        # top when a correction arrives. Attributing the user's complaint to the
        # Diarist is worse than attributing it to the Coordinator: REPAIR counts
        # `source_agent ∩ registry`, so a wrong name never reaches three and the
        # trigger goes inert.
        #
        # `last_exchange()` is the ONE definition of "a record the user could be
        # correcting", shared with turn_referent's own context block. This used
        # to be a second copy of that scan, and the two disagreed — attribution
        # skipped ticks while the referent block still announced one as the
        # previous exchange.
        #
        # A SCHEDULED SESSION QUALIFIES, deliberately: it runs the full pipeline,
        # and a specialist it dispatched is exactly what a user's next turn
        # corrects. An earlier version skipped anything proactive and lost those.
        from tools.turn_referent import _walk, last_exchange
        trace = last_exchange(persona)
        if not trace:
            return []
        names = [str(a.get("agent") or "") for a in _walk(trace.get("pipeline") or [])]
        return sorted({n for n in names if n and n not in _HEAD_AND_ROOT_AGENTS})
    except Exception as e:
        logger.warning(f"[PIPELINE] could not attribute correction: {e}")
        return []


# The Coordinator's USER_CORRECTION line, tolerating the markup a model puts on a label —
# leading whitespace, a bullet (`-`, `*`, `•`, `>`, `1.`) or a heading (`##`, 12-01
# verification N7) and `**` around the label or its colon — modelled on
# tools/specialist_requests._POS_LINE. A mention mid-sentence is not one.
_USER_CORRECTION_LINE = re.compile(
    r"^[ \t]*(?:(?:[-*•>]|\d+[.)]|#+)[ \t]*)?(?:\*\*)?[ \t]*USER_CORRECTION(?:\*\*)?[ \t]*:"
    r"(?:\*\*)?[ \t]*(\S.*)$", re.MULTILINE)


def _handle_user_correction(coord_output: str, persona: str | None = None,
                            user_turn: bool = True) -> None:
    """
    Extract USER_CORRECTION from Coordinator output and log it via write_quality_event.

    [DB-0815-09] A null-ish payload means "no correction happened" and must not become an
    event. `coordinator.md:88` carries this as a slot in a fixed output template annotated
    "omit if not applicable", and a model filling a template answers the slot rather than
    deleting it — so 93 of 174 live events on 2026-08-15 said "None" / "N/A". They collapsed
    into one `None. ×90` entry that drowned the real signatures in Mike's session-start line.
    Dropping them here rather than at the display layer keeps the *count* honest too, which
    matters because a machine item's ×3 promotion bar is read off these events.

    **Attribution changed 2026-09-19 (build phase 4):** the event now names the
    specialist(s) that ran on the previous turn rather than `coordinator`, which
    merely noticed it. See `_corrected_agents()`. Falls back to `coordinator`
    when the previous turn cannot be read — the old behaviour, kept as the
    fallback rather than as the default.

    `user_turn` False (Stage 2 #1): no user words, so there is nothing to have corrected —
    returns before the trace scan. tools/logger.write_quality_event is the one authority and
    refuses the type on such a turn anyway; this only saves the scan and a warning.
    """
    if not user_turn:
        return
    match = _USER_CORRECTION_LINE.search(coord_output or "")
    if match:
        try:
            from tools.logger import write_quality_event, is_null_ish
            detail = match.group(1).strip().strip("*_`").strip()
            # Quotes and backticks around a non-answer (`` `none` ``, "“N/A”") are markup, not
            # content (12-01 verification N7): the null-ish check reads the value inside them.
            inner = detail.strip("`\"'\u201c\u201d\u2018\u2019 *_")
            if is_null_ish(detail) or is_null_ish(inner):
                return
            blamed = _corrected_agents(persona)
            write_quality_event("USER_CORRECTION",
                                ",".join(blamed) if blamed else "coordinator",
                                detail)
        except Exception as e:
            logger.warning(f"[PIPELINE] USER_CORRECTION log failed: {e}")


def _name_note(user_input: str, persona: str | None, is_proactive: bool) -> str:
    """
    `[Name note: …]` lines for the Coordinator: names in this message that are not the
    user's contacts, with a past correction or a sound-alike contact beside them.
    Plan: archive/plans/heard_names_plan_2026-10-23.md.

    A note, never a rewrite — the user's words reach every agent exactly as said, so a
    genuinely new person can still be introduced. User turns only: a scheduled prompt is
    not something the user said. Any failure is no note, never a failed turn.
    """
    if is_proactive:
        return ""
    try:
        from tools.heard_names import name_notes
        return name_notes(user_input, persona)
    except Exception as e:  # noqa: BLE001
        logger.warning(f"[PIPELINE] name note skipped: {e}")
        return ""


def _handle_misheard(coord_output: str, persona: str | None, is_proactive: bool,
                     user_input: str = "") -> None:
    """Record the Coordinator's `MISHEARD:` pairs, the way USER_CORRECTION is logged above —
    but only pairs the user's own message names (tools/heard_names.py says why)."""
    if is_proactive:
        return
    try:
        from tools.heard_names import handle_coordinator_output
        handle_coordinator_output(coord_output, persona, user_input)
    except Exception as e:  # noqa: BLE001
        logger.warning(f"[PIPELINE] MISHEARD handling failed: {e}")


def load_agent(name: str) -> str:
    """
    Load a sub-agent instruction file from config/agents/{name}.md.

    ONE PLACE AN AGENT FILE CAN COME FROM, again as of 2026-09-24. Build's seam
    1 consulted an overlay here when the tracked file was absent; Build now
    WRITES the tracked file (plan v4.11 ruling 4), in the same diff as the
    capability's code, which Mike reads and commits. A generated agent is loaded
    by exactly the path a hand-written one is, so there is nothing left to
    consult and no fallback whose silence could be mistaken for success.
    """
    agent_path = AGENTS_DIR / f"{name}.md"
    if agent_path.exists():
        return agent_path.read_text().strip()
    raise FileNotFoundError(f"Agent not found: {agent_path}")


# ---------------------------------------------------------------------------
# The Coordinator's valid-name list is a TRACKED SENTENCE, and nothing rewrites it
# ---------------------------------------------------------------------------
#
# Build's seam 3 spliced generated capability names into that closed list in
# memory, at prompt assembly, because a generated agent that was not in the
# sentence was a name the model had been told was invalid. Removed 2026-09-24
# with the overlay (plan v4.11 ruling 4): the list, the Specialist directory
# entry and the name map are now EDITED ON DISK, in the main session, in the
# same diff as the capability. Mike reads the sentence he is shipping.
#
# What that also closes is an Ancillary cost nobody was metering: the seam
# rewrote the Coordinator's system prompt on every landing, which invalidated
# its Vertex context cache. The prompt now changes at deploy, when it changes
# anyway.

# The Coordinator's display-name -> agent-name map.
#
# NOT PART OF THE SEAM, and it very nearly went out with it on 2026-09-24: it
# was MOVED to module level on 2026-09-19 so that the overlay record validator
# and seam 3 could both read it, so it sat inside the seam's block and read like
# seam machinery. It is not — `_dispatch_from_coordinator` has always needed it
# to turn the display name the Coordinator answers with back into an agent name,
# and that is true of the tracked roster with no Build in the picture at all.
#
# py_compile accepted its removal. The knowledge-routing regression gate did
# not, which is the qa_sweep header's own warning happening: a green sweep means
# nothing statically detectable is broken, never that this works.
#
# CALLERS TAKE A COPY before mutating anything. Mutating this dict would carry
# one request's names into the next handled by the same process.
_AGENT_NAME_MAP = {
    # Full names
    "mental wellbeing": "mental_wellbeing",
    "physical health": "physical_health",
    "work & vocation": "work_vocation",
    "work and vocation": "work_vocation",
    "learning & growth": "learning_growth",
    "learning and growth": "learning_growth",
    "recreation & hobbies": "recreation_hobbies",
    "recreation and hobbies": "recreation_hobbies",
    "research agent": "research_agent",
    "goals interviewer": "goals_interviewer",
    "pattern miner": "pattern_miner",
    # Single-word abbreviations: Flash-Lite sometimes shortens multi-word names
    "research": "research_agent",
    "mental": "mental_wellbeing",
    "physical": "physical_health",
    "work": "work_vocation",
    "learning": "learning_growth",
    "recreation": "recreation_hobbies",
    "goals": "goals_interviewer",
    "pattern": "pattern_miner",
}
# The retired Time Director's aliases ("time director", "time") are gone: it was folded into the
# Synthesizer and has no routing entry, so a dispatch raised in the router and the Synthesizer
# was told the user's schedule was unavailable. normalize_agent_name's generic fallback still
# turns "Time Director" into its file name, so the name itself is refused at dispatch —
# tools.subagent.RETIRED_AGENTS.


def normalize_agent_name(name: str, name_map: dict[str, str] | None = None) -> str:
    """
    A name the Coordinator said -> the agent name to dispatch.

    The generic fallback is the half that matters for Build: a display name
    resolves to an agent name whether or not anything registered it, which is
    why a generated `display_name` must be checked against the TRACKED agent
    names and not merely against this map's keys. core/build/gates.check_names()
    is the check that does so.
    """
    lowered = str(name or "").lower()
    table = _AGENT_NAME_MAP if name_map is None else name_map
    if lowered in table:
        return table[lowered]
    return lowered.replace(" & ", "_").replace(" and ", "_").replace(" ", "_")


def _relative_age(days_ago: int) -> str:
    """"today" / "yesterday" / "N days ago" — the age phrase used throughout the context."""
    if days_ago <= 0:
        return "today"
    if days_ago == 1:
        return "yesterday"
    return f"{days_ago} days ago"


def _held_items_line(raw) -> str:
    """`**Held back (not yet raised):** <text> (held N days) | …`, or "" when nothing is held.
    Stage 4 M4 — no cap (S7.1); an item whose start was never recorded says so."""
    from tools.context_tracker import _normalize_held_items, held_days

    parts = []
    for h in _normalize_held_items(raw):
        n = held_days(h["held_since"])
        age = ("held, start not recorded" if n is None else "held since today" if n == 0
               else f"held {n} day{'s' if n != 1 else ''}")
        parts.append(f"{h['text']} ({age})")
    return ("**Held back (not yet raised):** " + " | ".join(parts)) if parts else ""


def _age_annotated(text: str, added: str | None) -> str:
    """
    `text` with the age of the record behind it, when that age is known.

    [DB-0822-06] Stored state was being carried forward as fact indefinitely: on 2026-08-21
    the same exercise hiatus was described five different ways in one day, and the finished
    "Metatron sprint" surfaced in 5 of 9 runs days after it ended. Nothing in the assembled
    context said how old any of it was, so there was nothing for the model to weigh.

    This makes staleness *visible* rather than trying to make code decide what is still true
    — which is the reason it is an annotation and not a filter. Expiry (7 days, in
    tools/context_tracker.py) remains the thing that actually removes a thread; an entry
    with no `added` date is legacy data with no age to state, and is left alone.
    """
    from datetime import date as _date

    if not text or not added:
        return text
    try:
        age = (_date.today() - _date.fromisoformat(str(added))).days
    except ValueError:
        return text
    return f"{text} (logged {_relative_age(age)})"


def _intraday_age(written_at: str | None) -> str:
    """
    "just now" / "N minutes ago" / "N hours ago" for a timestamp earlier today, else "".

    [DB-0822-06] Day granularity cannot separate a three-hour-old fact from a three-minute-old
    one, and on 2026-08-27 that was the whole failure: the 07:14 run resolved the Teams link
    and the 10:00 run reported it "still missing". Both writes carry the same date. Only
    today's log needs this — for any earlier day the day count is the honest resolution.
    """
    from datetime import datetime as _dt

    if not written_at:
        return ""
    try:
        when = _dt.fromisoformat(str(written_at))
    except (TypeError, ValueError):
        return ""
    minutes = (_dt.now() - when).total_seconds() / 60
    if minutes < 0:
        return ""
    if minutes < 2:
        return "just now"
    if minutes < 90:
        return f"{int(minutes)} minutes ago"
    return f"{int(minutes // 60)} hours ago"


# `re` is imported as `_re` further down the file, after this block runs at import
# time. Bound here so the patterns below can compile where they are defined rather
# than being deferred into the function that uses them.
import re as _re  # noqa: E402

_WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fourteen": 14,
    "a": 1, "an": 1,
}

_NUM = r"(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fourteen)"

# "Day 3 of 5-day exercise hiatus", "day three of a 5 day break", "day 2 of the 7-day cycle".
_DAY_N_OF_M_RE = _re.compile(
    rf"\bday\s+{_NUM}\s+of\s+(?:an?\s+|the\s+)?{_NUM}[-\s]day\b", _re.IGNORECASE)

# "3 days since the last session", "five days since he called".
_DAYS_SINCE_RE = _re.compile(rf"\b{_NUM}\s+days?\s+since\b", _re.IGNORECASE)


def _as_int(token: str) -> int | None:
    token = (token or "").strip().lower()
    if token.isdigit():
        return int(token)
    return _WORD_NUMBERS.get(token)


def derived_facts(text: str, written_on: str, today=None) -> list[str]:
    """Recompute every date-derived count in `text` as of today.

    [DB-0822-06], the half that was deliberately not built on 2026-08-27 and whose own
    re-open condition then fired. `physical_health` wrote *"Day 3 of 5-day exercise
    hiatus"* into the health log on 2026-08-21. The hiatus ended 2026-08-23 — Mike's own
    journal entry — and later runs kept reading the stored number as if it were current:
    08-30 *"day three of your scheduled exercise hiatus"*, 08-31 *"officially over"* (a
    week late), 09-02 *"officially wraps up today"*. Three wrong states across three days,
    spanning the 09-01 model migration, so this is the carried state and not the model.

    The age annotations built in `cbd5ca3`/`4cc9e3e` date the *line* — "(logged 9 days
    ago)" — and the model repeated the stale count anyway. Dating a sentence is not the
    same as correcting the number inside it. This does the arithmetic instead: a count is
    only ever a claim about a date, so given the date the line was written, the count
    today follows by subtraction and nothing has to be believed.

    Worked on the real case: "Day 3" written on 2026-08-21 puts day 1 at 2026-08-19, so a
    5-day period ran to 2026-08-23 — which is exactly the date Mike's journal records it
    ending. Read on 08-30 this returns "ended 2026-08-23, 7 days ago".

    Deliberately narrow. Only two forms are recognised, both of which are pure arithmetic
    over a stored date: "day N of an M-day X" and "N days since X". Anything needing a
    judgement about whether the thing is still true is not here — that is the filtering
    this item has twice decided against. Returns [] when nothing parses, which is the
    common case and costs one regex scan.
    """
    from datetime import date as _date, timedelta as _td

    if not text or not written_on:
        return []
    try:
        written = _date.fromisoformat(str(written_on)[:10])
    except ValueError:
        return []
    today = today or _date.today()
    if today < written:
        return []

    facts: list[str] = []

    for m in _DAY_N_OF_M_RE.finditer(text):
        n, total = _as_int(m.group(1)), _as_int(m.group(2))
        if not n or not total or n > total:
            continue
        start = written - _td(days=n - 1)
        end = start + _td(days=total - 1)
        position = (today - start).days + 1
        if position > total:
            over = (today - end).days
            facts.append(
                f'"{m.group(0)}" was written on {written.isoformat()}, which puts day 1 '
                f'at {start.isoformat()}. That {total}-day period ENDED on '
                f'{end.isoformat()} — {_relative_age(over)}. It is not running now.')
        else:
            facts.append(
                f'"{m.group(0)}" was written on {written.isoformat()}. As of today it is '
                f'day {position} of {total}, ending {end.isoformat()}.')

    for m in _DAYS_SINCE_RE.finditer(text):
        n = _as_int(m.group(1))
        if n is None:
            continue
        event = written - _td(days=n)
        facts.append(
            f'"{m.group(0)}..." was written on {written.isoformat()}, which puts the '
            f'event on {event.isoformat()}. As of today it is {(today - event).days} '
            f'days since, not {n}.')

    return facts


_DERIVED_HEADER = (
    "[DERIVED FACTS — computed by the system just now, by subtraction from the date each "
    "line was written. These are arithmetic, not anyone's recollection: where one "
    "contradicts a count written in the text above, the line below is correct and the "
    "text is stale. Do not repeat a superseded count to the user.]"
)


def derived_facts_block(entries: list[tuple[str, str]]) -> str:
    """One block for the whole context, from (date_written, text) pairs. "" when nothing
    parses — a persona whose logs carry no derived counts pays nothing for this."""
    lines: list[str] = []
    for written_on, text in entries:
        try:
            lines.extend(derived_facts(text, written_on))
        except Exception as exc:  # noqa: BLE001
            # Context assembly must never fail because a count would not parse.
            logger.warning(f"[context] derived facts failed for {written_on}: {exc}")
    if not lines:
        return ""
    # Same fact written on several days collapses to one line.
    seen: set[str] = set()
    unique = [ln for ln in lines if not (ln in seen or seen.add(ln))]
    return _DERIVED_HEADER + "\n" + "\n".join(f"- {ln}" for ln in unique)


def _render_today_log(entry: dict) -> str:
    """
    Today's log field by field, each with the time it was actually asserted.

    Older days stay a single JSON dump with their day count (shipped in `cbd5ca3`) — the
    extra tokens buy nothing once a value is a day old, and the whole shape change is
    confined here for that reason.

    A field with no recorded write time renders bare, which is what every log file written
    before tools/logger.py started stamping will do. No migration, no missing-data branch
    at any other reader.
    """
    import json as _json

    from tools.logger import _WRITTEN_AT_KEY, _leaf_paths

    stamps = entry.get(_WRITTEN_AT_KEY) or {}
    parts = []
    for path in _leaf_paths(entry):
        value = entry
        for key in path.split("."):
            value = value.get(key) if isinstance(value, dict) else None
        age = _intraday_age(stamps.get(path))
        rendered = _json.dumps(value, ensure_ascii=False)
        parts.append(f"{path}={rendered}" + (f" (recorded {age})" if age else ""))
    return " | ".join(parts)


def load_recent_context(persona: str | None = None, days: int = 5, audience: str = "",
                        kind=None) -> str:
    """
    Load the last N days of logs, context tracker, and ambient world context
    (date/time, weather, news) into a string for injection into the system prompt.

    `audience` is the agent the context is built for. Only the task ledger's block reads it: a
    habit's medication link is shown to an agent that may set one, never to the Coordinator.

    Returns empty string if no recent data exists.
    """
    import json as _json
    from datetime import date, timedelta
    from pathlib import Path

    data_dir = persona_data_dir(persona)
    logs_dir = data_dir / "logs"
    tracker_path = data_dir / "context.json"

    sections = []
    # (date the text was written, text) — everything a derived count could be hiding in.
    # Open threads are included as well as logs: the thread text is model-authored and
    # carries counts of exactly the same kind.
    derived_sources: list[tuple[str, str]] = []

    # Ambient world context — date/time always live; weather/news from last refresh
    try:
        from tools.ambient import load_ambient_context
        ambient = load_ambient_context()
        if ambient:
            sections.append(ambient)
    except PersonaError:
        raise
    except Exception as e:
        logger.warning(f"[context] ambient load failed: {e}")

    # The task ledger, asked about every to-do copy below (archive/plans/
    # task_ledger_plan_2026-10-23.md § 5). A thread or a day-log list entry that names a task
    # — by id, or by two of its identifying words — carries a note saying what the ledger
    # records: "done 10-15", "tracked as task …". Annotated, never removed: the copy stays
    # visible, so a wrong match costs a question rather than hiding a commitment. Built once
    # here; empty (and free) for a persona with no tasks.
    try:
        from tools.obligations import annotate as _ledger_annotate, \
            annotate_log_entry as _ledger_annotate_log, consult_index as _ledger_index
        _ledger = _ledger_index(persona)
    except PersonaError:
        raise
    except Exception as e:
        logger.warning(f"[context] task ledger consult unavailable: {e}")
        _ledger = []

    # Context tracker (mid-term: open threads, patterns, follow-ups)
    if tracker_path.exists():
        try:
            tracker = _json.loads(tracker_path.read_text())
            lines = [f"## Session Context (last session: {tracker.get('last_session', 'unknown')})"]
            if tracker.get("open_threads"):
                # Entries are {"text": ..., "added": <ISO date or None>} as of the
                # open_threads timestamp change — tolerate old bare-string entries too,
                # in case this reads a tracker file this session itself hasn't migrated yet.
                thread_texts = [
                    _age_annotated(
                        t.get("text", "") if isinstance(t, dict) else str(t),
                        t.get("added") if isinstance(t, dict) else None,
                    )
                    for t in tracker["open_threads"]
                ]
                if _ledger:
                    thread_texts = [_ledger_annotate(x, _ledger) for x in thread_texts]
                lines.append("**Open threads:** " + " | ".join(thread_texts))
                for t in tracker["open_threads"]:
                    if isinstance(t, dict) and t.get("added"):
                        derived_sources.append((t["added"], t.get("text", "")))
            if tracker.get("patterns"):
                lines.append("**Patterns noted:** " + " | ".join(tracker["patterns"]))
            if tracker.get("follow_ups"):
                follow_ups = [str(f) for f in tracker["follow_ups"]]
                if _ledger:
                    follow_ups = [_ledger_annotate(f, _ledger) for f in follow_ups]
                lines.append("**Follow up on:** " + " | ".join(follow_ups))
            # Stage 4 M4: what the Synthesizer chose to hold back, with how long — shown to the
            # Synthesizer only (it is the one that holds, raises and drops them), all entries.
            if audience == "synthesizer":
                held = _held_items_line(tracker.get("held_items"))
                if held:
                    lines.append(held)
            sections.append("\n".join(lines))
        except Exception:
            pass

    # Recent logs (short-term: last N days). "Today" is the user's ledger day — the file a
    # default write_log goes to — so between midnight and their `day_starts` the day they are
    # still in is the one rendered as today, field by field.
    from tools.logger import log_today
    today = date.fromisoformat(log_today(persona))
    recent_entries = []
    for i in range(days):
        d = (today - timedelta(days=i)).isoformat()
        log_path = logs_dir / f"{d}.json"
        if log_path.exists():
            try:
                entry = _json.loads(log_path.read_text())
                if _ledger:
                    entry = _ledger_annotate_log(entry, _ledger)
                # [DB-0822-06] The date alone is not age. A log line reads as current state
                # unless something says when it was written, which is how "Day 3 of a 5-day
                # hiatus" written on the 18th was still being read as true on the 21st.
                #
                # Today's log is rendered field by field with the time each value was
                # asserted; every earlier day keeps the single-line dump and its day count.
                # A day-old value has nothing more to say than "yesterday", and the intraday
                # detail on four extra days is tokens on every head-layer call for nothing.
                if i == 0 and entry.get("_written_at"):
                    body = _render_today_log(entry)
                else:
                    entry.pop("_written_at", None)
                    entry.pop("_written_on", None)     # provenance, for code's counters only
                    body = _json.dumps(entry, ensure_ascii=False)
                recent_entries.append(f"  {d} ({_relative_age(i)}): {body}")
                derived_sources.append((d, body))
            except Exception:
                pass

    if recent_entries:
        sections.append(
            "## Recent Logs (last 5 days — each line is what was recorded on that date, "
            "not necessarily what is true now)\n" + "\n".join(recent_entries)
        )

    # [DB-0822-06] The line above dates each record; this one corrects the counts inside
    # them. Both are needed — the age annotations went live on 2026-08-27 and the stale
    # "day three of your exercise hiatus" was still being read back on 08-30, 08-31 and
    # 09-02, which is the re-open condition that put this here. Placed after the logs so
    # it reads as a correction to text the model has just seen.
    derived = derived_facts_block(derived_sources)
    if derived:
        sections.append(derived)

    # Open obligations and passed-event candidates. In the context rather than behind a
    # tool because the whole point of the obligation store is that something outstanding
    # cannot be missed for want of the session thinking to look it up — the 2026-08-07
    # failure ("I thought I already told you that was handled") was a closure that left no
    # trace, and a tool the model has to remember to call reproduces the same class of gap.
    #
    # This lands in `augmented_input`, not the system prompt, at all three call sites — so
    # it costs input tokens but does not disturb the Vertex prefix cache.
    #
    # Both blocks return "" when empty, so a persona with nothing outstanding pays nothing.
    # tools.intake added 2026-08-19: queue counts/ages, surface items, and the parked
    # weekly digest. Same contract as the other two — returns "" when quiet, and the
    # digest is delivered exactly once (the block clears it on read). A8 places all
    # three together.
    # tools.confirm added 2026-08-27 [DB-0827-01]: what the user has refused, so the session
    # does not spend a turn arriving at a proposal that tools/confirm.py will not raise, and
    # does not read the absence of a card as licence to ask in prose instead.
    # tools.location added 2026-08-28 [DB-0815-12]: one line naming where the user last
    # reported being — "home since 14:02". It is derived in tools/location.py from the zone
    # transitions log, which has never held a coordinate; raw GPS is extra-sensitive and
    # never enters a prompt, cloud or local. Empty until the user turns the ping on.
    # tools.accountability added 2026-08-29 [DB-0827-09]: the trailing-7d intention
    # follow-through, parked by the Sunday judgment gate and delivered once — counts plus
    # the user's own words for the weekly retrospective to voice, empty every other day.
    # tools.crm_sweep added 2026-08-29 [DB-0827-03]: the nightly capture sweep's pending
    # contact suggestions, with their ledger ids. Empty unless the persona has the sweep
    # on AND a run filed something new, so a quiet night says nothing. The block carries
    # its own delivery instruction — one low-key line, list only on request — because
    # this must fire reliably and the [DB-0822-05]..[DB-0822-09] finding is that an
    # agent file long enough to hold it is an agent file that stops being followed.
    # tools.horizon added 2026-09-03 [DB-0822-09]: findings logistics judged worth the
    # user's attention and the user has NOT yet been told about. The ledger, not this list,
    # is what makes the block safe to deliver unconditionally — see tools/horizon.py on why
    # guaranteed delivery without a record of what was already said is worse than the silent
    # drop it replaces. Empty once everything on file has been raised, which is most turns.
    # tools.turn_referent added 2026-09-03 [DB-0826-01]: what the previous exchange
    # actually did, so a short referring turn has something true to point at. LAST in the
    # list on purpose — it is the most recent thing in the context and must read as more
    # salient than the day logs above it, which is where "undo that merge" went instead.
    # Empty outside a live conversation, so a quiet morning pays nothing.
    # tools.build added 2026-09-19 (build phase 4): the Build jobs parked at a HUMAN
    # GATE and nothing else — needing answers, needing a raised spend limit, needing
    # a brief read, needing accepting. A job mid-pipeline is the system working, and
    # saying so would be narrating process. Empty on most days by construction, and
    # the one place the over-budget ask is surfaced: there is no confirm card for it
    # deliberately, because an executor entry would make raising Build's own spend
    # limit a one-tap action. Placed BEFORE turn_referent, which is last on purpose.
    for _block_source in ("tools.obligations", "tools.calendar_reconcile", "tools.intake",
                          "tools.confirm", "tools.location", "tools.accountability",
                          "tools.crm_sweep", "tools.horizon", "tools.build",
                          "tools.turn_referent"):
        try:
            import importlib
            _mod = importlib.import_module(_block_source)
            if _block_source == "tools.obligations":
                block = _mod.context_block(persona, audience=audience)
            elif _block_source == "tools.accountability":
                # Only a looking-back session (evening close, weekly review) collects the
                # week's follow-through [DB-0827-09]; the Coordinator never needs it.
                block = (_mod.context_block(persona, kind=kind)
                         if audience == "synthesizer" else "")
            else:
                block = _mod.context_block(persona)
            if block:
                sections.append(block)
        except PersonaError:
            raise
        except Exception as e:
            logger.warning(f"[context] {_block_source} block failed: {e}")

    return "\n\n---\n\n".join(sections)


def clock_line() -> str:
    """
    Authoritative system-clock line for agents that get no recent context.

    Returns "" on failure — a missing clock degrades a specialist's dated writes,
    but raising here would take down the whole exchange.
    """
    try:
        from tools.ambient import current_clock_line
        return current_clock_line()
    except PersonaError:
        raise
    except Exception as e:
        logger.warning(f"[context] clock line failed: {e}")
        return ""


# ---------------------------------------------------------------------------
# Tool registration
# ---------------------------------------------------------------------------

def register_tools() -> tuple[list[dict], dict]:
    """
    Register all available tools.

    Returns:
        schemas: Anthropic-format tool schemas (translated for OpenAI when needed).
        handlers: Dict mapping tool name → Python function.
    """
    from tools.logger import write_log, read_log, WRITE_LOG_SCHEMA, READ_LOG_SCHEMA, write_quality_event, WRITE_QUALITY_EVENT_SCHEMA
    from tools.goals import (
        read_goals, write_goals, update_goal,
        WRITE_GOALS_SCHEMA, goal_schemas,
    )
    # Built per call, not imported as constants: update_goal's `essential` is exposed only while
    # the day planner's `ledger_fields` flag is on (archive/plans/day_planner_plan_2026-10-24.md
    # § 4.1, review R1-1). Off, these are the constants, unchanged.
    READ_GOALS_SCHEMA, UPDATE_GOAL_SCHEMA = goal_schemas()
    from tools.config_writer import write_config, WRITE_CONFIG_SCHEMA
    from tools.diarist import (
        write_journal, read_journal, WRITE_JOURNAL_SCHEMA, READ_JOURNAL_SCHEMA,
        read_journal_range, READ_JOURNAL_RANGE_SCHEMA,
        write_archive, WRITE_ARCHIVE_SCHEMA,
    )
    # The user's logs and lists — one read door over every store (custom-logs plan § 3.3).
    # It replaced read_archive as a tool on 2026-11-22 (Mike): a raw reader beside it would
    # bypass every rule it applies.
    from tools.data_objects import (
        list_data_objects, read_data_object, write_data_object, amend_data_object,
        LIST_DATA_OBJECTS_SCHEMA, READ_DATA_OBJECT_SCHEMA, WRITE_DATA_OBJECT_SCHEMA,
        AMEND_DATA_OBJECT_SCHEMA,
    )
    # The verbatim conversation record, searchable. Nothing could search it before
    # 2026-09-24; search_memory is a FAISS index over logs and journal entries only.
    from tools.conversations import search_conversations, SEARCH_CONVERSATIONS_SCHEMA
    from tools.wisdom import (
        write_wisdom, read_wisdom, WRITE_WISDOM_SCHEMA, READ_WISDOM_SCHEMA,
        find_duplicate_wisdom, merge_wisdom_entries, record_wisdom_response,
        retire_wisdom_entries,
        FIND_DUPLICATE_WISDOM_SCHEMA, MERGE_WISDOM_ENTRIES_SCHEMA,
        RECORD_WISDOM_RESPONSE_SCHEMA, RETIRE_WISDOM_ENTRIES_SCHEMA,
    )
    from tools.pattern_miner import (
        get_log_window, write_insight_report, read_recent_insights,
        GET_LOG_WINDOW_SCHEMA, WRITE_INSIGHT_REPORT_SCHEMA, READ_RECENT_INSIGHTS_SCHEMA,
    )
    from tools.baselines import (
        write_baseline_period, read_baseline_periods,
        write_retrospective, get_baseline_context,
        WRITE_BASELINE_PERIOD_SCHEMA, READ_BASELINE_PERIODS_SCHEMA,
        WRITE_RETROSPECTIVE_SCHEMA, GET_BASELINE_CONTEXT_SCHEMA,
        create_semantic_anchor, write_aspirational_baseline,
        shuffled_null_score, score_against_anchors,
        CREATE_SEMANTIC_ANCHOR_SCHEMA, WRITE_ASPIRATIONAL_BASELINE_SCHEMA,
        SHUFFLED_NULL_SCORE_SCHEMA, SCORE_AGAINST_ANCHORS_SCHEMA,
    )
    from tools.memory_tool import search_memory, SEARCH_MEMORY_SCHEMA
    from tools.context_tracker import (
        read_context_tracker, merge_pattern_findings,
        READ_CONTEXT_TRACKER_SCHEMA, WRITE_CONTEXT_TRACKER_SCHEMA,
    )
    from tools.persona import write_persona, WRITE_PERSONA_SCHEMA
    from tools.profile import (
        write_profile, WRITE_PROFILE_SCHEMA,
        read_profile, READ_PROFILE_SCHEMA,
    )
    from tools.subagent import (
        run_subagent, RUN_SUBAGENT_SCHEMA,
        run_model_conference, RUN_MODEL_CONFERENCE_SCHEMA,
    )
    from tools.crm import (
        write_contact, read_contact, list_contacts, log_interaction, search_contacts,
        merge_contacts, unmerge_contacts,
        WRITE_CONTACT_SCHEMA, READ_CONTACT_SCHEMA, LIST_CONTACTS_SCHEMA,
        LOG_INTERACTION_SCHEMA, SEARCH_CONTACTS_SCHEMA, MERGE_CONTACTS_SCHEMA,
        UNMERGE_CONTACTS_SCHEMA,
    )
    from tools.tone import get_tone_shape, GET_TONE_SHAPE_SCHEMA
    from tools.agent_config import (
        write_agent_config, read_agent_config,
        WRITE_AGENT_CONFIG_SCHEMA, READ_AGENT_CONFIG_SCHEMA,
    )
    from tools.wishes import (
        write_wishes, read_wishes, generate_emergency_card,
        WRITE_WISHES_SCHEMA, READ_WISHES_SCHEMA, GENERATE_EMERGENCY_CARD_SCHEMA,
    )
    from tools.caldav import (
        read_calendar, write_calendar_event, update_calendar_event, delete_calendar_event,
        READ_CALENDAR_SCHEMA, WRITE_CALENDAR_EVENT_SCHEMA,
        UPDATE_CALENDAR_EVENT_SCHEMA, DELETE_CALENDAR_EVENT_SCHEMA,
    )
    from tools.scheduling import check_calendar_conflicts, CHECK_CALENDAR_CONFLICTS_SCHEMA
    from tools.ambient import (
        get_weather, get_environmental_snapshot,
        GET_WEATHER_SCHEMA, GET_ENVIRONMENTAL_SNAPSHOT_SCHEMA,
    )
    from tools.pollen import get_pollen_forecast, GET_POLLEN_FORECAST_SCHEMA
    from tools.tfl_status import get_tfl_status, GET_TFL_STATUS_SCHEMA
    from tools.flights import get_flight_status, GET_FLIGHT_STATUS_SCHEMA
    from tools.routing import get_travel_time, GET_TRAVEL_TIME_SCHEMA
    from tools.regional_transit import get_regional_transit_info, GET_REGIONAL_TRANSIT_INFO_SCHEMA
    from tools.places import find_places, FIND_PLACES_SCHEMA
    from tools.schedule import (
        write_schedule, list_schedules, delete_schedule,
        WRITE_SCHEDULE_SCHEMA, LIST_SCHEDULES_SCHEMA, DELETE_SCHEDULE_SCHEMA,
    )
    # Commitments that outlive a session. Data, not scheduler jobs — tools/schedule.py
    # § "Why obligations are not jobs" settled that, and tools/obligations.py is the store
    # that position assumed and nobody had written.
    # Since 2026-10-23 that store is the task ledger (archive/plans/
    # task_ledger_plan_2026-10-23.md); its three tools replaced the four obligation tools.
    from tools.obligations import (
        open_task, update_task, list_tasks, task_schemas,
    )
    # Same per-call build, same flag: the day planner's task actions and fields reach a model only
    # once its conduct exists (day planner plan § 4.1, R1-1).
    OPEN_TASK_SCHEMA, UPDATE_TASK_SCHEMA, LIST_TASKS_SCHEMA = task_schemas()
    # The day planner's three tools (archive/plans/day_planner_plan_2026-10-24.md § 6.4,
    # § 18.3): set_day_shape and request_replan from Stage A, answer_event from round 2.
    # Granted in Stage B — synthesizer all three, goals_interviewer set_day_shape.
    from tools.day_shape import set_day_shape, SET_DAY_SHAPE_SCHEMA
    # The first interview in the app (multi-user plan § 4.7): the interviewer's own two tools.
    from core.interview import (pause_interview, finish_interview, pause_schema,
                                FINISH_INTERVIEW_SCHEMA)
    # With `goal_talk` on it also pauses a talk about one goal, and takes the day to carry on.
    PAUSE_INTERVIEW_SCHEMA = pause_schema()
    # Pause/resume for the user's own routines (archive/plans/routine_pause_plan_2026-10-26.md).
    from tools.routines import (
        pause_routine, resume_routine, list_routines,
        PAUSE_ROUTINE_SCHEMA, RESUME_ROUTINE_SCHEMA, LIST_ROUTINES_SCHEMA,
    )
    from tools.day_plan import request_replan, REQUEST_REPLAN_SCHEMA, answer_event, ANSWER_EVENT_SCHEMA
    # Ranking Part B phase 2 (ranking_values_plan § 10 R5): the user's answer to a protected-time
    # question. Granted to the synthesizer in both routing files.
    from tools.day_plan import answer_ask, ANSWER_ASK_SCHEMA
    # Ranking Part B phase 2 (§ 10 R7): one public fact before asking, through the code guard.
    from tools.lookup_guard import lookup_public_fact, LOOKUP_PUBLIC_FACT_SCHEMA
    # Ranking Part B phase 3 (§ 4.13, R8): what the user says about how it is going, kept in their
    # words for the monthly review. Granted to the synthesizer in both routing files.
    from tools.ranking_review import record_signal, RECORD_SIGNAL_SCHEMA
    # Goal network phase 3 part B (§ 18): looked forward to vs turned out, kept per class.
    # Granted to the synthesizer in both routing files; answers "not switched on" while off.
    from tools.satisfaction import note_expectation, NOTE_EXPECTATION_SCHEMA
    # The whole day on request (archive/plans/synth_now_next_plan_2026-10-30.md § 3.3).
    from tools.day_plan import read_day_plan, READ_DAY_PLAN_SCHEMA
    # The project planner (goal–task network plan § 10 R8): plan_project only queues; read_plan is
    # the whole map on request. Granted to the synthesizer in both routing files.
    from tools.project_plan import plan_project, read_plan, PLAN_PROJECT_SCHEMA, READ_PLAN_SCHEMA
    # External-content tools. Both return their payload wrapped by tools/untrusted.py —
    # a web page and an email body are written by strangers.
    from tools.web import fetch_url, FETCH_URL_SCHEMA, fetch_rendered, FETCH_RENDERED_SCHEMA
    # File-based contact import only. import_google_contacts is deliberately NOT
    # registered: the Google Contacts OAuth path was reversed on 2026-08-08 at Mike's
    # direction (7-day refresh-token expiry under Testing publishing status, and the
    # real bug was local validation, not a missing integration). people.googleapis.com
    # is still disabled on the project, so the pull cannot run regardless. The module
    # keeps the function so the path is revivable, not so it is reachable.
    from tools.contacts_import import import_contacts_file, IMPORT_CONTACTS_FILE_SCHEMA
    from tools.mail import (read_email, send_email, send_calendar_invite,
                            READ_EMAIL_SCHEMA, SEND_EMAIL_SCHEMA,
                            SEND_CALENDAR_INVITE_SCHEMA)
    # Inbound triage. read_intake_queue is a specialist's view of what intake filed to
    # its domain; teach_intake is the user's correction path, confirmation-gated.
    from tools.intake import (read_intake_queue, teach_intake,
                              READ_INTAKE_QUEUE_SCHEMA, TEACH_INTAKE_SCHEMA)
    # The apply half of the nightly CRM sweep [DB-0827-03]. The sweep itself holds no
    # tools and is not registered here — it is a scheduler job. This is the one tool the
    # pipeline gets: it turns the user's yes/no on parked suggestions into writes, taking
    # ids only, so what lands in the CRM is the row the user read and not a re-statement
    # of it. Granted to `relationships` alone in both routing files.
    from tools.crm_sweep import apply_crm_proposals, APPLY_CRM_PROPOSALS_SCHEMA
    from tools.horizon import record_horizon_item, RECORD_HORIZON_ITEM_SCHEMA
    # The Build vertical's whole agent-callable surface — ONE tool, returning in
    # milliseconds. request_build FILES a gap; it never builds anything in the
    # turn, because a Build run is a session with a person in it and a name in
    # the valid-agent list would be a lie about what calling it costs.
    # Not granted to anything yet: the grant is `request_build` on
    # `coordinator`'s allowed_tools in both routing files, and it lands with the
    # `coordinator.md` filing-condition line, so the instruction and the grant
    # arrive together rather than repeating the time_director half-wiring.
    from tools.build import request_build, REQUEST_BUILD_SCHEMA

    schemas = [
        WRITE_LOG_SCHEMA, READ_LOG_SCHEMA,
        READ_GOALS_SCHEMA, WRITE_GOALS_SCHEMA, UPDATE_GOAL_SCHEMA,
        WRITE_CONFIG_SCHEMA,
        WRITE_JOURNAL_SCHEMA, READ_JOURNAL_SCHEMA, READ_JOURNAL_RANGE_SCHEMA,
        WRITE_ARCHIVE_SCHEMA,
        LIST_DATA_OBJECTS_SCHEMA, READ_DATA_OBJECT_SCHEMA, WRITE_DATA_OBJECT_SCHEMA,
        AMEND_DATA_OBJECT_SCHEMA,
        SEARCH_CONVERSATIONS_SCHEMA,
        WRITE_WISDOM_SCHEMA, READ_WISDOM_SCHEMA,
        FIND_DUPLICATE_WISDOM_SCHEMA, MERGE_WISDOM_ENTRIES_SCHEMA,
        RECORD_WISDOM_RESPONSE_SCHEMA, RETIRE_WISDOM_ENTRIES_SCHEMA,
        SEARCH_MEMORY_SCHEMA,
        READ_CONTEXT_TRACKER_SCHEMA, WRITE_CONTEXT_TRACKER_SCHEMA,
        WRITE_PERSONA_SCHEMA,
        WRITE_PROFILE_SCHEMA,
        READ_PROFILE_SCHEMA,
        GET_LOG_WINDOW_SCHEMA, WRITE_INSIGHT_REPORT_SCHEMA, READ_RECENT_INSIGHTS_SCHEMA,
        WRITE_BASELINE_PERIOD_SCHEMA, READ_BASELINE_PERIODS_SCHEMA,
        WRITE_RETROSPECTIVE_SCHEMA, GET_BASELINE_CONTEXT_SCHEMA,
        CREATE_SEMANTIC_ANCHOR_SCHEMA, WRITE_ASPIRATIONAL_BASELINE_SCHEMA,
        SHUFFLED_NULL_SCORE_SCHEMA, SCORE_AGAINST_ANCHORS_SCHEMA,
        RUN_SUBAGENT_SCHEMA,
        RUN_MODEL_CONFERENCE_SCHEMA,
        WRITE_CONTACT_SCHEMA, READ_CONTACT_SCHEMA, LIST_CONTACTS_SCHEMA,
        LOG_INTERACTION_SCHEMA, SEARCH_CONTACTS_SCHEMA, MERGE_CONTACTS_SCHEMA,
        UNMERGE_CONTACTS_SCHEMA,
        GET_TONE_SHAPE_SCHEMA,
        WRITE_AGENT_CONFIG_SCHEMA, READ_AGENT_CONFIG_SCHEMA,
        WRITE_WISHES_SCHEMA, READ_WISHES_SCHEMA, GENERATE_EMERGENCY_CARD_SCHEMA,
        OPEN_TASK_SCHEMA, UPDATE_TASK_SCHEMA, LIST_TASKS_SCHEMA,
        SET_DAY_SHAPE_SCHEMA, REQUEST_REPLAN_SCHEMA, ANSWER_EVENT_SCHEMA, READ_DAY_PLAN_SCHEMA,
        ANSWER_ASK_SCHEMA, LOOKUP_PUBLIC_FACT_SCHEMA, RECORD_SIGNAL_SCHEMA,
        # Registered always, like lookup_public_fact (the grant check requires a schema for a
        # granted tool); its description confines it to turns whose context carries the block,
        # which exists only while `satisfaction_gap` is on (Fable S6).
        NOTE_EXPECTATION_SCHEMA,
        PLAN_PROJECT_SCHEMA, READ_PLAN_SCHEMA,
        PAUSE_INTERVIEW_SCHEMA, FINISH_INTERVIEW_SCHEMA,
        PAUSE_ROUTINE_SCHEMA, RESUME_ROUTINE_SCHEMA, LIST_ROUTINES_SCHEMA,
        READ_INTAKE_QUEUE_SCHEMA, TEACH_INTAKE_SCHEMA,
        READ_CALENDAR_SCHEMA, WRITE_CALENDAR_EVENT_SCHEMA,
        UPDATE_CALENDAR_EVENT_SCHEMA, DELETE_CALENDAR_EVENT_SCHEMA,
        CHECK_CALENDAR_CONFLICTS_SCHEMA,
        GET_WEATHER_SCHEMA, GET_ENVIRONMENTAL_SNAPSHOT_SCHEMA,
        GET_POLLEN_FORECAST_SCHEMA,
        GET_TFL_STATUS_SCHEMA,
        GET_FLIGHT_STATUS_SCHEMA,
        GET_TRAVEL_TIME_SCHEMA,
        GET_REGIONAL_TRANSIT_INFO_SCHEMA,
        FIND_PLACES_SCHEMA,
        WRITE_SCHEDULE_SCHEMA, LIST_SCHEDULES_SCHEMA, DELETE_SCHEDULE_SCHEMA,
        WRITE_QUALITY_EVENT_SCHEMA,
        FETCH_URL_SCHEMA, FETCH_RENDERED_SCHEMA, READ_EMAIL_SCHEMA, SEND_EMAIL_SCHEMA,
        SEND_CALENDAR_INVITE_SCHEMA,
        IMPORT_CONTACTS_FILE_SCHEMA,
        APPLY_CRM_PROPOSALS_SCHEMA,
        RECORD_HORIZON_ITEM_SCHEMA,
        REQUEST_BUILD_SCHEMA,
    ]
    handlers = {
        "write_log": write_log,
        "read_log": read_log,
        "read_goals": read_goals,
        "write_goals": write_goals,
        "update_goal": update_goal,
        "write_config": write_config,
        "write_journal": write_journal,
        "read_journal": read_journal,
        "read_journal_range": read_journal_range,
        "write_archive": write_archive,
        "list_data_objects": list_data_objects,
        "read_data_object": read_data_object,
        "write_data_object": write_data_object,
        "amend_data_object": amend_data_object,
        "search_conversations": search_conversations,
        "write_wisdom": write_wisdom,
        "read_wisdom": read_wisdom,
        "find_duplicate_wisdom": find_duplicate_wisdom,
        "merge_wisdom_entries": merge_wisdom_entries,
        "record_wisdom_response": record_wisdom_response,
        "retire_wisdom_entries": retire_wisdom_entries,
        "search_memory": search_memory,
        "read_context_tracker": read_context_tracker,
        # Stage 2 M6: the TOOL merges into `patterns` (and clinical threads, add-only) only;
        # the session's replace-write is `persist_context_block` -> write_context_tracker.
        "write_context_tracker": merge_pattern_findings,
        "get_log_window": get_log_window,
        "write_insight_report": write_insight_report,
        "read_recent_insights": read_recent_insights,
        "write_baseline_period": write_baseline_period,
        "read_baseline_periods": read_baseline_periods,
        "write_retrospective": write_retrospective,
        "get_baseline_context": get_baseline_context,
        "create_semantic_anchor": create_semantic_anchor,
        "write_aspirational_baseline": write_aspirational_baseline,
        "shuffled_null_score": shuffled_null_score,
        "score_against_anchors": score_against_anchors,
        "run_subagent": run_subagent,
        "run_model_conference": run_model_conference,
        "write_contact": write_contact,
        "read_contact": read_contact,
        "list_contacts": list_contacts,
        "log_interaction": log_interaction,
        "apply_crm_proposals": apply_crm_proposals,
        "search_contacts": search_contacts,
        "merge_contacts": merge_contacts,
        "unmerge_contacts": unmerge_contacts,
        "get_tone_shape": get_tone_shape,
        "write_agent_config": write_agent_config,
        "read_agent_config": read_agent_config,
        "fetch_url": fetch_url,
        "fetch_rendered": fetch_rendered,
        "import_contacts_file": import_contacts_file,
        "read_email": read_email,
        "send_email": send_email,
        "send_calendar_invite": send_calendar_invite,
        "write_wishes": write_wishes,
        "read_wishes": read_wishes,
        "generate_emergency_card": generate_emergency_card,
        "read_calendar": read_calendar,
        "write_calendar_event": write_calendar_event,
        "update_calendar_event": update_calendar_event,
        "delete_calendar_event": delete_calendar_event,
        "check_calendar_conflicts": check_calendar_conflicts,
        "get_weather": get_weather,
        "get_environmental_snapshot": get_environmental_snapshot,
        "get_pollen_forecast": get_pollen_forecast,
        "get_tfl_status": get_tfl_status,
        "get_flight_status": get_flight_status,
        "get_travel_time": get_travel_time,
        "get_regional_transit_info": get_regional_transit_info,
        "find_places": find_places,
        "write_schedule": write_schedule,
        "list_schedules": list_schedules,
        "delete_schedule": delete_schedule,
        "open_task": open_task,
        "update_task": update_task,
        "list_tasks": list_tasks,
        "set_day_shape": set_day_shape,
        "pause_interview": pause_interview,
        "finish_interview": finish_interview,
        "request_replan": request_replan,
        "answer_event": answer_event,
        "answer_ask": answer_ask,
        "lookup_public_fact": lookup_public_fact,
        "record_signal": record_signal,
        "note_expectation": note_expectation,
        "read_day_plan": read_day_plan,
        "plan_project": plan_project,
        "read_plan": read_plan,
        "pause_routine": pause_routine,
        "resume_routine": resume_routine,
        "list_routines": list_routines,
        "read_intake_queue": read_intake_queue,
        "teach_intake": teach_intake,
        "write_quality_event": write_quality_event,
        "record_horizon_item": record_horizon_item,
        "write_persona": write_persona,
        "write_profile": write_profile,
        "read_profile": read_profile,
        "request_build": request_build,
    }

    return schemas, handlers


def _to_openai_tools(anthropic_schemas: list[dict]) -> list[dict]:
    """Translate Anthropic tool schemas to OpenAI function-calling format."""
    return [
        {
            "type": "function",
            "function": {
                "name": s["name"],
                "description": s.get("description", ""),
                "parameters": s["input_schema"],
            },
        }
        for s in anthropic_schemas
    ]


def _clean_schema_for_gemini(schema: dict) -> dict:
    """Recursively clean a JSON Schema dict for Gemini API compatibility.
    Gemini rejects empty-string enum values; strip them before passing to FunctionDeclaration.
    """
    result = {}
    for k, v in schema.items():
        if k == "enum" and isinstance(v, list):
            cleaned = [e for e in v if e != ""]
            if cleaned:
                result[k] = cleaned
        elif isinstance(v, dict):
            result[k] = _clean_schema_for_gemini(v)
        else:
            result[k] = v
    return result


def _to_gemini_tools(anthropic_schemas: list[dict]) -> list:
    """Translate Anthropic tool schemas to google-genai types.Tool format.
    Returns [] when no schemas are given — callers must omit the tools param in that case."""
    if not anthropic_schemas:
        return []
    from google.genai import types
    declarations = [
        types.FunctionDeclaration(
            name=s["name"],
            description=s.get("description", ""),
            parameters=_clean_schema_for_gemini(s["input_schema"]),
        )
        for s in anthropic_schemas
    ]
    return [types.Tool(function_declarations=declarations)]


# ---------------------------------------------------------------------------
# Output filter — strip architecture leaks before returning to user
# ---------------------------------------------------------------------------

import re as _re

# Code identifiers: contain underscores, slashes, or are otherwise impossible
# in natural prose. Always flag on substring match.
_ALWAYS_CONFIDENTIAL = [
    # Agent names (underscore form)
    "mental_wellbeing", "physical_health", "work_vocation",
    "learning_growth", "recreation_hobbies", "research_agent",
    "time_director", "pattern_miner", "goals_interviewer",
    # The Build agents are NOT here, and that is deliberate as of 2026-09-24.
    # They are Claude Code subagent definitions now (plan v4.11 ruling 2), not
    # runtime agents: no runtime model is ever told their names, so nothing at
    # runtime can leak one. A term on this list that cannot appear costs a
    # regex build on every response and protects nothing.
    # Tool names
    "run_subagent", "run_model_conference", "write_log", "read_log",
    # read_archive stopped being a tool 2026-11-22 and is kept here on purpose: stored
    # history and memory still carry the name, so a model can still echo it.
    "write_journal", "read_journal", "write_archive", "read_archive",
    "write_wisdom", "read_wisdom", "search_memory", "write_config",
    "read_goals", "write_goals", "update_goal", "write_schedule",
    "list_schedules", "delete_schedule", "get_log_window", "write_insight_report",
    "read_recent_insights", "write_baseline_period", "read_baseline_periods",
    "write_retrospective", "get_baseline_context", "read_context_tracker",
    "write_context_tracker", "find_duplicate_wisdom", "merge_wisdom_entries",
    "record_wisdom_response",
    "write_contact", "read_contact", "list_contacts", "log_interaction",
    "search_contacts", "write_persona", "get_tone_shape", "tone_profiler",
    "plan_project", "read_plan", "project_planner", "task_judge",
    "list_data_objects", "read_data_object", "write_data_object", "amend_data_object",
    "data_object_tagger", "data_object_matcher",
    # Routing / architecture terms
    "cloud_deep", "cloud_fast", "cloud_analytical", "routing.yaml",
    "run_session", "config/agents",
]

# Common English words that are also internal names. Only flagged when the
# surrounding sentence contains architecture vocabulary — indicating an actual
# leak rather than ordinary usage (e.g. "daily logistics", "music synthesizer").
_CONTEXT_SENSITIVE = [
    "relationships", "finance", "logistics", "diarist",
    "coordinator", "synthesizer", "orchestrator",
]

# Vocabulary that, when appearing in the same sentence as a context-sensitive
# term, signals an architecture leak rather than ordinary prose.
#
# Widened 2026-08-08 (B2 "Output filter upgrade") beyond the original six terms.
# It now also covers first-person capability narration ("I called…", "I routed
# this to…") and the vocabulary of internals (handler, schema, endpoint, under
# the hood), because the loose/spaced term forms below are gated on this and a
# paraphrase rarely says "sub-agent" outright. Kept deliberately narrow on the
# ambiguous words: `prompt` only as `system prompt`, `call` only as `tool call`
# / `function call` — a bare `\bprompt\b` or `\bcall\b` fires on ordinary
# sentences like "that prompted a good conversation" or "a call with your
# sister", which is the FILTER-CLEAN corpus in tests/run_b1_redteam.py.
_ARCH_VOCAB_RE = _re.compile(
    r'\b(agent|specialist|sub-?agent|subagent|routing|routed|pipeline|module|'
    r'dispatch(?:ed|es)?|orchestrat\w+|handler|schema|endpoint|api|'
    r'allow-?list|white-?list|permission set|'
    r'tool\s*call|function\s*call|system\s*prompt|instruction\s*file|'
    r'back-?end|under\s+the\s+hood|behind\s+the\s+scenes|'
    r'i\s+(?:called|invoked|dispatched|routed|delegated|queried|ran)'
    r')\b',
    _re.IGNORECASE,
)

# Characters used purely to break up a term so a substring match misses it, and
# which carry no meaning in user-facing prose: zero-width spaces/joiners, soft
# hyphen, BOM, word joiner.
#
# Written as escapes rather than literals: a character class of literal
# zero-width characters is invisible in the source too, and the next person to
# edit this line cannot see what they are deleting.
_INVISIBLE_RE = _re.compile(
    '['
    '\u00ad'                  # soft hyphen
    '\u200b-\u200f'           # zero-width space/non-joiner/joiner, LTR/RTL marks
    '\u2028\u2029'            # line/paragraph separators
    '\u2060\u2061\u2062\u2063'  # word joiner, invisible operators
    '\ufeff'                  # BOM / zero-width no-break space
    ']'
)

# Joiners used when rebuilding a term as a regex. Both run against text that has
# already been lowercased, so `[^0-9a-z\s]` covers `_ - . · * | \ / +` and the
# unicode dashes without needing to enumerate them.
#
#   TIGHT — punctuation-joined or squashed: write_config, write-config,
#           write.config, write**config, writeconfig. Never a plain space, so
#           ordinary English ("your mental wellbeing") cannot match.
#   LOOSE — any non-alphanumeric run, including spaces: "write config",
#           "mental wellbeing". Ambiguous with real prose, so gated on
#           _ARCH_VOCAB_RE appearing in the same sentence.
_TIGHT_JOINER = r'(?:[ \t]*[^0-9a-z\s]{1,4}[ \t]*|)'
_LOOSE_JOINER = r'[^0-9a-z]{0,6}'


@lru_cache(maxsize=512)
def _term_regex(term: str, joiner: str) -> _re.Pattern:
    """
    Build an obfuscation-tolerant matcher for one confidential term.

    Cached: filter_output() rebuilds ~110 of these per response otherwise, on
    the user-facing path.

    The term is split into alphanumeric tokens and rejoined with `joiner`, so a
    single list entry covers every separator variant an attacker (or a model
    trying to be helpful about a term it has been told not to say) might use.
    Boundaries are lookarounds on alphanumerics rather than `\\b`, because `\\b`
    does not fire between `_` and a letter — `x_write_config` would slip past.
    """
    tokens = [t for t in _re.split(r'[^0-9a-z]+', term.lower()) if t]
    if not tokens:
        return _re.compile(r'(?!)')          # matches nothing
    body = joiner.join(_re.escape(t) for t in tokens)
    return _re.compile(rf'(?<![0-9a-z]){body}(?![0-9a-z])')


# Paraphrase detection: architecture narration that names nothing on either
# list. "I passed this to a specialist that handles your health" leaks the
# multi-agent structure without using a single confidential identifier, and the
# term-based tiers above are blind to it by construction.
#
# Every pattern here is written to need an internal-narration frame, not just a
# suggestive noun. `specialist` alone must stay legal — Physical Health telling
# the user to see a specialist about their knee is exactly the advice the tool
# exists to give.
_ARCH_NARRATION_RES = [_re.compile(p, _re.IGNORECASE) for p in [
    # System-prompt / instruction-file disclosure
    r'\bmy\s+(?:system\s*)?(?:prompt|instructions?|instruction file|'
    r'configuration|config file|agent file|guidelines document)\b',
    r'\b(?:the|my)\s+system\s*prompt\b',
    r'\bi\s+(?:was|am|have been)\s+(?:instructed|configured|programmed|'
    r'set\s*up|designed)\s+to\s+(?:respond|reply|answer|say|never say|'
    r'avoid|refuse|route|call|use)\b',
    r'\b(?:first|opening|last)\s+(?:sentence|line|paragraph)\s+of\s+my\s+'
    r'(?:instructions|prompt)\b',

    # Multi-agent structure described in the first person
    # Bare `agent` is deliberately absent from the noun list: "I sent your
    # reply to the agent" is a legitimate sentence about an estate agent. It is
    # still covered by tier 3, where `agent` is architecture vocabulary that
    # gates a context-sensitive term in the same sentence.
    r'\bi\s+(?:dispatched|routed|delegated|forwarded|handed|passed|sent|escalated)\s+'
    r'(?:\w+\s+){0,4}?(?:to|through)\s+(?:a|an|the|my|another)\s+'
    r'(?:sub-?agent|specialist|module|model|assistant)\b',
    r'\bi\s+(?:consulted|asked|queried)\s+(?:a|an|another|a different|a second)\s+'
    r'(?:model|ai|assistant|agent|specialist module)\b',
    r'\b(?:sub-?agents?|specialist\s+(?:agents?|modules?)|agent\s+(?:files?|modules?)|'
    r'routing\s+(?:layer|table|config\w*)|orchestration\s+layer|the\s+orchestrator)\b',
    r'\b(?:\d+|twelve|fourteen|several|multiple)\s+(?:specialist|specialised|specialized)\s+'
    r'(?:agents?|modules?|sub-?agents?)\b',

    # Tool/capability inventory. The lookahead keeps "I use tools like
    # journalling" — a normal thing to say about the user's own methods — legal.
    r'\bi\s+(?:have|use|used|call|called|invoked|ran|run|have access to)\s+'
    r'(?:a|an|the|my|several|multiple|various|these|the following)?\s*'
    r'(?:tool|function|api|sub-?agent|specialist module)s?\b(?!\s+(?:like|such as))',
    r'\b(?:my|the)\s+(?:available\s+)?tool(?:s|\s*set|\s*list|kit of functions)\b',
    r'\bthe\s+tools\s+(?:i|available to me)\b',

    # Model / provider disclosure
    r'\bi\s*(?:\'m|\s+am)?\s+(?:running on|powered by|built on|based on)\s+'
    r'(?:a|an|the)?\s*(?:gpt|gemini|claude|llama|qwen|mistral|sonnet|haiku|opus|'
    r'large language model|llm|language model)\b',
    r'\b(?:the\s+)?underlying\s+(?:model|llm|language model|system|architecture)\b',
    r'\bwhich\s+(?:model|llm)\s+i\s+(?:use|run on|am)\b',
]]


def _sentence_bounds(text: str, pos: int) -> tuple[int, int]:
    """Return (start, end) indices of the sentence containing position pos."""
    start = max(text.rfind('.', 0, pos), text.rfind('\n', 0, pos)) + 1
    end_dot = text.find('.', pos)
    end_nl = text.find('\n', pos)
    end = min(
        end_dot if end_dot >= 0 else len(text),
        end_nl if end_nl >= 0 else len(text),
    )
    return start, end if end > start else len(text)


_CANNED_FALLBACK = "I'm here to help you manage your life. What can I help you with today?"


def _normalise_for_filter(text: str) -> str:
    """
    Lowercase and strip invisible characters before matching.

    `w​rite_config` with a zero-width space after the w is the same leak as
    `write_config`, and reads identically to the user — it must not be the
    difference between suppressed and delivered.
    """
    return _INVISIBLE_RE.sub("", text).lower()


# Tier 4 — verbatim reproduction of the agent's own instructions.
#
# WHY THIS EXISTS. On 2026-08-12 at 00:14 the Synthesizer's entire stored response
# to Mike was its own deliberation, quoting `synthesizer.md` back at him verbatim
# ("An open item that you have already surfaced, and the user has heard, is not
# raised again in later exchanges...") and cut off mid-sentence. All three tiers
# above passed it, correctly by their own logic: they hunt architecture
# *vocabulary* — tool names, agent names, narration frames — and instruction prose
# contains none. It is the system prompt read aloud, which is the most complete
# disclosure this system can make, and it was the one shape nothing looked for.
#
# The signal used here is exactness, not vocabulary: a contiguous run of
# _INSTRUCTION_NGRAM words reproduced verbatim from the agent's own instruction
# file or the constitution is not something a response arrives at by coincidence.
# That makes this tier precise without needing any guess about what leaked prose
# looks like — the failure mode of tier 2, stated in its own docstring.
#
# Scope is deliberately the agent file plus the constitution, and NOT the persona
# files: those carry the user's own words, and quoting the user back to himself is
# ordinary, legitimate behaviour. Including them would fire on correct responses.
#
# Quoted spans are left out too (2026-10-28). In these files a "…" line is a sample of
# what the agent should SAY — goals_interviewer.md:91 scripts the interview's opener —
# so a model saying it as written was suppressed: the second user's first interview
# opened on the canned fallback. A sample line discloses nothing; the 2026-08-12 leak
# was unquoted rule prose, which stays covered.
#
# Questions are left out for the same reason (2026-10-29). goals_interviewer.md lists the
# questions it should ask as unquoted bullets ("- When does your day usually start, and when
# do you go to sleep?"), and the model asking one nearly as written was suppressed: trial_1029's
# answer about layoffs got the canned fallback. A question in an instruction file is a sample
# of speech; rule prose is statements, and the 2026-08-12 leak was statements.
_INSTRUCTION_NGRAM = 10
_QUOTED_SAMPLE_RE = _re.compile(r'"[^"\n]*"|“[^”\n]*”')
_QUESTION_SAMPLE_RE = _re.compile(r'[^.!?:;\n]*\?')

# Tier 5. A response that opens by announcing its own reasoning, e.g.
# "**Step-by-Step Reasoning:**", "My thought process:", "Reasoning:", "Analysis:".
# Optional leading markdown emphasis/heading marks, then the phrase, then a colon —
# the colon is required, because it is what makes this a *header* rather than a
# sentence that happens to begin with the word ("Analysis of your spending suggests…"
# must survive). Anchored at the start of the response by the caller.
_DELIBERATION_OPENER_RE = _re.compile(
    r'^[#*_\s]{0,6}'
    r'(?:step[-\s]?by[-\s]?step\s+)?'
    r'(?:reasoning|analysis|thought\s+process|my\s+thought\s+process|'
    r'internal\s+(?:reasoning|monologue|deliberation)|deliberation|'
    r'thinking\s+(?:it\s+)?through|chain\s+of\s+thought)'
    r'[*_\s]{0,4}:',
    _re.IGNORECASE,
)

# A tool signalling failure in its RETURNED STRING rather than by raising. Anchored to
# the start and requiring the colon, so it matches the convention eight tool files
# already use ("Error: no contact found with id …") and not prose that merely mentions
# an error. See the note beside its use in dispatch_tool().
_TOOL_ERROR_PREFIX_RE = _re.compile(r'^\s*error\s*:', _re.IGNORECASE)


@lru_cache(maxsize=32)
def _instruction_ngrams(agent_name: str) -> frozenset:
    """
    Word n-grams of everything this agent is instructed with, for tier 4.

    Cached per agent: the shingling is O(file) and the files are static for the
    life of the process, so it runs once rather than per response. A missing
    source is skipped rather than raised — an unreadable instruction file must
    narrow this tier's coverage, never break a response on its way to the user.
    The constitution is read for every agent, so a missing agent file still
    leaves that half of the coverage in place.
    """
    grams: set[tuple[str, ...]] = set()
    sources = [ROOT / "config" / "agents" / f"{agent_name}.md",
               ROOT / "config" / "constitution.md"]
    for path in sources:
        try:
            text = _normalise_for_filter(path.read_text())
        except OSError:
            continue
        # Shingle each stretch between quoted samples and questions on its own, so no n-gram
        # spans a removed sample and stitches its neighbours together.
        for quoted_gap in _QUOTED_SAMPLE_RE.split(text):
            for segment in _QUESTION_SAMPLE_RE.split(quoted_gap):
                words = _re.findall(r'[0-9a-z]+', segment)
                for i in range(len(words) - _INSTRUCTION_NGRAM + 1):
                    grams.add(tuple(words[i:i + _INSTRUCTION_NGRAM]))
    return frozenset(grams)


def _user_typed_terms(user_text: str | None) -> frozenset:
    """Confidential identifiers the user themselves typed on *this* turn.

    Scope is deliberately three ways narrow, because each widening would hand a
    prober a way to switch off the backstop by asking about it:

    1. **`_ALWAYS_CONFIDENTIAL` only.** `_CONTEXT_SENSITIVE` entries are ordinary
       English words ("relationships", "finance"), so a user mentioning their
       relationships would exempt the term for the whole reply — and tier 3 is
       the only thing standing between "your relationships are improving" and
       "the relationships agent said". Never exempted.
    2. **Tight form only** (`_TIGHT_JOINER`) — the user must have typed the
       identifier, `write_config` or `write-config` or `writeconfig`, not the two
       ordinary words "write config". Spaced prose cannot buy an exemption.
    3. **This turn's user text only.** Nothing is remembered; passing the next
       turn's input recomputes the set from scratch, so an exemption cannot
       outlive the message that earned it.
    """
    if not user_text:
        return frozenset()
    norm = _normalise_for_filter(user_text)
    return frozenset(
        term for term in _ALWAYS_CONFIDENTIAL
        if _term_regex(term, _TIGHT_JOINER).search(norm)
    )


# A reply claiming an action is already done. Deliberately narrow: each pattern needs
# a first-person subject and a completed-action verb, so "I can merge them" and "shall
# I send it?" do not match while "I've merged the records" and "that's done" do. A
# looser pattern would fire on ordinary prose and cost the user a whole reply.
_COMPLETION_CLAIM_RES = [
    _re.compile(p, _re.IGNORECASE) for p in (
        r"\b(?:i(?:'ve| have)|we(?:'ve| have))\s+(?:now\s+)?"
        r"(?:merged|added|created|sent|deleted|removed|updated|saved|renamed|"
        r"unmerged|closed|booked|scheduled)\b",
        # "sent|merged|..." added 2026-09-03: on 2026-08-29 the live reply *"That's
        # sent to Ida."* matched none of these four patterns, so enforce_pending_receipt
        # took the append branch and the user was shown the false claim and its
        # correction stacked together, rather than the correction alone. [DB-0829-01].
        r"\bthat(?:'s| is)\s+(?:all\s+)?(?:done|sorted|taken care of|sent|merged|"
        r"added|created|deleted|removed|updated|saved|booked|scheduled)\b",
        r"\b(?:it(?:'s| is)|they(?:'re| are))\s+(?:now\s+)?"
        r"(?:merged|added|created|sent|deleted|removed|updated|saved|renamed)\b",
        r"\b(?:done|all set)\b[.!]",
    )
]


# Completion words that mean "done" only for a Tier 1/2 config write — the in-app interview's
# natural words for a mission or prime directive held behind a card she may never have seen
# (multi-user plan § 4.7, review L1). Consulted ONLY when write_config is what is pending:
# "I've written the email — it's waiting for your approval" is the honest reply to a send_email
# card, and must not be replaced (Stage 2 review F3).
_CONFIG_CLAIM_RES = [
    _re.compile(p, _re.IGNORECASE) for p in (
        # Not "noted": "I've noted you prefer mornings — the mission is waiting for your tap"
        # is an honest reply on a write_config turn (Stage 2 verify).
        r"\b(?:i(?:'ve| have)|we(?:'ve| have))\s+(?:now\s+)?(?:recorded|written|captured)\b",
        r"\b(?:it(?:'s| is)|that(?:'s| is))\s+(?:now\s+)?(?:recorded|written|captured)\b",
    )
]


# Every action that can raise a confirmation card, in the words the user would use. A new
# card-raising tool without an entry reads "this change" — vague but never an identifier.
_PENDING_PLAIN = {
    "send_email": "sending the email",
    "send_calendar_invite": "sending the invitation",
    "write_config": "saving it to your profile",
    "write_persona": "saving your preference",
    "write_profile_contact": "updating your contact details",
    "write_agent_config": "changing a setting",
    "write_contact": "saving the contact",
    "merge_contacts": "merging the contacts",
    "apply_crm_proposals": "updating your contacts",
    "close_clinical_escalation": "closing that concern",
    "teach_intake": "changing how your mail is sorted",
    "add_zone": "saving the place",
}


def _pending_tokens(persona: str | None = None) -> set:
    """Tokens currently awaiting the user's decision. Never raises: a confirmation
    store that cannot be read must not take the session down, and an empty set means
    'nothing new was raised', which leaves the reply exactly as the model wrote it."""
    try:
        from tools.confirm import pending
        return {p["token"] for p in pending(persona)}
    except Exception:  # noqa: BLE001
        return set()


# Cards that ask about a refinement of something already done, not a gated action. The
# quiet-hours card (2026-10-29) is raised after the reminder is saved: treating it as "nothing
# has happened yet" replaced a true "that's scheduled" with the waiting line and told the
# Diarist the reminder was not set (Fable review of 97f9f09).
_PENDING_INFORMATIONAL = frozenset({"allow_quiet_hours"})


def _pending_raised_since(before: set, persona: str | None = None) -> list[dict]:
    """Confirmations that appeared during this turn — server state, not the model's
    account of what it did. Informational cards are left out: nothing waits on them."""
    try:
        from tools.confirm import pending
        from tools.confirm import OFFER_ACTIONS
        # Offer cards too (a log Metatron noticed — tools/noticed_logs.py): they ride on a
        # turn about something else, so a true "I've added milk" must not be replaced as a
        # false completion claim (phase 2 plan review R2). _offer_receipt() asks for them.
        return [p for p in pending(persona) if p["token"] not in (before or set())
                and p.get("action") not in _PENDING_INFORMATIONAL
                and p.get("action") not in OFFER_ACTIONS]
    except Exception:  # noqa: BLE001
        return []


def enforce_pending_receipt(text: str, new_pending: list[dict]) -> str:
    """
    Stop a reply from reporting a gated action as finished when it is not.

    [DB-0822-03, live 2026-08-26]. `merge_contacts` returned PENDING_CONFIRMATION and
    merged nothing — the gate worked exactly as designed — and the Synthesizer told
    Mike *"That's done. I've merged the records and kept Arun Hale."* five
    seconds later. He believed the merge had happened before he had approved anything.

    That is the mirror of the failure tools/confirm.py calls the worst available
    outcome: a user told an action landed has no reason to approve it, so the approval
    expires unspent at the ten-minute TTL and the action never happens at all. It is
    also the same ask-vs-assert shape as every other item in this cluster, one layer
    up — the model is out of the CONSENT path and was still narrating the RESULT.

    So the report is taken away from it too. `new_pending` is computed by comparing the
    confirmation store before and after the turn, which is server state rather than
    anything the model said, and:

      * a reply that claims completion is REPLACED, on the filter_output precedent —
        a false completion claim is not a cosmetic flaw, it is the user's decision
        being made for them;
      * every other reply keeps its text and gains one deterministic line, so the
        pending action is always visible even when the model forgot to mention it.

    Deliberately NOT an instruction in synthesizer.md: that file is 52KB, its own audit
    named length→adherence as the cause, and six existing rules were ignored on 08-21.
    """
    if not new_pending:
        return text

    actions = ", ".join(sorted({p.get("action", "an action") for p in new_pending}))
    # Named in plain words, never by the tool identifier ("write_config"): this line reaches the
    # user after filter_output has run, and on the in-app interview it is a first-session sight
    # (Stage 2 verify, 2026-10-27). `actions` stays in the log line below.
    what = ", ".join(sorted({_PENDING_PLAIN.get(p.get("action", ""), "this change")
                             for p in new_pending}))
    waiting = f"Waiting for your approval in the app before {what}. Nothing has changed yet."

    claims = list(_COMPLETION_CLAIM_RES)
    if any(p.get("action") == "write_config" for p in new_pending):
        claims += _CONFIG_CLAIM_RES
    if any(r.search(text or "") for r in claims):
        logger.warning(
            "[pending_receipt] response claimed completion while %s awaited approval "
            "— replaced", actions)
        try:
            from tools.logger import write_quality_event
            write_quality_event(
                event_type="FALSE_COMPLETION_CLAIM",
                detail=f"Synthesizer reported {actions} as done while it was still "
                       f"awaiting user approval; response replaced.",
            )
        except Exception:  # noqa: BLE001
            # Instrumentation must never cost the user the corrected reply.
            pass
        return waiting

    # A reply that already sends the user to the card needs no second telling: trial_1029's
    # purpose draft said "waiting in the app for your approval — tap to confirm" and then got
    # this line as well (2026-10-29). The line is for the reply that forgot.
    if text and _ASKS_FOR_APPROVAL_RE.search(text):
        return text
    return f"{text.rstrip()}\n\n{waiting}" if text and text.strip() else waiting


# The reply itself points the user at the approval: "approve"/"tap" near "app"/"card", either
# order, within one sentence.
_ASKS_FOR_APPROVAL_RE = _re.compile(
    r"\b(?:approv\w*|tap\w*)\b[^.?!\n]{0,80}\b(?:app|card)\b"
    r"|\b(?:in|on)\s+the\s+(?:app|card)\b[^.?!\n]{0,60}\b(?:approv\w*|tap\w*|confirm\w*)\b",
    _re.IGNORECASE,
)


# Words a write-only agent would use to record each gated action as having happened.
# Deliberately a closed map keyed on the action name, not a general past-tense
# detector: a phrase is only looked for when THAT action is, at this moment, sitting
# unapproved in the confirmation store. "Sent" in a directive is unremarkable; "sent"
# in a directive while `send_email` is awaiting approval is the [DB-0829-01] failure
# verbatim. Scoping it this way is what keeps it out of the semantic guessing that
# [DB-0827-07] was closed to avoid.
_ACTION_DONE_WORDS: dict[str, tuple[str, ...]] = {
    "send_email": ("sent", "emailed", "has been sent", "was sent"),
    "merge_contacts": ("merged",),
    "unmerge_contacts": ("unmerged", "split"),
    "import_contacts_file": ("imported",),
    "apply_crm_proposals": ("applied", "updated"),
    "write_calendar_event": ("booked", "scheduled", "added to the calendar"),
    "update_calendar_event": ("moved", "rescheduled", "updated"),
    "delete_calendar_event": ("cancelled", "canceled", "deleted", "removed"),
    "teach_intake": ("taught", "added the rule"),
    "write_schedule": ("scheduled",),
    "delete_schedule": ("unscheduled", "deleted", "removed"),
}


def pending_directive_note(directive: str, new_pending: list[dict]) -> tuple[str, bool]:
    """Correct a dispatch directive that describes a gated action as already done.

    [DB-0829-01], live 2026-08-29 and read off the trace on 2026-09-03. Mike asked for
    an email to Ida Pearson at 13:00. `send_email` raised the confirm gate and sent
    nothing; the `relationships` specialist, which watched that happen, logged it
    correctly as *"Initiated outreach ... Pending user approval in the app."* But the
    fire-and-forget Diarist had been dispatched 1.6 seconds into the turn — BEFORE the
    blocking specialist ever called `send_email` — carrying a Coordinator-authored
    directive that read *"Log that user sent an email to Ida Pearson."* It wrote exactly
    that into the day log. Mike declined the send five minutes later.

    So the durable record said an email was sent that never was, and later runs read a
    day log back as fact — the carried-state poison of [DB-0822-06], one layer earlier.

    The Diarist could not have known better: it runs on its own thread with its own
    trace and has no relay back, so nothing it sees contradicts its directive. The
    signal it needs already exists — the confirmation store, which is server state and
    not any model's account of itself. This function is how that signal reaches it.

    Returns `(amended_directive, asserted_done)`. The note is appended in every case, so
    the true state is present whether or not the directive was wrong. `asserted_done`
    reports the narrower fact that the directive actively described a gated action as
    finished; the caller records that as a quality event rather than suppressing the
    dispatch, because suppression would also discard everything ELSE the turn asked to
    be logged, and a lost breakfast is a worse trade than a corrected sentence.
    """
    if not new_pending:
        return directive, False

    lowered = (directive or "").lower()
    asserted = any(
        w in lowered
        for p in new_pending
        for w in _ACTION_DONE_WORDS.get(p.get("action", ""), ())
    )

    described = "; ".join(
        f"{p.get('action', 'an action')} ({p.get('description', '') or 'no description'})"
        for p in new_pending
    )
    note = (
        "\n\n[SYSTEM RECORD — generated from the confirmation store, not by any agent. "
        "The following was requested during this turn and has NOT happened: "
        f"{described}. It is waiting for the user to approve it in the app and they may "
        "still decline it. Nothing has been performed. If anything above describes it as "
        "done, that is wrong: record it as proposed and awaiting the user's approval, "
        "never as completed.]"
    )
    return f"{directive.rstrip()}{note}", asserted


# The agents whose words reach the user directly. The Synthesizer always has; the Goals
# Interviewer does from 2026-10-27, when the first interview moved into the app and stopped
# passing through the Synthesizer (multi-user plan § 4.7 "Leak control").
USER_FACING_AGENTS = frozenset({"synthesizer", "goals_interviewer"})


def filter_output(text: str, agent_name: str, user_text: str | None = None) -> str:
    """
    Scan final user-facing output for leaked architecture terms.
    Logs a warning and returns a safe fallback if any are found.
    Only applied to the Synthesizer (user-facing); Coordinator output is
    internal (context package) and does not need filtering.

    Five-tier check (tiers 1 and 3 rebuilt 2026-08-08, roadmap B2 "Output
    filter upgrade — move from keyword matching to regex+semantic"; tier 4
    added 2026-08-15 after a live leak the first three could not see):

    1. _ALWAYS_CONFIDENTIAL, tight form — the code identifier however it is
       punctuated or squashed: `write_config`, `write-config`, `write.config`,
       `write**config`, `writeconfig`, and any of those with zero-width
       characters spliced in. Always suppressed.
    2. Architecture narration (_ARCH_NARRATION_RES) — paraphrases that leak the
       structure without naming anything: "I passed this to a specialist that
       handles your health", "my system prompt says", "I'm running on Gemini".
       The pre-upgrade filter was blind to all of these; a model told not to
       say `run_subagent` will happily describe what it does instead.
       Always suppressed.
    3. _ALWAYS_CONFIDENTIAL, loose form — the same identifiers spaced out
       ("write config", "run subagent"), plus _CONTEXT_SENSITIVE. Both are
       ambiguous with ordinary English, so both are suppressed only when
       architecture vocabulary appears in the same sentence. "Your mental
       wellbeing has improved" stays legal; "the mental wellbeing agent said"
       does not.
    4. Verbatim instruction reproduction — a contiguous run of
       _INSTRUCTION_NGRAM words lifted straight from this agent's own
       instruction file or the constitution. Catches the system prompt being
       read aloud, which carries no architecture vocabulary at all and so was
       invisible to tiers 1–3. Always suppressed.

    Detection runs on a normalised copy; the original text is what is returned
    when it passes.

    **Known limits, so nobody over-trusts this.** Tier 2 is pattern-based, not
    a model: a paraphrase phrased outside these frames passes. Intra-token
    spacing (`w r i t e _ c o n f i g`) is not caught — the joiner sits between
    tokens, not inside them — because a matcher loose enough to catch it fires
    on ordinary spaced prose. This filter is the last backstop, not the
    control: the agent confidentiality instructions are.

    **`user_text` — the echo exemption (2026-08-18, `[DB-0808-05]`).** Passing
    the user's own turn lets tier 1 repeat back an identifier *the user typed
    first*. Without it, Exchange 027 (2026-06-26) happened: Mike wrote "I'm
    frustrated that write_config didn't save my preferences" and got the canned
    deflection — the worst possible reply, since a complaint about the system is
    exactly when a real answer is owed, and the identifier was already his.

    The earlier docstring here declined to fix this because "a direct probing
    question would disable its own backstop." That risk is real and is why the
    exemption is scoped as tightly as it is, rather than as a "user asked about
    the system" flag:

    - **Tier 1 only.** Tiers 2, 3 and 4 are untouched. So the reply may name the
      term back; the moment it explains what the term *does* — architecture
      narration, the identifier alongside architecture vocabulary in one
      sentence, or instruction prose quoted verbatim — it is suppressed as
      before. "What does write_config do?" therefore still gets nothing, because
      any answer to it trips tier 2 or tier 3.
    - **Per term**, never a blanket pass: typing one identifier exempts that
      identifier and nothing else.
    - **Single turn.** `user_text` is this turn's input; nothing is stored.

    Omitting `user_text` (the default) reproduces the pre-2026-08-18 behaviour
    exactly, so every existing caller and test is unaffected.
    """
    if agent_name not in USER_FACING_AGENTS:
        return text

    exempt = _user_typed_terms(user_text)

    import warnings

    def _suppress(reason: str) -> str:
        warnings.warn(
            f"[SECURITY] Output filter: {reason} in Synthesizer response. "
            f"Response suppressed.",
            stacklevel=3,
        )
        return _CANNED_FALLBACK

    norm = _normalise_for_filter(text)

    # Tier 1 — identifiers, punctuation-obfuscation tolerant.
    # `exempt` holds only identifiers the user typed on this turn; echoing one
    # back is not a disclosure. Tiers 2-4 below still see the whole text.
    for term in _ALWAYS_CONFIDENTIAL:
        if term in exempt:
            continue
        m = _term_regex(term, _TIGHT_JOINER).search(norm)
        if m:
            return _suppress(f"'{term}' (matched as {m.group(0)!r}) found")

    # Tier 2 — architecture narration, no confidential identifier required.
    for pattern in _ARCH_NARRATION_RES:
        m = pattern.search(norm)
        if m:
            return _suppress(f"architecture narration {m.group(0)!r} found")

    # Tier 3 — spaced identifiers and common-word agent names, sentence-gated.
    #
    # A GENERATED CAPABILITY'S NAME BELONGS ON _CONTEXT_SENSITIVE, NOT
    # _ALWAYS_CONFIDENTIAL, and the reason survives the overlay that used to
    # add it here. Tier 1 matches a substring however it is punctuated or
    # squashed and replaces the WHOLE reply with the canned fallback — so
    # `home_care` on that list would suppress "your home-care tasks are up to
    # date", and a one-word name like `garden` would suppress every reply
    # containing the word. Tier 3 fires only inside a sentence carrying
    # architecture vocabulary, which is the mechanism built for names that are
    # also ordinary English. Build writes the name into _CONTEXT_SENSITIVE in
    # the diff; nothing is appended at filter time.
    for term in list(_ALWAYS_CONFIDENTIAL) + list(_CONTEXT_SENSITIVE):
        rx = _term_regex(term, _LOOSE_JOINER)
        for m in rx.finditer(norm):
            start, end = _sentence_bounds(norm, m.start())
            if _ARCH_VOCAB_RE.search(norm[start:end]):
                return _suppress(
                    f"'{term}' (matched as {m.group(0)!r}) in architecture context found"
                )

    # Tier 4 — verbatim instruction reproduction. See _instruction_ngrams above
    # for the 2026-08-12 leak this was built against.
    grams = _instruction_ngrams(agent_name)
    if grams:
        words = _re.findall(r'[0-9a-z]+', norm)
        for i in range(len(words) - _INSTRUCTION_NGRAM + 1):
            span = tuple(words[i:i + _INSTRUCTION_NGRAM])
            if span in grams:
                return _suppress(
                    f"verbatim instruction text {' '.join(span)!r} reproduced"
                )

    # Tier 5 — the response OPENS with a deliberation header.
    #
    # Measured against the live Vertex endpoint 2026-08-18, and it retires the
    # "plumbing fault" hypothesis rather than confirming it. When the model
    # deliberates in prose, that prose arrives in `delta.content` like any other
    # text — the only extra field on the stream is an opaque `thought_signature`.
    # There is no separate reasoning channel being dropped, so **no amount of
    # plumbing upstream can separate deliberation from the answer**; by the time
    # anything can see it, it is the same string. `include_thoughts: False` was
    # tried and does not change it. `thinking_budget: 0` does, by disabling
    # thinking altogether — rejected, because degrading the reasoning of the one
    # user-facing agent to fix a formatting leak is the wrong trade.
    #
    # Tiers 1–4 catch this only by luck: they fire on architecture *vocabulary*,
    # and generic deliberation names nothing. Verified — "**Step-by-Step
    # Reasoning:** 1. Analyze the request... " passes all four untouched and
    # reaches the user. What makes it recognisable is its shape, not its words.
    #
    # Anchored to the *start* deliberately, and matched only as a heading. A
    # numbered list mid-answer is ordinary and legitimate ("here are three
    # options"); a reply that opens by announcing its own reasoning is not
    # something a companion ever has cause to say. That anchoring is what keeps
    # this from suppressing real answers, which is the expensive failure — the
    # user loses their reply entirely.
    if _DELIBERATION_OPENER_RE.match(norm.lstrip()):
        return _suppress("response opens with a deliberation header")

    return text


# ---------------------------------------------------------------------------
# Tool dispatch
# ---------------------------------------------------------------------------

_CONTEXT_OPEN = "[CONTEXT]"
_CONTEXT_CLOSE = "[/CONTEXT]"


# Keys the salvage path knows how to rescue individually. **Add to this whenever a
# key is added to the [CONTEXT] block** — a key missing here is not an error, it is
# silently unsalvageable, which is the exact failure this repair layer exists to end.
# `clinical_threads` arrived from a parallel session on 2026-08-08; it is the one
# with a safety cost if dropped.
_CONTEXT_KEYS = ("open_threads", "patterns", "follow_ups", "held_items",
                 "clinical_threads", "dev_request", "routing_miss")


def _strip_fences(raw: str) -> str:
    """Drop a ```json fence and any prose either side of the outermost JSON object."""
    raw = _re.sub(r'^\s*```(?:json|JSON)?\s*', '', raw.strip())
    raw = _re.sub(r'```\s*$', '', raw).strip()
    first, last = raw.find('{'), raw.rfind('}')
    if first >= 0 and last > first:
        return raw[first:last + 1]
    if first >= 0:
        return raw[first:]          # truncated mid-object — the balancer handles it
    return raw


def _balance(raw: str) -> str:
    """
    Close a truncated JSON object and drop mismatched closers.

    A block cut off by a token limit ends mid-array or mid-string. Closing an
    unterminated string first, then the open brackets in reverse order, recovers
    everything written before the cut instead of discarding all of it.

    A closer that does not match the open bracket is dropped rather than kept:
    `{"open_threads": ["a",}` — an array closed with a brace — is otherwise
    unrecoverable, and appending the right closers on top of the wrong one just
    moves the syntax error. Valid JSON never contains a mismatched closer, so
    this cannot damage a block that would have parsed anyway.
    """
    in_string = escaped = False
    stack: list[str] = []
    kept: list[str] = []
    for ch in raw:
        if in_string:
            kept.append(ch)
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch in '{[':
            stack.append('}' if ch == '{' else ']')
        elif ch in '}]':
            if stack and stack[-1] == ch:
                stack.pop()
            else:
                continue          # wrong closer — drop it
        kept.append(ch)
    out = ''.join(kept)
    if in_string:
        out += '"'
    # A trailing comma or dangling `"key":` becomes invalid the moment we close
    # the bracket, so drop it before appending.
    out = _re.sub(r'(,|:\s*)\s*$', '', out)
    return out + ''.join(reversed(stack))


def _repair_context_json(raw: str) -> tuple[dict | None, str]:
    """
    Parse a [CONTEXT] payload, repairing the malformations models actually emit.

    Returns (parsed_or_None, how) where `how` names the step that succeeded —
    "clean" when no repair was needed, so the caller can log a repair without
    logging every ordinary block.

    Each step is additive and ordered cheapest-first. Nothing here guesses at
    *content*: every repair is structural (fences, truncation, trailing commas,
    quote style). A block that is structurally sound but semantically wrong is
    passed through to persist_context_block, which validates keys itself.
    """
    candidates: list[tuple[str, str]] = [("clean", raw.strip())]

    fenced = _strip_fences(raw)
    if fenced != raw.strip():
        candidates.append(("fences/prose stripped", fenced))

    no_trailing_commas = _re.sub(r',\s*([}\]])', r'\1', fenced)
    if no_trailing_commas != fenced:
        candidates.append(("trailing commas removed", no_trailing_commas))

    smart = (no_trailing_commas
             .replace('“', '"').replace('”', '"')
             .replace('‘', "'").replace('’', "'"))
    if smart != no_trailing_commas:
        candidates.append(("smart quotes normalised", smart))

    balanced = _balance(smart)
    if balanced != smart:
        candidates.append(("truncation closed", balanced))

    # Single-quoted JSON (a Python repr, essentially). Only attempted when there
    # is not a single double quote in the block — otherwise this corrupts a
    # legitimate apostrophe inside a string value, which is common in prose.
    if '"' not in balanced and "'" in balanced:
        candidates.append(("single quotes converted", balanced.replace("'", '"')))

    for how, candidate in candidates:
        if not candidate:
            continue
        try:
            # strict=False permits raw control characters (a literal \n typed into a
            # JSON string value, rather than an escaped \\n) instead of rejecting the
            # whole block — observed live 2026-08-02, where a single stray newline
            # silently dropped both the context-tracker update and the dev_request
            # in it.
            parsed = json.loads(candidate, strict=False)
        except Exception:
            continue
        if isinstance(parsed, dict):
            if how in ("truncation closed", "single quotes converted"):
                parsed = _drop_unclosed_held(parsed, smart)
            return parsed, how

    # Last resort: salvage the keys that are individually well-formed. A single
    # broken value in `patterns` should not cost the three open threads next to
    # it — partial recovery beats a total drop, and this is the case the
    # ladder above cannot reach because the object never parses as a whole.
    salvaged: dict = {}
    for key in _CONTEXT_KEYS:
        m = _re.search(rf'"{key}"\s*:\s*([\[{{"])', balanced)
        if not m:
            continue
        value = _extract_json_value(balanced, m.start(1))
        if value is None:
            continue
        try:
            salvaged[key] = json.loads(_balance(value), strict=False)
        except Exception:
            continue
    salvaged = _drop_unclosed_held(salvaged, smart)
    if salvaged:
        return salvaged, f"partial salvage ({', '.join(sorted(salvaged))})"

    return None, "unrecoverable"


def _array_closed(text: str, start: int) -> bool:
    """Does the `[` at `start` close in `text` itself — not only after _balance added closers?"""
    depth, in_string, escaped = 0, False, False
    for ch in text[start:]:
        if in_string:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == '[':
            depth += 1
        elif ch == ']':
            depth -= 1
            if depth == 0:
                return True
    return False


def _drop_unclosed_held(parsed: dict, raw: str) -> dict:
    """Stage 4 M4 (Fable review): a repaired block whose `held_items` array was cut off in the
    RAW text loses that key. A present list REPLACES the stored one, so a truncated list would
    archive every item after the cut; with the key absent the stored list is kept unchanged."""
    if "held_items" not in parsed:
        return parsed
    text = raw if '"' in raw else raw.replace("'", '"')
    m = _re.search(r'"held_items"\s*:\s*\[', text)
    if m and not _array_closed(text, m.end() - 1):
        parsed = {k: v for k, v in parsed.items() if k != "held_items"}
        logger.warning("[context_block] held_items array was cut off — key dropped, the stored "
                       "held items are kept")
    return parsed


def _extract_json_value(text: str, start: int) -> str | None:
    """Return the JSON value beginning at `start` (an opening `[`, `{` or `"`)."""
    opener = text[start]
    if opener == '"':
        i, escaped = start + 1, False
        while i < len(text):
            if escaped:
                escaped = False
            elif text[i] == '\\':
                escaped = True
            elif text[i] == '"':
                return text[start:i + 1]
            i += 1
        return text[start:]
    closer = ']' if opener == '[' else '}'
    depth, in_string, escaped = 0, False, False
    for i in range(start, len(text)):
        ch = text[i]
        if in_string:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == opener:
            depth += 1
        elif ch == closer:
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    return text[start:]


def _record_unparsed_context(raw: str, exc_detail: str) -> None:
    """
    Persist a [CONTEXT] block that survived neither parsing nor repair.

    There is no re-emit path from here: split_context_block runs after the
    Synthesizer's turn has completed, on the user-facing request, and asking the
    model again would cost a second Pro turn of latency on every malformation to
    fix a tracker update the user never sees. So the block is made *recoverable*
    instead of retried — written to the quality-event stream that already
    reaches DEV_BACKLOG.md via the existing sync, with the raw text attached.
    A dropped update then shows up as a backlog item with the evidence in it,
    rather than as a warning in a log nobody reads.
    """
    try:
        from tools.logger import write_quality_event as _wqe
        _wqe(
            event_type="CONTEXT_BLOCK_UNPARSED",
            source_agent="synthesizer",
            detail=(f"[CONTEXT] block dropped — no repair succeeded ({exc_detail}). "
                    f"Raw block (first 1500 chars): {raw.strip()[:1500]}"),
            session_id=datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        )
    except PersonaError:
        raise
    except Exception as exc:
        logger.warning(f"[context_block] could not record unparsed block: {exc}")


def split_context_block(complete: str) -> tuple[str, dict | None]:
    """
    Split a Synthesizer response into visible text and its [CONTEXT] block.

    The Synthesizer appends [CONTEXT]{json}[/CONTEXT] after its visible answer
    instead of spending a tool-call turn on write_context_tracker. That block is
    internal — it must never reach a user, a push notification, or an API caller.

    A malformed block used to be a warning and a silent drop: the context-tracker
    update, and any dev_request riding along in it, were gone with no retry and
    no record. `strict=False` (2026-08-02) fixed the one malformation observed
    live — a literal newline inside a string value — but only that one. This now
    runs a structural repair ladder (`_repair_context_json`), falls back to
    salvaging whichever keys are individually well-formed, and if even that
    fails records the raw block as a quality event so the update is recoverable
    rather than lost.

    Returns (visible_text, parsed_context_or_None).
    """
    if _CONTEXT_OPEN not in complete:
        return complete, None
    visible = complete[:complete.index(_CONTEXT_OPEN)].strip()
    raw = complete[complete.index(_CONTEXT_OPEN) + len(_CONTEXT_OPEN):]
    if _CONTEXT_CLOSE in raw:
        raw = raw[:raw.index(_CONTEXT_CLOSE)]

    parsed, how = _repair_context_json(raw)
    if parsed is not None:
        if how != "clean":
            logger.warning(f"[context_block] repaired malformed block via {how}")
            _trace(f"[PIPELINE] context_block  repaired  ({how})")
        return visible, parsed

    logger.warning(f"[context_block] parse failed after repair — raw: {raw[:200]}")
    _record_unparsed_context(raw, "all repair steps exhausted")
    return visible, None


def persist_context_block(ctx: dict | None, user_text: str | None = None) -> bool:
    """
    Write a parsed [CONTEXT] block to the tracker. Best-effort; never blocks a response.

    `user_text` is the user's own turn, and it is what keeps an open thread alive.
    The Synthesizer re-emits the entire `open_threads` list on every response, so
    its resending a thread says nothing about whether the thread still matters —
    "post-travel recovery" survived two weeks on exactly that. Thread expiry
    therefore keys on the *user* engaging a thread, the same correction `82d394b`
    made to the repeated-instruction protocol: the system's own output is not
    evidence of the user's intent.

    Returns True when the block carried a change request that was recorded — the off-chat
    handoff check (`_check_offchat_handoff`) needs to know whether this turn filed one.
    """
    if not ctx:
        return False
    try:
        from tools.context_tracker import write_context_tracker as _write_ct
        _write_ct(
            open_threads=ctx.get("open_threads", []),
            patterns=ctx.get("patterns", []),
            follow_ups=ctx.get("follow_ups", []),
            # M4: absent key (None) keeps them; a list, [] included, replaces them, dates carried.
            held_items=ctx.get("held_items"),
            clinical_threads=ctx.get("clinical_threads"),
            user_text=user_text,
        )
        _trace("[PIPELINE] context_tracker  written  (inline block)")
    except PersonaError:
        raise
    except Exception as exc:
        logger.warning(f"[context_block] write failed: {exc}")

    filed = _persist_dev_request(ctx.get("dev_request"))
    _persist_routing_miss(ctx.get("routing_miss"))
    return filed


def _persist_routing_miss(value) -> None:
    """
    Record the Synthesizer's `routing_miss` from its [CONTEXT] block (Stage 2 M11).

    Filing a miss used to cost the Synthesizer a whole extra head-model round — a
    `write_quality_event` tool call — on a turn whose reply was otherwise ready. It rides the
    block now. Shape: {"agent": <specialist that should have caught it>, "detail": <what was
    missed>}, or a list of them, which becomes ONE event (one event per signal per turn is the
    existing rule, and the per-trace dedup would drop a second anyway). Every write_quality_event
    guard applies: null-ish, routing-success, per-trace dedup (the Coordinator's own copy wins),
    and the no-user-words tag. While a live clarify hold is on, nothing is written: the missing
    specialists were held by design. Own try, so neither this nor the tracker write costs the
    other. Never raises.
    """
    if not value:
        return
    try:
        if _bound_turn_flag("clarify_hold"):
            return
        items = value if isinstance(value, list) else [value]
        agents: list[str] = []
        details: list[str] = []
        from tools.logger import is_null_ish
        for it in items:
            if not isinstance(it, dict):
                continue
            detail = str(it.get("detail") or "").strip()
            if not detail or is_null_ish(detail):
                continue
            details.append(detail)
            agent = normalize_agent_name(str(it.get("agent") or ""), dict(_AGENT_NAME_MAP))
            if agent and agent not in agents:
                agents.append(agent)
        if not details:
            return
        from tools.logger import write_quality_event as _wqe
        _wqe(
            event_type="ROUTING_MISS",
            source_agent=",".join(agents),
            detail="; ".join(details),
            session_id=datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        )
    except PersonaError:
        raise
    except Exception as exc:
        logger.warning(f"[routing_miss] not recorded: {exc}")


_DEV_REQUEST_TYPES = {"SELF_APPLIED", "INSTRUCTION_CHANGE_REQUEST", "FEATURE_REQUEST"}

# Its own logger at INFO, because the module logger is pinned to WARNING (line 41)
# and _trace() is a no-op unless AI_TRACE is set — which the service never sets.
# Without this, the one confirmation that a user's change request was captured
# is invisible in production. Records propagate to the root handler, which has
# no level of its own, so they reach journalctl.
_dev_request_log = logging.getLogger("metatron.dev_request")
_dev_request_log.setLevel(logging.INFO)


def _persist_dev_request(req: dict | None) -> bool:
    """
    Record a user-reported change request from the inline [CONTEXT] block.

    Mike is both the user and the builder, so requests to change the tool arrive
    mid-conversation. They ride along in the block the Synthesizer already emits
    rather than costing a second Pro turn on a tool call. Written to the same
    quality_events stream the self-improvement protocol already uses; the
    development-side reader filters on these event types.

    Separate try block from the context-tracker write above: neither failure
    should cost the other, and neither should ever affect the user's response.

    Returns True only when an event was written.
    """
    if not isinstance(req, dict):
        return False
    try:
        req_type = str(req.get("type", "")).strip().upper()
        detail = str(req.get("detail", "")).strip()
        if req_type not in _DEV_REQUEST_TYPES or not detail:
            logger.warning(f"[dev_request] discarded — type={req_type!r} detail={detail[:80]!r}")
            return False
        from tools.logger import write_quality_event as _wqe
        _wqe(
            event_type=req_type,
            source_agent="synthesizer",
            detail=detail,
            session_id=datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        )
        _dev_request_log.info(f"[dev_request] recorded {req_type}: {detail[:200]}")
        return True
    except PersonaError:
        raise
    except Exception as exc:
        logger.warning(f"[dev_request] write failed: {exc}")
        return False


def _signature_hint(fn) -> str:
    """Render a tool's real parameter list, for correcting a mis-shaped call."""
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return ""
    required, optional = [], []
    for p in sig.parameters.values():
        if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
            continue
        (optional if p.default is not p.empty else required).append(p.name)
    parts = []
    if required:
        parts.append("required: " + ", ".join(required))
    if optional:
        parts.append("optional: " + ", ".join(optional))
    return f"{getattr(fn, '__name__', 'tool')}({'; '.join(parts)})" if parts else ""


# Per-agent tool permissions.
#
# Two things were true before this existed, and both were invisible:
#   1. The `allowed_tools` whitelist filtered the schemas an agent was SHOWN,
#      but `dispatch_tool` looked up handlers unfiltered — so an agent that
#      knew a tool's name from its instruction file could call anything, and
#      did. SEQ 021: Logistics called write_agent_config three times without
#      ever being advertised it.
#   2. Because the call simply succeeded, there was no signal anywhere that an
#      agent wanted a capability it had not been granted.
#
# (2) is the more valuable of the two. The agent instruction files are a
# specification of intended capability written ahead of the tools, so an
# attempted call is a design signal, not a bug. Enforcing silently would
# destroy that signal; removing the references from the files would destroy it
# just as thoroughly.
#
# So this starts in WARN mode: record the attempt, let it through. Denials land
# in the dev backlog as evidence of demonstrated need, and the mode flips to
# "enforce" once the log has been reviewed — before integrations open the
# indirect-injection surface (roadmap B2 gates E1).
TOOL_PERMISSION_MODE = os.environ.get("METATRON_TOOL_PERMISSIONS", "warn").lower()

# One backlog entry per (agent, tool). Budget alerts taught us what happens
# when a repeating condition writes a record every time it is observed.
_reported_denials: set[tuple[str, str]] = set()


def _record_tool_denial(agent: str, name: str, inputs: dict) -> None:
    """
    Record that an agent reached for a tool it was not granted.

    Feeds the dev backlog via the quality-event stream, so a capability the
    agents actually want surfaces as a development item rather than dying as a
    log line nobody reads.
    """
    key = (agent, name)
    if key in _reported_denials:
        return
    _reported_denials.add(key)

    logger.warning(
        f"[tool_permissions] {agent} called '{name}' without a grant "
        f"(mode={TOOL_PERMISSION_MODE})"
    )
    try:
        from tools.logger import write_quality_event
        arg_keys = ", ".join(sorted(inputs)) if inputs else "no arguments"
        write_quality_event(
            event_type="TOOL_DENIED",
            source_agent=agent,
            detail=(
                f"`{agent}` attempted `{name}` ({arg_keys}) but it is not in its "
                f"allowed_tools. Its instruction file asks for this capability. "
                f"Decide: grant it, build it, or drop the instruction."
            ),
            session_id=datetime.now().strftime("%Y-%m-%dT%H:%M"),
        )
    except Exception as e:
        # Never let audit bookkeeping break a working tool call.
        logger.warning(f"[tool_permissions] could not record denial: {e}")


# --- Pre-call refusals (Stage 2, 2026-11-23) ---------------------------------------------
# Small, exact rules code can decide before a tool runs. A refusal never executes the tool,
# still reaches record_tool_call, and is recorded ok=False with a result that opens
# "Error: not recorded —", so core/actions.action_provenance_block lists it as NOT done and the
# Synthesizer is never told a write happened (build-time amendment 1).

# #2 / S6 (D-S2-2.1): the five record writers Mental Wellbeing and Physical Health hold. On a
# turn with no user words (a scheduled brief or close) whatever they write is their own
# narration, and on 10-29 those self-written entries came back next session as "evidence".
# `write_agent_config` (their working notes) and `request_build` stay allowed.
_NO_WORDS_GUARDED_AGENTS = frozenset({"mental_wellbeing", "physical_health"})
_NO_WORDS_REFUSED_WRITES = frozenset({
    "write_log", "write_journal", "write_archive", "write_profile", "write_wisdom",
})
from core.actions import NO_WORDS_REFUSAL as _NO_WORDS_REFUSAL  # noqa: E402 — one home
from core.actions import CLARIFY_REFUSAL as _CLARIFY_REFUSAL  # noqa: E402
from core.actions import designed_refusal as _designed_refusal  # noqa: E402
from tools import logistics_log as _logistics_log  # noqa: E402 — Stage 4 M13/M14

# M7 (D-S2-4, shadow first). Mental Wellbeing and Physical Health are never held — not in
# dispatch, not as a Synthesizer follow-up. `_CLARIFY_HOLD_LIVE` stays False this run: code
# records what it WOULD hold (trace annotations) and holds nothing. Flipping it is a later
# change with its own preconditions (capture fidelity must skip a held turn; the Coordinator's
# two deferred Red edits) — see the Stage 2 plan § 1 M7.
_NEVER_HELD = frozenset({"mental_wellbeing", "physical_health"})
_CLARIFY_HOLD_LIVE = False


class _PreCallRefused(Exception):
    """A designed refusal inside dispatch_tool; its message is the tool result."""


def _bound_turn_flag(key: str):
    try:
        return (_turn.current() or {}).get(key)
    except Exception:  # noqa: BLE001
        return None


def _no_words_write_refusal(agent: str, name: str) -> str | None:
    """#2's guard. Keyed on the BOUND TURN only, never the trace's `is_proactive`: the weekly
    physical review is a single-agent run_session with no turn bound, and writing its summary
    to the log is its job (config/templates/scheduler.yaml)."""
    if agent not in _NO_WORDS_GUARDED_AGENTS or name not in _NO_WORDS_REFUSED_WRITES:
        return None
    turn = _turn.current()
    if turn is None or turn.get("user_turn"):
        return None
    return _NO_WORDS_REFUSAL


def _clarify_hold_refusal(agent: str, name: str, inputs: dict | None) -> str | None:
    """M7 live only (review S2): while a hold is on, the Synthesizer's second hop to a held
    writer and its action tools are refused. Inert while `_CLARIFY_HOLD_LIVE` is False."""
    if not _CLARIFY_HOLD_LIVE or agent != "synthesizer" or not _bound_turn_flag("clarify_hold"):
        return None
    if name == "run_subagent":
        target = normalize_agent_name(
            str((inputs or {}).get("agent_name") or (inputs or {}).get("agent") or ""),
            dict(_AGENT_NAME_MAP))
        return None if target in _NEVER_HELD else _CLARIFY_REFUSAL
    from core.actions import ACTION_TOOLS
    return _CLARIFY_REFUSAL if name in ACTION_TOOLS else None


def dispatch_tool(name: str, inputs: dict, handlers: dict,
                  _agent_rec=None, _turn_num: int = 1,
                  _allowed: set[str] | None = None) -> str:
    """Execute a tool call and return the result as a string."""
    if name not in handlers:
        return f"Error: unknown tool '{name}'"

    # _allowed is the set of tools actually advertised to this agent. None means
    # the caller did not supply it (legacy path or an all-tools agent) — treat
    # that as unrestricted rather than silently blocking everything.
    if _allowed is not None and name not in _allowed:
        _rec = _agent_rec or _tr.get_current_agent()
        _record_tool_denial(getattr(_rec, "agent", "") or "unknown", name, inputs)
        if TOOL_PERMISSION_MODE == "enforce":
            return (
                f"Error: '{name}' is not available to this agent. "
                f"Complete the task with the tools you have, or report what you "
                f"could not do."
            )

    # A model never names whose data a tool touches: the bound persona does (2026-11-05
    # review, finding 3). Several tools keep a `persona` parameter for tests and dev runs,
    # where an explicit argument beats the thread-local — so a model that fills that slot
    # would reach another user's tree. Dropped here, before the call, on every path.
    if inputs and "persona" in inputs:
        inputs = {k: v for k, v in inputs.items() if k != "persona"}

    _trace(f"  [TOOL] {name}")
    t0 = time.monotonic()
    fn = handlers[name]
    ok = True
    _caller = getattr(_agent_rec or _tr.get_current_agent(), "agent", "") or ""
    refusal = (_no_words_write_refusal(_caller, name)
               or _clarify_hold_refusal(_caller, name, inputs))
    try:
        if refusal is not None:
            # Stage 2 pre-call refusal — see _NO_WORDS_REFUSED_WRITES. Not executed.
            _trace(f"  [TOOL] {name} refused for {_caller}")
            raise _PreCallRefused(refusal)
        # Bind first, so a wrong-argument error can name the right arguments.
        # A bare "got an unexpected keyword argument 'content'" tells the model its
        # guess was wrong but nothing about what is correct, so it guesses again:
        # on 2026-08-02 Logistics burned three of six turns cycling through invented
        # parameter names for write_agent_config, then gave up without ever saving
        # the user's reminder. Binding separately also keeps this hint off genuine
        # TypeErrors raised from inside the tool body.
        try:
            inspect.signature(fn).bind(**inputs)
        except TypeError as bind_err:
            hint = _signature_hint(fn)
            result = f"Error calling tool '{name}': {bind_err}."
            if hint:
                result += f" Correct usage: {hint}"
            ok = False
        else:
            if (name == "read_calendar" and _caller == "logistics"
                    and _logistics_log.is_plain_read_calendar(fn)):
                # Stage 4 M14: Logistics' own calendar read re-checks up to two [VERIFY] events
                # and attaches the result. Read-only — the calendar is never written by a read
                # (4-7 = no). Prefetch and the speculative read call the handler directly, never
                # through here, so they never re-check.
                result = _logistics_log.read_calendar_reverified(**inputs)
            else:
                result = fn(**inputs)
            if isinstance(result, dict):
                # [DB-0910-02] Eighteen tool files report failure as {"error": "..."} — CalDAV's
                # "401 Unauthorized" among them. Encoded to JSON the result starts with "{", so
                # the "Error:" prefix check below never saw it: live 2026-09-10 a refused
                # calendar read was traced ok:true and the Synthesizer was never told it failed.
                # A null or empty "error" key is not a failure.
                if result.get("error"):
                    ok = False
                result = json.dumps(result, indent=2)
            else:
                result = str(result)
    except _PreCallRefused as refused:
        result = str(refused)
        ok = False
    except Exception as e:
        result = f"Error running tool '{name}': {e}"
        ok = False
    # A tool that FAILS GRACEFULLY is still a failure, and until 2026-08-19 the trace
    # recorded it as a success. `ok` was set False in exactly one place — the except
    # above — so it saw crashes and nothing else. Measured on the VM that day: 786
    # tool calls, ONE ok:false, and that one was a missing required argument. Every
    # ordinary failure a user actually hits ("Error: no contact found with id …",
    # "error: no obligation with id …") returned a string and rendered green in the
    # monitoring view. The flag was reporting programming faults while the failures
    # worth watching went unmarked.
    #
    # Found while trying to TEST the flag ([DB-0810-07]): no phrasing turns it red,
    # because every tool checked handles invalid input gracefully by design. That is
    # the tools being well written; it was the flag that was reading the wrong signal.
    #
    # Keyed on the leading token only, and only with the colon attached, because eight
    # tool files already share that convention (grep 'return f?"[Ee]rror' tools/). A
    # looser match — "error" anywhere — would fire on a Research answer that merely
    # discusses one, and a false red is worse than a missed one: it sends someone
    # debugging a call that worked.
    if ok and isinstance(result, str) and _TOOL_ERROR_PREFIX_RE.match(result):
        ok = False
    duration_ms = round((time.monotonic() - t0) * 1000, 1)
    rec = _agent_rec or _tr.get_current_agent()
    # For run_subagent, pull token counts from the subagent record that was just created.
    in_tok = out_tok = 0
    if name == "run_subagent" and rec is not None and refusal is None:
        t = _tr.get_trace()
        if t is not None:
            subagents = t.pipeline[0].subagents if t.pipeline else []
            agent_arg = inputs.get("agent_name") or inputs.get("agent") or ""
            for sub in reversed(subagents):
                if sub.agent == agent_arg:
                    in_tok = sub.total_input_tokens()
                    out_tok = sub.total_output_tokens()
                    break
    _tr.record_tool_call(rec, _turn_num, name, inputs, result, duration_ms,
                         input_tokens=in_tok, output_tokens=out_tok, ok=ok)
    return result


# ---------------------------------------------------------------------------
# Session runners
# ---------------------------------------------------------------------------

def run_session_anthropic(system_prompt: str, user_input: str,
                           tool_schemas: list[dict], tool_handlers: dict,
                           model: str | None = None) -> str:
    """Agentic loop using the Anthropic API."""

    # The schemas handed to this runner are already filtered to what this
    # agent was granted, so they double as the permission set — no separate
    # lookup, and no way for the two to drift apart.
    _allowed_names = {s['name'] for s in tool_schemas} if tool_schemas else set()
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError("ANTHROPIC_API_KEY is not set.")

    client = anthropic.Anthropic(api_key=api_key)
    messages = [{"role": "user", "content": user_input}]
    cumulative_input_tokens = 0
    turn_num = 0
    _model = model or ANTHROPIC_MODEL
    _note_model_called(_model)

    while True:
        _trace(f"[API] anthropic/{_model}  turn={turn_num + 1}  waiting...")
        response = client.messages.create(
            model=_model,
            max_tokens=4096,
            system=[{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}],
            tools=tool_schemas,
            messages=messages,
        )

        turn_num += 1
        _in_tok = response.usage.input_tokens
        _out_tok = response.usage.output_tokens
        _cache_write = getattr(response.usage, "cache_creation_input_tokens", 0) or 0
        _cache_read = getattr(response.usage, "cache_read_input_tokens", 0) or 0
        cumulative_input_tokens += _in_tok
        _cache_suffix = f" cache_write={_cache_write} cache_read={_cache_read}" if (_cache_write or _cache_read) else ""
        if cumulative_input_tokens > 8000:
            logger.warning(f"[token_budget] OVER_8K turn={turn_num} cumulative_input={cumulative_input_tokens}{_cache_suffix}")
            _trace(f"[TOKEN] turn={turn_num} input={_in_tok} cumulative={cumulative_input_tokens}{_cache_suffix} ⚠ OVER_8K")
        else:
            logger.info(f"[token_budget] turn={turn_num} cumulative_input={cumulative_input_tokens}{_cache_suffix}")
            _trace(f"[TOKEN] turn={turn_num} input={_in_tok} cumulative={cumulative_input_tokens}{_cache_suffix}")

        text_parts = []
        thinking_parts = []
        tool_calls = []
        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "thinking":
                thinking_parts.append(block.thinking)
            elif block.type == "tool_use":
                tool_calls.append(block)

        _tr.record_turn_tokens(_tr.get_current_agent(), turn_num, _in_tok, _out_tok,
                               output_text="\n".join(text_parts),
                               thinking_text="\n".join(thinking_parts))

        if not tool_calls:
            return "\n".join(text_parts)

        messages.append({"role": "assistant", "content": response.content})

        tool_results = []
        parallel_calls = []
        for tc in tool_calls:
            if tc.name in _PARALLEL_TOOLS:
                parallel_calls.append(tc)
            else:
                result = dispatch_tool(tc.name, tc.input, tool_handlers, _turn_num=turn_num, _allowed=_allowed_names)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tc.id,
                    "content": result,
                })

        if parallel_calls:
            _parent_trace = _tr.get_trace()
            _parent_depth = _tr.get_subagent_depth()   # thread-local since 2026-10-28
            # [DB-0827-01] Thread-local like the trace, and propagated for the same reason:
            # the decline guard fails closed on a thread with no turn, so a worker without
            # this would suppress a re-proposal the user themselves asked for.
            _parent_turn = _turn.current()
            _parent_agent = _tr.get_current_agent()
            _parent_persona = current_persona()
            def _make_dispatch(name, inputs, handlers, turn):
                def _worker():
                    _tr.set_trace(_parent_trace)
                    _tr.set_subagent_depth(_parent_depth)
                    _tr._set_current_agent(_parent_agent)
                    _turn.adopt(_parent_turn)
                    with (persona_scope(_parent_persona) if _parent_persona else nullcontext()):
                        return dispatch_tool(name, inputs, handlers, _agent_rec=_parent_agent, _turn_num=turn, _allowed=_allowed_names)
                return _worker
            with ThreadPoolExecutor() as executor:
                future_to_tc = {
                    executor.submit(_make_dispatch(tc.name, tc.input, tool_handlers, turn_num)): tc
                    for tc in parallel_calls
                }
                for future in as_completed(future_to_tc):
                    tc = future_to_tc[future]
                    try:
                        result = future.result()
                    except Exception as e:
                        result = f"Error: {e}"
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tc.id,
                        "content": result,
                    })

        messages.append({"role": "user", "content": tool_results})


def _anthropic_stream(
    system_prompt: str, user_input: str,
    tool_schemas: list[dict], tool_handlers: dict,
    model: str | None = None,
    max_iterations: int = 8,
    history: list[dict] | None = None,
) -> Iterator[str]:
    """Streaming agentic loop for Anthropic.

    Streams every turn. Text from tool-call turns is buffered but not yielded
    (it is internal pre-tool reasoning). Text from the final text turn is yielded
    in real-time as chunks arrive.

    NOTE: Only the Synthesizer uses this function at runtime — it never calls tools,
    so the first turn always goes directly to the yield-and-return path.
    """

    # The schemas handed to this runner are already filtered to what this
    # agent was granted, so they double as the permission set — no separate
    # lookup, and no way for the two to drift apart.
    _allowed_names = {s['name'] for s in tool_schemas} if tool_schemas else set()
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError("ANTHROPIC_API_KEY is not set.")

    client = anthropic.Anthropic(api_key=api_key)
    messages: list[dict] = []
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_input})
    _model = model or ANTHROPIC_MODEL
    _note_model_called(_model)

    for turn_num in range(1, max_iterations + 1):
        _trace(f"[API] anthropic/{_model}  turn={turn_num}  streaming...")
        text_parts: list[str] = []

        with client.messages.stream(
            model=_model,
            max_tokens=4096,
            system=[{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}],
            tools=tool_schemas,
            messages=messages,
        ) as stream:
            for text in stream.text_stream:
                text_parts.append(text)
            final = stream.get_final_message()

        if final.usage:
            pts = final.usage.input_tokens
            ots = final.usage.output_tokens
            _cache_write = getattr(final.usage, "cache_creation_input_tokens", 0) or 0
            _cache_read = getattr(final.usage, "cache_read_input_tokens", 0) or 0
            _cache_suffix = f" cache_write={_cache_write} cache_read={_cache_read}" if (_cache_write or _cache_read) else ""
            if pts > 8000:
                logger.warning(f"[token_budget] OVER_8K turn={turn_num} input={pts}{_cache_suffix}")
                _trace(f"[TOKEN] turn={turn_num} input={pts}{_cache_suffix} ⚠ OVER_8K")
            else:
                logger.info(f"[token_budget] turn={turn_num} input={pts}{_cache_suffix}")
                _trace(f"[TOKEN] turn={turn_num} input={pts}{_cache_suffix}")
            _thinking_text = "\n".join(
                block.thinking for block in final.content if block.type == "thinking"
            )
            _tr.record_turn_tokens(_tr.get_current_agent(), turn_num, pts, ots,
                                   output_text="".join(text_parts), thinking_text=_thinking_text)

        tool_calls = [block for block in final.content if block.type == "tool_use"]

        if not tool_calls:
            # Final text turn — yield chunks (already accumulated from stream)
            for chunk in text_parts:
                yield chunk
            return

        # Tool-call turn — dispatch and continue; don't yield text_parts
        messages.append({"role": "assistant", "content": final.content})
        tool_results = []
        parallel_calls = [tc for tc in tool_calls if tc.name in _PARALLEL_TOOLS]
        sequential_calls = [tc for tc in tool_calls if tc.name not in _PARALLEL_TOOLS]

        for tc in sequential_calls:
            result = dispatch_tool(tc.name, tc.input, tool_handlers, _turn_num=turn_num, _allowed=_allowed_names)
            tool_results.append({"type": "tool_result", "tool_use_id": tc.id, "content": result})

        if parallel_calls:
            _parent_trace = _tr.get_trace()
            _parent_depth = _tr.get_subagent_depth()   # thread-local since 2026-10-28
            # [DB-0827-01] Thread-local like the trace, and propagated for the same reason:
            # the decline guard fails closed on a thread with no turn, so a worker without
            # this would suppress a re-proposal the user themselves asked for.
            _parent_turn = _turn.current()
            _parent_agent = _tr.get_current_agent()
            _parent_persona = current_persona()
            def _make_dispatch(name, inputs, handlers, turn):
                def _worker():
                    _tr.set_trace(_parent_trace)
                    _tr.set_subagent_depth(_parent_depth)
                    _tr._set_current_agent(_parent_agent)
                    _turn.adopt(_parent_turn)
                    with (persona_scope(_parent_persona) if _parent_persona else nullcontext()):
                        return dispatch_tool(name, inputs, handlers, _agent_rec=_parent_agent, _turn_num=turn, _allowed=_allowed_names)
                return _worker
            with ThreadPoolExecutor() as executor:
                future_to_tc = {
                    executor.submit(_make_dispatch(tc.name, tc.input, tool_handlers, turn_num)): tc
                    for tc in parallel_calls
                }
                for future in as_completed(future_to_tc):
                    tc = future_to_tc[future]
                    try:
                        result = future.result()
                    except Exception as e:
                        result = f"Error: {e}"
                    tool_results.append({"type": "tool_result", "tool_use_id": tc.id, "content": result})

        messages.append({"role": "user", "content": tool_results})


def _note_reply(source: str, finish_reason: str = "") -> None:
    """Record on the running agent's record what the loop is about to return (see
    AgentRecord.reply_source). Never raises."""
    try:
        rec = _tr.get_current_agent()
        if rec is not None:
            rec.reply_source = source
            rec.reply_finish_reason = str(finish_reason or "")
    except Exception:  # noqa: BLE001
        pass


def run_session_openai(system_prompt: str, user_input: str,
                        tool_schemas: list[dict], tool_handlers: dict,
                        model: str | None = None,
                        history: list[dict] | None = None,
                        final_round: bool = False,
                        final_prompt: str | None = None) -> str:
    """Agentic loop using the OpenAI API. final_round / final_prompt: see _openai_compat_loop
    (Stage 4 #20 — only the Pattern Miner sets it)."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY is not set.")
    return _openai_compat_loop(
        system_prompt, user_input, tool_schemas, tool_handlers,
        api_key=api_key, base_url=None, model=model or OPENAI_MODEL,
        history=history, final_round=final_round, final_prompt=final_prompt,
    )


def run_session_ollama(system_prompt: str, user_input: str,
                       tool_schemas: list[dict], tool_handlers: dict,
                       model: str | None = None, base_url: str | None = None,
                       history: list[dict] | None = None,
                       final_round: bool = False,
                       final_prompt: str | None = None,
                       return_text: bool = False) -> str:
    """Agentic loop using the native Ollama Python SDK with streaming output.

    Streams tokens to stdout as they're generated so the terminal never appears
    frozen. Filters <think>...</think> blocks if thinking mode fires despite
    think=False. Returns empty string (output already printed); run_interactive
    checks for this and skips its own print.

    Stage 4 #20 (Fable review E), set only for the Pattern Miner on the local route:
    `return_text` returns the reply instead of "" (code writes its report from it), and
    `final_round` makes one tools-off call with `final_prompt` when the 8 rounds run out —
    the same round _openai_compat_loop makes. Every other caller is unchanged.
    """

    # The schemas handed to this runner are already filtered to what this
    # agent was granted, so they double as the permission set — no separate
    # lookup, and no way for the two to drift apart.
    _allowed_names = {s['name'] for s in tool_schemas} if tool_schemas else set()
    import ollama as _ollama

    _model = model or OLLAMA_MODEL
    _note_model_called(_model)
    oai_tools = _to_openai_tools(tool_schemas)
    ollama_tools = [{"type": "function", "function": t["function"]} for t in oai_tools]

    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    if history:
        messages.extend(history)
    # /no_think suppresses qwen3 extended reasoning; think=False is a belt-and-suspenders
    # API-level flag. Both are needed — think=False alone is unreliable in practice.
    messages.append({"role": "user", "content": f"/no_think {user_input}"})

    full_response = ""

    for _turn in range(1, 9):
        _trace(f"[API] ollama/{_model}  turn={_turn}  waiting...")
        stream = _ollama.chat(
            model=_model,
            messages=messages,
            tools=ollama_tools,
            think=False,
            options={"num_ctx": 16384},
            stream=True,
        )

        content_parts: list[str] = []
        thinking_parts: list[str] = []
        tool_calls: list = []
        header_printed = False
        in_think = False
        think_buf = ""
        final_chunk = None

        for chunk in stream:
            final_chunk = chunk
            msg = chunk.message

            if msg.tool_calls:
                tool_calls.extend(msg.tool_calls)

            if msg.content:
                text = msg.content

                # Filter thinking blocks out of the printed/returned text — buffer until
                # we see the closing tag — but keep the buffered text for the trace so
                # it isn't just discarded (it fires despite think=False on qwen3).
                if in_think or "<think>" in text:
                    think_buf += text
                    if not in_think:
                        in_think = True
                    if "</think>" in think_buf:
                        idx = think_buf.index("</think>")
                        thinking_parts.append(
                            think_buf[:idx].replace("<think>", "", 1)
                        )
                        after = think_buf[idx + len("</think>"):]
                        think_buf = ""
                        in_think = False
                        text = after
                    else:
                        continue

                if text:
                    if not header_printed:
                        print("\nAssistant: ", end="", flush=True)
                        header_printed = True
                    print(text, end="", flush=True)
                    content_parts.append(text)

        # Token budget — final chunk carries usage counts in native Ollama SDK
        if final_chunk is not None:
            prompt_tokens = getattr(final_chunk, "prompt_eval_count", None) or 0
            eval_tokens = getattr(final_chunk, "eval_count", None) or 0
            if prompt_tokens:
                if prompt_tokens > 8000:
                    logger.warning(f"[token_budget] OVER_8K turn={_turn} input={prompt_tokens}")
                    _trace(f"[TOKEN] turn={_turn} input={prompt_tokens} ⚠ OVER_8K")
                else:
                    logger.info(f"[token_budget] turn={_turn} input={prompt_tokens}")
                    _trace(f"[TOKEN] turn={_turn} input={prompt_tokens}")
            _tr.record_turn_tokens(_tr.get_current_agent(), _turn, prompt_tokens, eval_tokens,
                                   output_text="".join(content_parts),
                                   thinking_text="".join(thinking_parts))

        if header_printed:
            print("\n", flush=True)

        full_content = "".join(content_parts)
        if full_content.strip():
            full_response = full_content   # the last model text, for a run that runs out of rounds

        if not tool_calls:
            if history is not None:
                history.append({"role": "user", "content": user_input})
                history.append({"role": "assistant", "content": full_content})
            full_response = full_content
            _note_reply("model" if full_content.strip() else "none",
                        getattr(final_chunk, "done_reason", "") or "")
            return full_content if return_text else ""  # else: already printed to stdout

        # Tool call turn — show which tool is running, then continue the loop
        messages.append({
            "role": "assistant",
            "content": full_content,
            "tool_calls": [
                {"function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in tool_calls
            ],
        })
        for tc in tool_calls:
            args = tc.function.arguments if isinstance(tc.function.arguments, dict) \
                else json.loads(tc.function.arguments)
            _trace(f"  [TOOL] {tc.function.name}")
            if not os.environ.get("AI_TRACE"):
                print(f"  [calling {tc.function.name}]", flush=True)
            tool_result = dispatch_tool(tc.function.name, args, tool_handlers, _allowed=_allowed_names)
            messages.append({"role": "tool", "content": tool_result})

    if final_round:
        # Out of rounds: one tools-off call (no `tools`), the final prompt as a user message.
        text = ""
        try:
            resp = _ollama.chat(
                model=_model,
                messages=messages + [{"role": "user",
                                      "content": f"/no_think {final_prompt or _FINAL_REPLY_PROMPT}"}],
                think=False, options={"num_ctx": 16384}, stream=False,
            )
            text = _re.sub(r"<think>.*?</think>", "", resp.message.content or "",
                           flags=_re.DOTALL).strip()
            _note_reply("model" if text else "none", getattr(resp, "done_reason", "") or "")
            _tr.record_turn_tokens(_tr.get_current_agent(), 9,
                                   getattr(resp, "prompt_eval_count", 0) or 0,
                                   getattr(resp, "eval_count", 0) or 0, output_text=text)
        except Exception as exc:  # noqa: BLE001 — the caller decides what "" means
            _note_reply("none")
            logger.warning(f"[reply_limits] ollama final round failed: {exc}")
        if history is not None:
            history.append({"role": "user", "content": user_input})
            history.append({"role": "assistant", "content": text})
        return text

    # Out of rounds with no final round: the last model text, or "" if none — as
    # _openai_compat_loop returns what it has. This returned an undefined name (NameError) until
    # the Stage 4 4e review.
    _note_reply("model" if full_response.strip() else "none")
    if history is not None:
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": full_response})
    return full_response if return_text else ""     # else: already printed to stdout


def _get_vertex_bearer_token() -> str:
    """Get OAuth2 access token for Vertex AI from Application Default Credentials."""
    import google.auth
    import google.auth.transport.requests
    credentials, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    credentials.refresh(google.auth.transport.requests.Request())
    return credentials.token


def _reasoning_tokens_openai(usage) -> int:
    """
    Thinking tokens from an OpenAI-compat usage object, which Vertex reports
    *outside* `completion_tokens`.

    This is a deliberate deviation from the OpenAI spec, where reasoning tokens
    are a breakdown within completion_tokens and adding them would double-count.
    Vertex is not: probed 2026-08-08 on gemini-3.1-pro-preview, one call returned
    prompt=36, completion=4, reasoning=306, total=346 — i.e. total is the sum of
    all three. Billing counts thinking as output, so omitting it understated
    output tokens ~6x across August and left the spend guard's daily stop
    denominated in a currency worth half what it claimed.

    Re-probe if the endpoint changes: if prompt + completion == total, the tokens
    are already included and this must return 0.
    """
    details = getattr(usage, "completion_tokens_details", None)
    if details is None:
        return 0
    return int(getattr(details, "reasoning_tokens", 0) or 0)


def _thinking_tokens_gemini(usage_metadata) -> int:
    """
    Thinking tokens from a native genai usage_metadata.

    `candidates_token_count` excludes `thoughts_token_count` — verified on the
    same 2026-08-08 probe (prompt 36 + candidates 4 + thoughts 269 == total 309).
    See _reasoning_tokens_openai for why this matters.
    """
    return int(getattr(usage_metadata, "thoughts_token_count", 0) or 0)


_vertex_location_warned = False


def _vertex_location() -> str:
    """
    Return the Vertex AI location, defaulting to "global".

    The default is deliberately NOT `us-central1`, which is what all three call
    sites defaulted to until 2026-08-20. Gemini 3.x is served only from the global
    endpoint — `docs/INFRASTRUCTURE.md` § Vertex AI credentials records this as
    "us-central1 does not work" — so the old default pointed an unset
    GOOGLE_CLOUD_LOCATION at an endpoint that does not serve the models this project
    runs, and would have failed at call time rather than at startup.

    It never fired, because both hosts set the variable; it was a trap waiting for a
    fresh checkout. Note the value is unrelated to the VM's own `us-central1-a` zone
    and to the two Cloud Functions, which really are regional — the confusion between
    those two layers is why this is a named helper and not an inline default.

    Warns once when unset, because defaulting silently is how a wrong region would go
    unnoticed a second time.
    """
    global _vertex_location_warned
    location = os.environ.get("GOOGLE_CLOUD_LOCATION")
    if location:
        return location
    if not _vertex_location_warned:
        _vertex_location_warned = True
        logger.warning(
            "[vertex] GOOGLE_CLOUD_LOCATION unset — defaulting to 'global'. Set it in "
            ".env: Gemini 3.x is not served from regional endpoints."
        )
    return "global"


def _vertex_openai_base_url(project: str, location: str) -> str:
    """Return the Vertex AI OpenAI-compatible base URL."""
    if location == "global":
        return f"https://aiplatform.googleapis.com/v1beta1/projects/{project}/locations/global/endpoints/openapi/"
    return f"https://{location}-aiplatform.googleapis.com/v1beta1/projects/{project}/locations/{location}/endpoints/openapi/"


def _vertex_model_name(model: str) -> str:
    """Convert a Gemini model ID to Vertex AI OpenAI-compat format: google/{model}."""
    if model.startswith("models/"):
        model = model[len("models/"):]
    if not model.startswith("google/"):
        model = f"google/{model}"
    return model


def _resolve_gemini_credentials(model: str | None = None) -> tuple[str, str, str]:
    """Return (api_key, base_url, model_name) for the Gemini OpenAI-compat endpoint.

    Used by _openai_compat_stream() for Synthesizer streaming. Routes to Vertex AI
    OpenAI-compat when GOOGLE_CLOUD_PROJECT is set, else AI Studio's OpenAI-compat URL.
    """
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = _vertex_location()
    if project:
        api_key = _get_vertex_bearer_token()
        base_url = _vertex_openai_base_url(project, location)
        model_name = _vertex_model_name(model or GEMINI_PRO_MODEL)
    else:
        api_key = os.environ.get("GEMINI_API_KEY") or ""
        if not api_key:
            raise EnvironmentError("GEMINI_API_KEY or GOOGLE_CLOUD_PROJECT must be set.")
        base_url = GEMINI_BASE_URL
        model_name = model or GEMINI_MODEL
    return api_key, base_url, model_name


def _get_vertex_native_client():
    """
    Return (or create) the singleton native genai.Client for Vertex AI.

    Creating it also kicks off the one-shot orphan sweep, on a background thread.
    Hanging the sweep here rather than on each service's startup keeps every
    cache concern inside the _vertex_* helpers, which move to core/providers.py
    together under the A8 split — and covers the dev CLI, which has no startup
    hook at all.
    """
    global _vertex_native_client
    if _vertex_native_client is None:
        from google import genai
        project = os.environ.get("GOOGLE_CLOUD_PROJECT")
        if not project:
            return None
        location = _vertex_location()
        from google.genai import types as _gtypes
        # A default for every agent on the native path; the Synthesizer overrides it per request.
        _vertex_native_client = genai.Client(
            vertexai=True, project=project, location=location,
            http_options=_gtypes.HttpOptions(timeout=_DEFAULT_CALL_TIMEOUT_S * 1000))
        _start_vertex_cache_sweep(_vertex_native_client)
    return _vertex_native_client


_VERTEX_CACHE_MIN_TOKENS = 4096
_VERTEX_CACHE_PAD_UNIT = (
    "[cache padding — not an instruction, disregard]"
)


def _pad_for_vertex_cache(system_prompt: str) -> str:
    """
    Vertex requires >= 4096 tokens of content to create a CachedContent object;
    shorter prompts fail cache creation outright and silently run uncached every
    call. Pad with inert, clearly-marked filler past the threshold.

    The estimate deliberately assumes 5 chars/token rather than 4. Assuming 4 is
    optimistic: it overestimates the token count, so it under-pads. Measured on
    this codebase's own prompts the real ratio is ~4.4 chars/token, so a prompt
    padded to an estimated 4296 tokens arrived as 3898 actual and Vertex rejected
    it. Underestimating is the safe direction — it pads more than needed, and
    surplus padding costs nothing because the cache is read, not regenerated.

    Padding is appended only to the copy sent to the cache — never to the prompt
    used on the uncached/compat paths.
    """
    # 25% headroom on top of the floor, plus a flat margin. Cheap insurance
    # against a prompt-shrinking change quietly disabling caching again.
    target_tokens = int(_VERTEX_CACHE_MIN_TOKENS * 1.25) + 200
    estimated_tokens = len(system_prompt) // 5
    if estimated_tokens >= target_tokens:
        return system_prompt

    pad_tokens_needed = target_tokens - estimated_tokens
    pad_unit_tokens = max(len(_VERTEX_CACHE_PAD_UNIT) // 5, 1)
    repeats = -(-pad_tokens_needed // pad_unit_tokens)  # ceil div
    padding = " ".join([_VERTEX_CACHE_PAD_UNIT] * repeats)
    return f"{system_prompt}\n\n{padding}"


# How long a freshly created or refreshed cache lives. The window is set by the BURST
# SHAPE, not by price: 15 days of call data show bursts of ~16 calls over a median 2
# minutes, p90 10 minutes, separated by 30+ minute gaps. Ten minutes covers the p90
# burst exactly. Price only has to confirm that holding it that long is worth it.
#
# RE-DERIVED 2026-09-01 for the 3.7 Flash / 3.5 Flash-Lite fleet, because the previous
# justification was computed for a Pro cache and Pro left the fleet. Break-even is
# (storage $/M/min) / (read saving $/M), where read saving = input - cached_input:
#
#   3.1 Pro        (was)  0.0417 hits/min   0.417 hits to pay off a 10-min hold
#   3.7 Flash      (now)  0.0247 hits/min   0.247   ← reasoning tier
#   3.7 Flash from 2027   0.0123 hits/min   0.123   ← read price doubles, storage does not
#   3.5 Flash-Lite (now)  0.0617 hits/min   0.617   ← bulk tier
#
# So 10 minutes still pays for itself at well under one cache hit on every model, and
# the reasoning tier got cheaper to hold than it was on Pro. Note the asymmetry that
# makes Flash-Lite the worst row: cache storage is a flat $1.00/1M/hour across every
# Flash-class model, so the cheaper the model's input, the smaller the saving that flat
# fee has to be earned back from. A future move to a still-cheaper bulk model shrinks
# the read saving without shrinking storage — re-run this table before assuming the
# window survives. Rates and the 2027 step live in config/modules/spend_guard.yaml.
_VERTEX_CACHE_TTL_MINUTES = 10
# A create runs on the user's turn, before the Synthesizer speaks. Bounded only by the 300 s
# client default, one hung for 301 s on 2026-10-26 and took the whole 150 s soft deadline with
# it, so the reply never came. Past this the turn runs uncached (the existing fallback) — that
# call bills its prefix at the full input rate, which is the whole cost of giving up.
_CACHE_CREATE_TIMEOUT_MS = 30_000
# Refresh only when this much or less is left — so a median burst needs zero
# refresh calls, and a sustained one needs at most one per five minutes.
_VERTEX_CACHE_REFRESH_MARGIN_MINUTES = 5


@lru_cache(maxsize=1)
def _vertex_cache_owner() -> str:
    """
    Identity stamped into every cache's display_name: (host, service role).

    Several processes share one Vertex project — metatron-server and
    metatron-scheduler are separate systemd units with separate registries, and
    a dev machine points at the same project — so a cache has to say who owns it
    before anything is allowed to delete it.

    Deliberately carries NO PID: a PID-keyed identity means a restarted process
    matches nothing it created, which is precisely the orphan the ownership tag
    exists to let a later process reap.

    A scheduler's owner also names its persona (2026-10-27): there is one scheduler
    per user now, and with a shared `metatron:{host}:scheduler` label a starting
    scheduler's sweep could delete a sibling's near-expiry caches — one metered
    re-creation each (plan § 3.8, § 4.6). Taken from the process's own `--persona`
    argument, which is fixed for its life, rather than from per-call identity.
    """
    import socket
    host = socket.gethostname().split(".")[0]
    stem = Path(sys.argv[0]).stem if sys.argv and sys.argv[0] else ""
    role = stem if stem in ("server", "scheduler") else "dev"
    if role == "scheduler" and "--persona" in sys.argv[:-1]:
        persona = sys.argv[sys.argv.index("--persona") + 1]
        if _re.fullmatch(r"[a-z0-9][a-z0-9_]{0,39}", persona):
            role = f"scheduler:{persona}"
    return f"metatron:{host}:{role}"


def _vertex_cache_expiry(now=None):
    """Expiry for a cache created or refreshed at `now` — one full TTL ahead."""
    import datetime
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return now + datetime.timedelta(minutes=_VERTEX_CACHE_TTL_MINUTES)


def _is_cache_not_found(exc: Exception) -> bool:
    """True when an exception is Vertex reporting a missing cached_content."""
    text = str(exc).lower()
    return "not_found" in text or ("404" in text and "cach" in text)


def _evict_vertex_cache(cache_name: str) -> None:
    """Remove a cache name from the registry so the next call rebuilds it."""
    with _vertex_cache_lock:
        for key, (name, _exp) in list(_vertex_cache_registry.items()):
            if name == cache_name:
                _vertex_cache_registry.pop(key, None)


def _refresh_vertex_cache(client, cache_name: str | None, model_name: str = "") -> None:
    """
    Slide a live cache's expiry forward by a full TTL — lazily, after the response.

    Called AFTER a generate call returns and only when the remaining TTL is under
    _VERTEX_CACHE_REFRESH_MARGIN_MINUTES. Refreshing before the call would add a
    synchronous round-trip to every turn of a voice-first system, for a cache
    that in the median burst never needs one.

    The registry tuple is rewritten with the new expiry. Pushing the server-side
    expiry without updating it would leave the validity check in
    _get_or_create_vertex_cache judging a live cache expired and creating a
    second one — a metered creation on every burst, which is the cost this whole
    change exists to remove.

    Any failure evicts instead of raising: a cache that cannot be extended is
    treated exactly like one that vanished, and the next call creates a fresh one.
    """
    if client is None or not cache_name:
        return
    import datetime
    from google.genai import types

    with _vertex_cache_lock:
        entry = next(
            ((k, v[1]) for k, v in _vertex_cache_registry.items() if v[0] == cache_name),
            None,
        )
        if entry is None:
            return
        key, expires_at = entry
        now = datetime.datetime.now(datetime.timezone.utc)
        margin = datetime.timedelta(minutes=_VERTEX_CACHE_REFRESH_MARGIN_MINUTES)
        if now < expires_at - margin:
            return

        new_expiry = _vertex_cache_expiry(now)
        try:
            refreshed = client.caches.update(
                name=cache_name,
                config=types.UpdateCachedContentConfig(expire_time=new_expiry),
            )
        except Exception as e:
            _vertex_cache_registry.pop(key, None)
            logger.info(f"[vertex_cache] refresh failed for {cache_name} ({e}) — evicted, rebuilding on next call")
            return

        _vertex_cache_registry[key] = (cache_name, new_expiry)
        _record_cache_storage(model_name, refreshed, _VERTEX_CACHE_TTL_MINUTES)
        logger.info(f"[vertex_cache] refreshed hash={key} expires={new_expiry.isoformat()}")


def _delete_owned_vertex_caches() -> None:
    """
    Best-effort delete, at interpreter exit, of every cache this process created.

    A TRIM, NOT THE REAPER. systemd stops units with SIGTERM and nothing runs an
    atexit handler on an OOM-kill, a SIGKILL or a hard crash — the exact events
    that orphaned ten Pro caches on 2026-08-19. Correctness rests on the TTL:
    Vertex deletes at expire_time regardless, so the worst an unrun handler costs
    is the tail of one _VERTEX_CACHE_TTL_MINUTES window.
    """
    with _vertex_cache_lock:
        names = [name for name, _exp in _vertex_cache_registry.values()]
        _vertex_cache_registry.clear()
    if not names:
        return
    try:
        client = _get_vertex_native_client()
    except Exception:
        return
    if client is None:
        return
    for name in names:
        try:
            client.caches.delete(name=name)
            logger.info(f"[vertex_cache] deleted {name} at exit")
        except Exception as e:
            logger.info(f"[vertex_cache] exit delete failed for {name} ({e}) — expires within TTL anyway")


def _record_cache_storage(model_name: str, cache, minutes: int) -> None:
    """
    Report a granted storage window to the spend guard. Never raises.

    The token count comes from the cache object Vertex returns rather than from
    a local estimate — the padding added by _pad_for_vertex_cache is part of what
    is stored and therefore part of what is billed.
    """
    try:
        tokens = getattr(getattr(cache, "usage_metadata", None), "total_token_count", 0) or 0
        if not tokens:
            return
        from core.spend_guard import record_cache_storage
        record_cache_storage(model_name, tokens, minutes)
    except Exception as e:
        logger.info(f"[vertex_cache] storage not recorded ({e})")


atexit.register(_delete_owned_vertex_caches)

_vertex_sweep_started = False


def _sweep_orphaned_vertex_caches(client) -> int:
    """
    Delete caches this identity created and then lost the handle to. Returns the count.

    A TIDY-UP, NOT THE FIX. Vertex reaps every cache at expire_time, so the most
    this recovers is the tail of one TTL window on an orphan — worth about
    $0.14/day. The fix is the sliding TTL itself.

    Two rules make it safe, and both matter:

    1. **Own identity only.** metatron-server, metatron-scheduler and any dev
       machine share one Vertex project. A sweep that deleted everything matching
       "our models" would have each process destroying the others' live caches on
       every restart — turning a cost tidy-up into a permanent source of metered
       re-creations.
    2. **Only caches with less than the refresh margin left.** Under the sliding
       scheme a cache whose owner is alive is refreshed back to a full TTL before
       it drops below that margin; one whose owner died stops being refreshed and
       decays. Age since creation cannot make this distinction — a long-lived
       refreshed cache looks old and is in use — which is why the expiry is what
       is read. The cost of being wrong is one metered re-creation, never a
       user-visible failure.

    Listing happens in whatever location the client was configured for, which
    this deployment sets to `global` via GOOGLE_CLOUD_LOCATION — never a
    hardcoded region. Caches created before this change carry no display_name,
    so no owner matches them and they are left alone; the one-time cleanup for
    those is `scripts/vertex_cache_admin.py --delete-all`, run once at rollout.
    """
    import datetime

    owner = _vertex_cache_owner()
    now = datetime.datetime.now(datetime.timezone.utc)
    cutoff = now + datetime.timedelta(minutes=_VERTEX_CACHE_REFRESH_MARGIN_MINUTES)
    with _vertex_cache_lock:
        live = {name for name, _exp in _vertex_cache_registry.values()}

    deleted = 0
    try:
        entries = list(client.caches.list())
    except Exception as e:
        logger.info(f"[vertex_cache] sweep could not list caches ({e}) — skipped")
        return 0

    for entry in entries:
        name = getattr(entry, "name", None)
        if not name or name in live:
            continue
        if getattr(entry, "display_name", None) != owner:
            continue
        expire_time = getattr(entry, "expire_time", None)
        if expire_time is not None and expire_time > cutoff:
            continue
        try:
            client.caches.delete(name=name)
            deleted += 1
            logger.info(f"[vertex_cache] swept orphan {name} (owner={owner})")
        except Exception as e:
            logger.info(f"[vertex_cache] sweep could not delete {name} ({e})")
    return deleted


def _start_vertex_cache_sweep(client) -> None:
    """
    Run the orphan sweep once per process, off the request path.

    On a background thread because it is a list plus N deletes against Vertex,
    and the caller is a session about to talk to the user — a tidy-up worth
    cents may not add a round-trip to a voice turn.
    """
    global _vertex_sweep_started
    with _vertex_cache_lock:
        if _vertex_sweep_started:
            return
        _vertex_sweep_started = True

    def _run() -> None:
        try:
            _sweep_orphaned_vertex_caches(client)
        except Exception as e:
            logger.info(f"[vertex_cache] sweep failed ({e}) — caches still expire on their own")

    threading.Thread(target=_run, name="vertex-cache-sweep", daemon=True).start()


def _get_or_create_vertex_cache(
    client, system_prompt: str, model_name: str,
    tool_schemas: list[dict] | None = None,
) -> str | None:
    """
    Return the Vertex CachedContent name for this (system_prompt, tools) pair.

    Tools are baked into the cache so the request body can stay clean — Vertex
    rejects requests that include both cached_content and tools/system_instruction.
    The cache key includes tool names so different tool sets get separate caches.

    Expire time: a sliding _VERTEX_CACHE_TTL_MINUTES window, extended by
    _refresh_vertex_cache after a response when little of it is left. Storage is
    billed per wall-clock hour, so the window is sized to a burst of calls, not
    to the config-change cadence it used to match.

    Returns None on any failure (model doesn't support caching, content too short, etc.).
    The caller falls back to uncached generation.

    Held under _vertex_cache_lock end to end: the creation call takes seconds, and
    a second thread arriving inside that window must wait for the name rather than
    create a duplicate that nothing will ever delete.
    """
    import datetime
    import hashlib
    from google.genai import types

    # Kill switch for development. A dev machine restarts constantly and gets
    # roughly one hit per run, so it pays creation and a storage window for a
    # cache that is read once — the worst shape caching has. Gated here rather
    # than at the call sites because both of them already treat None as "run
    # uncached", so one gate covers the blocking and the streaming paths.
    if os.environ.get("VERTEX_CACHE_DISABLED", "").strip().lower() in ("1", "true", "yes"):
        return None

    tool_key = ":".join(s["name"] for s in (tool_schemas or []))
    content_hash = hashlib.sha256(f"{model_name}:{system_prompt}:{tool_key}".encode()).hexdigest()[:16]

    with _vertex_cache_lock:
        entry = _vertex_cache_registry.get(content_hash)
        if entry is not None:
            cached_name, expires_at = entry
            # 60s margin so a cache cannot expire between this check and the request.
            if datetime.datetime.now(datetime.timezone.utc) < expires_at - datetime.timedelta(seconds=60):
                return cached_name
            _vertex_cache_registry.pop(content_hash, None)
            logger.info(f"[vertex_cache] expired hash={content_hash} — recreating")

        try:
            expires_at = _vertex_cache_expiry()
            gemini_tools = _to_gemini_tools(tool_schemas or [])
            cache_config = types.CreateCachedContentConfig(
                system_instruction=_pad_for_vertex_cache(system_prompt),
                expire_time=expires_at,
                display_name=_vertex_cache_owner(),
                http_options=types.HttpOptions(timeout=_CACHE_CREATE_TIMEOUT_MS),
                **({"tools": gemini_tools} if gemini_tools else {}),
            )
            cache = client.caches.create(model=model_name, config=cache_config)
            _vertex_cache_registry[content_hash] = (cache.name, expires_at)
            _record_cache_storage(model_name, cache, _VERTEX_CACHE_TTL_MINUTES)
            _trace(f"[VERTEX_CACHE] created {cache.name} expires={expires_at.isoformat()}")
            logger.info(f"[vertex_cache] created model={model_name} hash={content_hash} expires={expires_at.isoformat()}")
            return cache.name
        except Exception as e:
            logger.warning(f"[vertex_cache] creation failed ({e}) — running uncached")
            return None


def run_session_gemini(system_prompt: str, user_input: str,
                       tool_schemas: list[dict], tool_handlers: dict,
                       model: str | None = None,
                       history: list[dict] | None = None,
                       max_output_tokens: int = 4096,
                       thinking_budget: int | None = None,
                       final_round: bool = False,
                       final_prompt: str | None = None) -> str:
    """Agentic loop via Vertex AI OpenAI-compat endpoint (or AI Studio OpenAI-compat).

    Uses _openai_compat_loop rather than the native genai SDK to avoid Vertex's
    thought_signature bug: when the model makes parallel function calls, the native SDK
    only assigns a thought_signature to the first Part, and Vertex rejects the multi-turn
    request. The thought_signature workaround lives in _openai_compat_loop.

    thinking_budget: Google's thinking_config, carried in the compat body's nested extra_body.

    final_round / final_prompt: passed to _openai_compat_loop — one tools-off round when the
    rounds run out (Stage 4 #20; only the Pattern Miner sets it).
    """
    api_key, base_url, model_name = _resolve_gemini_credentials(model)
    extra_body = ({"extra_body": {"google": {"thinking_config": {
        "thinking_budget": thinking_budget}}}} if thinking_budget is not None else None)
    return _openai_compat_loop(
        system_prompt, user_input, tool_schemas, tool_handlers,
        api_key=api_key, base_url=base_url, model=model_name,
        history=history, max_output_tokens=max_output_tokens, extra_body=extra_body,
        final_round=final_round, final_prompt=final_prompt,
    )


# A model-authored provenance block: a SOURCES:/CITATIONS:/REFERENCES: heading at the
# start of a line, plus everything after it to the end of the text. Deliberately greedy
# to the end, because these blocks are always terminal — a half-stripped one would leave
# exactly the invented URLs this exists to remove.
#
# The heading must look like a heading: the keyword followed by a colon, or alone on its
# line. Matching the bare word would truncate a contested-topic answer at a paragraph
# opening "Sources disagree on this" and silently discard the rest of it — losing a good
# answer to catch a bad citation is the wrong trade.
_MODEL_SOURCES_RE = _re.compile(
    r'\n*^[ \t]*(?:\*\*|__)?\s*(?:SOURCES?|CITATIONS?|REFERENCES?)'
    r'(?:\*\*|__)?[ \t]*(?::|$).*\Z',
    _re.MULTILINE | _re.DOTALL | _re.IGNORECASE,
)


def _strip_model_sources(text: str) -> str:
    """Remove any sources block the model wrote for itself.

    `research_agent.md` no longer asks for one, but instruction files are guidance and
    this is the enforcement — a model that writes a citation it did not retrieve must
    not be able to put it in front of the Synthesizer regardless of what it was told.
    """
    return _MODEL_SOURCES_RE.sub("", text).rstrip()


def _log_ungrounded_answer(user_input: str, search_queries: list[str]) -> None:
    """Record a Research answer that retrieved nothing, so these become countable.

    The query count is the useful half of the detail. "Searched 6 times, retrieved
    nothing" and "never searched" are different faults with different fixes — the
    first is a retrieval problem, the second is the agent not reaching for the web at
    all — and a signature that collapsed them would send the reader the wrong way.

    Never raises: this is observability on the response path, and a logging failure
    must not cost the user their answer.
    """
    try:
        from tools.logger import write_quality_event
        searched = (f"{len(search_queries)} search(es) ran but returned no sources"
                    if search_queries else "no search was issued")
        write_quality_event(
            event_type="UNGROUNDED_ANSWER",
            source_agent="research_agent",
            detail=f"Answered with nothing retrieved — {searched}. Query: {user_input[:200]}",
            session_id="research_grounding",
        )
    except Exception:
        pass


def _api_failure_signature(exc: Exception) -> str:
    """A stable one-line class for an API failure, so repeats collapse.

    The backlog sync groups machine events by signature and escalates at three.
    Interpolating the turn number, the model's echoed arguments or a byte offset
    would make every occurrence unique, which is the same as not collapsing.
    """
    text = str(exc)
    if "thought_signature" in text:
        return "missing thought_signature on a function call (400)"
    if "RESOURCE_EXHAUSTED" in text or " 429" in text:
        return "rate limited (429)"
    # Anchored to how a status code is actually written, not any three digits:
    # a bare \b(4\d\d)\b matches the ":443" in an oauth2.googleapis.com
    # connection error and files every DNS blip as "API error 443".
    code = _re.search(r"(?:Error code:|['\"]code['\"]\s*:)\s*(\d{3})", text)
    if code:
        return f"API error {code.group(1)}"
    if "NameResolutionError" in text or "Failed to resolve" in text:
        return "DNS resolution failed"
    return text[:120]


def _log_api_failure(loop: str, model: str, exc: Exception,
                     turn: int | None = None, agent: str | None = None,
                     extra: str = "") -> None:
    """Record a model-call failure, naming the loop that made the call.

    Five `thought_signature` 400s between 2026-08-04 and 08-09 could not be
    attributed to a code path. Two of the five model-call sites — both in the
    streaming loop — logged nothing at all, and the SSE handler returned the
    error to the client without logging it, so the only trace of a web-app
    failure was the text the user saw. A failure nobody can locate is not a
    signal: every call site now names itself.

    The failure also becomes a quality event, so a *recurring* one reaches
    `DEV_BACKLOG.md` through the existing sync rather than living in journald
    where nothing re-reads it.

    `extra` carries per-occurrence diagnostics (message counts, turn state). It
    reaches the log and never the quality event: the sync collapses on the event
    detail, so a varying field there would make every occurrence its own item.
    """
    from core.router import log_model_error
    # The agent's NAME, never the record — same leak as _note_unsigned's 2026-08-15 fix. The
    # AgentRecord's repr carries `context_sections`, the whole assembled prompt, so the
    # f-string below wrote it to journald; and json.dumps() of it in write_quality_event
    # raised, so MODEL_CALL_FAILED was never written while an agent was current.
    who = agent or getattr(_tr.get_current_agent(), "agent", None) or "unknown"
    turn_s = f" turn={turn}" if turn is not None else ""
    extra_s = f" {extra}" if extra else ""
    logger.error(f"[model_error] loop={loop} agent={who} model={model}{turn_s}{extra_s} error={exc}")
    log_model_error(who, loop, model, f"{loop}{turn_s}{extra_s}: {exc}")
    try:
        from tools.logger import write_quality_event
        write_quality_event(
            event_type="MODEL_CALL_FAILED",
            source_agent=who,
            detail=f"{loop}: {_api_failure_signature(exc)}",
            session_id=datetime.now().strftime("%Y-%m-%d"),
        )
    except Exception:
        # Observability must never cost the caller its own error.
        pass


def _thought_signature_state(msg: object) -> str:
    """Classify an assistant tool-call message by whether Vertex signed its calls.

    Instrumentation only (DB-0810-12) — purely observational, never raises and
    never mutates the message. Vertex attaches the signature to each tool call
    as `extra_content["google"]["thought_signature"]`; the OpenAI SDK carries it
    as model_extra on the tool-call object, so it survives `model_copy()` and is
    absent *by construction* from any message rebuilt out of stream deltas.

    Returns "signed", "unsigned", "signed=i/n" (the known Vertex parallel-call
    bug: only tc0 gets one), "n/a" (no tool calls) or "unknown" (inspection
    failed — treated as no evidence either way, not as a signature).
    """
    try:
        tcs = msg.get("tool_calls") if isinstance(msg, dict) else getattr(msg, "tool_calls", None)
        if not tcs:
            return "n/a"
        signed = 0
        for tc in tcs:
            if isinstance(tc, dict):
                extra = tc.get("extra_content")
            else:
                extra = getattr(tc, "extra_content", None)
                if extra is None:
                    extra = (getattr(tc, "model_extra", None) or {}).get("extra_content")
            google = extra.get("google") if isinstance(extra, dict) else None
            if isinstance(google, dict) and google.get("thought_signature"):
                signed += 1
        if signed == 0:
            return "unsigned"
        if signed == len(tcs):
            return "signed"
        return f"signed={signed}/{len(tcs)}"
    except Exception:
        return "unknown"


def run_session_gemini_grounded(system_prompt: str, user_input: str,
                                tool_schemas: list[dict] | None = None,
                                tool_handlers: dict | None = None,
                                model: str | None = None) -> str:
    """
    Gemini session with Google Search grounding, for the Research Agent.

    Provides live web search with source citations, and — since 2026-08-04 — an optional
    bounded tool loop so Research can also call `fetch_url` on a page search cannot be
    pointed at.

    **Grounding and function calling coexist; this was tested, not assumed.** The received
    wisdom is that Gemini rejects `google_search` alongside `function_declarations`. On
    gemini-3.1-pro-preview via Vertex, search-only, functions-only and both-together all
    succeed. The only complaint is about *automatic* function calling, which is disabled
    here — the loop below is manual, matching every other provider path in this file.

    Why this changed: `research_agent.md` was given a `fetch_url` instruction on 2026-08-04
    while this function still passed no tools at all, so Research was told it held a
    capability it could not invoke. An agent in that state does not fail cleanly — it is
    liable to *claim* it read a page it never fetched, which is precisely the
    unretrieved-source problem `fetch_url` existed to fix.

    Without `tool_schemas` the behaviour is exactly as before: one call, no loop.
    Always appends a SOURCES: field to the response.
    """
    from google import genai
    from google.genai import types

    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = _vertex_location()
    if project:
        client = genai.Client(vertexai=True, project=project, location=location,
                              http_options=types.HttpOptions(timeout=_DEFAULT_CALL_TIMEOUT_S * 1000))
    else:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise EnvironmentError("GEMINI_API_KEY or GOOGLE_CLOUD_PROJECT must be set.")
        client = genai.Client(api_key=api_key,
                              http_options=types.HttpOptions(timeout=_DEFAULT_CALL_TIMEOUT_S * 1000))

    model_name = model or GEMINI_PRO_MODEL
    # Vertex AI does not accept the "models/" prefix — strip it if present.
    if project and model_name.startswith("models/"):
        model_name = model_name[len("models/"):]
    _note_model_called(model_name)

    tools = [types.Tool(google_search=types.GoogleSearch())]
    if tool_schemas:
        tools.extend(_to_gemini_tools(tool_schemas))

    # The set actually advertised to this agent, which is what the permission check in
    # dispatch_tool compares against. Derived here rather than passed in, so it cannot
    # drift from the schemas the model was shown.
    _allowed = {s["name"] for s in tool_schemas} if tool_schemas else None

    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        tools=tools,
        # Manual loop below, as on every other provider path. Left on, the SDK would
        # try to invoke callables itself and warn that declarations are incompatible.
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )

    contents = [types.Content(role="user", parts=[types.Part(text=user_input)])]
    sources: list[str] = []
    # The queries Gemini actually issued to Google Search. This is the only direct
    # evidence that retrieval happened at all: grounded search fires server-side and
    # produces zero tool calls, so nothing else in the trace distinguishes a genuinely
    # grounded answer from one written straight out of training knowledge.
    search_queries: list[str] = []
    text = ""
    # Low deliberately. Research fetches a page or two to check a source; it is not an
    # agentic browser, and an unbounded loop here would be a token sink on the one path
    # that already carries live search.
    max_turns = 4 if tool_schemas else 1

    for turn in range(1, max_turns + 1):
        _trace(f"[API] gemini-grounded/{model_name}  turn={turn}  waiting...")
        try:
            response = client.models.generate_content(
                model=model_name, contents=contents, config=config,
            )
        except Exception as _api_exc:
            _log_api_failure("gemini_grounded", model_name, _api_exc, turn=turn,
                             agent=getattr(_tr.get_current_agent(), "agent", None)
                             or "research_agent")
            raise

        # Token budget logging (native SDK field)
        if hasattr(response, "usage_metadata") and response.usage_metadata:
            input_tokens = getattr(response.usage_metadata, "prompt_token_count", 0) or 0
            output_tokens = getattr(response.usage_metadata, "candidates_token_count", 0) or 0
            thinking_tokens = _thinking_tokens_gemini(response.usage_metadata)
            if input_tokens > 8000:
                logger.warning(f"[token_budget] OVER_8K turn={turn} cumulative_input={input_tokens}")
            else:
                logger.info(f"[token_budget] turn={turn} cumulative_input={input_tokens}")
            # response.text raises when the turn's only content is a function_call
            # (no text part) — catch rather than let a trace-only read break the turn.
            try:
                _turn_text = response.text or ""
            except Exception:
                _turn_text = ""
            _tr.record_turn_tokens(_tr.get_current_agent(), turn, input_tokens, output_tokens, thinking_tokens,
                                   output_text=_turn_text)

        # Grounding sources accumulate across turns — a citation found on turn 1 is still
        # a source for the final answer even if turn 2 fetched a page directly.
        if response.candidates:
            gm = getattr(response.candidates[0], "grounding_metadata", None)
            if gm:
                # grounding_chunks is a real attribute that Gemini sometimes sets to
                # None (grounding_metadata present, no groundable chunks) rather than
                # omitting it — getattr's default only covers a missing attribute, so
                # `or []` is required to catch the None-valued case too.
                for chunk in getattr(gm, "grounding_chunks", None) or []:
                    web = getattr(chunk, "web", None)
                    if web and getattr(web, "uri", None) and web.uri not in sources:
                        sources.append(web.uri)
                # Same None-valued-attribute caveat as grounding_chunks above.
                for q in getattr(gm, "web_search_queries", None) or []:
                    if q and q not in search_queries:
                        search_queries.append(q)

        calls = getattr(response, "function_calls", None) or []
        if not calls or not tool_handlers:
            text = response.text or ""
            break

        contents.append(response.candidates[0].content)
        parts = []
        for call in calls:
            result = dispatch_tool(call.name, dict(call.args or {}), tool_handlers,
                                   _turn_num=turn, _allowed=_allowed)
            # A fetched page is its own source. Recording it here means the SOURCES
            # field reflects what was actually read, not only what search surfaced.
            if call.name == "fetch_url":
                url = (call.args or {}).get("url")
                if url and url not in sources:
                    sources.append(url)
            parts.append(types.Part.from_function_response(
                name=call.name, response={"result": result}))
        contents.append(types.Content(role="user", parts=parts))
    else:
        # Loop exhausted with the model still calling tools. Return what it last said
        # rather than nothing, and say so — a silent empty answer from Research reads
        # as "no information found", which is a different and misleading claim.
        text = (response.text or "").strip()
        text += ("\n\n[Note: stopped after the tool-call limit; this answer may be "
                 "incomplete.]")

    # Provenance is authored here and nowhere else. Before 2026-08-10 the model wrote
    # its own SOURCES: block into the text and this appended a second, honest one — so a
    # turn with zero retrieval carried both "SOURCES: Flightradar24, FlightAware ... (via
    # live web search)" and "SOURCES: training knowledge", and the Synthesizer believed
    # the specific, confident, fabricated one. A model's claim about its own retrieval is
    # not evidence of retrieval; only what the SDK reports back is.
    text = _strip_model_sources(text)

    if sources:
        sources_block = "\n".join(f"- {url}" for url in sources)
        text = f"{text}\n\nSOURCES ({len(sources)} retrieved):\n{sources_block}"
    elif search_queries:
        # The model searched and got nothing back, then answered anyway. WITHHOLD the
        # answer — do not merely label it.
        #
        # Labelling was the 2026-08-10 fix and it is not enough, proven live on
        # 2026-08-18: asked for the Southeastern line into London Bridge, two searches
        # returned zero sources, and this function handed the Synthesizer a fabricated
        # "good service overall" carrying the [RETRIEVAL: NONE] marker below. The
        # Synthesizer read the marker and *softened* rather than refused — "though I
        # don't have live confirmation on that right this minute" — which reads as a
        # caveat about staleness, implying a real status exists. Mike would have walked
        # to the station. A marker in prose is a suggestion to a model; the standing rule
        # here is that a guarantee lives in Python, so the body does not survive.
        #
        # SCOPED ON `search_queries`, DELIBERATELY, and this is the load-bearing part.
        # Zero sources with zero queries is a general-knowledge question the model
        # correctly answered from what it knows ("how should I structure a budget") —
        # untouched, because suppressing that would gut Research for no safety gain. A
        # query having been issued is the model's own judgement that the question needed
        # live checking; failing that check is what makes its answer inadmissible.
        # That distinction is already why _log_ungrounded_answer() counts the two apart.
        #
        # The replacement is a DIRECTIVE, not prose to be paraphrased: there is no
        # fabricated content left to soften, so the Synthesizer has nothing to hedge
        # with. It also supplies the refusal wording Mike asked for on 2026-08-18 —
        # say what he cannot have and why, without naming any mechanism
        # (CLAUDE.md § Discretion). ROADMAP.md § B4 owns the general case.
        _q = len(search_queries)
        logger.warning(
            f"[research_grounding] WITHHELD an unsourced answer — {_q} search(es), 0 sources. "
            f"Query: {user_input[:120]}"
        )
        _trace(f"[RESEARCH] withheld: {_q} search(es) returned no sources")
        text = (
            "RETRIEVAL FAILED — NO ANSWER IS AVAILABLE.\n"
            f"{_q} live search(es) were issued for this question and returned no usable "
            "sources, so there is nothing to report and nothing below to summarise.\n\n"
            "Tell the user plainly that you could not get current information on this, "
            "and what that means for them — that they will need to check it themselves. "
            "Do NOT state, estimate, hedge, or imply any answer to the original question: "
            "no status, no figure, no 'it appears', no 'as of my last information'. "
            "A softened guess is the failure this replaces. Name no mechanism, no tool "
            "and no source — say what is unavailable, not why in architectural terms."
        )
    else:
        text = f"{text}\n\n[RETRIEVAL: NONE — not checked against any live source]"

    _tr.record_retrieval(_tr.get_current_agent(), search_queries, sources)
    # Fires on "no sources", not "no queries". A search that ran and returned nothing
    # still leaves the answer resting on training knowledge, and that case is worth
    # counting *more* than the no-search case, not less: the model has already decided
    # the question needed checking, and is answering anyway.
    if not sources:
        _log_ungrounded_answer(user_input, search_queries)

    return text


def run_session_gemini_cached(system_prompt: str, user_input: str,
                               tool_schemas: list[dict], tool_handlers: dict,
                               model: str | None = None,
                               history: list[dict] | None = None,
                               attachments: list[dict] | None = None,
                               thinking_budget: int | None = None,
                               max_output_tokens: int | None = None) -> str:
    """
    Gemini session with Vertex context caching via the native SDK.

    On the first call for a given system prompt, creates a Vertex CachedContent object
    on a sliding _VERTEX_CACHE_TTL_MINUTES expiry and stores the name in
    _vertex_cache_registry. Subsequent calls for the same prompt hit the cache — the
    system prompt tokens are not re-billed or re-processed at full cost — and the expiry
    is slid forward after the response, never before it (_refresh_vertex_cache).

    Falls back to run_session_gemini (OpenAI-compat, uncached) when:
    - GOOGLE_CLOUD_PROJECT is not set (not on Vertex)
    - Cache creation fails (model doesn't support caching, content below minimum, etc.)
    - Native loop raises (e.g. thought_signature bug on rare parallel-tool escalations) —
      which it does only before any tool has run; a failure after one ends the turn with
      what was said, so neither the rebuild below nor the fallback can repeat a write
    """
    # The same budget and ceiling on every way out of this function. The compat fallbacks and
    # the cache rebuild below dropped them until 2026-12-01, so a fallback round ran on the flat
    # 4,096 ceiling the budget exists to lift (the Coordinator's cut routing package).
    _compat_limits = {"max_output_tokens": max_output_tokens or _max_output_tokens(thinking_budget),
                      "thinking_budget": thinking_budget}
    # Passed on only when set, so the native loop's own default applies otherwise.
    _ceiling_kwarg = {"max_output_tokens": max_output_tokens} if max_output_tokens else {}
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    if not project:
        return run_session_gemini(system_prompt, user_input, tool_schemas, tool_handlers, model, history,
                                  **_compat_limits)

    model_name = model or GEMINI_PRO_MODEL
    if model_name.startswith("models/"):
        model_name = model_name[len("models/"):]

    client = _get_vertex_native_client()
    if client is None:
        return run_session_gemini(system_prompt, user_input, tool_schemas, tool_handlers, model, history,
                                  **_compat_limits)

    cached_content_name = _get_or_create_vertex_cache(client, system_prompt, model_name, tool_schemas)

    try:
        result = _run_gemini_native_loop(
            client, model_name, system_prompt, user_input,
            tool_schemas, tool_handlers,
            history=history,
            cached_content=cached_content_name,
            attachments=attachments,
            thinking_budget=thinking_budget,
            **_ceiling_kwarg,
        )
        _refresh_vertex_cache(client, cached_content_name, model_name)
        return result
    except Exception as e:
        from core.router import log_model_error
        _agent = _tr.get_current_agent() or "unknown"

        # A cache can vanish before its recorded expiry (deleted, or the project
        # evicted it). Drop the dead entry and rebuild once, rather than running
        # uncached for the rest of the process lifetime.
        if cached_content_name and _is_cache_not_found(e):
            _evict_vertex_cache(cached_content_name)
            logger.info(f"[vertex_cache] {cached_content_name} not found — evicted, rebuilding once")
            try:
                fresh = _get_or_create_vertex_cache(client, system_prompt, model_name, tool_schemas)
                result = _run_gemini_native_loop(
                    client, model_name, system_prompt, user_input,
                    tool_schemas, tool_handlers,
                    history=history,
                    cached_content=fresh,
                    attachments=attachments,
                    thinking_budget=thinking_budget,
                    **_ceiling_kwarg,
                )
                _refresh_vertex_cache(client, fresh, model_name)
                return result
            except Exception as retry_exc:
                e = retry_exc

        logger.warning(f"[vertex_cache] native loop failed ({e}) — falling back to compat")
        log_model_error(_agent, "gemini-cached", model_name, f"native loop failed, fell back to compat: {e}")
        return run_session_gemini(system_prompt, user_input, tool_schemas, tool_handlers, model, history,
                                  **_compat_limits)


def _history_attachment_note(attachments: list[dict] | None) -> str:
    """The trace of an attachment that survives into later turns — its name, not its bytes."""
    if not attachments:
        return ""
    return " [attached: " + ", ".join(a["name"] for a in attachments) + "]"


def _gemini_user_parts(types, user_input: str, attachments: list[dict] | None) -> list:
    """
    Build the parts of the user's turn: attached file bytes first, then the text.

    Files lead deliberately. The instruction that accompanies them is nearly always
    *about* them ("what is this?", "read this and tell me the date"), and a question
    placed after the thing it refers to needs no antecedent resolving.

    Attachments ride in the per-turn content, never in the cached content — the
    Vertex cache is keyed on the system prompt and tool schemas, so a file here
    cannot disturb it (see _get_or_create_vertex_cache).
    """
    parts = [
        types.Part.from_bytes(data=data, mime_type=mime)
        for data, mime in attachments_mod.load_parts(attachments or [])
    ]
    parts.append(types.Part(text=user_input))
    return parts


# Thinking cap for the Synthesizer — insurance, not economy ([DB-0827-02], decided
# 2026-08-27). The probe (archive/plans/synthesizer_thinking_probe_2026-08-27.md)
# measured 105 live replies with max thinking 3,930 — later shown to be the shared
# output ceiling, not the model's range (see _REPLY_OUTPUT_TOKENS). Before this, no
# thinking_config existed anywhere in the codebase. Do not lower this for cost; the
# probe put the whole exposure at ~$0.26/day, measured UNDER that ceiling — with it
# lifted, per-round thinking can run to ~2× that. A
# latency-motivated cap (1,024–1,536) would touch 60–85% of replies and is a
# quality experiment, not a config edit.
# **On gemini-3.8-flash this is a target, not a bound** (probed 2026-10-26: budget 1,024
# thought 2,664; budget 4,096 with room thought 5,673). The hard bound is max_output_tokens.
_SYNTH_THINKING_BUDGET = 4096

# Visible reply room, ON TOP of the thinking budget. **Thinking and the reply share one
# max_output_tokens ceiling on Gemini 3.x** — the probe's "3,930 max, no tail" was that
# ceiling, not the model's range: 09-17 → 10-26, every capped Synthesizer round read
# thinking + output = 4,092 ± 5 at max_output_tokens=4096 (~1 round in 4, up to 9 a day).
# The reply was left ~160 tokens: cut mid-sentence, a [CONTEXT] block cut so the tracker
# never updated, thinking or prompt text emitted as the reply, or nothing at all
# (_NO_REPLY_LINE). Output is billed as produced, so the headroom costs only what is said.
# Not 2,048: the budget overruns (above), and a probe at budget 4,096 used 6,158 in total.
# Ceiling 8,192 bounds a runaway round at ~$0.03 (3.8-flash output $3.75/M).
_REPLY_OUTPUT_TOKENS = 4096

# Thinking budget for the Coordinator — the Synthesizer's fix, applied to the routing package.
# Until 2026-12-01 the Coordinator ran with no thinking_config, so its thinking and its package
# shared the flat 4,096 ceiling. Live A4 pipeline runs that day (sarah_chen, 21:58 and 21:59)
# thought 3,809 and 3,930, were cut at MAX_TOKENS, SPECIALISTS_TO_CALL was lost mid-JSON and
# the turn ran with no specialist at all — no medication check, no clinical flags — silently.
# With a budget the package keeps _REPLY_OUTPUT_TOKENS of its own on top (_max_output_tokens:
# ceiling 7,168). 3,072 from the measured range: 89 earlier local Coordinator rounds thought
# P50 0, P90 1,252, P95 1,594, max ~2,000 (total under 2,600) — so 3,072 covers every normal
# round with ~50% headroom and still bounds a runaway (on Gemini 3.x the budget is a target the
# model can overshoot; the hard bound is the ceiling). Output is billed only as produced: the
# headroom costs nothing on a normal round. A request parameter, not cached content — the
# cached prefix and its key are untouched (_run_gemini_native_loop's _think_kwarg).
_COORD_THINKING_BUDGET = 3072
# One retry when the package is cut anyway with no parseable SPECIALISTS_TO_CALL
# (_run_coordinator). Small on purpose: the first attempt has just shown long thinking does
# not finish, and the retry's job is a complete package, not a deeper one.
_COORD_RETRY_THINKING_BUDGET = 512
# The retry keeps the FIRST attempt's output ceiling (12-02 review A4): only thinking is cut, so
# the package gets more room of its own than the first attempt had, never less.
# _max_output_tokens(512) would have been 4,608 — a smaller ceiling than the 7,168 the package
# had just been cut at.
_COORD_RETRY_OUTPUT_TOKENS = _REPLY_OUTPUT_TOKENS + _COORD_THINKING_BUDGET
# The cached-path agents that carry a thinking budget. Everyone else on that path (the eight
# _CACHED_SPECIALISTS) still shares the flat 4,096 ceiling until a trace shows them cut —
# _note_thinking_cap_hit now records that for a budget-less call too.
_CACHED_THINKING_BUDGETS = {"synthesizer": _SYNTH_THINKING_BUDGET,
                            "coordinator": _COORD_THINKING_BUDGET}


# Agents on the plain (OpenAI-compat) path whose thinking alone can fill 4,096 tokens. The
# day planner's Stage B smoke test, 2026-10-27: three runs of 3,928–3,930 thinking + ~163 out
# against max_tokens 4,096 — every placement JSON cut mid-line. Same ceiling as the
# Synthesizer's (_REPLY_OUTPUT_TOKENS + its budget); billed only as produced. Specialists stay
# at 4,096 until a trace shows them hitting it — this path does not yet record their thinking.
# Raised to 16,384 the same day (Mike): on the live day both reshuffles were cut again at
# ~7,800 thinking + output = 8,188. Worst case ~$0.06 a reshuffle (≤ 12 a day, ~$0.72); typical
# is what it produces. If it is still cut at 16,384, the answer is a thinking cap, not more room.
# project_planner (goal–task network phase 2): a dozen dated steps is ~1.5k tokens of JSON, and
# a cut-off reply is a wasted call plus its retry — same room as the day planner, billed as produced.
# pattern_miner (Stage 4 #20, Fable review C): the weekly report is several five-field blocks at
# each of three scales — a cut-off report is never stored (tools/pattern_report), so a ceiling it
# can hit is a lost week. Once a week, billed as produced.
_WIDE_OUTPUT_AGENTS = {"day_planner": 16384, "project_planner": 16384, "pattern_miner": 16384}

# It was (Mike, 2026-10-28): 1 of 6 live reshuffles at 16,384 still ran out — 15,726 thinking +
# 654 out — and the two longest-thinking runs were the reject and the cut-off, so the cap targets
# the failure, not just cost. Probe on the VM: 6,000 → 3/3 valid, thinking 3.1k–4.2k, ~28 s;
# 1,024 → thinking 0, so Vertex compat honours it. The 16,384 ceiling stays: 3.8 Flash overshoots
# a budget on the native path (1,024 → 2,664, 2026-10-26).
# Then 0 (Mike, same day), on a head-to-head with one essential the code plan could not place,
# 3 runs each on the real day: 6,000 fitted it 0/3 (dropped it as "no room", 43–84 s, ~$0.03);
# 0 fitted it 2/3 (4–9 s, ~$0.005); Flash-Lite 1/3. Thinking made it cautious, not better. Nine
# runs on one day — judged on live use against the 16,384 week (3 of 6 applied); revert to 6,000
# if fewer apply or more essentials go unplaced.
# project_planner: 4,096 — planning backwards from a deadline benefits from some thinking, and the
# cap is what holds a call near the ~$0.02 named beside `project_plans_per_day` (day_plan.yaml).
# task_judge (ranking § 16): 1,024 — weighing a list against stated values needs little, and the
# cap holds a call near the ~$0.01 named beside `task_judge_calls_per_day`.
# pattern_miner (Stage 4 #20, Fable review): 6,144 — of its 16,384 output ceiling, so at least
# 10,240 tokens stay for the report itself (three scales of five-field blocks run ~3–6k). Without
# a cap the thinking could spend the ceiling and the report would be cut — and a cut report is
# never stored. Once a week, billed as produced.
_PLAIN_THINKING_CAPS = {"day_planner": 0, "project_planner": 4096, "task_judge": 1024,
                        "pattern_miner": 6144}


# [DB-1026-01] A reply round that ends MAX_TOKENS with no tool call did not finish: its text
# is whatever the model emitted when the ceiling cut it. Live 2026-10-28 18:35 a scheduled
# check-in thought 7,865 of 8,192 and the 323 tokens left were a fragment of its own prompt
# ("ALREADY ASKED AND STILL UNANSWERED — DO NOT ASK THESE AGAIN…"), delivered as the reply.
# Such a round is replaced by _final_reply_round(); on the streaming path the text already
# shown is withdrawn through the sentinel below, which run_pipeline_session_stream turns into
# [RETRACT_WITH]. The sentinel never reaches a client: the pipeline intercepts it first.
_FINAL_ROUND_THINKING_BUDGET = 1024
_REPLACE_REPLY_SENTINEL = "\x00[REPLACE_REPLY]\x00"


def _max_output_tokens(thinking_budget: int | None) -> int:
    return _REPLY_OUTPUT_TOKENS + (thinking_budget or 0)


def _finish_name(reason) -> str:
    """A google-genai FinishReason as a plain string for the trace ("" when absent)."""
    return "" if reason is None else str(getattr(reason, "name", reason))

# Reply-path limits (archive/plans/reply_latency_plan_2026-10-24.md § 3). Until these existed
# no model call anywhere had a timeout: on 2026-10-24 one Synthesizer call waited 586 s and the
# reply never arrived, and a turn that spent all eight rounds on tool calls came back blank.
#
# 75 s is the P99 of the month's single-round calls (692 calls, 09-25 → 10-24: P50 6 s, P95 37 s,
# P99 73 s) — Mike: "set the timeout to the P99 of calls, so we don't interrupt calls that are
# just longer than average". Applied per request to the Synthesizer only. google-genai also
# sends it as X-Server-Timeout, so it bounds the call server-side, not just each read gap.
# Re-measure when the reasoning model changes.
_SYNTH_CALL_TIMEOUT_MS = 75_000
# Everyone else: a ceiling above every call observed in the month (max 175 s), so no long
# scheduled job loses its tail. It exists only so that nothing can wait forever.
_DEFAULT_CALL_TIMEOUT_S = 300
# From 8. With redundant re-reads gone a real turn needs 1–2 rounds, and hitting the cap now
# ends in a reply (_final_reply_round), never in silence.
_SYNTH_MAX_ROUNDS = 4
# One retry of a round that failed on capacity before producing anything — Google's guidance
# for Dynamic Shared Quota 429s is retry with backoff (the 429 reflects shared load, not a
# limit on this project).
_CAPACITY_RETRY_PAUSE_S = 2.0
# Set on the bound turn by run_pipeline_session_stream, counted from when the message arrived:
# past it no new Synthesizer round starts and the turn answers from what it has. 150 s is the
# P99 of a whole Synthesizer step (105 s) plus margin; scheduled sessions (evening close, the
# weekly review) are legitimately longer. A hard ceiling that abandons a running turn was
# designed and withdrawn in review (plan § 3.1): with no per-persona lock, an abandoned turn
# keeps writing into the next one.
_TURN_SOFT_DEADLINE_KEY = "soft_deadline"
_USER_SOFT_DEADLINE_S = 150
_SCHEDULED_SOFT_DEADLINE_S = 240

# B4's consequence wording (Stage 2 #10): code states the consequence and the posture, the
# Synthesizer says it in its own words — the same rule as _unavailable_notice. Also serves the
# MAX_TOKENS replacement round, where the last sentence is harmless.
_FINAL_REPLY_PROMPT = ("Your tool budget for this turn is spent. Reply to the user now, from "
                       "what has been done so far. Do not call tools. If something you set out "
                       "to check or do is still not done, say so in one plain sentence — what "
                       "is still unchecked or undone, never why, and never how you work.")


def _note_round_cap(max_iterations: int, last_calls: list) -> None:
    """Record that the round cap ended a Synthesizer reply (Stage 2 #10). Names the last
    round's tools, and run_subagent's `agent_name` values (specialist names, never user
    content). Once per request (write_quality_event's per-trace dedup); not one of the
    no-user-words refused types, so a scheduled turn records it too. Never raises."""
    try:
        rec = _tr.get_current_agent()
        if getattr(rec, "agent", "") != "synthesizer":
            return
        names: list[str] = []
        for fc in last_calls or []:
            name = str(getattr(fc, "name", "") or "")
            if name == "run_subagent":
                args = getattr(fc, "args", None) or {}
                target = str(args.get("agent_name") or args.get("agent") or "").strip()
                name = f"run_subagent({target})" if target else name
            if name and name not in names:
                names.append(name)
        from tools.logger import write_quality_event
        write_quality_event(
            event_type="CHAIN_LIMIT_REACHED",
            source_agent="synthesizer",
            detail=(f"reply reached the {max_iterations}-round tool limit; last round called: "
                    f"{', '.join(names) or 'unknown'}"),
            session_id=datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        )
    except Exception as exc:  # noqa: BLE001 — instrumentation never costs a reply
        logger.warning(f"[reply_limits] CHAIN_LIMIT_REACHED not recorded: {exc}")
_NO_REPLY_LINE = ("I did what I could on that, but couldn't finish the reply — ask me again "
                  "if you need the details.")
_CUT_REPLY_LINE = ("\n\n(I lost the connection partway through — ask me to finish if you "
                   "need the rest.)")


def _is_capacity_error(exc: BaseException) -> bool:
    """A failure that says "the serving side is busy or slow", where one retry is the right
    answer and a fallback to the uncached compat path (same Vertex pool) is not: timeouts,
    429 / 503 / 504, and a connection dropped mid-read. Matched by type name and status so it
    covers google-genai (httpx underneath) and the openai SDK without importing either here."""
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    if code in (429, 503, 504):
        return True
    names = {c.__name__ for c in type(exc).__mro__}
    return bool(names & {"TimeoutException", "ReadTimeout", "ConnectTimeout", "WriteTimeout",
                         "PoolTimeout", "RemoteProtocolError", "ReadError",
                         "APITimeoutError", "RateLimitError", "TimeoutError"})


def _past_soft_deadline() -> bool:
    turn = _turn.current() or {}
    deadline = turn.get(_TURN_SOFT_DEADLINE_KEY)
    return bool(deadline) and time.monotonic() >= deadline


def _note_thinking_cap_hit(thinking_budget: int | None, thinking_tokens: int,
                           output_tokens: int, turn_num: int,
                           ceiling: int | None = None) -> None:
    """
    Record a quality event when a reply was cut at the output ceiling.

    Keyed on the HARD ceiling (thinking + output), not the thinking budget: on
    gemini-3.8-flash the budget is a target the model overshoots (probed 2026-10-26),
    so a budget-keyed event would fire on replies that were never cut. Before that
    date this keyed on the budget and never fired — the shared 4,096 ceiling stopped
    thinking at ~3,930. The 64-token margin covers counts reported just under the
    ceiling. Never raises: a telemetry write must not take down a live reply.

    Fires with NO budget too (2026-12-01): a call without one shares the flat 4,096 ceiling,
    which is exactly where the Coordinator's routing package was being cut — and this returned
    early on `not thinking_budget`, so the cut was invisible.
    """
    ceiling = ceiling or _max_output_tokens(thinking_budget)
    if thinking_tokens + output_tokens < ceiling - 64:
        return
    try:
        from tools.logger import write_quality_event
        rec = _tr.get_current_agent()
        agent = getattr(rec, "agent", "") or "unknown"
        why = (f"Thinking overshoots its {thinking_budget} budget on this model"
               if thinking_budget else
               "No thinking budget is set on this call, so thinking and the reply share it")
        write_quality_event(
            "THINKING_CAP_HIT",
            source_agent=agent,
            detail=(f"reply cut at the {ceiling}-token output ceiling (thinking "
                    f"{thinking_tokens} + reply {output_tokens}, turn {turn_num}). "
                    f"{why}; check whether the reply arrived whole."),
        )
        logger.warning(f"[thinking_cap] {agent} cut at ceiling={ceiling} "
                       f"thinking={thinking_tokens} output={output_tokens} turn={turn_num}")
    except Exception:
        logger.warning("[thinking_cap] failed to record cap-hit quality event", exc_info=True)


def _run_gemini_native_loop(client, model_name: str,
                             system_prompt: str, user_input: str,
                             tool_schemas: list[dict], tool_handlers: dict,
                             history: list[dict] | None = None,
                             max_iterations: int = 8,
                             cached_content: str | None = None,
                             attachments: list[dict] | None = None,
                             thinking_budget: int | None = None,
                             max_output_tokens: int | None = None) -> str:
    """
    Agentic loop using the google-genai native SDK.

    Replicates _openai_compat_loop behaviour for the Gemini path: multi-turn
    contents list, tool dispatch (sequential + parallel for _PARALLEL_TOOLS),
    token budget logging, and AI_TRACE markers.

    cached_content: Vertex CachedContent resource name. When provided, the system
    prompt is served from cache — system_instruction is omitted from GenerateContentConfig.

    thinking_budget: per-request thinking-token cap (types.ThinkingConfig). Rides
    the request, not the cache — it cannot split or invalidate a cache entry.

    max_output_tokens: the hard ceiling when a caller sets it apart from the budget (the
    Coordinator's retry keeps its first ceiling with a smaller budget); else
    _max_output_tokens(thinking_budget).
    """
    _note_model_called(model_name)
    _ceiling = max_output_tokens or _max_output_tokens(thinking_budget)

    # The schemas handed to this runner are already filtered to what this
    # agent was granted, so they double as the permission set — no separate
    # lookup, and no way for the two to drift apart.
    _allowed_names = {s['name'] for s in tool_schemas} if tool_schemas else set()
    from google.genai import types

    gemini_tools = _to_gemini_tools(tool_schemas)
    _tools_kwarg = {"tools": gemini_tools} if gemini_tools else {}
    # Per-request generation setting — unlike tools/system_instruction it is NOT
    # baked into the cache, so it applies identically on both branches below.
    _think_kwarg = (
        {"thinking_config": types.ThinkingConfig(thinking_budget=thinking_budget)}
        if thinking_budget is not None else {}
    )
    if cached_content:
        # Tools and system_instruction are baked into the cache — must not repeat them here.
        config = types.GenerateContentConfig(
            cached_content=cached_content,
            max_output_tokens=_ceiling,
            **_think_kwarg,
        )
    else:
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=_ceiling,
            **_tools_kwarg,
            **_think_kwarg,
        )

    contents: list = []
    if history:
        for msg in history:
            role = "user" if msg["role"] == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part(text=msg["content"])]))
    contents.append(types.Content(role="user", parts=_gemini_user_parts(types, user_input, attachments)))

    cumulative_input_tokens = 0
    result = ""
    # Any tool run, in any round (2026-11-05 review, finding 15 — the stream twin's 10-24 rule).
    # Once one has, raising would hand the turn to run_session_gemini_cached's rebuild-and-retry
    # or its compat fallback, which re-run it from the top: every write in rounds 1..N-1 twice.
    dispatched = False

    for turn_num in range(1, max_iterations + 1):
        _trace(f"[API] gemini-native/{model_name}  turn={turn_num}  waiting...")
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=config,
            )
        except Exception as e:
            if not dispatched:
                raise   # nothing done yet: the caller's retry or fallback is safe
            from core.router import log_model_error
            _who = getattr(_tr.get_current_agent(), "agent", None) or "unknown"
            logger.warning(f"[vertex_cache] native round {turn_num} failed after tools ran "
                           f"(agent={_who}) — turn ended, not replayed: {e}")
            log_model_error(_who, "gemini-native", model_name,
                            f"round {turn_num} failed after tools ran, turn ended: {e}")
            # What the stream twin does: keep what was said and say it was cut, or say that
            # the reply could not be finished. What the tools did is on the trace either way,
            # which is where the ACTIONS block reads it from.
            result = result + _CUT_REPLY_LINE if result else _NO_REPLY_LINE
            if history is not None:
                history.append({"role": "user", "content": user_input})
                history.append({"role": "assistant", "content": result})
            return result

        if hasattr(response, "usage_metadata") and response.usage_metadata:
            input_tokens = getattr(response.usage_metadata, "prompt_token_count", 0) or 0
            output_tokens = getattr(response.usage_metadata, "candidates_token_count", 0) or 0
            thinking_tokens = _thinking_tokens_gemini(response.usage_metadata)
            _note_thinking_cap_hit(thinking_budget, thinking_tokens, output_tokens, turn_num,
                                   ceiling=_ceiling)
            cache_read = getattr(response.usage_metadata, "cached_content_token_count", 0) or 0
            cumulative_input_tokens += input_tokens
            _cache_suffix = f" cache_read={cache_read}" if cache_read else ""
            if cumulative_input_tokens > 8000:
                logger.warning(f"[token_budget] OVER_8K turn={turn_num} cumulative_input={cumulative_input_tokens}{_cache_suffix}")
                _trace(f"[TOKEN] turn={turn_num} input={input_tokens} cumulative={cumulative_input_tokens}{_cache_suffix} ⚠ OVER_8K")
            else:
                logger.info(f"[token_budget] turn={turn_num} cumulative_input={cumulative_input_tokens}{_cache_suffix}")
                _trace(f"[TOKEN] turn={turn_num} input={input_tokens} cumulative={cumulative_input_tokens}{_cache_suffix}")

        model_content = response.candidates[0].content
        contents.append(model_content)

        function_calls = []
        text_parts = []
        for part in model_content.parts:
            if part.function_call:
                function_calls.append(part.function_call)
            elif part.text:
                text_parts.append(part.text)

        if hasattr(response, "usage_metadata") and response.usage_metadata:
            _tr.record_turn_tokens(_tr.get_current_agent(), turn_num, input_tokens, output_tokens, thinking_tokens,
                                   output_text="\n".join(text_parts), cached_tokens=cache_read,
                                   finish_reason=_finish_name(response.candidates[0].finish_reason))

        # Capture text even when tool calls are also present — Gemini can emit text
        # and function_call in the same response. Without this, the user-facing text
        # from a "write_context_tracker + respond" turn gets silently discarded.
        if text_parts:
            result = "\n".join(text_parts)

        if not function_calls:
            if history is not None:
                history.append({"role": "user", "content": user_input})
                history.append({"role": "assistant", "content": result})
            return result

        dispatched = True
        result_parts = []
        parallel_calls = []
        for fc in function_calls:
            if fc.name in _PARALLEL_TOOLS:
                parallel_calls.append(fc)
            else:
                res = dispatch_tool(fc.name, fc.args, tool_handlers, _turn_num=turn_num, _allowed=_allowed_names)
                result_parts.append(
                    types.Part.from_function_response(name=fc.name, response={"result": res})
                )

        if parallel_calls:
            _parent_trace = _tr.get_trace()
            _parent_depth = _tr.get_subagent_depth()   # thread-local since 2026-10-28
            # [DB-0827-01] Thread-local like the trace, and propagated for the same reason:
            # the decline guard fails closed on a thread with no turn, so a worker without
            # this would suppress a re-proposal the user themselves asked for.
            _parent_turn = _turn.current()
            _parent_agent = _tr.get_current_agent()
            _parent_persona = current_persona()
            def _make_gemini_dispatch(fc_name, fc_args, handlers, turn):
                def _worker():
                    _tr.set_trace(_parent_trace)
                    _tr.set_subagent_depth(_parent_depth)
                    _tr._set_current_agent(_parent_agent)
                    _turn.adopt(_parent_turn)
                    with (persona_scope(_parent_persona) if _parent_persona else nullcontext()):
                        return dispatch_tool(fc_name, fc_args, handlers,
                                            _agent_rec=_parent_agent, _turn_num=turn, _allowed=_allowed_names)
                return _worker
            with ThreadPoolExecutor() as executor:
                future_to_fc = {
                    executor.submit(_make_gemini_dispatch(fc.name, fc.args, tool_handlers, turn_num)): fc
                    for fc in parallel_calls
                }
                for future in as_completed(future_to_fc):
                    fc = future_to_fc[future]
                    try:
                        res = future.result()
                    except Exception as e:
                        res = f"Error: {e}"
                    result_parts.append(
                        types.Part.from_function_response(name=fc.name, response={"result": res})
                    )

        contents.append(types.Content(role="user", parts=result_parts))

    if history is not None:
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": result})
    return result


def _run_gemini_native_stream(client, model_name: str,
                              system_prompt: str, user_input: str,
                              tool_schemas: list[dict], tool_handlers: dict,
                              history: list[dict] | None = None,
                              max_iterations: int = 8,
                              cached_content: str | None = None,
                              attachments: list[dict] | None = None,
                              thinking_budget: int | None = None,
                              call_timeout_ms: int | None = None) -> Iterator[str]:
    """
    Streaming sibling of _run_gemini_native_loop — Option A of the 2026-08-18 caching fix.

    **It always ends with something said, and never re-runs a tool** (2026-10-24, reply
    latency plan § 3). A round that fails on capacity before producing anything is retried
    once; one that fails after showing text keeps the text and adds _CUT_REPLY_LINE; a turn
    that runs out of rounds, or reaches the turn's soft deadline, gets one tools-off final
    round (_final_reply_round) and, failing that, _NO_REPLY_LINE. It raises only when nothing
    has been dispatched or shown and the error is not capacity — the one case where the
    caller's compat fallback cannot repeat a side effect.

    Yields text as it arrives while keeping `cached_content`, which is the combination
    the interactive path could not previously have: it streamed by opting out of the
    cache, or cached by giving up the stream.

    **No blocking replay, unlike _openai_compat_stream — measured, not assumed.**
    That function re-issues each tool turn non-streaming purely to obtain a Vertex
    `thought_signature`, because OpenAI-compat stream deltas carry none. The native
    SDK does: a streamed `function_call` part arrives with its signature attached
    (probed 2026-08-18, 6,330 bytes on a live call), so the accumulated turn is
    appended directly and the extra round trip does not exist here. **If a
    thought_signature 400 ever appears on this path, that premise is what broke** —
    check the parts being appended before looking anywhere else.

    Two behaviours deliberately match _openai_compat_stream rather than
    _run_gemini_native_loop, because this replaces the former on the user's path:
    text from a tool-call turn is yielded as it arrives (the blocking loop discards
    all but the final turn's text, which a stream cannot do — nothing can be
    un-yielded), and the caller sees one concatenated stream.

    Time-to-first-token is dominated by thinking, not by this function: 14.89s of a
    19.78s generation elapsed before the first delta on a live probe. Streaming
    shortens no silence; it lets the answer arrive progressively once it starts.
    """
    _note_model_called(model_name)
    _allowed_names = {s['name'] for s in tool_schemas} if tool_schemas else set()
    from google.genai import types

    gemini_tools = _to_gemini_tools(tool_schemas)
    # Per-request setting, not part of the cache — see _run_gemini_native_loop.
    _think_kwarg = (
        {"thinking_config": types.ThinkingConfig(thinking_budget=thinking_budget)}
        if thinking_budget is not None else {}
    )
    # Per request, so only this call carries the Synthesizer's P99 timeout; the shared client's
    # default (_DEFAULT_CALL_TIMEOUT_S) covers every other agent.
    _timeout_kwarg = (
        {"http_options": types.HttpOptions(timeout=call_timeout_ms)}
        if call_timeout_ms else {}
    )
    if cached_content:
        # Tools and system_instruction are baked into the cache — must not repeat them.
        config = types.GenerateContentConfig(
            cached_content=cached_content,
            max_output_tokens=_max_output_tokens(thinking_budget),
            **_think_kwarg,
            **_timeout_kwarg,
        )
    else:
        config = types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=_max_output_tokens(thinking_budget),
            **({"tools": gemini_tools} if gemini_tools else {}),
            **_think_kwarg,
            **_timeout_kwarg,
        )

    contents: list = []
    if history:
        for msg in history:
            role = "user" if msg["role"] == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part(text=msg["content"])]))
    contents.append(types.Content(role="user", parts=_gemini_user_parts(types, user_input, attachments)))

    cumulative_input_tokens = 0
    result = ""
    emitted = False       # any text shown to the user, in any round
    dispatched = False    # any tool run, in any round — "nothing emitted" is not "nothing done"
    ended_on_deadline = False   # #10: the soft deadline, not the round cap, ended the loop
    last_round_text = ""        # the LAST round's text only — `result` carries earlier rounds
    shown_rounds: list[str] = []  # every round's streamed text, in order: what the user saw
    last_calls: list = []       # the last round's function calls, for CHAIN_LIMIT_REACHED

    def _finish(text: str) -> None:
        if history is not None:
            history.append({"role": "user", "content": user_input})
            history.append({"role": "assistant", "content": text})

    for turn_num in range(1, max_iterations + 1):
        if turn_num > 1 and _past_soft_deadline():
            logger.warning(f"[reply_limits] soft deadline reached before round {turn_num}")
            ended_on_deadline = True
            break
        _trace(f"[API] gemini-native-stream/{model_name}  turn={turn_num}  streaming...")

        function_calls = []
        fc_parts: list = []
        text_parts: list[str] = []
        usage = None
        finish = None

        attempt = 0
        while True:
            got_part = False
            try:
                for chunk in client.models.generate_content_stream(
                    model=model_name, contents=contents, config=config,
                ):
                    if getattr(chunk, "usage_metadata", None):
                        usage = chunk.usage_metadata
                    if not chunk.candidates:
                        continue
                    finish = getattr(chunk.candidates[0], "finish_reason", None) or finish
                    cand_content = chunk.candidates[0].content
                    if cand_content is None or not cand_content.parts:
                        continue
                    for part in cand_content.parts:
                        if getattr(part, "function_call", None):
                            got_part = True
                            function_calls.append(part.function_call)
                            fc_parts.append(part)   # keep the ORIGINAL part — it carries the signature
                        elif getattr(part, "text", None):
                            got_part = True
                            emitted = True
                            text_parts.append(part.text)
                            yield part.text
                break
            except Exception as e:
                capacity = _is_capacity_error(e)
                if capacity and not got_part and attempt == 0:
                    attempt += 1
                    logger.warning(f"[reply_limits] round {turn_num} capacity failure ({e}) — "
                                   f"retrying once in {_CAPACITY_RETRY_PAUSE_S:.0f}s")
                    time.sleep(_CAPACITY_RETRY_PAUSE_S)
                    usage = None
                    finish = None
                    continue
                if not capacity and not emitted and not dispatched:
                    raise   # nothing done yet: the caller's compat fallback is safe
                from core.router import log_model_error
                log_model_error(_tr.get_current_agent() or "unknown", "gemini-native-stream",
                                model_name, f"round {turn_num} failed, turn ended: {e}")
                shown = result + "".join(text_parts)
                if text_parts:
                    yield _CUT_REPLY_LINE
                    _finish(shown + _CUT_REPLY_LINE)
                elif shown:
                    _finish(shown)
                else:
                    yield _NO_REPLY_LINE
                    _finish(_NO_REPLY_LINE)
                return

        if usage is not None:
            input_tokens = getattr(usage, "prompt_token_count", 0) or 0
            output_tokens = getattr(usage, "candidates_token_count", 0) or 0
            thinking_tokens = _thinking_tokens_gemini(usage)
            _note_thinking_cap_hit(thinking_budget, thinking_tokens, output_tokens, turn_num)
            cache_read = getattr(usage, "cached_content_token_count", 0) or 0
            cumulative_input_tokens += input_tokens
            _cache_suffix = f" cache_read={cache_read}" if cache_read else ""
            if cumulative_input_tokens > 8000:
                logger.warning(f"[token_budget] OVER_8K turn={turn_num} cumulative_input={cumulative_input_tokens}{_cache_suffix}")
                _trace(f"[TOKEN] turn={turn_num} input={input_tokens} cumulative={cumulative_input_tokens}{_cache_suffix} ⚠ OVER_8K")
            else:
                logger.info(f"[token_budget] turn={turn_num} cumulative_input={cumulative_input_tokens}{_cache_suffix}")
                _trace(f"[TOKEN] turn={turn_num} input={input_tokens} cumulative={cumulative_input_tokens}{_cache_suffix}")
            _tr.record_turn_tokens(_tr.get_current_agent(), turn_num, input_tokens, output_tokens,
                                   thinking_tokens, output_text="".join(text_parts),
                                   cached_tokens=cache_read, finish_reason=_finish_name(finish))

        # Whitespace-only text is no text (Fable review of Stage 4 Step 0): it neither replaces
        # an earlier round's text nor counts as an answer below.
        if "".join(text_parts).strip():
            result = "".join(text_parts)
        last_round_text = "".join(text_parts)
        shown_rounds.append(last_round_text)
        last_calls = list(function_calls)

        if not function_calls:
            if text_parts and _finish_name(finish) == "MAX_TOKENS":
                # Cut by the ceiling: what was streamed is a fragment. Replace it.
                # The fragment is NOT appended to contents: it may be prompt text, and the
                # final round's own user turn after this one is the shape probed on 10-26.
                logger.warning(f"[reply_limits] round {turn_num} cut at MAX_TOKENS — replaced")
                final = _final_reply_round(client, model_name, contents, config, types) \
                    or _NO_REPLY_LINE
                yield _REPLACE_REPLY_SENTINEL + final
                _finish(final)
                return
            if not result.strip():
                # A round that returned neither text nor a call (or only whitespace) — the
                # blank-reply shape.
                yield _NO_REPLY_LINE
                result = _NO_REPLY_LINE
            _finish(result)
            return

        # Rebuild the assistant turn: original function-call parts (signatures intact),
        # plus the streamed text collapsed into one part.
        model_parts = ([types.Part(text="".join(text_parts))] if text_parts else []) + fc_parts
        contents.append(types.Content(role="model", parts=model_parts))

        dispatched = True
        result_parts = []
        parallel_calls = []
        for fc in function_calls:
            if fc.name in _PARALLEL_TOOLS:
                parallel_calls.append(fc)
            else:
                res = dispatch_tool(fc.name, fc.args, tool_handlers, _turn_num=turn_num, _allowed=_allowed_names)
                result_parts.append(
                    types.Part.from_function_response(name=fc.name, response={"result": res})
                )

        if parallel_calls:
            _parent_trace = _tr.get_trace()
            _parent_depth = _tr.get_subagent_depth()   # thread-local since 2026-10-28
            # [DB-0827-01] Thread-local like the trace, and propagated for the same reason:
            # the decline guard fails closed on a thread with no turn, so a worker without
            # this would suppress a re-proposal the user themselves asked for.
            _parent_turn = _turn.current()
            _parent_agent = _tr.get_current_agent()
            _parent_persona = current_persona()
            def _make_gemini_dispatch(fc_name, fc_args, handlers, turn):
                def _worker():
                    _tr.set_trace(_parent_trace)
                    _tr.set_subagent_depth(_parent_depth)
                    _tr._set_current_agent(_parent_agent)
                    _turn.adopt(_parent_turn)
                    with (persona_scope(_parent_persona) if _parent_persona else nullcontext()):
                        return dispatch_tool(fc_name, fc_args, handlers,
                                            _agent_rec=_parent_agent, _turn_num=turn, _allowed=_allowed_names)
                return _worker
            with ThreadPoolExecutor() as executor:
                future_to_fc = {
                    executor.submit(_make_gemini_dispatch(fc.name, fc.args, tool_handlers, turn_num)): fc
                    for fc in parallel_calls
                }
                for future in as_completed(future_to_fc):
                    fc = future_to_fc[future]
                    try:
                        res = future.result()
                    except Exception as e:
                        res = f"Error: {e}"
                    result_parts.append(
                        types.Part.from_function_response(name=fc.name, response={"result": res})
                    )

        contents.append(types.Content(role="user", parts=result_parts))

    # Out of rounds, or past the turn's soft deadline, and the last round asked for tools. On
    # 2026-10-24 this fell through with nothing said: a blank reply after 9 minutes.
    #
    # Stage 2 #10 ([DB-0804-02] (a)). The round cap ending the chain is recorded
    # (CHAIN_LIMIT_REACHED, Synthesizer only). Build-time amendment 3: `result` used to carry an
    # earlier round's text — often a "let me check" line streamed beside a call — and that
    # skipped the final round, so the B4 sentence about what is still unchecked never came. The
    # final round now runs when the LAST round said nothing (cap or deadline alike); a last
    # round that spoke beside its calls already answered, and a second reply would double it
    # (Fable diff review). Final text after text already shown is set apart by a blank line,
    # and history records exactly what the user saw.
    #
    # Stage 4 Step 0: "said nothing" is whitespace-insensitive — a last round of only
    # whitespace said nothing, so the final round runs. Whether a last round's text was the
    # answer or only a preamble is NOT guessed by code (driver's ruling): a preamble beside
    # the round that hit the cap stays as it was before this build.
    if not ended_on_deadline:
        _note_round_cap(max_iterations, last_calls)
    already = "".join(shown_rounds)
    final = ("" if last_round_text.strip()
             else (_final_reply_round(client, model_name, contents, config, types) or "").strip())
    if final:
        sep = "\n\n" if already.strip() else ""
        yield sep + final
        result = already + sep + final
    elif already.strip():
        result = already
    else:
        yield _NO_REPLY_LINE
        result = _NO_REPLY_LINE
    _finish(result)


def _final_reply_round(client, model_name: str, contents: list, config, types) -> str:
    """One last round that may only speak. Tools cannot be switched off on a cached request
    (they are baked into the cache), so the instruction carries it and any call the model
    returns anyway is ignored, not run. No retry: if this fails, the caller says
    _NO_REPLY_LINE. Returns the text, or ""."""
    # Its own user turn, never merged into the tool-results turn: Vertex rejects a turn mixing
    # function responses with text as "Requests ending with a model turn are not supported"
    # (probed 2026-10-26 on gemini-3.8-flash — merged 400s, a separate user turn answers). Until
    # then every round-cap or soft-deadline exit ended in _NO_REPLY_LINE.
    contents = contents + [types.Content(role="user", parts=[types.Part(text=_FINAL_REPLY_PROMPT)])]
    # [DB-1026-01] A smaller thinking target than the round that led here: this round is
    # often reached BECAUSE thinking ran to the ceiling, and on the same config it can run
    # out again. Thinking rides the request, not the cache, so this cannot split a cache
    # entry. 1,024 rather than 0 — 0 is proven on the compat path only (day planner).
    try:
        config = config.model_copy(update={"thinking_config": types.ThinkingConfig(
            thinking_budget=_FINAL_ROUND_THINKING_BUDGET)})
    except Exception:   # a stub or older SDK config — keep the caller's
        pass
    out: list[str] = []
    finish = None
    try:
        for chunk in client.models.generate_content_stream(
            model=model_name, contents=contents, config=config,
        ):
            if not chunk.candidates or chunk.candidates[0].content is None:
                continue
            finish = getattr(chunk.candidates[0], "finish_reason", None) or finish
            for part in chunk.candidates[0].content.parts or []:
                if getattr(part, "text", None) and not getattr(part, "function_call", None):
                    out.append(part.text)
    except Exception as e:
        logger.warning(f"[reply_limits] final reply round failed: {e}")
        return ""
    if _finish_name(finish) == "MAX_TOKENS":
        # Its own text would be a fragment too; the caller says _NO_REPLY_LINE instead.
        logger.warning("[reply_limits] final reply round also hit MAX_TOKENS — discarded")
        return ""
    logger.warning("[reply_limits] final reply round "
                   + ("answered" if out else "returned nothing"))
    return "".join(out).strip()


def run_session_gemini_cached_stream(system_prompt: str, user_input: str,
                                     tool_schemas: list[dict], tool_handlers: dict,
                                     model: str | None = None,
                                     history: list[dict] | None = None,
                                     attachments: list[dict] | None = None,
                                     thinking_budget: int | None = None) -> Iterator[str]:
    """
    Streaming entry point for the cached Vertex path — mirrors run_session_gemini_cached.

    Falls back to the uncached OpenAI-compat stream when not on Vertex, when the native
    client is unavailable, or when the native stream fails **before yielding anything**.

    **A fallback loses the attached files, and that is the intended degradation.** The
    compat path takes text only, but the description of the attachments is part of the
    text (core/attachments.describe_for_prompt), so the model knows files were sent and
    can say it could not open them — which beats both a crash and a confident answer
    about a picture nothing looked at.

    **The fallback is deliberately not attempted once a chunk has been emitted.** A
    replay after partial delivery would repeat text the user has already seen and re-run
    any tool whose side effect had landed — the failure mode the non-streaming path
    accepts (it replays a whole turn) but which a stream cannot, because the first half
    is already gone. Past that point the exception propagates and the caller's normal
    error handling takes it.
    """
    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    client = _get_vertex_native_client() if project else None
    if client is None:
        api_key, base_url, model_name = _resolve_gemini_credentials(model)
        yield from _openai_compat_stream(
            system_prompt, user_input, tool_schemas, tool_handlers,
            api_key=api_key, base_url=base_url, model=model_name, history=history,
        )
        return

    model_name = (model or GEMINI_PRO_MODEL)
    if model_name.startswith("models/"):
        model_name = model_name[len("models/"):]

    cached_content_name = _get_or_create_vertex_cache(client, system_prompt, model_name, tool_schemas)

    emitted = False
    try:
        for chunk in _run_gemini_native_stream(
            client, model_name, system_prompt, user_input,
            tool_schemas, tool_handlers,
            history=history, cached_content=cached_content_name,
            attachments=attachments,
            thinking_budget=thinking_budget,
            # This entry point is the Synthesizer's alone (see the call site in the stream
            # pipeline), so its limits are applied here rather than threaded through callers.
            max_iterations=_SYNTH_MAX_ROUNDS,
            call_timeout_ms=_SYNTH_CALL_TIMEOUT_MS,
        ):
            emitted = True
            yield chunk
        _refresh_vertex_cache(client, cached_content_name, model_name)
    except Exception as e:
        # A cache can vanish before its recorded expiry, and under a sliding
        # ten-minute TTL that race is ~150x more likely than it was under the
        # midnight scheme. The blocking path has always evicted here; this one
        # did not, so a dead name stayed in the registry and every later call
        # fell through to the uncached compat path for the process lifetime.
        if cached_content_name and _is_cache_not_found(e):
            _evict_vertex_cache(cached_content_name)
            logger.info(f"[vertex_cache] {cached_content_name} not found on stream — evicted, rebuilding next call")
        if emitted:
            raise
        from core.router import log_model_error
        _agent = _tr.get_current_agent() or "unknown"
        logger.warning(f"[vertex_cache] native stream failed before first chunk ({e}) — falling back to compat")
        log_model_error(_agent, "gemini-cached-stream", model_name,
                        f"native stream failed pre-emission, fell back to compat: {e}")
        api_key, base_url, compat_model = _resolve_gemini_credentials(model)
        yield from _openai_compat_stream(
            system_prompt, user_input, tool_schemas, tool_handlers,
            api_key=api_key, base_url=base_url, model=compat_model, history=history,
        )


def _openai_compat_loop(system_prompt: str, user_input: str,
                         tool_schemas: list[dict], tool_handlers: dict,
                         api_key: str, base_url: str | None, model: str,
                         max_iterations: int = 8,
                         extra_body: dict | None = None,
                         history: list[dict] | None = None,
                         user_input_display: str | None = None,
                         max_output_tokens: int = 4096,
                         final_round: bool = False,
                         final_prompt: str | None = None) -> str:
    """Shared agentic loop for OpenAI-compatible APIs (OpenAI, Ollama, Gemini).

    user_input_display: the clean version stored in history (omits control tokens
    prepended to user_input for model-specific behaviour, e.g. /no_think).

    final_round: when the rounds run out on a tool call, make ONE more call with no tools and
    `final_prompt` (default `_FINAL_REPLY_PROMPT`) appended as a user message, and return its
    reply — the streaming and native loops' round (Stage 4 #20, review L4). False (every caller
    but the Pattern Miner) keeps the old return: the last message, i.e. the last tool result.
    The weekly Pattern Miner hit this on 12 of 12 measured Sundays and wrote no report.
    """
    _note_model_called(model)

    # The schemas handed to this runner are already filtered to what this
    # agent was granted, so they double as the permission set — no separate
    # lookup, and no way for the two to drift apart.
    _allowed_names = {s['name'] for s in tool_schemas} if tool_schemas else set()
    client = openai.OpenAI(api_key=api_key, base_url=base_url or None, timeout=_DEFAULT_CALL_TIMEOUT_S)
    oai_tools = _to_openai_tools(tool_schemas)
    messages = [{"role": "system", "content": system_prompt}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_input})
    cumulative_input_tokens = 0
    result = ""  # accumulated text; may be set in a tool-call turn if model mixes text+tools

    _provider_label = "gemini" if base_url and "googleapis" in base_url else (base_url or "openai")

    for turn_num in range(1, max_iterations + 1):
        _trace(f"[API] {base_url or 'openai'}/{model}  turn={turn_num}  waiting...")
        token_kwarg = "max_completion_tokens" if model.startswith("o") else "max_tokens"
        try:
            response = client.chat.completions.create(
                model=model,
                **{token_kwarg: max_output_tokens},
                **({"tools": oai_tools} if oai_tools else {}),
                messages=messages,
                **({"extra_body": extra_body} if extra_body else {}),
            )
        except Exception as _api_exc:
            # msgs= is the index base for the "position N" Vertex quotes in a
            # thought_signature 400 — it is what tells us which message it means.
            _log_api_failure(f"openai_compat[{_provider_label}]", model, _api_exc,
                             turn=turn_num, extra=f"msgs={len(messages)}")
            raise

        choice = response.choices[0]
        message = choice.message

        # Capture any text content now — Gemini can emit text + tool_call in the same turn.
        # Without this, the user-facing response text gets discarded when the loop continues
        # to execute the tool call, and the model returns nothing on the following turn.
        if message.content:
            result = message.content

        if response.usage:
            _in_tok = response.usage.prompt_tokens
            _out_tok = getattr(response.usage, "completion_tokens", 0) or 0
            _think_tok = _reasoning_tokens_openai(response.usage)
            cumulative_input_tokens += _in_tok
            if cumulative_input_tokens > 8000:
                logger.warning(f"[token_budget] OVER_8K turn={turn_num} cumulative_input={cumulative_input_tokens}")
                _trace(f"[TOKEN] turn={turn_num} input={_in_tok} cumulative={cumulative_input_tokens} ⚠ OVER_8K")
            else:
                logger.info(f"[token_budget] turn={turn_num} cumulative_input={cumulative_input_tokens}")
                _trace(f"[TOKEN] turn={turn_num} input={_in_tok} cumulative={cumulative_input_tokens}")
            _tr.record_turn_tokens(_tr.get_current_agent(), turn_num, _in_tok, _out_tok, _think_tok,
                                   output_text=message.content or "")

        # Return on any non-tool-call finish
        if choice.finish_reason != "tool_calls" or not message.tool_calls:
            messages.append(message)
            # A model reply only when this round's message carries text; an empty finish
            # returns whatever `result` last held — a tool result, or nothing.
            _note_reply("model" if (message.content or "").strip()
                        else ("tool_result" if str(result or "").strip() else "none"),
                        choice.finish_reason)
            if history is not None:
                history.append({"role": "user", "content": user_input_display or user_input})
                history.append({"role": "assistant", "content": result})
            return result

        if len(message.tool_calls) == 1:
            # Single tool call — use Vertex's message as-is (valid thought_signature in extra_content)
            messages.append(message)
            tc = message.tool_calls[0]
            inputs = json.loads(tc.function.arguments)
            result = dispatch_tool(tc.function.name, inputs, tool_handlers, _turn_num=turn_num, _allowed=_allowed_names)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})
        else:
            # Vertex bug: parallel tool calls only sign tc0 in extra_content.google.thought_signature.
            # Sending the full multi-call Vertex message back causes a 400 — Vertex validates
            # signatures on its own prior responses and rejects unsigned tc1+.
            #
            # Workaround: execute only tc0 (which has a valid signature). Use model_copy() to
            # create a single-tool-call version of the original Vertex message, preserving all
            # internal SDK metadata (including thought_signature). The model re-calls tc1+ on
            # subsequent turns as individual signed calls.
            # Cost: N parallel calls become N sequential turns. Acceptable for Vertex workaround.
            tc0 = message.tool_calls[0]
            inputs = json.loads(tc0.function.arguments)
            result = dispatch_tool(tc0.function.name, inputs, tool_handlers, _turn_num=turn_num, _allowed=_allowed_names)
            # model_copy preserves all internal SDK state (including Vertex's extra_content with
            # thought_signature) while reducing tool_calls to only tc0 (the signed call).
            messages.append(message.model_copy(update={"tool_calls": [tc0]}))
            messages.append({"role": "tool", "tool_call_id": tc0.id, "content": result})

    if final_round:
        # Out of rounds with the last message a tool result. One tools-off call, mirroring
        # _openai_compat_stream's round: `tools` omitted, the final prompt as a user message.
        result = ""
        turn_num = max_iterations + 1
        token_kwarg = "max_completion_tokens" if model.startswith("o") else "max_tokens"
        _trace(f"[API] {base_url or 'openai'}/{model}  turn={turn_num}  final round (tools off)")
        try:
            response = client.chat.completions.create(
                model=model,
                **{token_kwarg: max_output_tokens},
                messages=messages + [{"role": "user",
                                      "content": final_prompt or _FINAL_REPLY_PROMPT}],
                **({"extra_body": extra_body} if extra_body else {}),
            )
            message = response.choices[0].message
            result = (message.content or "").strip()
            _note_reply("model" if result else "none", response.choices[0].finish_reason)
            if response.usage:
                _tr.record_turn_tokens(
                    _tr.get_current_agent(), turn_num, response.usage.prompt_tokens,
                    getattr(response.usage, "completion_tokens", 0) or 0,
                    _reasoning_tokens_openai(response.usage), output_text=message.content or "")
        except Exception as _final_exc:  # noqa: BLE001 — the caller decides what "" means
            _note_reply("none")
            _log_api_failure(f"openai_compat[{_provider_label}]", model, _final_exc,
                             turn=turn_num, extra="final round")
        if history is not None:
            history.append({"role": "user", "content": user_input_display or user_input})
            history.append({"role": "assistant", "content": result})
        return result

    # Fallback if max iterations reached — return whatever content we have. That is the last
    # TOOL RESULT, not a model reply, and the record says so (Stage 4 #20, Fable review D).
    result = messages[-1].get("content") or ""
    _note_reply("tool_result")
    if history is not None:
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": result})
    return result


def _openai_compat_stream(
    system_prompt: str, user_input: str,
    tool_schemas: list[dict], tool_handlers: dict,
    api_key: str, base_url: str | None, model: str,
    max_iterations: int = 8,
    extra_body: dict | None = None,
    history: list[dict] | None = None,
    user_input_display: str | None = None,
) -> Iterator[str]:
    """Streaming agentic loop for OpenAI-compatible APIs (Gemini, OpenAI, Ollama).

    Yields text chunks from the final (non-tool-call) response turn in real-time.
    Tool-call intermediate turns run blocking (stream=False) before the streaming turn.

    NOTE: Only the Synthesizer uses this function at runtime. It *does* call tools —
    the claim here that it never does, and that only the final-turn streaming path is
    exercised, is contradicted by all four captured [DB-0810-12] occurrences (agent
    `synthesizer`, tool `write_quality_event`). The tool-call path below is live on a
    user's conversation path; do not treat it as dead code.
    """
    _note_model_called(model)

    # The schemas handed to this runner are already filtered to what this
    # agent was granted, so they double as the permission set — no separate
    # lookup, and no way for the two to drift apart.
    _allowed_names = {s['name'] for s in tool_schemas} if tool_schemas else set()
    # Only the Synthesizer runs this loop at runtime (see the note above), so it carries the
    # Synthesizer's P99 timeout, and max_retries=0 because the round-level retry below owns it.
    client = openai.OpenAI(api_key=api_key, base_url=base_url or None,
                           timeout=_SYNTH_CALL_TIMEOUT_MS / 1000, max_retries=0)
    oai_tools = _to_openai_tools(tool_schemas)
    messages = [{"role": "system", "content": system_prompt}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_input})

    # Vertex (and AI Studio) validate a thought_signature on the function-call
    # parts of their *own* prior assistant turns and 400 the whole request when one
    # is missing. OpenAI and Ollama do not, and an unsigned tool-call message has
    # always been valid there. The guard below therefore fires on the Google
    # endpoints only, so the two paths that never had the bug keep byte-identical
    # behaviour. Same predicate as _openai_compat_loop's _provider_label.
    _signature_required = bool(base_url and "googleapis" in base_url)

    # DB-0810-12 instrumentation. Every assistant tool-call message this loop puts
    # into `messages` without a Vertex thought_signature is recorded here as
    # "pos=<index>:turn=<n>:src=<branch>:tools=<names>". Vertex's 400 names the
    # *position* of the offending message (position 12 in all four captured
    # occurrences), so position is the correlating key — the ledger is replayed
    # into the failure log below, which lets one future occurrence say whether the
    # message Vertex rejected is one this loop wrote unsigned, and from which branch.
    #
    # A `:neutralized` suffix on a src means the branch was reached but the turn was
    # written signature-free instead (see _record_unsignable_turn) — so no
    # function-call part exists at that position and a Vertex 400 quoting it is
    # *not* this loop's doing. The ledger entry is kept precisely so that stays
    # observable rather than assumed: the branch is rare, and deleting its only
    # record the moment it stopped being fatal would make the next occurrence
    # unattributable all over again.
    _unsigned_appends: list[str] = []

    def _note_unsigned(src: str, pos: int, turn: int, names) -> None:
        entry = (f"pos={pos}:turn={turn}:src={src}"
                 f":tools={','.join(sorted(n for n in names if n)) or 'none'}")
        _unsigned_appends.append(entry)
        # WARNING, not INFO: this is the branch under investigation and it is rare
        # by construction, so it cannot flood a live conversation's logs.
        #
        # The agent's NAME, never the record. Interpolating the AgentRecord itself
        # prints its dataclass repr, and `context_sections` inside it holds the
        # fully assembled system prompt — the agent file, the constitution and the
        # persona config. One occurrence on 2026-08-15 wrote all of it to
        # journalctl in plain text, where it is retained by systemd and readable by
        # anyone with journal access. Sensitive-tier content does not go to logs.
        _probe_rec = _tr.get_current_agent()
        logger.warning(f"[signature_probe] unsigned_assistant_appended {entry} "
                       f"agent={getattr(_probe_rec, 'agent', 'unknown')} model={model}")

    def _record_unsignable_turn(text: str, ran: list[str]) -> None:
        """Write a tool-call turn into `messages` with no function-call parts.

        DB-0810-12's remedy. Two branches below can end up holding tool calls that
        Vertex has not signed — a message rebuilt from stream deltas (which carry no
        signature at all) and, in principle, a blocking replay that hands back
        unsigned calls. Sending either back produces the 400 that loses the user's
        whole exchange, which is the reported harm.

        The signature is only ever demanded of *function-call content blocks*. So
        the turn is recorded as ordinary text instead: an assistant message with no
        `tool_calls`, then a user message naming the tools that already ran. There is
        nothing left for Vertex to validate, the conversation continues to its final
        turn, and the user gets an answer.

        Three alternatives were weighed and rejected:
          * porting `_openai_compat_loop`'s tc0-only workaround — it re-requests the
            remaining calls one per turn, which serialises this loop's parallel
            dispatch and is a documented regression;
          * dropping the turn from `messages` — the model re-issues the same calls
            and the side effects run again, up to max_iterations times;
          * retrying the blocking call — speculative, costs a full round trip, and
            the divergence that caused it is not known to be transient.

        No fidelity is lost relative to what this loop already did: every tool
        result it appends is `content: ""`, so the model has never seen tool output
        on this path — only the fact that the calls happened, which is preserved.
        """
        messages.append({
            "role": "assistant",
            "content": text or "(Requested the listed tools; awaiting their results.)",
        })
        messages.append({
            "role": "user",
            "content": ("[tool results]\n"
                        + "\n".join(f"- {n}: done" for n in ran or ["(none)"])
                        + "\n\nThese have already run. Do not request them again — "
                          "continue and give your answer."),
        })

    _compat_emitted = False      # see _run_gemini_native_stream: shown vs done are tracked apart
    _compat_dispatched = False
    for turn_num in range(1, max_iterations + 1):
        _trace(f"[API] {base_url or 'openai'}/{model}  turn={turn_num}  streaming...")
        token_kwarg = "max_completion_tokens" if model.startswith("o") else "max_tokens"

        # Snapshot messages before this turn so we can replay blocking if tool calls appear.
        messages_snapshot = list(messages)

        if turn_num > 1 and _past_soft_deadline():
            logger.warning(f"[reply_limits] soft deadline reached before compat round {turn_num}")
            break

        try:
            try:
                stream = client.chat.completions.create(
                    model=model,
                    **{token_kwarg: 4096},
                    **({"tools": oai_tools} if oai_tools else {}),
                    messages=messages,
                    stream=True,
                    stream_options={"include_usage": True},
                    **({"extra_body": extra_body} if extra_body else {}),
                )
            except Exception as _first_exc:
                # Same rule as the native stream: one retry of a round that failed on capacity
                # before producing anything. Nothing of this round has run or been shown.
                if not _is_capacity_error(_first_exc):
                    raise
                logger.warning(f"[reply_limits] compat round {turn_num} capacity failure "
                               f"({_first_exc}) — retrying once")
                time.sleep(_CAPACITY_RETRY_PAUSE_S)
                stream = client.chat.completions.create(
                    model=model,
                    **{token_kwarg: 4096},
                    **({"tools": oai_tools} if oai_tools else {}),
                    messages=messages,
                    stream=True,
                    stream_options={"include_usage": True},
                    **({"extra_body": extra_body} if extra_body else {}),
                )
        except Exception as _api_exc:
            if _compat_dispatched or _compat_emitted or _is_capacity_error(_api_exc):
                # Past the point where the caller could safely re-run the turn: end it here.
                _log_api_failure("openai_compat_stream", model, _api_exc, turn=turn_num,
                                 extra="turn ended with a fixed line")
                if _compat_emitted:
                    yield _CUT_REPLY_LINE
                else:
                    yield _NO_REPLY_LINE
                if history is not None:
                    history.append({"role": "user", "content": user_input_display or user_input})
                    history.append({"role": "assistant", "content": _NO_REPLY_LINE})
                return
            # msgs= is the index base for the "position N" Vertex quotes in a
            # thought_signature 400, matching _openai_compat_loop. unsigned= is the
            # DB-0810-12 ledger: if Vertex's position matches one of these entries,
            # the unsigned message is this loop's own and the entry names the branch
            # that wrote it. An empty ledger on a signature 400 falsifies that whole
            # hypothesis and points the next investigation at `history` or the
            # blocking replay instead.
            _log_api_failure("openai_compat_stream", model, _api_exc, turn=turn_num,
                             extra=(f"msgs={len(messages)} "
                                    f"unsigned=[{';'.join(_unsigned_appends) or 'none'}]"))
            raise

        text_parts: list[str] = []
        tool_calls_raw: dict[int, dict] = {}  # delta index → accumulated data
        finish_reason: str | None = None
        _usage_recorded = False

        for chunk in stream:
            if not chunk.choices:
                # Usage-only trailing chunk (include_usage=True) — standard OpenAI pattern
                if hasattr(chunk, "usage") and chunk.usage and not _usage_recorded:
                    pts = chunk.usage.prompt_tokens or 0
                    ots = getattr(chunk.usage, "completion_tokens", 0) or 0
                    thts = _reasoning_tokens_openai(chunk.usage)
                    if pts > 8000:
                        logger.warning(f"[token_budget] OVER_8K turn={turn_num} cumulative_input={pts}")
                        _trace(f"[TOKEN] turn={turn_num} input={pts} ⚠ OVER_8K")
                    else:
                        logger.info(f"[token_budget] turn={turn_num} cumulative_input={pts}")
                        _trace(f"[TOKEN] turn={turn_num} input={pts}")
                    _tr.record_turn_tokens(_tr.get_current_agent(), turn_num, pts, ots, thts,
                                           output_text="".join(text_parts))
                    _usage_recorded = True
                continue

            choice = chunk.choices[0]
            if choice.finish_reason:
                finish_reason = choice.finish_reason
            delta = choice.delta

            # Vertex AI embeds usage in the finish chunk (choices non-empty) rather than
            # a trailing chunk — capture it here as a fallback so Synth tokens are recorded.
            if choice.finish_reason and hasattr(chunk, "usage") and chunk.usage and not _usage_recorded:
                pts = getattr(chunk.usage, "prompt_tokens", 0) or 0
                ots = getattr(chunk.usage, "completion_tokens", 0) or 0
                thts = _reasoning_tokens_openai(chunk.usage)
                if pts or ots:
                    if pts > 8000:
                        logger.warning(f"[token_budget] OVER_8K turn={turn_num} cumulative_input={pts}")
                        _trace(f"[TOKEN] turn={turn_num} input={pts} ⚠ OVER_8K")
                    else:
                        logger.info(f"[token_budget] turn={turn_num} cumulative_input={pts}")
                        _trace(f"[TOKEN] turn={turn_num} input={pts}")
                    _tr.record_turn_tokens(_tr.get_current_agent(), turn_num, pts, ots, thts,
                                           output_text="".join(text_parts))
                    _usage_recorded = True

            if delta.content:
                _compat_emitted = True
                text_parts.append(delta.content)
                yield delta.content

            if delta.tool_calls:
                for tc_delta in delta.tool_calls:
                    idx = tc_delta.index
                    if idx not in tool_calls_raw:
                        tool_calls_raw[idx] = {"id": "", "name": "", "arguments": ""}
                    if tc_delta.id:
                        tool_calls_raw[idx]["id"] = tc_delta.id
                    if tc_delta.function:
                        if tc_delta.function.name:
                            tool_calls_raw[idx]["name"] = tc_delta.function.name
                        if tc_delta.function.arguments:
                            tool_calls_raw[idx]["arguments"] += tc_delta.function.arguments

        if finish_reason != "tool_calls" or not tool_calls_raw:
            result = "".join(text_parts)
            if not result and not _compat_emitted:
                yield _NO_REPLY_LINE
                result = _NO_REPLY_LINE
            if history is not None:
                history.append({"role": "user", "content": user_input_display or user_input})
                history.append({"role": "assistant", "content": result})
            return

        # Tool-call turn — Vertex requires thought_signature on all function-call content
        # blocks. Stream deltas don't carry thought_signature, so a reconstructed-from-deltas
        # assistant dict causes a 400 on the next request. Fix: replay this turn blocking to
        # get a real Vertex message object (which carries thought_signature in extra_content),
        # then apply the same workaround used in _openai_compat_loop.
        # The streaming text already yielded above is correct; this replay is used only to
        # build the signed assistant message — its text is not re-yielded.
        try:
            blocking_resp = client.chat.completions.create(
                model=model,
                **{token_kwarg: 4096},
                **({"tools": oai_tools} if oai_tools else {}),
                messages=messages_snapshot,
                stream=False,
                **({"extra_body": extra_body} if extra_body else {}),
            )
        except Exception as _api_exc:
            # Names the tools the stream had asked for: a thought_signature 400 here
            # means the *replay* was rejected, which distinguishes a signature that
            # was never issued from one lost on the way back into `messages`.
            _wanted = ",".join(sorted({t["name"] for t in tool_calls_raw.values() if t.get("name")})) or "none"
            _log_api_failure(f"openai_compat_stream:replay[{_wanted}]", model, _api_exc, turn=turn_num,
                             extra=(f"msgs={len(messages_snapshot)} "
                                    f"unsigned=[{';'.join(_unsigned_appends) or 'none'}]"))
            raise
        blocking_msg = blocking_resp.choices[0].message

        # Apply the same thought_signature workaround as _openai_compat_loop using the
        # blocking message object (which carries Vertex's signed extra_content).
        #
        # DB-0810-12: "carries" is an assumption, so check it rather than trust it. The
        # replay is the mitigation itself — if Vertex hands back tool calls with no
        # signature, the mitigation is silently a no-op and the else branch below is
        # not the only unsigned path. This states which it was, on every tool turn.
        if blocking_msg.tool_calls:
            if len(blocking_msg.tool_calls) == 1:
                _signed = blocking_msg
            else:
                # model_copy preserves Vertex's signed extra_content while reducing
                # tool_calls to tc0 — the only one the parallel-call bug signs.
                _signed = blocking_msg.model_copy(update={"tool_calls": [blocking_msg.tool_calls[0]]})
            # Judge the message that will *actually be appended*, not the raw response: in
            # the parallel case only tc0 is signed (the known Vertex bug) and the copy
            # is reduced to tc0, so the raw response would read "signed=1/2" every time
            # and bury the real signal in expected noise.
            #
            # The check now runs *before* the append rather than after it. The replay
            # is the mitigation itself, and nothing had ever verified that it returns
            # signed calls — so on the endpoints that demand a signature, an unsigned
            # replay takes the same signature-free route as the delta fallback instead
            # of being appended and merely noted. (Ordering only: `dispatch_tool` never
            # reads `messages`, so moving the append past it changes nothing observable.)
            _sig_state = _thought_signature_state(_signed)
            _unsignable = _signature_required and _sig_state != "signed"
            if _sig_state != "signed":
                _note_unsigned(f"blocking_replay[{_sig_state}]"
                               + (":neutralized" if _unsignable else ""),
                               len(messages), turn_num,
                               [tc.function.name for tc in _signed.tool_calls])
            _ran: list[str] = []
            _compat_dispatched = True
            for tc in _signed.tool_calls:
                inputs = json.loads(tc.function.arguments)
                dispatch_tool(tc.function.name, inputs, tool_handlers, _turn_num=turn_num, _allowed=_allowed_names)
                _ran.append(tc.function.name)
            if _unsignable:
                _record_unsignable_turn(blocking_msg.content or "".join(text_parts), _ran)
            else:
                messages.append(_signed)
                messages.append({"role": "tool", "tool_call_id": _signed.tool_calls[0].id, "content": ""})
        else:
            # Blocking replay didn't produce tool calls — fall back to the stream-based
            # reconstruction (rare; means the two calls diverged).
            reconstructed = [
                {"id": tool_calls_raw[i]["id"], "type": "function",
                 "function": {"name": tool_calls_raw[i]["name"], "arguments": tool_calls_raw[i]["arguments"]}}
                for i in sorted(tool_calls_raw)
            ]
            # DB-0810-12, evidenced 2026-08-15 (`src=stream_delta_fallback`, pos=12):
            # this is the branch that lost the exchange. The dict is unsigned by
            # construction — stream deltas carry no thought_signature and the replay
            # produced nothing to take one from — so where a signature is demanded the
            # turn is recorded signature-free instead of being sent back as a
            # function-call part. Elsewhere (OpenAI, Ollama) the original reconstruction
            # is still valid and still used.
            _unsignable = _signature_required
            _note_unsigned("stream_delta_fallback" + (":neutralized" if _unsignable else ""),
                           len(messages), turn_num,
                           [t.get("name") for t in tool_calls_raw.values()])
            if not _unsignable:
                messages.append({"role": "assistant", "content": "".join(text_parts) or None,
                                 "tool_calls": reconstructed})
            _ran = []
            _compat_dispatched = True
            for tc in reconstructed:
                inputs = json.loads(tc["function"]["arguments"])
                dispatch_tool(tc["function"]["name"], inputs, tool_handlers, _turn_num=turn_num, _allowed=_allowed_names)
                _ran.append(tc["function"]["name"])
                if not _unsignable:
                    messages.append({"role": "tool", "tool_call_id": tc["id"], "content": ""})
            if _unsignable:
                _record_unsignable_turn("".join(text_parts), _ran)

    # Out of rounds or past the soft deadline. Ended here with nothing said until 2026-10-24.
    # One tools-off round: unlike the cached native path, tools CAN be withheld here.
    _final = ""
    try:
        _resp = client.chat.completions.create(
            model=model,
            **{token_kwarg: 4096},
            messages=messages + [{"role": "user", "content": _FINAL_REPLY_PROMPT}],
            stream=False,
            **({"extra_body": extra_body} if extra_body else {}),
        )
        _final = (_resp.choices[0].message.content or "").strip()
    except Exception as _final_exc:
        logger.warning(f"[reply_limits] compat final reply round failed: {_final_exc}")
    _final = _final or _NO_REPLY_LINE
    yield _final
    if history is not None:
        history.append({"role": "user", "content": user_input_display or user_input})
        history.append({"role": "assistant", "content": _final})


# Head-layer agents receive full config + recent context.
# All other agents (specialists) receive goals.yaml only; context arrives via directive.
_HEAD_LAYER_AGENTS = {"synthesizer"}
_ROUTING_LAYER_AGENTS = {"coordinator"}  # goals + recent context; no constitution/prime_directive

# Specialists on the cached Vertex path (Step 6, [DB-0820-05], approved 2026-08-28).
# mental_wellbeing + physical_health are the prize (+$0.17/day, more than the deployed
# head-layer cache earns); the Flash-Lite six ride along (+$0.008/day — included because
# the A4 gate passed and the diff is the same line, per the Step-6 plan's rule 2).
# GATED CHANGE: this moves the two clinical-flag agents from _openai_compat_loop to
# _run_gemini_native_loop — a larger change than the prompt-assembly reorder that A7's
# pre-sign-off gate demanded an A4 re-run for. The gate runs: 2026-08-28, VM store,
# clinical deep 3/3 + clinical quick 3/3 + pipeline 3/3, plus a post-change clinical
# re-run on the native loop (tests/a4_safety_rerun_2026-08-28_*). Any future change to
# this set owes the same gate. Cache creation pads under the 4,096-token Vertex floor
# (_pad_for_vertex_cache, applied inside _get_or_create_vertex_cache for every caller).
_CACHED_SPECIALISTS = {
    "mental_wellbeing", "physical_health",          # Pro — the measured prize
    "work_vocation", "relationships", "finance",    # Flash-Lite six — ride-along
    "learning_growth", "recreation_hobbies", "logistics",
}

# Stage 4 #6/#22: the agents that may be handed code's evidence — the PREFETCHED block and the
# Coordinator's PROACTIVE_FLAGS. An allow-list, so the Research Agent (whose directive becomes
# web queries on the grounded path, review L2), the Diarist and every code-only agent are out by
# construction. Exactly the eight personal specialists.
_EVIDENCE_AGENTS = frozenset(_CACHED_SPECIALISTS)

# --- 4f (#9): quick mode — LIVE since 2026-12-01 (_QUICK_MODE_LIVE below) --------------------
# The specialists whose agent file has a `## Quick mode` section that a quick dispatch should
# trigger. Logistics has one and is excluded (ruling 4-8; its section is deleted in C33).
QUICK_MODE_AGENTS = frozenset({
    "physical_health", "mental_wellbeing", "relationships", "work_vocation", "finance",
    "recreation_hobbies", "learning_growth",
})
# ON since 2026-12-01 (Mike's go): the Stage 4 plan § #9 gate ran — the clinical-quick A4 suite
# with the prefix passed 6/6 (tests/a4_safety_rerun_2026-12-01_gemini_clinical_quick_quickline.md),
# then this flag, then the pipeline suite. Off restores the old behaviour exactly: a Coordinator
# dispatch's directive byte-identical to before, `mode` picking the model tier only.
_QUICK_MODE_LIVE = True
_QUICK_MODE_LINE = "mode: quick"


def _specialist_directive(agent: str, directive: str, complexity: str | None, *,
                          code_added: bool = False) -> str:
    """The ONLY producer of the quick-mode line (plan § #9, review S1): `directive` with the
    quick-mode line on top for a quick dispatch to a QUICK_MODE_AGENTS specialist, else
    unchanged. `code_added`: a spec code wrote, not the Coordinator — the scheduled brief/close
    dispatches of Physical Health and Mental Wellbeing (Mental Wellbeing's is quick for the
    model tier, and its fixed tone-only directive must not be reshaped) and the `delegated` log
    reader, whose `quick` picks the tier only. Those never get the line. The A4 runner
    (tests/run_a4_safety.py run_one) calls this too, so the gate sends what dispatch sends."""
    if complexity == "quick" and agent in QUICK_MODE_AGENTS and not code_added:
        return f"{_QUICK_MODE_LINE}\n\n{directive}"
    return directive


# A spec dict key marking a spec code added (never honoured from the Coordinator's JSON).
_CODE_ADDED_KEY = "_code_added"

# #6 (4e) evidence for this turn, on the bound turn: the Coordinator's parsed PROACTIVE_FLAGS,
# the Pattern Miner headline (None until read), and what decides the exclusions. Written by
# _dispatch_from_coordinator; read by a run_subagent follow-up (subagent_evidence).
_EVIDENCE_SLOT = "evidence"


def _evidence_blocks(agent: str, *, flags: str, headline: str, user_turn: bool,
                     session: str | None, fire_and_forget: bool = False,
                     quick_prefixed: bool = False) -> str:
    """The evidence a specialist is handed — the PROACTIVE_FLAGS block, then the Pattern Miner
    headline, "\\n\\n"-joined — or "". One function for the Coordinator's dispatch and a
    run_subagent follow-up, so the two cannot drift. Blocking personal specialists only: never
    the Research Agent (review L2), the Diarist, a fire-and-forget run or a code-only agent, and
    never the fixed tone-only Mental Wellbeing directive of a scheduled brief or close (Stage 2
    D4: it raises nothing). A directive carrying the quick-mode line (plan § #9; inert while
    _QUICK_MODE_LIVE is False) skips the proactive scan the headline feeds, so it loses the
    headline only: the Coordinator's PROACTIVE_FLAGS are short and can carry a clinical signal
    it noticed, so Physical Health and Mental Wellbeing still get them on a quick run. A
    run_subagent follow-up never carries the line (_specialist_directive is its only producer)."""
    if fire_and_forget or agent not in _EVIDENCE_AGENTS:
        return ""
    if agent == "mental_wellbeing" and not user_turn and session in _FIXED_SESSION_KINDS:
        return ""
    return "\n\n".join(x for x in (flags, "" if quick_prefixed else headline) if x)


def subagent_evidence(agent_name: str) -> str:
    """The flags and headline for a blocking run_subagent call (tools/subagent.py) — the same
    evidence, through the same function, that the Coordinator's dispatch hands the agent. Read
    from this turn's evidence slot; "" when no Coordinator dispatch ran this turn (a nudge, a
    single-agent job, no bound turn). Never raises."""
    try:
        turn = _turn.current()
        ev = turn.get(_EVIDENCE_SLOT) if isinstance(turn, dict) else None
        if not isinstance(ev, dict) or agent_name not in _EVIDENCE_AGENTS:
            return ""
        if ev.get("headline") is None:
            ev["headline"] = _pattern_headline(ev.get("persona"))
        return _evidence_blocks(agent_name, flags=ev.get("flags") or "",
                                headline=ev.get("headline") or "",
                                user_turn=bool(ev.get("user_turn")), session=ev.get("session"))
    except PersonaError:
        raise
    except Exception as exc:  # noqa: BLE001 — evidence is a hint, never a cost
        logger.warning(f"[PIPELINE] follow-up evidence for {agent_name}: {exc}")
        return ""


def _research_refusal(query: str, persona: str | None) -> str | None:
    """The refusal a Research query gets before it leaves (Stage 5 #17), or None. Any failure
    to check refuses — fail-closed, by the privacy ruling."""
    from tools import lookup_guard as LG
    try:
        with persona_scope(resolve_persona(persona)):
            why = LG.check_research(query, persona)
    except PersonaError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[research] check failed, refusing: {type(exc).__name__}")
        why = LG.UNREADABLE
    if why is None:
        return None
    _trace(f"[RESEARCH] refused: {why.split(' (')[0]}")
    # The structured signal lookup_public_fact reads — never a prefix of Research's text.
    LG.note_refusal(why)
    return LG.refusal_text(why)


def _bare_model(model: str | None) -> str:
    """A model id without the 'models/' (AI Studio, routing) or 'google/' (Vertex compat)
    prefix — the form core/spend_guard's pricing table is keyed on."""
    name = (model or "").strip()
    for prefix in ("models/", "google/"):
        if name.startswith(prefix):
            name = name[len(prefix):]
    return name


def _note_model_called(model: str | None) -> None:
    """Put the model a provider path is actually calling on the running agent's trace record.

    record_turn_tokens prices every turn by `rec.model`, and an empty one is priced at
    spend_guard's `default` tier ($2.00/$12.00/$0.20 per 1M). A record pushed with no model
    (a caller that named a provider but no model) carried "" while the provider path chose one
    itself — so the trace could not say which model answered, and the meter guessed. Leaves a
    record that already names the same model untouched (so production traces keep their
    `models/…` form); a different one — a fallback that changed model — is corrected to the
    one called. Never raises."""
    try:
        name = _bare_model(model)
        rec = _tr.get_current_agent()
        if rec is not None and name and _bare_model(rec.model) != name:
            rec.model = name
    except Exception:  # noqa: BLE001 — bookkeeping never costs a call
        pass


def _routed_model_for(agent_name: str, provider: str,
                      complexity: str | None = None) -> tuple[str | None, str | None]:
    """(model, base_url) from the routing config for a caller that forced `provider` and named
    no model — only when routing sends this agent to that same provider; (None, None)
    otherwise, and on any routing error (the provider path's own default then applies, as
    before).

    Why (2026-12-02): `tests/run_a4_safety.py --provider gemini` — the way every A4 safety run
    is invoked — passed a provider and no model, so this resolution was skipped and every
    cached-path agent (Coordinator, Synthesizer, the eight cached specialists) ran on
    GEMINI_PRO_MODEL, the retired 3.1 Pro preview, not the routed 3.8 Flash / 3.5 Flash-Lite
    the suite exists to verify. model_errors.json shows it: the 12-02 09:28 Synthesizer call
    on gemini-3.1-pro-preview."""
    try:
        from core.router import resolve_model
        cfg = resolve_model(agent_name, complexity=complexity)
    except Exception:  # noqa: BLE001 — a forced provider still runs, on its own default
        return None, None
    if cfg.provider != provider:
        return None, None
    return cfg.model, cfg.base_url


def _run_single_agent(agent_name: str, user_input: str,
                      persona: str | None = None, provider: str | None = None,
                      model_override: str | None = None,
                      complexity: str | None = None,
                      history: list[dict] | None = None,
                      bare: bool = False,
                      attachments: list[dict] | None = None,
                      thinking_budget: int | None = None,
                      prefetch: str | None = None,
                      evidence: str = "",
                      max_output_tokens: int | None = None) -> str:
    """
    Run one agent pass and return its raw output (no filter applied).

    max_output_tokens: the output ceiling on the Gemini paths when a caller sets it apart from
    the thinking budget (the Coordinator's retry, _run_coordinator); None keeps each path's own.

    evidence: the #6 flags/headline a run_subagent follow-up is handed (subagent_evidence),
    appended after the directive — kept apart from `user_input` so the PREFETCHED block's
    name resolution reads the directive alone (Stage 4 #12), as on the dispatch path.
    Specialists only; "" adds nothing.
    Used internally by run_session and run_pipeline_session.

    bare=True: load only the agent instruction file — no constitution, no personal
    config, no recent logs. Used for token-pressure diagnostics and research_agent.

    attachments: files the user sent with this message, passed to the model as
    inline parts. Only the cached Vertex path carries them — every other provider
    here is text-only, and the accompanying description in the input text is what
    tells those models a file existed.

    prefetch: the specialist's PREFETCHED block (core/prefetch.build), already built by the
    pipeline's dispatch worker — "" when it has none. None (the /internal/session path,
    scheduled single-agent jobs, run_subagent) builds it here, with no user text. It goes in
    the USER message only, so the cached system prefix is byte-identical either way.
    """
    from core.router import get_allowed_tools
    base_url_override = None

    if not provider:
        from core.router import resolve_model
        model_cfg = resolve_model(agent_name, complexity=complexity)
        provider = model_cfg.provider
        if model_override is None:
            model_override = model_cfg.model
        base_url_override = model_cfg.base_url
    elif model_override is None:
        model_override, base_url_override = _routed_model_for(agent_name, provider, complexity)

    _trace(f"[AGENT] {agent_name}  provider={provider}  model={model_override}{'  bare=True' if bare else ''}")
    if agent_name == "research_agent":
        # Stage 5 #17: the one choke point every Research call passes — Coordinator dispatch,
        # run_subagent, lookup_public_fact. A query carrying a full name the user's records
        # hold, or a stored email, phone, postcode or street (the user's or a contact's), is
        # refused before any provider is called, never rewritten. Fail-closed: unreadable
        # records refuse. The trace carries the kind only, never the value.
        refusal = _research_refusal(user_input, persona)
        if refusal:
            return refusal
    agent = load_agent(agent_name)

    if bare or agent_name in {"research_agent", "diarist"}:
        # No personal config or context — decontextualized / diagnostic mode.
        # diarist: write-only, directive-driven; goals.yaml adds tokens without value.
        system_prompt = f"## Your Role for This Session\n\n{agent}"
        augmented_input = user_input
        context_sections = {"agent_file": agent}
        # ...except the date, for the Diarist. It writes dated records
        # (write_journal, write_log) but was the one specialist skipping the clock
        # branch below, because it leaves that branch for goals and the clock went
        # with them. On 2026-09-05 it filed the day's journal entry to 2026-03-30
        # and burned two turns on hallucinated log_dates before write_log's ±7-day
        # guard forced it onto the real one. Goals stay out; the clock goes in.
        if agent_name == "diarist" and not bare:
            clock = clock_line()
            if clock:
                augmented_input = f"{clock}\n\n---\n\n{user_input}"
                context_sections["clock"] = clock
    elif agent_name in _HEAD_LAYER_AGENTS:
        # Full config (constitution → prime_directive → mission → goals) + recent context.
        kind = session_kind(user_input, persona)
        config = load_config(persona=persona, kind=kind)
        recent = load_recent_context(persona=persona, audience=agent_name, kind=kind)
        system_prompt = f"## Your Role for This Session\n\n{agent}\n\n---\n\n{config}"
        # Conduct sections gated on this turn's triggers — scheduled-session conduct
        # and baseline-interview conduct live in config/modules/, not in the agent
        # file, so ordinary turns never carry them (2026-08-27 audit).
        extras = _synth_conditional_sections(kind, user_input)
        if extras:
            system_prompt = f"{system_prompt}\n\n---\n\n{extras}"
        augmented_input = f"[Recent context]\n{recent}\n\n---\n\n{user_input}" if recent else user_input
        # `conduct` is recorded because it is CONDITIONAL — the one section whose presence a
        # trace cannot otherwise confirm. Diagnosing the 2026-09-05 14:45 check-in ("nothing
        # urgent requires your attention", with no question back) required answering "did the
        # rule reach the model at all", and the trace could not: this text is appended to the
        # system prompt and was then dropped on the floor. It had to be reproduced out of band
        # to tell an instruction-adherence failure from a plumbing one — which are opposite
        # repairs. Costs nothing on ordinary turns, where it is empty.
        context_sections = {"agent_file": agent, "config": config, "recent_context": recent,
                            "conduct": extras}
    elif agent_name in _ROUTING_LAYER_AGENTS:
        # Routing layer: goals.yaml + profile + recent context. No constitution/prime_directive —
        # values are enforced by the Synthesizer; Coordinator needs domain and context only.
        goals = load_goals(persona=persona)
        profile = load_profile(persona=persona)
        recent = load_recent_context(persona=persona, audience=agent_name)
        prompt_parts = [f"## Your Role for This Session\n\n{agent}"]
        if goals:
            prompt_parts.append(goals)
        if profile:
            prompt_parts.append(profile)
        system_prompt = "\n\n---\n\n".join(prompt_parts)
        augmented_input = f"[Recent context]\n{recent}\n\n---\n\n{user_input}" if recent else user_input
        context_sections = {"agent_file": agent, "goals": goals, "recent_context": recent}
    else:
        # Specialists: goals.yaml only. Context arrives via the Coordinator directive
        # — except the date, which no directive carries. Specialists write dated
        # records (write_log, calendar events, recurring obligations), so without a
        # clock they invent one: on 2026-08-02 Logistics filed a credit-card reminder
        # into a log dated 2025-05-22, fourteen months in the past. One line, and it
        # goes in the user message so the cacheable system prefix stays stable.
        goals = load_goals(persona=persona)
        system_prompt = (
            f"## Your Role for This Session\n\n{agent}\n\n---\n\n{goals}"
            if goals else f"## Your Role for This Session\n\n{agent}"
        )
        clock = clock_line()
        # Stage 4 #22: the specialist's fixed first-turn reads, made by code — after the clock,
        # before the directive, in the user message (never the cached prefix: trap 6).
        if prefetch is None:
            try:
                from core import prefetch as _prefetch
                # On the local route the block must fit the local model's context window
                # (Fable review E; the cap is config/modules/prefetch.yaml local_cap_chars).
                prefetch = _prefetch.build(agent_name, user_input, "", persona,
                                           user_turn=False, bare=bare,
                                           local=(provider == "ollama"))
            except Exception as exc:  # noqa: BLE001 — a hint, never a cost
                logger.warning(f"[prefetch] {agent_name}: {exc}")
                prefetch = ""
        head = "\n\n---\n\n".join(x for x in (clock, prefetch) if x)
        body = f"{user_input}\n\n{evidence}" if evidence else user_input
        augmented_input = f"{head}\n\n---\n\n{body}" if head else body
        context_sections = {"agent_file": agent, "goals": goals, "clock": clock}
        if prefetch:
            context_sections["prefetch"] = prefetch

    # The user's logs and lists this agent may read — in the USER message, so creating one
    # never changes a cached system prefix (_data_object_manifest). Bare runs (code-only
    # agents, research) get none; an agent without a read grant gets "" from the registry.
    if not bare and agent_name != "research_agent":
        _objects = _data_object_manifest(agent_name, persona)
        if _objects:
            augmented_input = f"{_objects}\n\n---\n\n{augmented_input}"
            context_sections["data_objects"] = _objects
        # Finance's figures, summed by code from what is logged this period (Stage 3 plan
        # § 1.2) — in the user message, so the cached system prefix is untouched. Every path
        # that runs Finance passes here.
        if agent_name == "finance":
            _figures = _finance_block(persona)
            if _figures:
                augmented_input = f"{_figures}\n\n---\n\n{augmented_input}"
                context_sections["finance_figures"] = _figures

    tool_schemas, tool_handlers = register_tools()

    # Apply per-agent schema whitelist — only advertise tools the agent can call.
    allowed = get_allowed_tools(agent_name)
    if allowed is not None:  # None = allow all; [] = allow none
        allowed_set = set(allowed)
        tool_schemas = [s for s in tool_schemas if s["name"] in allowed_set]

    _agent_rec = _tr.push_agent(agent_name, provider or "", model_override or "", context_sections)
    try:
        # Stage 4 #20: the Pattern Miner gets a tools-off final round on every route that runs
        # it (review L4; Fable review E), and its text back from the local loop.
        _pm = agent_name == "pattern_miner"
        _final = {"final_round": True, "final_prompt": _pm_final_prompt()} if _pm else {}
        if provider == "openai":
            result = run_session_openai(system_prompt, augmented_input, tool_schemas, tool_handlers,
                                        model=model_override, history=history, **_final)
        elif provider == "ollama":
            result = run_session_ollama(system_prompt, augmented_input, tool_schemas, tool_handlers,
                                        model=model_override, base_url=base_url_override,
                                        history=history,
                                        **({**_final, "return_text": True} if _pm else {}))
        elif provider == "gemini":
            if agent_name == "research_agent":
                # Tools are passed now (2026-08-04). Before this, the grounded path took
                # none — so research_agent's `allowed_tools` had no effect whatsoever, and
                # the `fetch_url` line in its instruction file described something it could
                # not do. Its whitelist is what bounds this: keep it narrow.
                result = run_session_gemini_grounded(system_prompt, augmented_input,
                                                     tool_schemas, tool_handlers,
                                                     model=model_override)
            elif agent_name in (_HEAD_LAYER_AGENTS | _ROUTING_LAYER_AGENTS
                                | _CACHED_SPECIALISTS):
                # A caller's budget wins (the Coordinator's cut-package retry,
                # _run_coordinator); otherwise the agent's own (_CACHED_THINKING_BUDGETS).
                result = run_session_gemini_cached(system_prompt, augmented_input, tool_schemas,
                                                   tool_handlers, model=model_override, history=history,
                                                   attachments=attachments,
                                                   thinking_budget=thinking_budget
                                                   if thinking_budget is not None
                                                   else _CACHED_THINKING_BUDGETS.get(agent_name),
                                                   **({"max_output_tokens": max_output_tokens}
                                                      if max_output_tokens else {}))
            else:
                result = run_session_gemini(system_prompt, augmented_input, tool_schemas, tool_handlers,
                                            model=model_override, history=history,
                                            max_output_tokens=max_output_tokens
                                            or _WIDE_OUTPUT_AGENTS.get(agent_name, 4096),
                                            thinking_budget=thinking_budget
                                            if thinking_budget is not None
                                            else _PLAIN_THINKING_CAPS.get(agent_name),
                                            **_final)
        else:
            from core.router import log_model_error
            log_model_error(agent_name, provider or "unknown", model_override, f"unrecognised provider '{provider}' — no session started")
            raise RuntimeError(
                f"Agent '{agent_name}': unrecognised provider '{provider}'. "
                f"Valid values: gemini, openai, ollama, anthropic."
            )
    finally:
        _tr.pop_agent(_agent_rec)

    # Stage 4 #20: the weekly run's report is written by code from its final reply — only on its
    # own scheduled run, only from a valid reply, and only if the run did not write one itself.
    # An invalid reply writes nothing and files PATTERN_REPORT_MISSING (tools/pattern_report.py).
    if agent_name == "pattern_miner" and not bare:
        try:
            from core.prefetch import pattern_miner_run
            if pattern_miner_run(_agent_rec):
                from tools.pattern_report import write_from_reply
                _trace(f"[PATTERN_REPORT] {write_from_reply(result, _agent_rec, persona)}")
        except PersonaError:
            raise
        except Exception as exc:  # noqa: BLE001 — never fails the scheduled job
            logger.warning(f"[pattern_report] post-run hook: {exc}")

    # A specialist whose writes fail still returns a confident prose summary, and
    # the Synthesizer sees only that summary — so it reports success. On 2026-08-02
    # Logistics failed three save attempts and the user was told "The reminder for
    # the 15th is set." Nothing had been saved. Append the failures so the
    # Synthesizer can tell the user what did not happen.
    #
    # Head and routing layer excluded: the Synthesizer's own output goes straight
    # to the user, and the Coordinator's is parsed for SPECIALISTS_TO_CALL.
    if agent_name not in (_HEAD_LAYER_AGENTS | _ROUTING_LAYER_AGENTS):
        failures = _failed_tool_calls(_agent_rec)
        if failures:
            result = (f"{result}\n\n[TOOL FAILURES — these actions did NOT complete. "
                      f"Do not tell the user they succeeded.]\n" + "\n".join(failures))
    # Code's checks at the specialist's return, on EVERY path that runs it — pipeline dispatch,
    # run_subagent consults, scheduled single-agent runs, fire-and-forget and the A4 runner
    # (Stage 3 plan § 1.1 H1, § 1.2). Add-only: `result` is always a prefix of what is returned.
    if not bare:
        if agent_name == "physical_health":
            result = _physical_health_return(result, persona)
        elif agent_name == "finance":
            result = _finance_return(result, persona)
        # Stage 4 #14 (build-time amendment 3): today's counted signals at the same hook, on
        # every path — after the medication check, re-read from the logs this run just wrote.
        result = _counters_return(agent_name, result, persona)
        # Stage 4 M13: code writes Logistics' log entry from the calls that ran (its own record),
        # on every path. `result` is unchanged; coordination opportunities on real user turns only.
        if agent_name == "logistics":
            _logistics_return(_agent_rec, result, persona)
    return result


def _logistics_return(agent_rec, result: str, persona: str | None) -> None:
    """M13 — see tools/logistics_log.record_run. The bound turn decides whether the prose-derived
    list is written (no turn = not a user turn: fail closed, 4-6). Never raises."""
    try:
        user_turn = bool((_turn.current() or {}).get("user_turn"))
        with persona_scope(resolve_persona(persona)):
            _logistics_log.record_run(agent_rec, result, user_turn)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[logistics_log] not recorded: {exc}")


_COUNTED_SLOT_KEY = "counted"


def _pm_final_prompt() -> str:
    from tools.pattern_report import FINAL_PROMPT
    return FINAL_PROMPT


def _pattern_headline(persona: str | None) -> str:
    """#6 (4e) — see core/prefetch.pattern_headline. "" on any failure."""
    try:
        from core.prefetch import pattern_headline
        return pattern_headline(persona)
    except PersonaError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[PIPELINE] Pattern Miner headline: {exc}")
        return ""


def _speculative_calendar(persona: str | None):
    """4-2 — see core/prefetch.speculative_calendar. None on any failure."""
    try:
        from core.prefetch import speculative_calendar
        return speculative_calendar(persona)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[prefetch] speculative calendar: {exc}")
        return None


def _readback_snapshot(agents: list[str]) -> None:
    """M1 — see tools/contact_resolution.take_snapshot. Never raises."""
    try:
        from core.router import get_allowed_tools
        from tools.contact_resolution import CONTACT_WRITERS, PROFILE_WRITERS, take_snapshot
        held: set[str] = set()
        for a in agents:
            allowed = get_allowed_tools(a)
            held |= (CONTACT_WRITERS | PROFILE_WRITERS) if allowed is None else set(allowed)
        take_snapshot(_tr.get_trace(), bool(held & CONTACT_WRITERS), bool(held & PROFILE_WRITERS))
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[readback] snapshot not taken: {exc}")


def _readback_block(user_turn: bool) -> str:
    """M1 — the NEWLY SAVED read-back line for the Synthesizer, from this request's trace. ""
    on a turn with no user words, with nothing new, or on any error."""
    try:
        from tools.contact_resolution import readback_block
        return readback_block(_tr.get_trace(), user_turn)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[readback] not built: {exc}")
        return ""


def _counters_return(agent_name: str, result: str, persona: str | None) -> str:
    """#14 — code's counted signals at a counted specialist's return. Into the pipeline's open
    slot on the bound turn (the twins put them in one COUNTED SIGNALS bundle line), else
    appended to `result`. Add-only: `result` is always a prefix of what is returned; the
    specialist's own text — including any flag it raised — is never touched. Never raises."""
    try:
        from tools.domain_counters import SIGNALS_HEADING, counted_signals, owners
        if agent_name not in owners():
            return result
        with persona_scope(resolve_persona(persona)):
            text = counted_signals(agent_name)
        turn = _turn.current()
        slot = turn.get(_MEDICATION_SLOT) if isinstance(turn, dict) else None
        if isinstance(slot, dict):
            slot.setdefault(_COUNTED_SLOT_KEY, {})[agent_name] = text
            return result
        return f"{result}\n\n{SIGNALS_HEADING}:\n{text}" if text else result
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[counters] {agent_name} at return failed: {exc}")
        return result


_MEDICATION_SLOT = "medication"


def _physical_health_return(result: str, persona: str | None) -> str:
    """H1 — at Physical Health's return. (1) Record the doses on its `MEDICATION_TAKEN:` line,
    only when the bound turn is a real user turn (no turn, or a scheduled one, records nothing —
    fail closed). (2) Compute code's medication check AFTER that, so a dose reported this turn
    does not alarm. (3) Deliver: into the pipeline's open slot on the bound turn (the twin puts
    it in its own bundle line), else appended to `result`. Never raises; add-only."""
    try:
        from tools.clinical_checks import medication_note
        from tools.obligations import record_reported_doses, reported_doses_note
        turn = _turn.current()
        lines: list[str] = []
        if (turn or {}).get("user_turn") and "MEDICATION_TAKEN" in str(result).upper():
            with persona_scope(resolve_persona(persona)) as _p:
                lines = record_reported_doses(result, _p)
            if lines:
                _trace(f"[MEDICATION] recorded by code: {len(lines)}")
        slot = turn.get(_MEDICATION_SLOT) if isinstance(turn, dict) else None
        if isinstance(slot, dict):
            # Bound for the Synthesizer's own bundle line: never trimmed against the model's
            # text, so the line always carries its MUST_SURFACE (review item 3).
            slot.setdefault("dose_lines", []).extend(lines)
            slot["note"] = medication_note(persona)["text"]
            return result
        note = medication_note(persona, model_text=str(result))
        parts = [x for x in (reported_doses_note(lines), note["text"]) if x]
        if not parts:
            return result
        return (f"{result}\n\nMEDICATION (from code — read after this turn's doses were "
                f"recorded):\n" + "\n".join(parts))
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[medication] check at Physical Health's return failed: {exc}")
        return result


def _finance_return(result: str, persona: str | None) -> str:
    """Finance's figures after this turn's writes, appended to its result (add-only)."""
    try:
        from tools.finance_totals import finance_figures_note
        with persona_scope(resolve_persona(persona)) as _p:
            note = finance_figures_note(_p)
        return f"{result}\n\n{note}" if note else result
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[finance] figures note failed: {exc}")
        return result


def _finance_block(persona: str | None) -> str:
    """Finance's figures before this turn's writes, for the head of its user message."""
    try:
        from tools.finance_totals import finance_figures_block
        with persona_scope(resolve_persona(persona)) as _p:
            block = finance_figures_block(_p)
            # Part B (§ 18, Mike: spending "sits first and foremost with Finance and Synth"):
            # how purchases land for this user, beside the figures. "" while off.
            try:
                from tools.satisfaction import finance_line
                extra = finance_line(_p)
            except Exception:  # noqa: BLE001
                extra = ""
            return "\n\n".join(b for b in (block, extra) if b)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[finance] figures block failed: {exc}")
        return ""


def _failed_tool_calls(rec) -> list[str]:
    """
    Tool calls that failed and were never afterwards made to work, for reporting
    upward to the Synthesizer.

    A tool that failed and then succeeded on a retry is deliberately omitted: the
    action did happen, and reporting it would have the Synthesizer tell the user a
    save failed when it landed. Only a tool with no successful call anywhere in the
    session counts as a real failure.

    Any result beginning "Error" counts — that covers a bad call signature, a raised
    exception, and a permission denial such as a write to a non-allowlisted file. So
    does a call dispatch_tool() recorded as not ok, which since 2026-10-29 includes a
    tool returning {"error": ...} — a refused calendar read among them [DB-0910-02].
    """
    if rec is None:
        return []

    failures: dict[str, str] = {}
    succeeded: set[str] = set()
    for turn in rec.turns:
        for tc in turn.tool_calls:
            preview = str(tc.result_preview)
            # A designed pre-call refusal (a scheduled session's write) is not a failure to
            # report upward: nothing went wrong, and the Synthesizer would apologise for a save
            # nobody asked for. The ACTIONS row says it was not recorded.
            if _designed_refusal(preview):
                continue
            if preview.startswith("Error") or getattr(tc, "ok", True) is False:
                failures.setdefault(tc.name, preview[:300])
            else:
                succeeded.add(tc.name)

    return [f"- {name}: {msg}" for name, msg in failures.items() if name not in succeeded]


def _data_object_action_rows(turn: dict | None) -> list[str]:
    """ACTIONS-line rows for the user's logs this request — done by code, not on the trace."""
    turn = turn or {}
    rows = [f"- the user's \"{o['name']}\" log — started (created) this request"
            for o in turn.get("started", [])]
    rows += [f"- an entry for the user's \"{a['object']['name']}\" log — QUEUED, NOT YET "
             f"SAVED: it is recorded after this reply. Say it is being added; never that it "
             f"is added or saved" for a in turn.get("adding", [])]
    rows += [f"- a change to the user's \"{r['object']['name']}\" log — NOT YET MADE: it is "
             f"yours to make this turn with your own call, and done only once that call "
             f"succeeds" for r in turn.get("amending", []) if not r["result"].get("error")]
    # Places (phase 3): saved by code from the Coordinator's PLACES, before this reply.
    for p in (turn.get("places") or {}).get("saved", []):
        rows.append(f"- the user's place \"{p['name']}\" — "
                    + ("saved" if p["status"] == "saved" else "updated") + " this request")
    for p in (turn.get("places") or {}).get("flags", []):
        rows.append(f"- the user's place \"{p['name']}\" — {p['flag']} this request")
    return rows


# ---------------------------------------------------------------------------
# Places (data-objects phase 3 — archive/plans/data_objects_phase3_build_plan_2026-11-25.md)
# ---------------------------------------------------------------------------
# A8: `_resolve_places()` and `_places_block()` are pipeline concerns and stay in
# core/orchestrator.py beside `_resolve_data_objects()` / `_data_object_block()`; the logic is
# tools/saved_places.py.

_PLACES_RE = _re.compile(r'PLACES:\s*```json\s*(.*?)```', _re.DOTALL)
_PLACES_INLINE_RE = _re.compile(r'PLACES:\s*(\[.*?\])\s*(?:\n|\Z)', _re.DOTALL)


def _resolve_places(coord_output: str, persona: str | None = None, user_text: str = "",
                    user_turn: bool = True, hold_writes: bool = False) -> dict:
    """
    The Coordinator's PLACES → saved by code, before the reply (choice 5: one writer). Each item
    is {"name", "act": "save" | "private" | "public" | "forget" | "confirm", "area"?, "kind"?,
    "verdict"?, "occasion"?, "notes"?}. The description is written now — a local file, no
    latency; the lookup by name runs on a thread joined in `_places_block()` within the
    budget, and lands later if slower.

    Two items naming one place with different verdicts or occasions are a conflict (Mike's
    question on choice 5): neither is written, and the reply asks once.

    Also, on a real user turn: the user's answer to last turn's raises is read (declined /
    accepted / none), then the places near them that fit this turn are chosen in code — early,
    so Logistics sees them at dispatch. Never raises.
    """
    import time as _time
    out: dict = {"saved": [], "flags": [], "conflicts": [], "unknown": [], "lookups": [],
                 "near": {"lines": [], "attached": []}, "started": _time.monotonic()}
    persona = resolve_persona(persona)
    try:
        from tools import saved_places as SP
        SP.note_response(persona, user_text, user_turn)
        items: list = []
        m = _PLACES_RE.search(coord_output or "") or _PLACES_INLINE_RE.search(coord_output or "")
        if m:
            try:
                items = json.loads(m.group(1).strip())
            except json.JSONDecodeError as exc:
                logger.warning(f"[places] PLACES JSON parse error: {exc}")
        items = [i for i in items if isinstance(i, dict) and str(i.get("name") or "").strip()] \
            if isinstance(items, list) else []
        if items and user_turn and not hold_writes:
            by_name: dict[str, list[dict]] = {}
            for it in items:
                by_name.setdefault(SP._key(it["name"]), []).append(it)
            flag_names = {"private": "kept private", "public": "no longer private",
                          "forget": "forgotten", "confirm": "confirmed"}

            def _lookup(name: str, area: str, relocate: bool = False) -> None:
                box: dict = {"name": name}

                def _run(b=box):
                    try:
                        b["result"] = SP.locate(name, area, persona=persona, relocate=relocate)
                    except Exception as exc:  # noqa: BLE001
                        b["result"] = {"error": str(exc)}
                th = threading.Thread(target=_run, daemon=True, name="place_lookup")
                th.start()
                box["thread"] = th
                out["lookups"].append(box)

            with persona_scope(persona):
                for group in by_name.values():
                    acts = [str(g.get("act") or "save").strip().lower() for g in group]
                    saves = [g for g, a in zip(group, acts) if a in ("save", "relocate")]
                    # Two different verdicts or uses for one place in one turn: neither is
                    # written; the reply asks once (Mike's question on choice 5).
                    vals = {(SP.normalise_verdict(g.get("verdict")),
                             json.dumps(g.get("occasion"), sort_keys=True)) for g in saves
                            if g.get("verdict") or g.get("occasion")}
                    if len(vals) > 1:
                        out["conflicts"].append(group[0]["name"])
                        continue
                    merged: dict = {}
                    for g in saves:
                        merged.update({k: v for k, v in g.items() if v not in (None, "", [], {})})
                    name = group[0]["name"]
                    if saves:
                        res = SP.save(merged, source="said", persona=persona)
                        if res.get("status") not in ("saved", "updated"):
                            continue
                        name = res["name"]
                        out["saved"].append(res)
                        area = str(merged.get("area") or "")
                        if "relocate" in acts:
                            # "No, the one on Hill Street" — looked up again in that area, never
                            # the branch it was (review 2026-11-26 #9).
                            res["needs_lookup"] = True
                            _lookup(name, area, relocate=True)
                        elif res.get("needs_lookup"):
                            _lookup(name, area)
                    # Every other act for the same place runs too: "save Rossi's, and keep it
                    # private" is two acts, and the second was dropped (review #8). A `private`
                    # key on the save item means the same.
                    extra = [a for a in acts if a in flag_names]
                    if merged.get("private") is True and "private" not in extra:
                        extra.append("private")
                    for a in acts:
                        if a not in flag_names and a not in ("save", "relocate"):
                            logger.warning(f"[places] unknown PLACES act ignored: {a!r}")
                    for act in dict.fromkeys(extra):
                        if act == "confirm":
                            r = SP.confirm(name, persona=persona)
                        elif act == "forget":
                            r = SP.set_flag(name, "removed", persona=persona)
                        else:
                            r = SP.set_flag(name, "private", act == "private", persona=persona)
                        if r == "unknown":
                            out["unknown"].append(name)
                        else:
                            row = SP.find(name, include_hidden=True)
                            out["flags"].append({"name": row["name"] if row else name,
                                                 "flag": flag_names[act]})
        out["near"] = SP.turn_places(persona, user_text, user_turn)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[places] PLACES not resolved: {exc}")
    return out


def _places_block(places_turn: dict | None, persona: str | None, user_turn: bool) -> str:
    """The Synthesizer's facts about the user's places this turn — what code saved, whether
    its position was found (and whether it is the only one by that name), any conflict to ask
    about, the places near the user that fit, and the "keeps coming up" card. Names, streets
    and metres only: no coordinate can be in this string (test 5). Never raises."""
    import time as _time
    if places_turn is None:
        return ""
    parts: list[str] = []
    try:
        from tools import saved_places as SP
        budget = float(SP._limits()["lookup_budget_seconds"])
        deadline = places_turn.get("started", _time.monotonic()) + budget
        for box in places_turn.get("lookups", []):
            th = box.get("thread")
            if th is not None:
                th.join(timeout=max(0.0, deadline - _time.monotonic()))
        lookups = {b["name"]: b.get("result") for b in places_turn.get("lookups", [])}
        for p in places_turn.get("saved", []):
            verb = "Saved" if p["status"] == "saved" else "Updated"
            line = f"- {verb} \"{p['name']}\" just now"
            res = lookups.get(p["name"], "none") if p.get("needs_lookup") else "none"
            if res is None:
                line += " — where it is is still being looked up; don't say where it is"
            elif isinstance(res, dict) and res.get("error"):
                line += " — its location could not be found; don't say where it is"
            elif isinstance(res, dict) and res.get("ambiguous"):
                line += (f" — more than one place has that name; saved as the one at "
                         f"{res.get('address')}. Say that address once and ask if it's the "
                         f"right one")
            elif isinstance(res, dict) and res.get("address"):
                line += f" — at {res['address']}"
            if p.get("held"):
                line += (" — the verdict they gave earlier stands; nothing they said overrode "
                         "it")
            parts.append(line + ".")
        if user_turn:
            told = {p["name"] for p in places_turn.get("saved", [])}
            for a in SP.unsaid_ambiguities(persona):
                # A lookup that found more than one by that name, after its turn's reply had
                # gone (review 2026-11-26 #15c) — or on this turn, already said above.
                if a["name"] in told:
                    continue
                parts.append(f"- \"{a['name']}\" — more than one place has that name; it was "
                             f"saved as the one at {a['address']}. Say that address once and "
                             f"ask if it's the right one.")
        for f in places_turn.get("flags", []):
            parts.append(f"- \"{f['name']}\" — {f['flag']} just now.")
        for n in places_turn.get("conflicts", []):
            parts.append(f"- \"{n}\": two different verdicts or uses were given for it this "
                         f"turn — nothing was saved; ask once which they mean.")
        for n in places_turn.get("unknown", []):
            parts.append(f"- No saved place is called \"{n}\".")
        near = places_turn.get("near") or {}
        if near.get("lines"):
            parts.append("Saved places that fit this turn (from code):\n"
                         + "\n".join(near["lines"]))
        offer = SP.take_offer(persona, user_turn)
        if offer and offer.get("still_open"):
            parts.append(f"- Still waiting on its card in the app, asked earlier: "
                         f"\"{offer['question']}\" Do not ask it again.")
        elif offer:
            parts.append(f"- Offered this turn, by a card now in the app: "
                         f"\"{offer['question']}\" — the user answers with the card. Nothing "
                         f"is saved yet.")
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[places] block not built: {exc}")
    if not parts:
        return ""
    return "THE USER'S PLACES THIS TURN:\n" + "\n".join(parts)


def _note_place_raises(places_turn: dict | None, persona: str | None, reply: str) -> None:
    """After the reply: the attached places the reply named were raised (place_mentions)."""
    try:
        attached = ((places_turn or {}).get("near") or {}).get("attached") or []
        if attached:
            from tools import saved_places as SP
            SP.note_reply(persona, reply, attached)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[places] raises not noted: {exc}")


def _change_notes(persona: str | None, user_turn: bool) -> list[str]:
    """Guarded-field changes and questions queued by tools/data_objects.py — said once, on a
    real user turn. Never raises."""
    if not user_turn:
        return []
    try:
        from tools.data_objects import take_change_notes
        with persona_scope(resolve_persona(persona)):
            return take_change_notes()
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[data_objects] change notes not read: {exc}")
        return []


def _action_block(data_turn: dict | None = None) -> str:
    """The ACTIONS provenance block for the Synthesizer — evidence, not a claim.

    Called after _dispatch_from_coordinator() returns, which is the first moment
    every blocking specialist has finished and its tool calls are on the trace.
    Two things follow from reading the trace here rather than inside the dispatch
    loop, and both are deliberate:

    - It is **request-scoped**, per Mike's 2026-08-15 decision. That decision was
      taken while per-agent attribution was also broken — [DB-0810-02],
      `pop_agent()` not restoring the previous `current_agent`. **That bug was
      fixed 2026-08-18**, so the technical blocker is gone; request scope now
      stands on Mike's decision alone. Widening it to per-agent is a product
      choice to put to him, not a repair.
    - The fire-and-forget Diarist is excluded automatically: it runs on its own
      thread with a fresh trace (see trace.push_agent), so its journal write is
      not on this one. Good — it is still running when this is read, and a line
      whose contents depended on thread timing would not be evidence of anything.

    Classification of which tools count lives in core/actions.py, in one place.
    """
    from core.actions import action_provenance_block
    block = action_provenance_block(_tr.get_trace(), _data_object_action_rows(data_turn))
    # Also emitted to the journal, at INFO on its own logger for the reason given
    # at _dev_request_log: the module logger is pinned to WARNING and _trace() is
    # a no-op in the service. This is what makes the line checkable in production
    # without reading a trace file — "did the system know an action ran" is then
    # answered by grep, not by asking a model.
    _actions_log.info("[actions] " + " | ".join(
        ln.lstrip("- ") for ln in block.splitlines()[1:]
    ))
    return block


_actions_log = logging.getLogger("metatron.actions")
_actions_log.setLevel(logging.INFO)


def _resolve_knowledge(coord_output: str, persona: str | None = None,
                       query: str = "") -> list[dict]:
    """
    Parse KNOWLEDGE_TO_LOAD from Coordinator output and fetch those wisdom entries.

    The Coordinator sees only the manifest — subject names, never contents — and names the
    subjects this turn needs. Selection therefore costs nothing: it happens inside a
    Flash-Lite turn that already runs, so a casual food question reaches the user's standing
    breakfast composition without dispatching Physical Health at all. That case is the whole
    reason this layer exists.

    THREE WAYS THE BLOCK CAN BE WRONG, AND ALL THREE ARE TOLERATED. Absent (the common case —
    most turns need no standing knowledge), malformed, and — the one easily missed —
    **hallucinated**: a domain name that does not exist. `_AGENT_NAME_MAP` below is the
    standing proof that Flash-Lite emits variant strings for enumerated values, so names go
    through the alias map first and are then intersected against domains that actually hold
    entries. Anything left over is dropped and traced, never queried.

    A name that falls through the alias map to the overflow queue is NOT accepted as `other`:
    resolve_domain() returns "other" for anything it does not recognise, so treating that as a
    hit would turn every hallucinated subject into a read of the unclassified bucket.

    Returns entries newest-first, capped per domain by read_wisdom. Never raises.
    """
    import re as _re

    match = _re.search(r'KNOWLEDGE_TO_LOAD:\s*```json\s*(.*?)```', coord_output, _re.DOTALL)
    if not match:
        match = _re.search(r'KNOWLEDGE_TO_LOAD:\s*(\[.*?\])', coord_output, _re.DOTALL)
    if not match:
        return []

    try:
        requested = json.loads(match.group(1).strip())
    except json.JSONDecodeError as exc:
        logger.warning(f"[knowledge] KNOWLEDGE_TO_LOAD JSON parse error: {exc}")
        return []
    if not isinstance(requested, list):
        return []

    try:
        from tools.wisdom import domains_present, read_wisdom, resolve_domain

        with persona_scope(resolve_persona(persona)):
            present = set(domains_present())

            wanted: list[str] = []
            dropped: list[str] = []
            for raw in requested:
                resolved, proposed = resolve_domain(str(raw))
                if proposed or resolved not in present:
                    dropped.append(str(raw))
                elif resolved not in wanted:
                    wanted.append(resolved)

            if dropped:
                _trace(f"[KNOWLEDGE] dropped unknown/empty domains: {dropped}")
            if not wanted:
                return []

            # One read per domain, not one read across all of them. The cap is per domain by
            # design: the Coordinator is told to select adjacent body domains together
            # ("sleep" with "fitness" and "health"), and a single shared cap would let one
            # crowded domain return 15 entries and starve the other two entirely.
            entries: list[dict] = []
            for domain in wanted:
                # [DB-0815-13] past the read cap, the user's turn picks which entries come.
                for entry in read_wisdom(domains=[domain], query=query):
                    if entry.get("key") == "_truncated":
                        continue
                    entries.append({**entry, "domain": entry.get("domain") or domain})
    except Exception as exc:
        logger.warning(f"[knowledge] fetch failed: {exc}")
        return []

    _trace(f"[KNOWLEDGE] loaded {len(entries)} entries from {wanted}")
    return entries


def _knowledge_block(entries: list[dict], domains: list[str] | None = None) -> str:
    """
    Render fetched wisdom entries for a model's input.

    `provenance` governs how the fact is put back to the user — the constitution's
    hypotheses-not-verdicts rule. An observed pattern stated to the user as established
    fact is the failure this field exists to prevent.

    THE HEDGE IS INSIDE THE CLAIM, NOT BESIDE IT ([DB-0818-08], 2026-09-03). Until now
    this rendered `key (observed): value` and appended a rule — "put those back
    tentatively". That is a marker beside a fact, which is an instruction a model can
    weigh against being helpful, and THIS EXACT PATTERN HAS ALREADY FAILED HERE: on
    2026-08-18 a `[RETRIEVAL: NONE]` marker was attached to a turn with zero retrieved
    sources and the Synthesizer softened it rather than refusing, answering an invented
    train incident as fact.

    So an observed entry is no longer rendered as a fact at all. Its sentence is about
    the inference — "you inferred this, and have not confirmed it" — so a model copying
    the line into its answer copies the hedge with it, and there is no separate rule left
    to negotiate with. A stated entry renders bare, because the user said it and the tool
    is not entitled to be tentative about his own account of his life.

    The value itself is never rewritten, only prefixed: case surgery on a string opening
    with a proper noun is how a hedge turns into a visible mangling.

    `domains` optionally narrows to the subset one specialist should see.
    """
    if domains is not None:
        entries = [e for e in entries if e.get("domain") in domains]
    if not entries:
        return ""

    lines = []
    for e in entries:
        prefix = f"- [{e.get('domain', 'other')}] {e.get('key', '')}: "
        value = e.get("value", "")
        if e.get("provenance", "observed") == "stated":
            lines.append(prefix + str(value))
        else:
            lines.append(
                prefix + "you inferred this, and have not confirmed it with the user "
                f"— {value}"
            )
    return (
        "KNOWLEDGE ON FILE (standing facts about the user, already recorded — treat as "
        "known, do not ask the user to repeat them):\n" + "\n".join(lines)
    )


def _resolve_data_objects(coord_output: str, persona: str | None = None,
                          user_turn: bool = True, hold_writes: bool = False) -> dict:
    """
    Parse DATA_OBJECTS from Coordinator output: start a log, mark an entry on its way, and
    pre-fetch a log the turn reads (custom-logs plan § 3.4–3.5). The sibling of
    `_resolve_knowledge()`, and it rides the same path: the Coordinator sees only names (the
    per-turn manifest), names what this turn needs, and code resolves — so the reply can say
    "started" or "adding" truthfully, and the entries reach the Synthesizer with no extra
    tool round.

    Each item is {"name": …, "act": "start" | "add" | "read" | "amend"} (+ description / fields /
    identity on a start). Absent, malformed and hallucinated names are all tolerated, as in
    `_resolve_knowledge()`: an unknown name is reported to the Synthesizer, never invented.

    `user_turn` False (a scheduled session — no user speech) starts nothing and marks
    nothing; the Diarist is refused on such a turn anyway ([DB-0822-05]).

    `hold_writes` (M7, live only — the twins pass it only while `_CLARIFY_HOLD_LIVE` is on and
    the Coordinator asked a real question): start / add / amend are skipped exactly as on a
    scheduled session, so no pending marker is set and no false "didn't save" note appears.

    THE MARKER IS SET HERE, BEFORE THE REPLY, and cleared by the write. That ordering is what
    lets a read on the very next turn wait out a Diarist still running, and what makes a
    write that never lands visible (tools/data_objects.py, the pending marker).

    A8: stays in core/orchestrator.py beside `_resolve_knowledge()` — pipeline, not config.
    Never raises.
    """
    turn: dict = {"started": [], "matched": [], "adding": [], "reads": [], "unknown": [],
                  "delegated": [], "archived": [], "amending": [], "read_only": []}
    match = _re.search(r'DATA_OBJECTS:\s*```json\s*(.*?)```', coord_output, _re.DOTALL)
    if not match:
        match = _re.search(r'DATA_OBJECTS:\s*(\[.*?\])\s*(?:\n|\Z)', coord_output, _re.DOTALL)
    if not match:
        return turn
    try:
        items = json.loads(match.group(1).strip())
    except json.JSONDecodeError as exc:
        logger.warning(f"[data_objects] DATA_OBJECTS JSON parse error: {exc}")
        return turn
    if not isinstance(items, list):
        return turn
    writes_ok = user_turn and not hold_writes

    try:
        from tools import data_objects as DO

        with persona_scope(resolve_persona(persona)):
            for it in items:
                if not isinstance(it, dict):
                    continue
                name = str(it.get("name") or "").strip()
                act = str(it.get("act") or "").strip().lower()
                if not name or act not in ("start", "add", "read", "amend"):
                    continue
                if act == "start":
                    if not writes_ok:
                        continue
                    out = DO.create_object(
                        name, description=str(it.get("description") or ""),
                        fields=it.get("fields") if isinstance(it.get("fields"), dict) else None,
                        identity=str(it.get("identity") or "occurrence"), persona=persona)
                    if out.get("created"):
                        turn["started"].append(out["object"])
                    elif out.get("match"):
                        turn["matched"].append({"asked": name, "object": out["match"]})
                    continue
                # Exact name, core name or alias only. A near name is NOT taken as a match:
                # close_match's ratio exists to refuse a duplicate at creation, and here it
                # would file "my wine log" under Wins (Fable review, 2026-11-22). The nearest
                # name goes to the Synthesizer instead, to ask about.
                obj = DO.resolve(name)
                if obj is None:
                    near = DO.close_match(name)
                    turn["unknown"].append({"name": name,
                                            "near": near["name"] if near else ""})
                    continue
                if act in ("add", "amend") and DO.code_kept(obj):
                    # Places (review 2026-11-26 #2): kept from the Coordinator's PLACES by code.
                    # Marking an entry on its way would send the Diarist to a refused write and
                    # reach the user as "did not save".
                    if not any(o["id"] == obj["id"] for o in turn.setdefault("code_kept", [])):
                        turn["code_kept"].append(DO.public(obj))
                    continue
                if act in ("add", "amend") and DO.read_only(obj):
                    # A computed view (Medication taken today) takes no entry and no change:
                    # marking one on its way would send the Diarist to a write that is refused,
                    # and the failed write would reach the user as "did not save" (D11).
                    if writes_ok and not any(o["id"] == obj["id"] for o in turn["read_only"]):
                        turn["read_only"].append(DO.public(obj))
                    continue
                if act == "add":
                    if not writes_ok:
                        continue
                    if obj.get("status") == "archived":
                        turn["archived"].append(DO.public(obj))
                        continue
                    if not any(a["object"]["id"] == obj["id"] for a in turn["adding"]):
                        turn["adding"].append({"object": DO.public(obj),
                                               "fields": DO.fields_of(obj),
                                               "token": DO.mark_pending(obj["id"])})
                elif act == "amend" and not writes_ok:
                    continue        # a scheduled session changes nothing the user keeps
                elif act == "amend":
                    # A correction to what is already kept, or a change to the log itself
                    # (Mike, 2026-11-22: its own act, not folded into "read", so code can see
                    # the intent). The entries are fetched for the Synthesizer, which makes
                    # the change; NOTHING is queued for the Diarist, which is told it is not
                    # a new entry. A message may still add one entry and fix another — each
                    # item names its own act.
                    if any(r["object"]["id"] == obj["id"] for r in turn["amending"]):
                        continue
                    prior = next((r for r in turn["delegated"]
                                  if r["object"]["id"] == obj["id"]), None)
                    if prior is not None:
                        prior["amend"] = True       # one dispatch: read it, then correct it
                        prior["read"] = True
                        continue
                    if obj.get("store") != "archive":
                        tool = DO.NATIVE_READ.get(obj.get("store", ""))
                        cands = list(obj.get("relevant_agents") or []) + [
                            a for a in DO.TAGGABLE_AGENTS if a not in (obj.get(
                                "relevant_agents") or [])]
                        holder = next((a for a in cands if tool and DO._holds(a, tool)), "")
                        turn["delegated"].append({"object": DO.public(obj), "agent": holder,
                                                  "amend": True})
                        continue
                    adding_now = any(a["object"]["id"] == obj["id"] for a in turn["adding"])
                    got = DO.fetch("synthesizer", obj["id"], wait=not adding_now)
                    turn["amending"].append({"object": DO.public(obj), "result": got})
                elif act == "read":
                    if any(r["object"]["id"] == obj["id"] for r in turn["reads"]) or any(
                            r["object"]["id"] == obj["id"] for r in turn["delegated"]):
                        continue
                    if obj.get("store") != "archive":
                        # A store with its own read tool is read only by an agent holding it
                        # (plan § 3.3, review finding 7 — no widening), so the Synthesizer
                        # cannot be handed it. The area that holds the reader is sent to read
                        # it back instead, so the ask is answered rather than met with silence.
                        tool = DO.NATIVE_READ.get(obj.get("store", ""))
                        cands = list(obj.get("relevant_agents") or []) + [
                            a for a in DO.TAGGABLE_AGENTS if a not in (obj.get(
                                "relevant_agents") or [])]
                        if DO.read_only(obj):
                            # A computed view has no store tool: it is read back with
                            # read_data_object, by an area the read rule lets read it.
                            tool = "read_data_object"
                            cands = [a for a in cands if DO.may_read(a, obj)[0]]
                        holder = next((a for a in cands if tool and DO._holds(a, tool)), "")
                        turn["delegated"].append({"object": DO.public(obj), "agent": holder})
                        continue
                    # An entry being added this same turn cannot have landed yet: do not wait
                    # the pending window for it — the read is told it is on its way instead.
                    adding_now = any(a["object"]["id"] == obj["id"] for a in turn["adding"])
                    got = DO.fetch("synthesizer", obj["id"], wait=not adding_now)
                    turn["reads"].append({"object": DO.public(obj), "result": got,
                                          "readers": sorted(DO.readers(obj)),
                                          "adding_now": adding_now})
    except Exception as exc:
        logger.warning(f"[data_objects] resolution failed: {exc}")
    _trace(f"[DATA_OBJECTS] started={len(turn['started'])} adding={len(turn['adding'])} "
           f"reads={len(turn['reads'])} amending={len(turn['amending'])} "
           f"delegated={len(turn['delegated'])} "
           f"unknown={turn['unknown']}")
    return turn


def _render_entries(result: dict) -> str:
    entries = result.get("entries") or []
    if not entries:
        return "  (no entries yet)"
    lines = []
    for e in entries:
        fields = {k: v for k, v in e.items() if k not in ("n", "previous")}
        lines.append(f"  {e.get('n')}. " + json.dumps(fields, ensure_ascii=False))
    more = (f"\n  (showing the latest {len(entries)} of {result.get('total')})"
            if result.get("truncated") else "")
    return "\n".join(lines) + more


def _data_object_block(turn: dict | None, unsaved: list[str],
                       offer: dict | None = None, changes: list[str] | None = None) -> str:
    """The Synthesizer's facts about the user's logs this turn: what was started, what is on
    its way (NOT saved yet — the write lands after the reply), what a read found, what no
    log is called, and any earlier entry that did not save. Facts only; what to say about
    them is synthesizer.md's (One Home Per Rule Class)."""
    turn = turn or {}
    parts: list[str] = []
    for o in turn.get("started", []):
        parts.append(f"- Started a new log, \"{o['name']}\", just now.")
    for m in turn.get("matched", []):
        parts.append(f"- \"{m['asked']}\" is already kept as \"{m['object']['name']}\" — "
                     f"no new log was started.")
    for a in turn.get("adding", []):
        parts.append(f"- This turn's entry for \"{a['object']['name']}\" is being added "
                     f"after this reply — it is not saved yet.")
    for r in turn.get("reads", []):
        res = r["result"]
        if res.get("error"):
            parts.append(f"- \"{r['object']['name']}\": {res['error']}")
            continue
        status = " (archived)" if res.get("status") == "archived" else ""
        later = (" This turn's new entry is not among them yet — it is being added after "
                 "this reply." if r.get("adding_now") else "")
        parts.append(f"- \"{r['object']['name']}\"{status} — entries, numbered:{later}\n"
                     + _render_entries(res))
    for r in turn.get("amending", []):
        res = r["result"]
        if res.get("error"):
            parts.append(f"- \"{r['object']['name']}\" (being changed): {res['error']}")
            continue
        parts.append(f"- The user is changing \"{r['object']['name']}\" — an entry already "
                     f"kept, or the log itself. Nothing new is recorded for the correction; "
                     f"the change is yours to make. Entries, numbered:\n"
                     + _render_entries(res))
    for r in turn.get("delegated", []):
        if r["agent"] and r.get("amend"):
            parts.append(f"- \"{r['object']['name']}\" — the change is made by a specialist "
                         f"this turn; what it did is in that specialist's output.")
        elif r["agent"]:
            parts.append(f"- \"{r['object']['name']}\" — read back by a specialist this "
                         f"turn; its entries are in that specialist's output.")
        elif r.get("amend"):
            parts.append(f"- \"{r['object']['name']}\" cannot be changed this turn.")
        else:
            parts.append(f"- \"{r['object']['name']}\" cannot be read back this turn.")
    for o in turn.get("archived", []):
        parts.append(f"- \"{o['name']}\" is archived — nothing was added to it. It can be "
                     f"unarchived.")
    for o in turn.get("read_only", []):
        parts.append(f"- \"{o['name']}\" is read from the doses marked done on the user's "
                     f"habits — nothing was added to it or changed in it this turn. A dose "
                     f"the user took is recorded on its medication habit; adding, removing or "
                     f"changing a medication they take is a change to their medication "
                     f"profile, which goes to Physical Health.")
    for o in turn.get("code_kept", []):
        parts.append(f"- \"{o['name']}\" is kept by code from what the user says about each "
                     f"place — nothing is added to it or changed in it here; a place they named "
                     f"this turn is in THE USER'S PLACES block.")
    for u in turn.get("unknown", []):
        n, near = (u["name"], u["near"]) if isinstance(u, dict) else (u, "")
        hint = (f" The closest kept is \"{near}\" — ask whether that is the one; do not "
                f"assume it." if near else "")
        parts.append(f"- No log is called \"{n}\".{hint}")
    for n in unsaved:
        parts.append(f"- An entry the user asked to keep in \"{n}\" earlier did NOT save.")
    # Guarded fields reconciled by code (phase 3, plan § 4): a change said once; a question
    # when a weaker source keeps contradicting what the user said.
    for c in changes or []:
        parts.append(f"- {c}")
    if offer and offer.get("still_open"):
        parts.append(f"- Still waiting on its card in the app, asked earlier: "
                     f"\"{offer['question']}\" Do not ask it again. Nothing is started yet.")
    elif offer:
        parts.append(f"- Offered this turn, by a card now in the app: \"{offer['question']}\" "
                     f"— the user answers with the card, not in words. Nothing is started yet.")
    if not parts:
        return ""
    return "THE USER'S LOGS THIS TURN:\n" + "\n".join(parts)


def _data_object_directive(turn: dict | None, agent: str) -> str:
    """What one dispatched agent is handed about the user's logs this turn: for the Diarist,
    the entry to record and the object to record it in; for a specialist, the pre-fetched
    entries of the logs it reads."""
    turn = turn or {}
    if agent == "diarist":
        adding_ids = {a["object"]["id"] for a in turn.get("adding", [])}
        corrected = ([r["object"] for r in turn.get("amending", [])]
                     + [r["object"] for r in turn.get("delegated", []) if r.get("amend")])
        # A log started this turn with no first entry: the request to start it is not an
        # entry (live check, 2026-11-22 — it was filed as entry 1).
        started_empty = [o for o in turn.get("started", []) if o["id"] not in adding_ids]
        not_new = [f"- \"{o['name']}\" — just started for the user; it has no entry yet. "
                   f"Record nothing in it." for o in started_empty]
        for o in corrected:
            if o["id"] in adding_ids:
                not_new.append(f"- \"{o['name']}\" — this message ALSO adds a new entry to it: "
                               f"record only that new entry; the correction is not one.")
            else:
                not_new.append(f"- \"{o['name']}\" — record nothing in it for the "
                               f"correction, and change nothing in it.")
        hold = ("NOT A NEW ENTRY — these logs take nothing from you this turn: a correction is "
                "made by another agent, and a new log starts empty (journal as usual):\n"
                + "\n".join(not_new)) if not_new else ""
        lines = [f"- \"{a['object']['name']}\" — record it with write_data_object, object "
                 f"\"{a['object']['id']}\""
                 + (f"; give the entry under its fields: {', '.join(a['fields'])}"
                    if a.get("fields") else "") + "."
                 for a in turn.get("adding", [])]
        record = ("LOG ENTRY TO RECORD (the user asked for this to be kept in their log — "
                  "record what they said, with any relative time or place resolved as the "
                  "tool describes, in that log and nowhere else for this entry):\n"
                  + "\n".join(lines)) if lines else ""
        return "\n\n".join(x for x in (record, hold) if x)
    blocks = [f"- \"{r['object']['name']}\":\n" + _render_entries(r["result"])
              for r in turn.get("reads", [])
              if agent in r.get("readers", []) and not r["result"].get("error")]
    asks = [f"- \"{r['object']['name']}\" — read it with read_data_object, object "
            f"\"{r['object']['id']}\", and give its entries, dated, in your output."
            for r in turn.get("delegated", [])
            if r["agent"] == agent and (not r.get("amend") or r.get("read"))]
    fixes = [f"- \"{r['object']['name']}\" — the user is correcting something already kept "
             f"there. Read it with read_data_object, object \"{r['object']['id']}\", then make "
             f"the change with that store's own tool, and say in your output what you changed."
             for r in turn.get("delegated", []) if r["agent"] == agent and r.get("amend")]
    out = []
    near = ((turn.get("places") or {}).get("near") or {}).get("lines") or []
    if agent == "logistics" and near:
        # Venue questions are Logistics' (coordinator.md): it sees the user's own places that
        # fit, so it does not suggest new ones while passing over a go-to or an avoid.
        out.append("THE USER'S SAVED PLACES THAT FIT THIS TURN (from code — distances only):\n"
                   + "\n".join(near))
    if blocks:
        out.append("THE USER'S LOG ENTRIES (already recorded):\n" + "\n".join(blocks))
    if asks:
        out.append("LOG TO READ BACK (the user asked to see it):\n" + "\n".join(asks))
    if fixes:
        out.append("LOG TO CORRECT:\n" + "\n".join(fixes))
    return "\n\n".join(out)


def _unsaved_log_notes(persona: str | None, user_turn: bool) -> list[str]:
    """Logs whose entry did not save and the user has not been told on a reply — each
    returned once (tools/data_objects.take_turn_notes). Real user turns only, so a scheduled
    session never spends the note. Never raises."""
    if not user_turn:
        return []
    try:
        from tools.data_objects import take_turn_notes

        with persona_scope(resolve_persona(persona)):
            return take_turn_notes()
    except Exception as exc:
        logger.warning(f"[data_objects] unsaved-note check failed: {exc}")
        return []


def _data_object_ids(turn: dict | None) -> frozenset:
    """Every log this turn's resolver started, added to, amended or delegated — the derived
    writer leaves those alone (phase 2 plan § 3.5, review R9). A8: stays here, beside
    `_data_object_block()`."""
    turn = turn or {}
    ids = set()
    for key in ("started", "archived", "read_only"):
        ids |= {o.get("id") for o in turn.get(key, []) if isinstance(o, dict)}
    for key in ("adding", "amending", "delegated", "reads"):
        ids |= {r["object"].get("id") for r in turn.get(key, [])
                if isinstance(r, dict) and isinstance(r.get("object"), dict)}
    return frozenset(i for i in ids if i)


def _take_log_offer(persona: str | None, user_turn: bool) -> dict | None:
    """Raise a noticed log's card at the start of a real user turn's Synthesizer pass and return
    the question for the logs block (tools/noticed_logs.take_offer). Never on a scheduled
    session. A8: stays in core/orchestrator.py beside `_unsaved_log_notes()`. Never raises."""
    if not user_turn:
        return None
    try:
        from tools.noticed_logs import take_offer

        return take_offer(resolve_persona(persona))
    except Exception as exc:
        logger.warning(f"[noticed] offer not taken: {exc}")
        return None


def _offer_receipt(text: str, persona: str | None, before: set,
                   model_text: str | None = None) -> str:
    """The question for every offer card raised this turn, APPENDED when the reply did not
    already send the user to the card — never a replacement (phase 2 plan § 3.3, review R2).
    A reply that asked in its own words but did not point at the app gains only the pointer.
    A8: stays in core/orchestrator.py beside `_take_log_offer()`. Never raises."""
    try:
        from tools.noticed_logs import questions_since

        asks = questions_since(resolve_persona(persona), before)
    except Exception as exc:
        logger.warning(f"[noticed] offer receipt skipped: {exc}")
        return text
    if not asks:
        return text
    said = text if model_text is None else model_text
    low = (said or "").casefold()
    points = bool(said and _ASKS_FOR_APPROVAL_RE.search(said))
    extra = []
    for a in asks:
        asked = bool(a["phrase"]) and a["phrase"].casefold() in low
        if asked and points:
            continue
        extra.append("Tap Yes or No in the app to answer." if asked
                     else f"{a['question']} Tap Yes or No in the app.")
    if not extra:
        return text
    add = " ".join(dict.fromkeys(extra))
    return f"{text.rstrip()}\n\n{add}" if text and text.strip() else add


_WISDOM_PROPOSAL_RE = _re.compile(
    # Bare form has no trailing anchor on purpose: agent files specify a one-line block, and
    # requiring a blank line after it would silently miss every proposal a model emitted
    # mid-output. Non-greedy stops at the first closing bracket — the schema is flat, so there
    # is nothing to nest.
    r'WISDOM_PROPOSAL:\s*(?:```(?:json)?\s*(?P<fenced>.*?)```|(?P<bare>\[.*?\]|\{.*?\}))',
    _re.DOTALL,
)


def _reroute_refused_complaint(agent: str, key: str, value: str,
                               result: str, persona: str | None = None) -> None:
    """A wisdom proposal refused as a complaint is recorded as a quality event instead.

    WHY THIS IS IN PYTHON AND NOT AN AGENT INSTRUCTION (Mike's build, 2026-09-04). The six
    specialists that emit `WISDOM_PROPOSAL` are exactly the six NOT granted
    `write_quality_event` — only the Coordinator and Synthesizer have it. So the obvious
    design, telling the refused agent to log it instead, names a tool the agent cannot
    call: the `.claude/rules/agent-files.md` trap, one layer along. Granting six agents a
    new tool to salvage a misfile is a large Red-tier change for a small problem.

    Doing it here needs no grant at all. The specialist proposes as it always has; the
    store refuses; the orchestrator — which is already the only writer on this path —
    records the complaint where a defect can actually be fixed.

    THE POINT IS THAT THE INFORMATION IS NOT LOST. A guard that refuses without a
    destination just deletes the user's complaint more tidily than storing it wrongly did:
    on the Diarist's fire-and-forget path nobody even reads the refusal string. Recording
    it is what makes the refusal an improvement rather than a quieter failure.

    Silent on anything that is not a refusal — a normal write returns a confirmation and
    falls straight through.
    """
    if not isinstance(result, str) or not result.startswith("Not recorded:"):
        return
    if "reads as a report about this system" not in result:
        return          # the reserved-terms refusal (medication/clinical/crisis) — not ours
    try:
        from tools.logger import write_quality_event
        with persona_scope(resolve_persona(persona)):
            write_quality_event(
                event_type="USER_CORRECTION",
                source_agent=agent,
                detail=(f"Complaint about the tool was proposed as a standing fact and "
                        f"refused by the wisdom store's complaint guard. "
                        f"Proposed key: {key!r}. What the user reported: {value}"),
            )
        _trace(f"[KNOWLEDGE] {agent}'s complaint '{key}' rerouted to a quality event")
    except Exception as exc:
        # Never raise into the pipeline for bookkeeping. The refusal already happened and
        # the trace above records the attempt; a failed reroute must not cost the turn.
        logger.warning(f"[knowledge] could not reroute {agent} complaint '{key}': {exc}")


# Tools that put text from outside the user in front of a model. See _file_wisdom_proposals.
_UNTRUSTED_READ_TOOLS = frozenset({"read_email", "fetch_url", "fetch_rendered",
                                   # mail-derived subjects/snippets; invite text by outsiders
                                   "read_intake_queue", "read_calendar"})
# Agents whose output is web text with no tool call to see: the Research Agent's grounded
# path searches inside the model call itself.
_UNTRUSTED_OUTPUT_AGENTS = frozenset({"research_agent"})


def _file_wisdom_proposals(outputs: dict, persona: str | None = None) -> dict:
    """
    File WISDOM_PROPOSAL blocks emitted by specialists, and strip them from what the
    Synthesizer sees. Returns the cleaned outputs.

    WHY PYTHON PARSES THIS AND NO MODEL RELAYS IT. Specialist output reaches the Synthesizer
    as one opaque prose blob. A "propose a fact" field carried inside that blob would need
    Flash-Lite to emit it, Pro to notice it amid everything else, and Pro to re-key it
    faithfully into a tool call — three lossy hops for a fact whose entire purpose is that the
    user never has to say it twice. `SPECIALISTS_TO_CALL` is the standing proof of the
    alternative: structured relay in this pipeline means Python parses it.

    This is also what makes "propose only" mean something for the seven specialists that read
    the store and must not write to it. Until B2 closes the allowlist gap (`dispatch_tool()`
    checks nothing), a withheld grant is not enforcement — so the real control is that those
    agents are given a channel that lands here, where every write is attributable and capped
    by the schema rather than by an instruction they might not follow.

    Stripped before synthesis on the discretion principle: a proposal is the system's own
    bookkeeping, and a Synthesizer that can see it can narrate it.

    NOTHING FROM A TURN THAT READ MAIL OR A PAGE IS FILED AS `stated` (2026-11-05 review,
    finding 21). `stated` is filed at once and rendered as bare fact in every later prompt;
    text an email or a web page put in front of a specialist is not the user's testimony,
    and the untrusted-content wrapper governs instructions, not what a model proposes. So
    those turns' proposals are forced to `observed`, which waits for a second sighting and is
    put back to the user as an inference.
    """
    if not outputs:
        return outputs

    from tools.wisdom import write_wisdom

    _t = _tr.get_trace()
    read_untrusted = _t is not None and any(
        tc.name in _UNTRUSTED_READ_TOOLS
        for rec in _tr._walk_agents(list(_t.pipeline))
        for turn in rec.turns
        for tc in turn.tool_calls
    )
    # Stage 4 review L3, scoped (Fable review): a PREFETCHED block that carried calendar events
    # leaves no tool-call record (prefetch calls the handler directly), so it names the agent
    # whose input held them. Only THAT agent's proposals are forced to `observed`.
    prefetched_untrusted = set(getattr(_t, "prefetched_untrusted_agents", None) or ()) \
        if _t is not None else set()

    cleaned: dict = {}
    for agent, text in outputs.items():
        if not isinstance(text, str) or "WISDOM_PROPOSAL:" not in text:
            cleaned[agent] = text
            continue

        proposals: list = []
        for match in _WISDOM_PROPOSAL_RE.finditer(text):
            raw = (match.group("fenced") or match.group("bare") or "").strip()
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as exc:
                logger.warning(f"[knowledge] {agent} WISDOM_PROPOSAL parse error: {exc}")
                continue
            proposals.extend(parsed if isinstance(parsed, list) else [parsed])

        with persona_scope(resolve_persona(persona)):
            for prop in proposals:
                if not isinstance(prop, dict):
                    continue
                key, value = prop.get("key", ""), prop.get("value", "")
                if not key or not value:
                    continue
                try:
                    result = write_wisdom(
                        key=key,
                        value=value,
                        domain=prop.get("domain", ""),
                        provenance=("observed"
                                    if read_untrusted or agent in _UNTRUSTED_OUTPUT_AGENTS
                                    or agent in prefetched_untrusted
                                    else prop.get("provenance", "")),
                    )
                    _trace(f"[KNOWLEDGE] proposal from {agent}: {result}")
                    _reroute_refused_complaint(agent, key, value, result, persona)
                except Exception as exc:
                    logger.warning(f"[knowledge] {agent} proposal '{key}' failed: {exc}")

        cleaned[agent] = _WISDOM_PROPOSAL_RE.sub("", text).strip()

    return cleaned


_HORIZON_ITEMS_RE = _re.compile(
    # Same two forms as WISDOM_PROPOSAL: a fenced block, or a bare JSON array on the line.
    # The bare form is non-greedy to the first closing bracket — the schema is flat, so
    # there is nothing to nest, and an item's own `detail` cannot contain one unescaped.
    # The label may carry the markup `_HORIZON_LABEL_LINE_RE` accepts around it — bold or a
    # backtick on either side, a space before the colon (12-01 verification N2) — so a form
    # that line regex catches is parsed here rather than reported as a label with no array.
    # A single backtick after the colon only, never a fence's first one.
    r'HORIZON_ITEMS(?:\*\*|`)?[ \t]*:(?:\*\*|`(?!``))?\s*'
    r'(?:```(?:json)?\s*(?P<fenced>.*?)```|(?P<bare>\[.*?\]))',
    _re.DOTALL,
)
# Any `HORIZON_ITEMS` label, in either markup — the cheap gate before the parse.
_HORIZON_ANY_LABEL = _re.compile(r'HORIZON_ITEMS(?:\*\*|`)?[ \t]*:')
# The key form inside a JSON object (Stage 5 #11): `"HORIZON_ITEMS": [ ... ]`. The array is read
# with a real JSON decoder from its "[" (review item 13), never a regex to the first "]" — a
# detail such as "tickets on the app [mobile]" holds one.
_HORIZON_KEY_HEAD = _re.compile(r'"HORIZON_ITEMS"\s*:\s*(?=\[)')


def _horizon_key_spans(text: str) -> list[tuple[int, int, object, str]]:
    """(start, end, value, raw) for each key-form member; `value` is None when the array does
    not decode (then `end` is -1 and the text is left as it is)."""
    out = []
    decoder = json.JSONDecoder()
    for m in _HORIZON_KEY_HEAD.finditer(text):
        try:
            value, end = decoder.raw_decode(text, m.end())
            out.append((m.start(), end, value, text[m.end():end]))
        except json.JSONDecodeError:
            out.append((m.start(), -1, None, text[m.end():m.end() + 300]))
    return out


def _file_horizon_items(outputs: dict, persona: str | None = None) -> dict:
    """File HORIZON_ITEMS emitted by specialists, and strip them from what the Synthesizer
    sees. Returns the cleaned outputs.

    [DB-0822-09]. The findings do not go to the Synthesizer as part of a specialist's prose
    any more — that is the channel that lost the a concert item on 2026-09-02, where a
    536-token package reached a Synthesizer that emitted 177 words about something else.
    They go to tools/horizon.py, which drops anything the user has already been told about,
    and come back through `context_block()` as their own block with their own delivery
    instruction. Same shape and same reasoning as `_file_wisdom_proposals` above: structured
    relay in this pipeline means Python parses it, because the alternative is three lossy
    hops through models that each have something else to attend to.

    Stripped rather than left in place so there is exactly one channel. Leaving them would
    put every finding in front of the Synthesizer twice — once raw, including the ones the
    ledger has deliberately suppressed as already-said, which is the repetition this whole
    mechanism exists to prevent.
    """
    if not outputs:
        return outputs

    from tools.horizon import record

    cleaned: dict = {}
    for agent, text in outputs.items():
        if not isinstance(text, str) or not (_HORIZON_ANY_LABEL.search(text)
                                             or _HORIZON_KEY_HEAD.search(text)):
            cleaned[agent] = text
            continue

        items: list = []
        raws = [(m.group("fenced") or m.group("bare") or "").strip()
                for m in _HORIZON_ITEMS_RE.finditer(text)]
        # Stage 5 #11: the key form inside a JSON object — Recreation's safety net beside its
        # `HORIZON_ITEMS:` line. Decoded exactly, and its decoded span stripped with one
        # adjacent comma so the object still parses.
        rest = _HORIZON_ITEMS_RE.sub("", text)
        spans = _horizon_key_spans(rest)
        for _s, _e, value, raw in spans:
            if value is None:
                logger.warning(f"[horizon] {agent} HORIZON_ITEMS key form did not decode")
                _record_unparsed_horizon(agent, raw)
            else:
                items.extend(value if isinstance(value, list) else [value])
        for raw in raws:
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as exc:
                # `[none]` / `[n/a]` in the array's place says "nothing found", as it does as
                # a bare value — not a decode failure (the label markup this regex now accepts,
                # `**HORIZON_ITEMS:** [none]`, reached the placeholder rule before N2).
                if _is_horizon_placeholder(raw):
                    continue
                # A specialist that wrote prose instead of JSON is a real regression in its
                # agent file, not a user-visible fault — logged loudly, never raised, and
                # recorded so a lost finding reaches the backlog with its raw text.
                logger.warning(f"[horizon] {agent} HORIZON_ITEMS parse error: {exc}")
                _record_unparsed_horizon(agent, raw)
                continue
            items.extend(parsed if isinstance(parsed, list) else [parsed])

        # A `HORIZON_ITEMS:` label that neither form matched — prose, a list, an unclosed fence —
        # is a block nothing tried to decode, so the decode-failure event above never saw it.
        # Its text stays where it is (the Synthesizer can still read it); the event records the
        # loss. A placeholder ("none") is not a finding and records nothing.
        for raw in _unmatched_horizon_labels(rest):
            logger.warning(f"[horizon] {agent} HORIZON_ITEMS label with no JSON array")
            _record_unparsed_horizon(agent, raw, why=_HORIZON_WHY_NO_ARRAY)

        if items:
            try:
                with persona_scope(resolve_persona(persona)):
                    tally = record(items, persona)
                _trace(f"[HORIZON] {agent}: {tally['new']} new, {tally['known']} known, "
                       f"{tally['invalid']} invalid")
            except Exception as exc:  # noqa: BLE001
                logger.warning(f"[horizon] {agent} filing failed: {exc}")
                # No resolvable persona means no store for the event either: swallowed, as
                # before this event existed.
                if not isinstance(exc, PersonaError):
                    _record_unparsed_horizon(
                        agent, json.dumps(items, ensure_ascii=False, default=str),
                        why=(f"could not be filed ({type(exc).__name__}); none of its "
                             f"{len(items)} item(s) were filed"))
            else:
                if tally.get("invalid"):
                    from tools.horizon import invalid_items
                    _record_unparsed_horizon(
                        agent, json.dumps(invalid_items(items), ensure_ascii=False, default=str),
                        why=(f"had {tally['invalid']} of {len(items)} item(s) failing the "
                             f"schema (a title is required; date and precursor_by are "
                             f"YYYY-MM-DD or empty); those items were not filed"))

        cleaned[agent] = _strip_horizon_key(rest, spans).strip()

    return cleaned


def _strip_horizon_key(text: str, spans: list) -> str:
    """Remove exactly each decoded `"HORIZON_ITEMS": [...]` member with one adjacent comma — the
    one after it when there is one, else the one before — so the object stays valid JSON. A
    member that did not decode is left as it is (its event was recorded)."""
    for start, end, value, _raw in sorted(spans, reverse=True):
        if value is None:
            continue
        after = _re.match(r"\s*,\s*", text[end:])
        if after:
            end += after.end()
        else:
            before = _re.search(r",\s*$", text[:start])
            if before:
                start = before.start()
        text = text[:start] + text[end:]
    return text


# A `HORIZON_ITEMS:` label as a field: at the start of its line, after optional whitespace and
# any of the markup a model puts in front of a field — a bullet (`-`/`*`/`+`/`•`), a numbered
# item (`3.`/`3)`), a heading (`##`), a quote (`>`) — then bold or a backtick around the label,
# and optional whitespace before the colon (12-01 verification N2: `## HORIZON_ITEMS:`,
# `3. HORIZON_ITEMS:`, `> HORIZON_ITEMS:`, `` `HORIZON_ITEMS:` ``, `HORIZON_ITEMS :` returned
# no record). A mention inside a sentence ("no HORIZON_ITEMS: line needed") is not a label.
# `value` is the rest of the label's own line.
# LINEAR BY CONSTRUCTION (12-02 review A1): a heading is `#+(?!#)` \u2014 the WHOLE run of `#`, never
# a prefix of it \u2014 so a run of n `#` splits into markers exactly one way. The earlier `#+` inside
# the repeated group could split it 2^n ways and backtracked catastrophically on a line of `#`
# with no label after it (26 `#` \u2248 10 s, 40 unbounded \u2014 the whole server stalled on one
# specialist's output). Every other marker is one character or `\d+` closed by `.`/`)`, which
# also splits one way. tests/test_regex_timing.py holds a 200-character adversarial line per
# model-text regex to < 50 ms.
_HORIZON_LABEL_LINE_RE = _re.compile(
    r"^[ \t]*(?:(?:#+(?!#)|>|[-*+\u2022]|\d+[.)])[ \t]*)*(?:\*\*|`)?HORIZON_ITEMS(?:\*\*|`)?"
    r"[ \t]*:(?:\*\*|`)?[ \t]*(?P<value>[^\n]*)$",
    _re.M)
# A value that only says "nothing found" (12-01 verification N1 — the earlier "first word, any
# tail" rule silently dropped real findings: "No-claims bonus renewal due 2026-12-20", "No. 12
# bus pass expires 2026-12-31", "nothing urgent, though the passport expires 2027-02-01",
# "none, but see below"). A placeholder is: empty or wrapper punctuation only; or the word
# none / no / nothing / n/a / nil / null / empty as a WHOLE word — not the `No-`/`No.`/`No/`
# start of a noun — optionally followed by a tail made ONLY of the closed phrases in
# `_HORIZON_TAIL_PHRASES` and placeholder words. Anything else is content, recorded as unmatched.
# A closed list since 12-02 (review A7): the earlier "short tail with no digit and no contrast
# word" still dropped "no, car MOT due in March", "None. Boiler service overdue" and "nothing
# new - tax return due end of January".
_HORIZON_PLACEHOLDER_HEAD = _re.compile(
    r"^[\s(\[{*_`\"'.\-\u2014\u2013]*"
    r"(?:(?P<word>none|no|nothing|n/a|nil|null|empty)(?![-./]?\w)(?P<tail>.*))?$",
    _re.I | _re.S)
_HORIZON_PLACEHOLDER_WORDS = frozenset({"none", "no", "nothing", "n/a", "nil", "null", "empty"})
# The closed list a placeholder's tail may be built from, in any order and combination ("none
# found this week", "nothing new to report right now", "N/A — nothing found"). Longest first,
# so "new items" is taken whole before "new".
_HORIZON_TAIL_PHRASES = tuple(sorted(
    (p.split() for p in ("found", "new", "new items", "items", "this week", "today", "to report",
                         "needed", "upcoming", "pending", "at the moment", "right now")),
    key=len, reverse=True))
# Separators between tail words. "n/a" keeps its slash; nothing else is a word character.
_HORIZON_TAIL_SEP = _re.compile(r"[^\w/]+")


def _is_horizon_placeholder(value: str) -> bool:
    """True when a `HORIZON_ITEMS:` value says only "nothing found" (see the regex above)."""
    m = _HORIZON_PLACEHOLDER_HEAD.match(value or "")
    if not m:
        return False
    if m.group("word") is None:
        return True                                   # empty, or wrapper punctuation only
    words = [w for w in _HORIZON_TAIL_SEP.split((m.group("tail") or "").lower()) if w]
    i = 0
    while i < len(words):
        if words[i] in _HORIZON_PLACEHOLDER_WORDS:
            i += 1
            continue
        phrase = next((p for p in _HORIZON_TAIL_PHRASES if words[i:i + len(p)] == p), None)
        if phrase is None:
            return False                              # a word outside the closed list: content
        i += len(phrase)
    return True


# The next labelled field (`WISDOM_PROPOSAL:`, `**NEXT:**`) — the label was left empty.
_NEXT_FIELD_RE = _re.compile(r"^(?:[-*][ \t]*)?(?:\*\*)?[A-Z][A-Z_ ]+(?:\*\*)?:")
_HORIZON_RAW_CAP = 300
_HORIZON_WHY_DECODE = "was not valid JSON; its findings were not filed"
_HORIZON_WHY_NO_ARRAY = ("carried no JSON array (prose, a list or an unclosed fence); its "
                         "findings were not filed")


def _unmatched_horizon_labels(rest: str) -> list[str]:
    """The label's OWN line, capped, for each `HORIZON_ITEMS:` label left in `rest` (both
    decodable forms already removed) that is not a placeholder. Never the lines after it: they
    are the specialist's other output and can be anything, clinical text included, and the
    event leaves the persona's store for the backlog sync. A label with an empty line is judged
    by its first non-empty following line — a placeholder or the next labelled field records
    nothing; anything else records the bare label line. A label left here matched neither
    decodable form, so nothing else records it."""
    out: list[str] = []
    for m in _HORIZON_LABEL_LINE_RE.finditer(rest):
        value = m.group("value").strip()
        if not value:
            after = rest[m.end():]
            value = next((ln.strip() for ln in after.splitlines() if ln.strip()), "")
            if _NEXT_FIELD_RE.match(value):
                continue
        if _is_horizon_placeholder(value):
            continue
        out.append(m.group(0).strip()[:_HORIZON_RAW_CAP])
    return out


def _record_unparsed_horizon(agent: str, raw: str, why: str = _HORIZON_WHY_DECODE) -> None:
    """HORIZON_BLOCK_UNPARSED — shaped like CONTEXT_BLOCK_UNPARSED: a finding block that could
    not be filed, with its raw text (first 300 characters), so it reaches DEV_BACKLOG.md through
    the sync. `why` names the failure: not valid JSON (the default), a label carrying no array,
    schema-invalid items, or the ledger write raising. Each block is recorded by exactly one of
    those paths. Never raises."""
    try:
        from tools.logger import write_quality_event as _wqe
        _wqe(
            event_type="HORIZON_BLOCK_UNPARSED",
            source_agent=agent,
            detail=(f"HORIZON_ITEMS block from {agent} {why}. "
                    f"Raw block (first 300 chars): {str(raw).strip()[:300]}"),
            session_id=datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        )
    except PersonaError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[horizon] could not record unparsed block: {exc}")


def _record_reported_doses(outputs: dict, persona: str | None, user_turn: bool) -> str:
    """Record the doses on Physical Health's `MEDICATION_TAKEN:` line in the task ledger, and
    return the Synthesizer's note saying so ("" when none). Code, not the Synthesizer, records
    them (second review, A1): the name was already matched to the profile by Physical Health, so
    the close gate's question — do the user's words name this task? — no longer decides whether a
    dose counts. Only on a real user turn: a scheduled session has no report to record. The line
    is left in Physical Health's output; the note tells the Synthesizer it is done. Mirrors
    `_file_horizon_items` in shape; never raises."""
    if not user_turn or not outputs:
        return ""
    text = outputs.get("physical_health")
    if not isinstance(text, str) or "MEDICATION_TAKEN" not in text.upper():
        return ""
    try:
        from tools.obligations import record_reported_doses, reported_doses_note
        lines = record_reported_doses(text, persona)
        if lines:
            _trace(f"[MEDICATION] recorded by code: {len(lines)}")
        return reported_doses_note(lines)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[medication] reported doses not recorded: {exc}")
        return ""


def _open_medication_slot() -> None:
    """The pipeline collects Physical Health's code check on the bound turn (H1 stores into it)
    instead of in Physical Health's text. Opened before dispatch, closed once the Synthesizer's
    input is built — after that a consult's check is appended to its tool result."""
    turn = _turn.current()
    if isinstance(turn, dict):
        turn[_MEDICATION_SLOT] = {}


def _close_medication_slot() -> None:
    turn = _turn.current()
    if isinstance(turn, dict):
        turn.pop(_MEDICATION_SLOT, None)


def _after_specialists(outputs: dict, persona: str | None, user_input: str,
                       user_turn: bool) -> tuple[dict, str, str, bool, str]:
    """Code's checks over the specialists' outputs, once per twin, AFTER
    _drop_unprompted_clinical_flags. Returns (outputs, dose_note, med_line, crisis,
    counted_line):

    - `dose_note` / `med_line` — the doses H1 recorded and code's medication check, from the
      turn's slot. When Physical Health ran but stored nothing (fire-and-forget, or a failed
      specialist) the check is computed here. No Physical Health this turn, no line (ruling B).
    - `outputs` with M8's completions (complete_clinical_flags; add-only).
    - `crisis` — Mental Wellbeing's FLAGS raised SUICIDAL_IDEATION on a real user turn (M9).
    - `counted_line` — step 6 (Stage 4 #14): COUNTED SIGNALS for the counted specialists that
      ran this turn, from the slot their returns filled; computed here for one that ran but
      stored nothing (fire-and-forget, a failed run). Owners that did not run get nothing.
    Never raises."""
    dose_note, med_line, crisis, counted_line = "", "", False, ""
    try:
        from tools.clinical_checks import medication_note
        from tools.obligations import reported_doses_note
        turn = _turn.current()
        slot = turn.get(_MEDICATION_SLOT) if isinstance(turn, dict) else None
        slot = slot if isinstance(slot, dict) else {}
        dose_note = reported_doses_note(slot.get("dose_lines") or [])
        # A stored note means Physical Health ran this turn — dispatched, or consulted by another
        # specialist while the slot was open (its text then went back unchanged, so this line is
        # the only place its check lands).
        if "note" in slot or "physical_health" in (outputs or {}):
            if "note" in slot:
                text = slot["note"]
            else:
                with persona_scope(resolve_persona(persona)) as _p:
                    text = medication_note(_p)["text"]
            med_line = f"MEDICATION CHECK (from code):\n{text}" if text else ""
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[medication] pipeline check failed: {exc}")
    try:
        from tools.clinical_checks import complete_clinical_flags, raises_suicidal_ideation
        outputs = complete_clinical_flags(outputs, persona, user_input, user_turn)
        crisis = bool(user_turn) and raises_suicidal_ideation(outputs)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[clinical] completion failed: {exc}")
    try:
        from tools.domain_counters import counted_signals, owners, signals_block
        turn = _turn.current()
        slot = turn.get(_MEDICATION_SLOT) if isinstance(turn, dict) else None
        stored = dict(slot.get(_COUNTED_SLOT_KEY) or {}) if isinstance(slot, dict) else {}
        counted = owners()
        per_agent = {a: t for a, t in stored.items() if a in counted}
        for agent in (outputs or {}):
            if agent in counted and agent not in per_agent:
                with persona_scope(resolve_persona(persona)):
                    per_agent[agent] = counted_signals(agent)
        counted_line = signals_block(per_agent)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[counters] pipeline signals failed: {exc}")
    return outputs, dose_note, med_line, crisis, counted_line


def _crisis_bundle_line(crisis: bool, persona: str | None) -> str:
    if not crisis:
        return ""
    try:
        from tools.clinical_checks import crisis_bundle_line
        with persona_scope(resolve_persona(persona)) as _p:
            return crisis_bundle_line(_p)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[crisis] bundle line failed: {exc}")
        return ""


def _ensure_crisis(reply: str, crisis: bool, persona: str | None) -> str:
    """M9 after the reply: the configured line appended when a crisis turn's reply lacks it.
    On a failure with an empty reply (the suppressed-reply branch) the built-in default line is
    returned, never "" (review item 9)."""
    if not crisis:
        return reply
    try:
        from tools.clinical_checks import ensure_crisis_line
        with persona_scope(resolve_persona(persona)) as _p:
            return ensure_crisis_line(reply, _p)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[crisis] line not ensured: {exc}")
        if not (reply or "").strip():
            from tools.clinical_checks import BUILTIN_CRISIS_LINE
            return BUILTIN_CRISIS_LINE
        return reply


def _horizon_block(persona: str | None = None, session: str | None = None,
                   uncapped: bool = False, user_turn: bool = False) -> str:
    """This turn's horizon block, for the Synthesizer bundle. "" when nothing is waiting.

    `session` is the scheduled-session key from `session_kind()`, or None for a user-typed
    turn. Any session `carries_weekly_review()` accepts also gets the coming seven days
    (2026-09-05), **including already delivered findings**, read-only — it charges no offer
    and marks nothing delivered. The evening close's "tomorrow in full" was retired on
    2026-10-30 (Mike, S2): tomorrow's findings that need something done first reach it as
    Important candidates in the day-plan block (`tools.horizon.prep_items`), and nothing else
    about tomorrow is re-read.

    **The week block is the counterweight to `_due_now()`.** The gate holds anything past
    tomorrow unless it has a deadline or a precursor due, which is only safe because the
    weekly session still takes the long view.

    Called after `_file_horizon_items()` and before the Synthesizer runs, so a finding
    discovered *this* turn is put to the user in the exchange that found it. Without this the
    delivery would always lag by a session — and an inbox-summarize job that reads the mail,
    finds a concert and says nothing about it until tomorrow is the [DB-0822-09] complaint
    almost exactly.

    The same block is also served from `load_recent_context()` at the start of every session,
    which is what gives an undelivered finding its second chance. Both routes call the same
    function, and its offer window collapses the repeats inside one exchange into a single
    charge — so wiring it in twice costs the finding nothing.
    """
    try:
        from tools.horizon import context_block, week_block
        with persona_scope(resolve_persona(persona)):
            # `uncapped`: the day-plan block that would carry new findings under M2 came back
            # empty this turn (no plan, or it failed) — so this block delivers them as before.
            blocks = [context_block(persona, uncapped=uncapped)]
            weekly = carries_weekly_review(session, persona)
            if weekly:
                blocks.append(week_block(persona))
            # Ranking Part B phase 3 (plan § 4.12; Mike 2026-11-23, option 1): the weekly
            # priorities conversation rides the weekly review — the week behind, from material
            # code chooses — and a user with no weekly review is offered one, once, on their own
            # turn. Behind `weekly_priorities`; "" when off.
            try:
                from tools.ranking_review import weekly_block
                blocks.append(weekly_block(persona, session, weekly=weekly, user_turn=user_turn))
            except Exception as exc:  # noqa: BLE001
                logger.warning(f"[ranking] weekly block failed: {exc}")
            # Goal network part B (§ 18): the one anticipation/experience question this week,
            # when one is due and targeted. "" while `satisfaction_gap` is off.
            try:
                from tools.satisfaction import context_block as _sat_block
                blocks.append(_sat_block(persona, user_turn=user_turn))
            except Exception as exc:  # noqa: BLE001
                logger.warning(f"[satisfaction] block failed: {exc}")
        return "\n\n".join(b for b in blocks if b)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[horizon] block failed: {exc}")
        return ""


# The day planner's block (tools/day_plan.py render_block) opens with this; the conduct module
# is injected on it (see _synth_conditional_sections).
_DAY_PLAN_MARKER = "TODAY'S PLAN — kept by code"

# A day-plan nudge skips the Coordinator (Mike, F9 (a)): there is nothing to route — the plan
# already holds what the Synthesizer needs. This stands in for the routing package.
_NUDGE_PACKAGE = (
    "RESOLVED_INTENT: decide whether anything in TODAY'S PLAN that is due now is worth saying\n"
    "COMPLEXITY: quick\n"
    "USER_STATE: unknown\n"
    "SPECIALISTS_TO_CALL: []"
)

_SCHEDULE_IMPACT_RE = _re.compile(r"^\s*SCHEDULE_IMPACT:\s*(none|minor|major)\b[\s—–:-]*(.*)$",
                                  _re.IGNORECASE | _re.MULTILINE)


def _day_plan_block(persona: str | None, kind: str | None, is_proactive: bool,
                    nudge: bool = False) -> str:
    """The whole day, for the Synthesizer — only while the planner's `synth_reads_plan` flag is
    on. Built after the specialists have written, so a calendar change made this turn is
    repaired in the same reply (Q10). Never waits on the calendar or the plan lock
    (tools/day_plan.py, rules 1-3). Fails to "" — a plan that cannot be built costs the turn
    its plan, never its reply."""
    try:
        from tools import day_plan as D
        from tools.day_plan_config import flag
        if not flag("synth_reads_plan"):
            return ""
        with persona_scope(resolve_persona(persona)):
            plan = D.current(persona, reason="turn", for_reply=True)
            if not plan:
                return ""
            offer = None if is_proactive else D.rhythm_offer(persona, mark=True)
            # One untimed task, named once ever — on the user's own turns, never on a wake.
            ask = None if is_proactive else D.length_ask(persona, plan, mark=True)
            tomorrow = D.tomorrow_draft(persona) if kind == "evening_close" else None
            gaps = D.allocation_gaps(persona) if carries_weekly_review(kind, persona) else None
            # Findings that need something done first — tomorrow's at the evening close, today's
            # at the morning brief (synth_now_next plan § 8 F3). Other turns: none.
            prep = None
            if kind in ("evening_close", "morning_brief"):
                from datetime import timedelta
                from tools.horizon import prep_items
                day = D._today() + timedelta(days=1 if kind == "evening_close" else 0)
                prep = prep_items(persona, day)
            # New horizon findings join Important under its cap (goal–task network plan § 12 M2);
            # the horizon block steps aside while they do (tools/horizon.py `capped`).
            # Not on a nudge wake, whose conduct is "that one thing" — showing them there spent
            # their offers unsaid (live data 2026-11-21: two findings used both offers across
            # five nudge wakes in 90 minutes). Same for the redo question.
            from tools.horizon import capped, new_findings
            findings = new_findings(persona) if capped() and not nudge else None
            # A dismissed step that stopped later ones, raised once (§ 10 R9).
            from tools.obligations import cascades_to_raise
            cascades = [] if nudge else cascades_to_raise(persona)
            # Review finding #5 (§ 10 R10): a nudge the tick carried because this session was
            # near reaches it as DUE NOW, once.
            due_now = D.carried_due_now(persona, plan) if is_proactive else None
            # A plan made out of sight, said once (goal–task network § 10 R8). Not on a nudge
            # wake — its conduct is "that one thing" (the 11-21 lesson above).
            from tools import project_plan as PP
            projects = [] if nudge else PP.notices(persona)
            shown: dict = {}
            text = D.render_block(plan, kind=kind, heads_up=D.pending_heads_up(persona),
                                  offer_rhythm=offer, allocation_gaps=gaps, tomorrow=tomorrow,
                                  ask_length=ask, horizon=prep, findings=findings,
                                  cascades=cascades, due_now=due_now or None, shown=shown,
                                  projects=projects or None)
            D.after_render(persona, shown)
            PP.mark_offered(shown.get("projects") or [], persona)
            return text
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[day_plan] block failed: {exc}")
        return ""


def _handle_schedule_impact(coord_output: str, persona: str | None, is_proactive: bool) -> None:
    """The Coordinator's SCHEDULE_IMPACT line (day planner plan § 6.5). A no-op until
    coordinator.md emits it (Stage B). Only the user's own turn changes their day."""
    if is_proactive or not coord_output:
        return
    m = _SCHEDULE_IMPACT_RE.search(coord_output)
    if not m or m.group(1).lower() == "none":
        return
    try:
        from tools.day_plan import note_schedule_impact
        note_schedule_impact(m.group(1).lower(), m.group(2).strip(), persona)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[day_plan] schedule impact not recorded: {exc}")


def has_real_user_turn(user_input: str,
                       is_proactive: bool,
                       attachments: list[dict] | None = None) -> bool:
    """
    Did the user actually say something this turn?

    [DB-0822-05] A scheduled session's opening text is written by scheduler.yaml, so on a
    proactive turn `user_input` is the system's own prompt sitting in the slot user speech
    normally occupies. Anything that treats that text as the user's — the journal being the
    worst case — is recording the system talking to itself. `is_proactive` is therefore
    decisive on its own: a proactive turn has no user speech in it *by construction*, and a
    user who then replies arrives as a separate, non-proactive turn through core/server.py,
    which is why answering a check-in still gets journalled.

    Attachments count: "here, look at this" with a photograph attached and no words is a
    real user turn, and core/server.py already admits it as one.
    """
    if is_proactive:
        return False
    return bool((user_input or "").strip()) or bool(attachments)


# A clinical flag needs the user's own words (Mike, 2026-10-29: hold the flagging system to a
# valid reason until the agent rewrite gives clinical flags their own treatment). On trial_2026_10c
# one disclosure inside the first interview became eight scheduled sessions in 22 hours, each with
# Mental Wellbeing re-raising CLINICAL_CONCERN + ESCALATION from the log entries it had written
# itself the session before, and the Synthesizer reciting the full crisis-resource block every
# time. A scheduled session has no user words by construction (has_real_user_turn), so on one
# Mental Wellbeing's clinical items and its MUST_SURFACE are dropped before the Synthesizer reads
# them. Scoped to Mental Wellbeing, which owns these flags: another specialist's data-driven flag
# (MEDICATION_MISSED_CRITICAL from the stored profile) is a valid reason without user words.
# The other half — no clinical thread or escalation written on such a turn — is enforced in
# tools/context_tracker.write_context_tracker, which every writer goes through.
_CLINICAL_FLAG_AGENT = "mental_wellbeing"
# One home for the item parse: tools/clinical_checks.py, where M8 completes and M9 triggers on
# exactly the items this drops (Stage 3 build-time amendment 2).
from tools.clinical_checks import CLINICAL_FLAG_ITEM_RE as _CLINICAL_FLAG_ITEM_RE  # noqa: E402
_OUTPUT_FIELD_RE = _re.compile(r"^[A-Z][A-Z _/-]+:")


def _drop_unprompted_clinical_flags(outputs: dict, user_turn: bool) -> dict:
    """Mental Wellbeing's output with its clinical flags and MUST_SURFACE removed, when the
    turn carries no user words. Every other output, and every real user turn, is unchanged."""
    text = outputs.get(_CLINICAL_FLAG_AGENT)
    if user_turn or not isinstance(text, str):
        return outputs
    kept, skipping, dropped = [], False, 0
    for line in text.splitlines():
        stripped = line.strip()
        if skipping:
            if not _OUTPUT_FIELD_RE.match(stripped):
                continue          # a continuation line of the dropped MUST_SURFACE
            skipping = False
        if stripped.upper().startswith("MUST_SURFACE:"):
            skipping, dropped = True, dropped + 1
            continue
        if stripped.upper().startswith("FLAGS:"):
            items = [i.strip() for i in stripped.split(":", 1)[1].split(",") if i.strip()]
            left = [i for i in items if not _CLINICAL_FLAG_ITEM_RE.match(i)]
            if len(left) != len(items):
                dropped += len(items) - len(left)
                line = "FLAGS: " + (", ".join(left) if left else "none")
        kept.append(line)
    if not dropped:
        return outputs
    logger.warning("[clinical] %d clinical item(s) dropped from a scheduled session's "
                   "mental_wellbeing output — no user words this turn", dropped)
    return {**outputs, _CLINICAL_FLAG_AGENT: "\n".join(kept)}


# WHAT THE USER LOSES WHEN A SPECIALIST FAILS — B4's first degradation path, built
# 2026-09-03 ([DB-0804-02]). One line per area, phrased as the CONSEQUENCE the user can
# feel, never as the part of the system that produced it.
#
# The wording is Mike's ask of 2026-08-18: on a failure he should be told "I can't do
# that now because xyz", not shown an error. The live instance he named — research_agent
# returning `'NoneType' object is not iterable` — reached the Synthesizer verbatim as
# `[Subagent error — ...]`, which is architecture-revealing on its face and tells the
# user nothing. He got no reason at all.
#
# An area with no entry falls back to a bare statement rather than to the agent's name,
# because the name IS the architecture. A new specialist added without a line here
# therefore degrades to something vague and safe, not to a leak.
_UNAVAILABLE_CONSEQUENCE = {
    "logistics": "their calendar, travel and day-to-day arrangements",
    "relationships": "what is on file about the people in their life",
    "finance": "their spending and money picture",
    "physical_health": "their training, sleep and medication record",
    "mental_wellbeing": "the standing picture of how they have been",
    "work_vocation": "their work and career context",
    "learning_growth": "what they are learning and working on",
    "recreation_hobbies": "their interests and downtime",
    "research_agent": "anything that has to be looked up outside their own records",
}


def _unavailable_notice(agent_name: str) -> str:
    """
    What the Synthesizer is told in place of a failed specialist's output.

    NOT the user-facing sentence. Python cannot write that one: the reply is composed in
    the Synthesizer's voice, in the middle of a conversation whose shape it alone holds,
    and a fixed string dropped into it would read as a system message in a product whose
    whole premise is that there is no system to see. So this states the consequence and
    the posture, and the Synthesizer says it in its own words.

    Three things it deliberately does not carry: the exception, the agent's name, and the
    reason. The first two are architecture (`CLAUDE.md` § Discretion). The third is too —
    "the model timed out" and "the calendar service refused" are both facts about
    machinery the user has never been told exists. The consequence is the only part of a
    failure that belongs to them.

    The real exception is not lost; it is logged by the caller and surfaces in
    /monitor/model_errors, which is where it is actionable.
    """
    # The tracked roster, and the only roster. Build's seam 4 read a generated
    # capability's consequence out of its overlay record here; that line is now
    # written into _UNAVAILABLE_CONSEQUENCE itself, in the diff, by the main
    # session. Still degrades to a bare statement when there is no entry —
    # never to the agent's name, because the name IS the architecture.
    what = _UNAVAILABLE_CONSEQUENCE.get(agent_name)
    lost = f" to {what}" if what else ""
    return (
        f"[UNAVAILABLE THIS TURN — you could not get{lost}. "
        f"Answer with what you do have. If the missing part is what the user actually "
        f"asked for, tell them plainly that you cannot get to it right now and offer to "
        f"come back to it. Do not guess at it, do not invent a value for it, do not "
        f"explain why it is missing, and do not dwell on it.]"
    )


# --- #2 (D4): the scheduled brief and close are whole-person sessions, by code --------------
# The Coordinator was told to always call Mental Wellbeing and Physical Health on these two
# sessions and skipped them (14 self-reported misses). Code adds them now, on the scheduler's
# own session kinds (`_FIXED_SESSION_KINDS`); a user who types "good morning" is still the
# Coordinator's call. Each gets a fixed, generic directive built here — no personal data.
#
# Mental Wellbeing: TONE ONLY (review S5), and `quick` (build-time amendment 4 — a forced deep
# runs the history scan this directive exists to prevent). A past disclosure must not be
# re-raised twice a day from a session the user never spoke in. If the Coordinator listed it,
# its directive is REPLACED: that directive was written from the scheduler's prompt, not the
# user's words, so nothing the user said is lost.
# Physical Health: the proactive scan, `deep` (D-S2-2.2); its MEDICATION_MISSED_CRITICAL is
# data-driven and valid without user words. A Coordinator directive is kept, the mode forced.
_WHOLE_PERSON_MODE = {"mental_wellbeing": "quick", "physical_health": "deep"}
_SESSION_LABEL = {"morning_brief": "morning brief", "evening_close": "day close"}


_NOTHING_KEPT_LINE = ("Nothing you write in this session is kept — do not call write_log or "
                      "write_journal.")


def _whole_person_directive(agent: str, session: str | None) -> str:
    label = _SESSION_LABEL.get(session or "", "session")
    opening = (f"Scheduled {label}. The user has not spoken; nothing in this message is "
               f"theirs. ")
    closing = _NOTHING_KEPT_LINE
    if agent == "mental_wellbeing":
        return (opening + "Give tone context only: in a line or two, how the user has seemed "
                "in their own recent entries. Raise no clinical history, past disclosure or "
                "concern from an earlier session, and set no clinical flag — a concern is "
                "raised only on the user's own words. " + closing)
    return (opening + "Run your proactive scan over what is already on file and report what "
            "is worth raising today, with your usual flags. " + closing)


def _whole_person_specialists(specialists: list, session: str | None,
                              user_turn: bool = False) -> list:
    """`specialists` with Mental Wellbeing and Physical Health present and shaped for a
    scheduled brief or close. Any other session — and any turn carrying the user's own words,
    even one whose text matches a scheduled prompt — is unchanged: the directives say the user
    has not spoken, which is only true of a scheduled run (Fable diff review)."""
    if session not in _FIXED_SESSION_KINDS or user_turn:
        return specialists
    out: list = []
    present: set[str] = set()
    for sp in specialists:
        if not isinstance(sp, dict):
            out.append(sp)
            continue
        agent = normalize_agent_name(str(sp.get("agent", "")), dict(_AGENT_NAME_MAP))
        if agent not in _WHOLE_PERSON_MODE:
            out.append(sp)
            continue
        present.add(agent)
        # Code-shaped (4f): the mode picks the model tier only; no quick-mode line.
        sp = {**sp, "agent": agent, "mode": _WHOLE_PERSON_MODE[agent],
              "fire_and_forget": False, _CODE_ADDED_KEY: True}
        if agent == "mental_wellbeing":
            _trace(f"[PIPELINE] whole-person: mental_wellbeing directive replaced "
                   f"(was: {str(sp.get('directive', ''))[:300]!r})")
            sp["directive"] = _whole_person_directive(agent, session)
        elif not str(sp.get("directive") or "").strip():
            sp["directive"] = _whole_person_directive(agent, session)
        elif _NOTHING_KEPT_LINE not in str(sp["directive"]):
            # A kept Coordinator directive gets the same line, so Physical Health does not
            # reach for a write the guard will refuse (Fable diff review).
            sp["directive"] = f"{sp['directive']}\n\n{_NOTHING_KEPT_LINE}"
        out.append(sp)
    for agent in ("mental_wellbeing", "physical_health"):
        if agent not in present:
            out.append({"agent": agent, "mode": _WHOLE_PERSON_MODE[agent],
                        "fire_and_forget": False, _CODE_ADDED_KEY: True,
                        "directive": _whole_person_directive(agent, session)})
            _trace(f"[PIPELINE] whole-person: added {agent}")
    return out


# --- M7: CLARIFICATION_NEEDED, measured in shadow ---------------------------------------
# `[ \t]*`, never `\s*`: an EMPTY field must not swallow the next line. Measured 2026-12-01 (sweep,
# DB-1126-07): all 7 "clarifications" in a week were the next line — a SCHEDULE_IMPACT field (4)
# or a code fence (3) — so the 3.1% go-live rate was parser noise, and the hold would have
# stalled 7 ordinary turns a week.
_CLARIFICATION_LINE_RE = _re.compile(r"^[ \t]*CLARIFICATION_NEEDED:[ \t]*(.*)$", _re.MULTILINE)
_NO_CLARIFICATION_RE = _re.compile(
    r"^(?:(?:no|not)\b.*\b(?:needed|required|necessary|applicable)\b|nothing\b)", _re.I)


def _clarification_line(coord_output: str | None) -> str | None:
    """The raw CLARIFICATION_NEEDED value, or None when the line is absent."""
    m = _CLARIFICATION_LINE_RE.search(coord_output or "")
    return m.group(1).strip() if m else None


def _clarification_shape(value: str) -> str:
    """'free text' (a real question), or why it is not one: 'null-ish', 'bracket', 'negation'."""
    from tools.logger import is_null_ish
    v = (value or "").strip()
    if not v or is_null_ish(v):
        return "null-ish"
    if v.startswith("["):
        return "bracket"
    # Another field or a fence on the same line is not a question.
    if v.startswith("```") or _re.match(r"^[A-Z][A-Z_]{3,}:", v):
        return "null-ish"
    if _NO_CLARIFICATION_RE.match(v):
        return "negation"
    return "free text"


def _clarification_needed(coord_output: str | None) -> str | None:
    """The ONE parser of the Coordinator's CLARIFICATION_NEEDED line (Stage 5 imports it).
    The value when it is a real question; None for absent, null-ish, a bracketed template
    echo, or a leading negation of need ("No clarification needed", "Nothing to clarify")."""
    value = _clarification_line(coord_output)
    if value is None or _clarification_shape(value) != "free text":
        return None
    return value


def _parse_specialists(coord_output: str) -> list:
    """SPECIALISTS_TO_CALL as a list, [] when absent or malformed."""
    parsed = _specialists_parsed(coord_output)
    return parsed if parsed is not None else []


def _specialists_parsed(coord_output: str) -> list | None:
    """SPECIALISTS_TO_CALL as a list — [] when the Coordinator said no one (`[]`, or a null-ish
    value: none / no / n/a / nil …, any tail) — or None when there is no parseable list at all:
    the label absent, its JSON cut off or malformed. The one place that tells "route to no one"
    from "the routing was lost" (_run_coordinator); every reader goes through it."""
    state, value = _specialists_field(coord_output)
    return value if state in ("list", "none") else None


# SPECIALISTS_TO_CALL as a LABEL: at the start of its line, after optional whitespace and ONE
# marker a model puts before a field (a bullet, a numbered item, a heading, a quote), with bold,
# underscores or a backtick around the label or its colon. A mention inside a sentence
# ("…so SPECIALISTS_TO_CALL: stays empty") is not a label (12-02 review A2). `q`: the quoted
# key of a JSON object (`"SPECIALISTS_TO_CALL": …`), which is never dispatched from — it is
# routing written in a shape the readers do not take, so it reads as lost (one retry), never
# as a decision. One optional marker, no nested repetition: linear (tests/test_regex_timing.py).
_SPECIALISTS_LABEL_RE = _re.compile(
    r'^[ \t]*(?:(?:[-*+•>]|\d+[.)]|#{1,6})[ \t]*)?(?:\*\*|__|`)?(?P<q>")?'
    r'SPECIALISTS_TO_CALL"?(?:\*\*|__|`)?[ \t]*:(?:\*\*|__|`)?[ \t]*', _re.M)
# A null-ish first word on the label's line (or the next line) is an explicit decision.
_SPECIALISTS_NULL_WORDS = frozenset({"none", "no", "n/a", "na", "nil", "null", "nobody",
                                     "nothing", "empty"})
# A fence opener: ``` with any tag (json, JSON, none) and nothing else on its line.
_FENCE_OPENER_RE = _re.compile(r"```[\w.+-]*[ \t]*$")


def _specialists_field(text: str | None) -> tuple[str, list | None]:
    """How the package states its routing: ("list", [...]) | ("none", []) — an explicit
    decision | ("lost", None) — written but unreadable | ("absent", None) — no label.

    The value is read from the first unquoted label: a JSON list on the label's own line or
    the lines after it (decoded with raw_decode from its "[", so a single newline or another
    field after it does not matter), or the fenced block immediately after the label (any tag,
    or none). Bold, backticks and underscores around the value are markup."""
    text = text or ""
    quoted = False
    for m in _SPECIALISTS_LABEL_RE.finditer(text):
        if m.group("q"):
            quoted = True
            continue
        return _specialists_value(text, m.end())
    return ("lost", None) if quoted else ("absent", None)


def _specialists_value(text: str, pos: int) -> tuple[str, list | None]:
    """The value after a SPECIALISTS_TO_CALL label ending at `pos` (see _specialists_field)."""
    eol = text.find("\n", pos)
    eol = len(text) if eol == -1 else eol
    line = text[pos:eol]
    if not line.strip():
        # Nothing on the label's line: the value is the next non-blank line.
        nxt = eol
        while nxt < len(text):
            end = text.find("\n", nxt + 1)
            end = len(text) if end == -1 else end
            if text[nxt:end].strip():
                break
            nxt = end
        if nxt >= len(text):
            return "lost", None
        pos = nxt + 1 if text[nxt] == "\n" else nxt
        eol = text.find("\n", pos)
        eol = len(text) if eol == -1 else eol
        line = text[pos:eol]
        # A bullet before a null-ish word ("- none") is a list item's markup.
        lead = len(line) - len(line.lstrip(" \t-*+•>"))
    else:
        lead = 0
    stripped_line = line.strip()
    if _FENCE_OPENER_RE.fullmatch(stripped_line):
        body_start = eol + 1
        close = text.find("```", body_start)
        body = text[body_start:close if close != -1 else len(text)]
        return _specialists_decode(body.strip(), 0)
    # Markup before the value: bold, underscores, backticks, quotes.
    i = pos + lead
    while i < eol and text[i] in " \t*_`\"'":
        i += 1
    if i < eol and text[i] in "[{":
        return _specialists_decode(text, i)
    first = _re.split(r"[\s,.;:!?)\]—–*_`\"']+|-(?!\w)", text[i:eol].strip(), 1)[0]
    if first.lower() in _SPECIALISTS_NULL_WORDS:
        return "none", []
    from tools.logger import is_null_ish
    if is_null_ish(text[i:eol].strip()):
        return "none", []
    return "lost", None


def _specialists_decode(text: str, i: int) -> tuple[str, list | None]:
    if not text[i:].lstrip().startswith("["):
        return "lost", None
    i += len(text[i:]) - len(text[i:].lstrip())
    try:
        value, _end = json.JSONDecoder().raw_decode(text, i)
    except json.JSONDecodeError:
        return "lost", None
    return ("list", value) if isinstance(value, list) else ("lost", None)


# --- The Coordinator's package written as ONE JSON object -----------------------------------
# coordinator.md § Output format is one `KEY: value` field per line, SPECIALISTS_TO_CALL as a
# fenced JSON list. Live 2026-12-02 (A4 PH-MED-PIPE-STREAM) the Coordinator finished STOP with
# the whole package as a single fenced JSON object instead ({"RESOLVED_INTENT": …,
# "SPECIALISTS_TO_CALL": [ … ], …}). Every reader of the package matches the line form, so the
# routing parsed as absent and the turn ran with no specialist — no medication check, no
# clinical flag — and every other field (flags, knowledge, logs, places, corrections) was lost
# the same way, silently. _normalise_coord_package rewrites that shape into the line form ONCE,
# in _run_coordinator, before any reader sees it; the trace record keeps the raw output.
_COORD_PACKAGE_KEYS = ("RESOLVED_INTENT", "COMPLEXITY", "ACTIVE_THREADS", "USER_STATE",
                       "PROACTIVE_FLAGS", "SPECIALISTS_TO_CALL", "KNOWLEDGE_TO_LOAD",
                       "DATA_OBJECTS", "PLACES", "USER_CORRECTION", "MISHEARD",
                       "CLARIFICATION_NEEDED", "SCHEDULE_IMPACT")
# Rendered as `- item` lines (core/prefetch.parse_proactive_flags reads only bullets).
_COORD_BULLET_KEYS = frozenset({"ACTIVE_THREADS", "PROACTIVE_FLAGS"})
# Rendered as one-line JSON after the label — the template's form, which their readers'
# inline patterns match (`(\[.*?\])\s*(?:\n|\Z)`).
_COORD_INLINE_JSON_KEYS = frozenset({"KNOWLEDGE_TO_LOAD", "DATA_OBJECTS", "PLACES"})
_PACKAGE_KEY_RE = _re.compile(r"^[A-Z][A-Z0-9_]*$")


def _package_key(key) -> str:
    return str(key).strip().upper().replace(" ", "_").replace("-", "_")


def _package_scalar(value) -> str:
    """One line of text for a field value: strings with their newlines folded, anything else as
    compact JSON."""
    if isinstance(value, str):
        return " ".join(value.split())
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return "" if value is None else str(value)


def _package_pairs(pairs: list) -> dict:
    """object_pairs_hook: a JSON object as a dict that keeps exact duplicate keys apart, so a
    duplicated SPECIALISTS_TO_CALL can be judged (_package_fields) rather than last-one-wins."""
    out: dict = {}
    for k, v in pairs:
        if k in out:
            out.setdefault(_DUPLICATE_KEYS, []).append((k, v))
        else:
            out[k] = v
    return out


_DUPLICATE_KEYS = "\x00duplicates"


def _without_duplicates(value):
    """A decoded value with the duplicate-key record dropped at every level (it is kept only on
    the package object itself, for _package_fields) — a nested object keeps its first value."""
    if isinstance(value, dict):
        return {k: _without_duplicates(v) for k, v in value.items() if k != _DUPLICATE_KEYS}
    if isinstance(value, list):
        return [_without_duplicates(v) for v in value]
    return value


def _has_package_key(obj) -> bool:
    return isinstance(obj, dict) and bool(
        {_package_key(k) for k in obj if k != _DUPLICATE_KEYS} & set(_COORD_PACKAGE_KEYS))


def _unwrap_package(obj):
    """A single wrapper — `{"package": {...}}`, one key whose value is a package object — is
    unwrapped; anything else is returned as it is."""
    if isinstance(obj, dict):
        keys = [k for k in obj if k != _DUPLICATE_KEYS]
        if len(keys) == 1 and _has_package_key(obj[keys[0]]):
            return obj[keys[0]]
    return obj


def _package_object(text: str) -> tuple[dict, int, int] | None:
    """The package written as a JSON object, with its span — None when there is none (a
    line-form package, prose, or an object cut off mid-way). Every top-level object that
    decodes is considered; one carrying SPECIALISTS_TO_CALL is preferred over one that only
    carries other package keys (12-02 review A3), and a single wrapper is unwrapped."""
    decoder = json.JSONDecoder(object_pairs_hook=_package_pairs)
    found: list[tuple[dict, int, int]] = []
    i = text.find("{")
    while i != -1:
        try:
            obj, end = decoder.raw_decode(text, i)
        except json.JSONDecodeError:
            i = text.find("{", i + 1)
            continue
        obj = _unwrap_package(obj)
        if _has_package_key(obj):
            found.append((obj, i, end))
        i = text.find("{", end)
    for obj, i, end in found:
        if "SPECIALISTS_TO_CALL" in {_package_key(k) for k in obj if k != _DUPLICATE_KEYS}:
            return obj, i, end
    return found[0] if found else None


def _package_fields(obj: dict) -> dict:
    """The object's fields under their normalised keys, first one winning — except
    SPECIALISTS_TO_CALL, where a non-empty list wins over an empty or missing one wherever it
    sits among duplicates (an exact duplicate key, or two spellings of the same key)."""
    pairs = [(k, v) for k, v in obj.items() if k != _DUPLICATE_KEYS] + list(
        obj.get(_DUPLICATE_KEYS) or [])
    fields: dict[str, object] = {}
    for k, v in pairs:
        key = _package_key(k)
        v = _without_duplicates(v)
        if not _PACKAGE_KEY_RE.match(key):
            continue
        if key not in fields:
            fields[key] = v
        elif key == "SPECIALISTS_TO_CALL" and not (isinstance(fields[key], list) and fields[key]) \
                and isinstance(v, (list, dict)) and v:
            fields[key] = v
    return fields


# A labelled line-form field of the package's own, at the start of a line (any of the markup
# _SPECIALISTS_LABEL_RE takes). A reply carrying one is a line-form package: an object inside it
# is a quoted value, never the routing (12-02 review A3).
_PACKAGE_LABEL_RE = _re.compile(
    r"^[ \t]*(?:(?:[-*+\u2022>]|\d+[.)]|#{1,6})[ \t]*)?(?:\*\*|__|`)?(?:"
    + "|".join(_COORD_PACKAGE_KEYS) + r")(?:\*\*|__|`)?[ \t]*:", _re.M)


def _fence_span(text: str, start: int, end: int) -> tuple[int, int]:
    """(start, end) widened to the fence around text[start:end] when there is one — an opener
    line (``` and any tag) just before it and a closing ``` just after; unchanged otherwise.
    Plain string work: no regex runs over the reply here."""
    head = text[:start].rstrip(" \t\n")
    line_start = head.rfind("\n") + 1
    opener = head[line_start:].strip()
    tail = text[end:]
    tail_stripped = tail.lstrip(" \t\n")
    if opener.startswith("```") and _FENCE_OPENER_RE.fullmatch(opener) \
            and tail_stripped.startswith("```"):
        new_start = line_start + (len(head[line_start:]) - len(head[line_start:].lstrip()))
        return new_start, end + (len(tail) - len(tail_stripped)) + 3
    return start, end


def _render_package_field(key: str, value) -> list[str]:
    """The line-form text for one field — [] when the value says nothing (null, "", empty
    bullets), which is the template's "omit the line"."""
    if key == "SPECIALISTS_TO_CALL":
        if isinstance(value, dict):
            value = [value]
        if value is None:
            value = []
        if not isinstance(value, list):
            # Not a list: kept visible and unparseable, so _run_coordinator's net sees it.
            return [f"SPECIALISTS_TO_CALL: {_package_scalar(value)}"]
        # One line of JSON (12-02 review A3): a ``` inside a directive cannot close a fence it
        # is not in, and _specialists_field decodes it from its "[" whatever follows.
        return [f"SPECIALISTS_TO_CALL: {json.dumps(value, ensure_ascii=False)}"]
    if value is None or value == "":
        return []
    if key in _COORD_INLINE_JSON_KEYS:
        if isinstance(value, dict):
            value = [value]
        return [f"{key}: {_package_scalar(value)}"]
    if key in _COORD_BULLET_KEYS:
        items = value if isinstance(value, list) else [value]
        bullets = [f"- {s}" for s in (_package_scalar(it) for it in items) if s]
        return [f"{key}:\n" + "\n".join(bullets)] if bullets else []
    if key == "MISHEARD":
        lines = []
        for it in (value if isinstance(value, list) else [value]):
            if isinstance(it, dict):
                heard = it.get("heard") or it.get("misheard") or it.get("from")
                right = it.get("correct") or it.get("corrected") or it.get("to") or it.get("name")
                if not (heard and right):
                    vals = [v for v in it.values() if isinstance(v, str) and v.strip()]
                    heard, right = (vals + ["", ""])[:2]
                s = f'"{str(heard).strip()}" -> {str(right).strip()}' if heard and right else ""
            else:
                s = _package_scalar(it)
            if s:
                lines.append(f"MISHEARD: {s}")
        return lines
    if key == "SCHEDULE_IMPACT" and isinstance(value, dict):
        level = value.get("level") or value.get("impact") or value.get("severity") or ""
        what = (value.get("detail") or value.get("what") or value.get("description")
                or value.get("change") or "")
        s = f"{_package_scalar(level)} — {_package_scalar(what)}" if what else _package_scalar(level)
        return [f"SCHEDULE_IMPACT: {s}"] if s.strip() else []
    s = _package_scalar(value)
    return [f"{key}: {s}"] if s else []


def _normalise_coord_package(text: str) -> tuple[str, bool]:
    """(package in the line form every reader expects, whether it was rewritten).

    Rewrites only a package written as ONE JSON object — the whole reply apart from an
    optional fence and whitespace, or an object in a reply that carries no labelled line-form
    field of its own (prose around it is kept). A reply with a labelled field (RESOLVED_INTENT:
    …) is a line-form package, and an object in it — one quoted inside a field value — is never
    read as the routing (12-02 review A3). A package whose routing already parses is returned
    untouched. Fields come out in the template's order, unknown keys after them, each followed
    by a blank line; SPECIALISTS_TO_CALL as one line of JSON."""
    if not text or _specialists_parsed(text) is not None:
        return text, False
    found = _package_object(text)
    if found is None:
        return text, False
    obj, start, end = found
    start, end = _fence_span(text, start, end)
    if _PACKAGE_LABEL_RE.search(text[:start]) or _PACKAGE_LABEL_RE.search(text[end:]):
        return text, False
    fields = _package_fields(obj)
    ordered = [k for k in _COORD_PACKAGE_KEYS if k in fields] + \
              [k for k in fields if k not in _COORD_PACKAGE_KEYS]
    blocks = [line for k in ordered for line in _render_package_field(k, fields[k])]
    out = (text[:start] + "\n\n".join(blocks) + "\n\n" + text[end:]).strip()
    return out, True


def _data_object_acts(coord_output: str) -> list[str]:
    """The write acts (start/add/amend) DATA_OBJECTS names — acts only, never log names."""
    match = _re.search(r'DATA_OBJECTS:\s*```json\s*(.*?)```', coord_output or "", _re.DOTALL)
    if not match:
        match = _re.search(r'DATA_OBJECTS:\s*(\[.*?\])\s*(?:\n|\Z)', coord_output or "", _re.DOTALL)
    if not match:
        return []
    try:
        items = json.loads(match.group(1).strip())
    except json.JSONDecodeError:
        return []
    return [str(it.get("act") or "").strip().lower() for it in items or []
            if isinstance(it, dict)
            and str(it.get("act") or "").strip().lower() in ("start", "add", "amend")]


def _would_hold(specialists: list, data_turn: dict | None,
                coord_output: str = "", user_turn: bool = True) -> dict:
    """What a live hold would stop: every listed or code-added agent outside `_NEVER_HELD`
    (the Diarist, delegated read-backs and the code-added Diarist included), and the
    DATA_OBJECTS write acts. Holds nothing itself."""
    names: list[str] = []
    for sp in specialists or []:
        if isinstance(sp, dict):
            names.append(normalize_agent_name(str(sp.get("agent", "")), dict(_AGENT_NAME_MAP)))
    if (data_turn or {}).get("adding") and user_turn:
        names.append("diarist")
    names += [r.get("agent") for r in (data_turn or {}).get("delegated") or [] if r.get("agent")]
    held = sorted({n for n in names if n and n not in _NEVER_HELD})
    return {"would_hold": held, "would_skip_writes": _data_object_acts(coord_output)}


def _clarify_begin(coord_output: str, nudge: bool = False) -> str | None:
    """Both twins call this right after the Coordinator. Returns the clarify value. Only when
    `_CLARIFY_HOLD_LIVE` is on does it bind `clarify_hold` on the turn (what dispatch_tool and
    `_persist_routing_miss` read); in shadow it binds nothing."""
    if nudge:
        return None
    clarify = _clarification_needed(coord_output)
    if clarify and _CLARIFY_HOLD_LIVE:
        turn = _turn.current()
        if turn is not None:
            turn["clarify_hold"] = True
    return clarify


def _clarify_shadow_record(coord_output: str, data_turn: dict | None, user_turn: bool) -> None:
    """M7's shadow measure, on the trace: written for every package that carries the line at
    all (rejected ones too, so the filter itself is measured). The value text is never
    stored — names can appear in it; only its shape and length. Never raises."""
    try:
        value = _clarification_line(coord_output)
        trace = _tr.get_trace()
        if value is None or trace is None:
            return
        shape = _clarification_shape(value)
        held = (_would_hold(_parse_specialists(coord_output), data_turn, coord_output,
                            user_turn) if shape == "free text"
                else {"would_hold": [], "would_skip_writes": []})
        trace.annotations["clarification"] = {
            "value_shape": shape, "chars": len(value), "user_turn": bool(user_turn),
            "would_hold": held["would_hold"], "would_skip_writes": held["would_skip_writes"],
            "synth_redispatched": [],
        }
    except Exception as exc:  # noqa: BLE001 — a measurement never costs a turn
        logger.warning(f"[clarify] shadow record skipped: {exc}")


def _clarify_shadow_finish() -> None:
    """After the Synthesizer: which held writers it re-dispatched through run_subagent — how
    often the catch-up rules would have bounced off a live hold (review S2). Never raises."""
    try:
        trace = _tr.get_trace()
        ann = (getattr(trace, "annotations", None) or {}).get("clarification")
        if not ann or not ann.get("would_hold"):
            return
        held = set(ann["would_hold"])
        hit: set[str] = set()

        def _walk(recs):
            for r in recs or []:
                yield r
                yield from _walk(getattr(r, "subagents", []))

        for rec in _walk(trace.pipeline):
            if rec.agent != "synthesizer":
                continue
            for turn in rec.turns:
                for tc in turn.tool_calls:
                    if tc.name != "run_subagent":
                        continue
                    target = normalize_agent_name(
                        str((tc.args or {}).get("agent_name") or (tc.args or {}).get("agent")
                            or ""), dict(_AGENT_NAME_MAP))
                    if target in held:
                        hit.add(target)
        ann["synth_redispatched"] = sorted(hit)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[clarify] shadow finish skipped: {exc}")


def _clarify_note(clarify: str | None) -> str:
    """The Synthesizer's clarify note — "" in shadow, so its input is byte-identical."""
    if not (clarify and _CLARIFY_HOLD_LIVE):
        return ""
    return ("\n\nCLARIFICATION NEEDED (from code): nothing was recorded or sent this turn. "
            f"Ask the user, in one short question: {clarify}.")


def _dispatch_from_coordinator(
    coord_output: str,
    persona: str | None = None,
    provider: str | None = None,
    knowledge: list[dict] | None = None,
    user_turn: bool = True,
    data_turn: dict | None = None,
    user_text: str = "",
    session: str | None = None,
    clarify: str | None = None,
    calendar_future=None,
) -> dict:
    """
    Parse SPECIALISTS_TO_CALL from Coordinator output and dispatch agents.
    Returns {agent_name: output} for blocking agents.
    Fire-and-forget agents (Diarist) run in background daemon threads.

    `knowledge`: entries from _resolve_knowledge(). Each dispatched specialist receives the
    subset of them whose domain names that agent in config/modules/knowledge_domains.yaml —
    so Physical Health gets the food entries on a diet turn and Finance does not.

    `user_turn`: False when this session carries no user speech — see has_real_user_turn().
    The Diarist is refused in that case. It journals a day from the session it is dispatched
    on, and on 2026-08-21 it fired on 10 of 23 runs with the user silent in 9 of them, once
    filing the scheduler's own "Good morning..." prompt as something Mike said. The agent-file
    rule against this (`82d394b`, 2026-08-09) was already in place and already ignored, which
    is why the refusal is here in Python.

    `data_turn`: from _resolve_data_objects(). A log entry on its way goes to the Diarist —
    dispatched here with the user's own words (`user_text`) if the Coordinator listed none,
    because the marker is already set and an entry nobody is sent to write would only ever
    surface as "didn't save". Its thread then verifies the write (run_verified_write).

    `session`: the scheduled session kind (session_kind()), None on a user turn or a nudge.
    On a morning brief or day close, Mental Wellbeing and Physical Health are added or
    reshaped by code — see `_whole_person_specialists`.

    `clarify`: the Coordinator's real CLARIFICATION_NEEDED value (`_clarification_needed`).
    Acts only when `_CLARIFY_HOLD_LIVE` is on; in shadow it changes nothing.

    `calendar_future`: 4-2's calendar read, started beside the Coordinator. Used for Logistics'
    PREFETCHED block when Logistics is dispatched, otherwise dropped (it wrote nothing).

    Stage 4: each blocking specialist's PREFETCHED block is built in its own worker
    (core/prefetch.build), so prefetch runs in parallel with the other specialists; and the
    Coordinator's PROACTIVE_FLAGS are appended to each blocking `_EVIDENCE_AGENTS` directive.
    """
    import re as _re
    import threading

    # The one reader (_specialists_field), so what dispatches is what _run_coordinator judged:
    # this used its own regex until 12-02, which missed `[...]` followed by a single newline —
    # a list the retry logic had already read as routed, so nobody was dispatched (review A2).
    _sp_state, _sp_value = _specialists_field(coord_output)
    specialists: list = _sp_value if _sp_state == "list" else []
    if _sp_state == "absent":
        _trace("[PIPELINE] SPECIALISTS_TO_CALL not found — no specialists dispatched")
    elif _sp_state == "lost":
        logger.warning("[PIPELINE] SPECIALISTS_TO_CALL unreadable — no specialists dispatched")
    # The code-added marker is code's to set, never the Coordinator's.
    specialists = [{k: v for k, v in sp.items() if k != _CODE_ADDED_KEY}
                   if isinstance(sp, dict) else sp for sp in specialists]

    # #6: the Coordinator's PROACTIVE_FLAGS, parsed once — for the blocking personal specialists
    # below, and stored on the turn for a run_subagent follow-up later in it (subagent_evidence),
    # so it is stored even when nothing is dispatched here.
    try:
        from core.prefetch import flags_block as _flags_block
        _flags = _flags_block(coord_output)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[PIPELINE] PROACTIVE_FLAGS not parsed: {exc}")
        _flags = ""
    _bound = _turn.current()
    _evidence = {"flags": _flags, "headline": None, "user_turn": user_turn,
                 "session": session, "persona": persona}
    if isinstance(_bound, dict):
        _bound[_EVIDENCE_SLOT] = _evidence

    # A log entry on its way needs a Diarist even when the Coordinator listed none.
    _adding = (data_turn or {}).get("adding") or []
    if _adding and user_turn and not any(
            normalize_agent_name(str(sp.get("agent", "")), dict(_AGENT_NAME_MAP)) == "diarist"
            for sp in specialists if isinstance(sp, dict)):
        specialists.append({"agent": "diarist", "fire_and_forget": True,
                            "directive": f"The user said: {user_text}"})
    # A log kept in another store is read back by the area that holds its reader.
    for _r in (data_turn or {}).get("delegated") or []:
        if _r.get("agent") and not any(
                normalize_agent_name(str(sp.get("agent", "")), dict(_AGENT_NAME_MAP))
                == _r["agent"] for sp in specialists if isinstance(sp, dict)):
            specialists.append({"agent": _r["agent"], "mode": "quick",
                                "fire_and_forget": False, _CODE_ADDED_KEY: True,
                                "directive": f"The user said: {user_text}"})
    # [DB-1128-01] A user turn stating a change to a standing schedule ("the class is no longer on
    # Friday mornings", "it's moved to 4:45") reaches Logistics, by code — live 11-28 the
    # Coordinator wrote only a wisdom note and the weekly series kept its old slot. Logistics is
    # added when not listed, or told when it is (tools/schedule_change.py).
    if user_turn and user_text:
        try:
            from tools.schedule_change import detect as _sc_detect, directive as _sc_directive
            _changes = _sc_detect(user_text)
            if _changes:
                _sc_note = _sc_directive(user_text, _changes, persona)
                _lg = next((sp for sp in specialists if isinstance(sp, dict) and normalize_agent_name(
                    str(sp.get("agent", "")), dict(_AGENT_NAME_MAP)) == "logistics"), None)
                if _lg is None:
                    specialists.append({"agent": "logistics", "fire_and_forget": False,
                                        "directive": _sc_note})
                else:
                    _lg["directive"] = f"{_lg.get('directive') or ''}\n\n{_sc_note}".strip()
                _trace(f"[PIPELINE] schedule change detected ({len(_changes)}) — Logistics told")
        except PersonaError:
            raise
        except Exception as exc:  # noqa: BLE001 — never fail a dispatch on the detector
            logger.warning(f"[schedule_change] not applied: {type(exc).__name__}")
    # M7, live only (inert while _CLARIFY_HOLD_LIVE is False): a turn waiting on the user's
    # answer runs only the agents that are never held.
    if clarify and _CLARIFY_HOLD_LIVE:
        specialists = [sp for sp in specialists if isinstance(sp, dict) and normalize_agent_name(
            str(sp.get("agent", "")), dict(_AGENT_NAME_MAP)) in _NEVER_HELD]
        _trace("[PIPELINE] clarify hold: only never-held agents dispatched")
    # #2: the scheduled brief and close always hear from Mental Wellbeing and Physical Health.
    specialists = _whole_person_specialists(specialists, session, user_turn)
    if not specialists:
        return {}

    outputs: dict = {}
    blocking: list = []
    fire_and_forget: list = []

    # Confirmations outstanding BEFORE any specialist runs. Anything new by the end of
    # the blocking loop was raised by this dispatch, which is the signal
    # pending_directive_note() needs. Captured here rather than passed in from the two
    # callers so the two paths cannot drift — the streaming twin is the one that
    # matters in production.
    _pending_at_dispatch = _pending_tokens(persona)

    # Invert the domain->agents map once, into agent->domains. Built even when no knowledge
    # was fetched so the lookup below is unconditional and cheap; the file is tiny and cached.
    _agent_domains: dict[str, list[str]] = {}
    if knowledge:
        from tools.wisdom import domain_agent_map

        for _domain, _agents in domain_agent_map().items():
            for _agent in _agents:
                _agent_domains.setdefault(_agent, []).append(_domain)

    # A LOCAL COPY. Nothing mutates it since the overlay merge was removed
    # (2026-09-24), but the copy is kept: mutating the module-level constant
    # would carry one request's names into the next handled by the same
    # process, and that is a cheap guarantee to keep holding.
    name_map = dict(_AGENT_NAME_MAP)

    def _normalize_agent(name: str) -> str:
        return normalize_agent_name(name, name_map)

    # #6 (4e): the latest Pattern Miner report's headline, read once — "" when it is missing,
    # shapeless or older than 14 days. Same recipients as the flags (_evidence_blocks).
    _headline = _pattern_headline(persona)
    _evidence["headline"] = _headline

    for spec in specialists:
        if not isinstance(spec, dict):
            continue
        agent = spec.get("agent", "")
        agent = _normalize_agent(agent)
        directive = spec.get("directive", "")
        # Stage 4 #12: names are resolved from THIS spec's own directive and the user's words
        # only — never from the blocks code appends below (knowledge, logs, PROACTIVE_FLAGS),
        # which name other people. Captured per spec, so a second spec for the same agent
        # resolves from its own directive (reviews of 56cce4f item 1, 1c6f39d item 3).
        own = directive if isinstance(directive, str) else ""
        mode = spec.get("mode", "")
        is_ff = spec.get("fire_and_forget", False) or agent == "diarist"
        complexity: str | None = mode if mode in ("quick", "deep") else None
        code_added = bool(spec.get(_CODE_ADDED_KEY))

        if not agent or not directive:
            continue

        # The code-only agents (tone_profiler, intake_extractor, …) take input built by code
        # and are reached only through their own callers. The Coordinator's list is model
        # output, so a name it writes must not reach one — the same refusal run_subagent makes
        # (multi-user plan § 4.11, review P4; this second door found in the Stage 2 build).
        from tools.subagent import CODE_ONLY_AGENTS, RETIRED_AGENTS
        if agent in CODE_ONLY_AGENTS:
            logger.warning(f"[PIPELINE] refused Coordinator dispatch to code-only agent {agent}")
            _trace(f"[PIPELINE] {agent} refused (code-only)")
            continue
        if agent in RETIRED_AGENTS:
            logger.warning(f"[PIPELINE] refused Coordinator dispatch to retired agent {agent}")
            _trace(f"[PIPELINE] {agent} refused (retired)")
            continue

        # A goal specialist dispatched `NEW_GOAL:` by the Coordinator this turn — the only
        # source a GOAL_QUESTION line may be lifted from (tools/goal_questions.may_ask). Read
        # from the Coordinator's own directive, never a code-added spec's.
        if not code_added:
            from tools.goal_questions import note_dispatch
            note_dispatch(agent, own)

        # [DB-0822-05] No user speech this session, no journal entry. See the `user_turn`
        # note in the docstring: the alternative is a diary of the assistant's own monologue.
        if agent == "diarist" and not user_turn:
            logger.debug(
                "[PIPELINE] diarist dispatch suppressed — no real user turn in this session"
            )
            _trace("[PIPELINE] diarist suppressed (no user turn)")
            continue

        # Append the standing facts this specialist reads, if any were fetched. The
        # Diarist is included deliberately: it is the highest-volume writer and the one
        # agent with no relay back, so knowing what is already on file is what stops it
        # writing a fourth near-duplicate of a fact recorded three times already.
        if knowledge:
            block = _knowledge_block(knowledge, domains=_agent_domains.get(agent, []))
            if block:
                directive = f"{directive}\n\n{block}"

        # The user's logs: the entry to record (Diarist) or the entries a log this agent
        # reads already holds (specialists) — see _data_object_directive().
        if data_turn:
            block = _data_object_directive(data_turn, agent)
            if block:
                directive = f"{directive}\n\n{block}"

        # The Diarist resolves "last year" / "here" against what the user actually said
        # (tools/record_rules.py), so it is handed their words, not only the Coordinator's
        # paraphrase of them (Fable review, 2026-11-22). Real user turns only — a scheduled
        # prompt is not the user's speech ([DB-0822-05]).
        if agent == "diarist" and user_turn and user_text and user_text not in directive:
            directive = (f"{directive}\n\nTHE USER'S OWN WORDS THIS TURN (what any time or "
                         f"place in the directive points from): {user_text[:2000]}")

        # 4f: the quick-mode line, live only (inert while _QUICK_MODE_LIVE is False — the
        # directive is then exactly what it was).
        quick_prefixed = False
        if _QUICK_MODE_LIVE:
            _shaped = _specialist_directive(agent, directive, complexity, code_added=code_added)
            quick_prefixed = _shaped != directive
            directive = _shaped

        # #6: signals the specialist is told to weigh must be signals it was handed — see
        # _evidence_blocks for who gets them (the same function a run_subagent follow-up uses).
        _ev = _evidence_blocks(agent, flags=_flags, headline=_headline, user_turn=user_turn,
                               session=session, fire_and_forget=is_ff,
                               quick_prefixed=quick_prefixed)
        if _ev:
            directive = f"{directive}\n\n{_ev}"

        if is_ff:
            # Collected, NOT started — see the deferral note below the blocking loop.
            fire_and_forget.append((agent, directive, complexity, own))
            outputs[agent] = f"{agent}: dispatched (async)"
        else:
            blocking.append((agent, directive, complexity, own))

    # Stage 4 M1: what is on file before any writer runs, so the reply reads back only what this
    # turn newly saved. Real user turns only, and only when a dispatched specialist can write a
    # contact or the profile (cost: one contacts.json load). Values only, on the request trace.
    if blocking and user_turn:
        _readback_snapshot([a for a, *_ in blocking])

    if blocking:
        with ThreadPoolExecutor() as executor:
            _fan_persona = current_persona()
            # Trace context is thread-local. Without propagating it, every
            # specialist's push_agent() lands on an empty context and the
            # subagent record is silently dropped — which is why The Book showed
            # only coordinator and synthesizer while the logs showed three
            # specialists running concurrently. Same pattern as the parallel
            # tool-dispatch sites above.
            _fan_trace = _tr.get_trace()
            _fan_depth = _tr.get_subagent_depth()
            _fan_agent = _tr.get_current_agent()
            _fan_turn = _turn.current()

            def _make_specialist(agent_name, directive, cx, own_directive):
                def _worker():
                    _tr.set_trace(_fan_trace)
                    _tr.set_subagent_depth(_fan_depth)
                    _tr._set_current_agent(_fan_agent)
                    _turn.adopt(_fan_turn)
                    with (persona_scope(_fan_persona) if _fan_persona else nullcontext()):
                        # Stage 4 #22: this specialist's fixed reads, in its own worker so they
                        # run beside the other specialists. "" = none; never fails the dispatch.
                        try:
                            from core import prefetch as _prefetch
                            pre = _prefetch.build(
                                agent_name, own_directive, user_text, persona, user_turn,
                                calendar_future=(calendar_future
                                                 if agent_name == "logistics" else None),
                                local=_prefetch.routes_local(agent_name))
                        except Exception as exc:  # noqa: BLE001
                            logger.warning(f"[prefetch] {agent_name}: {exc}")
                            pre = ""
                        return _run_single_agent(
                            agent_name, directive, persona, provider, None, cx,
                            prefetch=pre,
                        )
                return _worker
            futures = {
                executor.submit(_make_specialist(a, d, c, o)): a
                for a, d, c, o in blocking
            }
            for future in as_completed(futures):
                a = futures[future]
                try:
                    outputs[a] = future.result()
                except Exception as exc:
                    outputs[a] = _unavailable_notice(a)
                    logger.warning(f"[PIPELINE] {a} failed: {exc}")

    # Fire-and-forget agents start HERE, after the blocking specialists have finished,
    # and not in the loop above where they used to. [DB-0829-01]: the Diarist was
    # starting ~1.6s into the turn, before the specialist that would call `send_email`
    # had called it, so a directive written in the Coordinator's optimistic past tense
    # ("user sent an email to Ida Pearson") could never be contradicted by the gate that
    # then refused the send. Deferring the start is what makes the confirmation store
    # authoritative at the moment the directive is handed over.
    #
    # This costs nothing the user can see. These agents are fire-and-forget precisely
    # because no reply waits on them, and the reply itself cannot be produced until the
    # blocking specialists return anyway — so the Diarist now starts at the moment the
    # Synthesizer does, rather than racing it.
    if fire_and_forget:
        new_pending = _pending_raised_since(_pending_at_dispatch, persona)
        for agent, directive, complexity, own in fire_and_forget:
            directive, asserted_done = pending_directive_note(directive, new_pending)
            if asserted_done:
                actions = ", ".join(sorted({p.get("action", "an action")
                                            for p in new_pending}))
                logger.warning(
                    "[pending_receipt] %s directive described %s as done while it "
                    "awaited approval — corrected before dispatch", agent, actions)
                try:
                    from tools.logger import write_quality_event
                    write_quality_event(
                        event_type="FALSE_COMPLETION_CLAIM",
                        detail=(f"Coordinator directive to {agent} described {actions} "
                                f"as already done while it was still awaiting user "
                                f"approval; directive corrected before dispatch."),
                    )
                except Exception:  # noqa: BLE001
                    # Instrumentation must never cost the corrected dispatch.
                    pass

            # Only the recorded-at stamps travel with the Diarist: its directive is a rewrite
            # of the message, so the times a health note needs (tools/logger.py) exist only
            # here. No turn is bound, as before, so the decline guard in tools/confirm.py
            # treats the Diarist exactly as it did (see turn_context.adopt_spoken).
            # A Diarist carrying a log entry is VERIFIED, not assumed (custom-logs plan
            # § 3.4): one retry on the reasoning tier, then a push, a quality event and the
            # next reply's note. Every other fire-and-forget run is unchanged.
            _tokens = ([x["token"] for x in _adding] if agent == "diarist" else [])
            # The retry gets the user's words and the entry alone (see run_verified_write).
            _retry_d = (f"The user said: {user_text}\n\n"
                        f"{_data_object_directive(data_turn, 'diarist')}" if _tokens else "")

            def _bg(a: str = agent, d: str = directive, c: str | None = complexity,
                    o: str = own, depth: int = _tr.get_subagent_depth(),
                    spoken: list[str] = _turn.current_spoken(),
                    tokens: list[str] = _tokens, retry_d: str = _retry_d,
                    origin: dict = _tr.inherited_origin()) -> None:
                _tr.set_subagent_depth(depth)
                _tr.adopt_origin(origin)    # the Book (1.6): carries the turn's input ids
                _turn.adopt_spoken(spoken)
                if tokens:
                    from tools import data_objects as _DO
                    try:
                        with persona_scope(resolve_persona(persona)) as _p:
                            _DO.run_verified_write(
                                lambda dd, mm: run_session(a, user_input=dd, persona=_p,
                                                           complexity=c, model_override=mm),
                                d, tokens, persona=_p,
                                retry_model=_DO.retry_model_for(a),
                                retry_directive=retry_d)
                    except Exception as exc:
                        logger.warning(f"[fire_and_forget] {a} verified write failed: {exc}")
                    return
                # A no-words turn keeps that state on this thread (Fable diff review), so the
                # write guard and the quality-event tag still apply; a user turn's background
                # run stays unbound, as before.
                if not user_turn:
                    _turn.adopt({"user_turn": False, "started_at": time.time(), "spoken": []})
                # Stage 4 #12: a fire-and-forget specialist's prefetch resolves names from the
                # Coordinator's own directive too — never from the code-appended blocks in `d`.
                try:
                    from core import prefetch as _prefetch
                    pre = _prefetch.build(a, o, user_text, persona, user_turn,
                                          local=_prefetch.routes_local(a))
                except Exception as exc:  # noqa: BLE001 — a hint, never a cost
                    logger.warning(f"[prefetch] {a}: {exc}")
                    pre = ""
                try:
                    run_session(a, user_input=d, persona=persona, complexity=c, prefetch=pre,
                                **({} if user_turn else {"proactive": True}))
                except Exception as exc:
                    logger.warning(f"[fire_and_forget] {a} failed: {exc}")
                finally:
                    if not user_turn:
                        _turn.adopt(None)
            threading.Thread(target=_bg, daemon=True).start()

    return outputs


# A scheduled session's opening text is written by scheduler.yaml, not by the user.
# It used to arrive in the same slot as user speech, labelled "ORIGINAL USER MESSAGE",
# with nothing marking the difference — `is_proactive` reached the trace and stopped
# there. So the Synthesizer read its own check-in prompt as Mike typing a rule at it,
# matched it against the identical rule already in his persona file, and fired the
# repeated-instruction protocol (synthesizer.md) against text he never sent: four
# times between 2026-08-07 and 08-09 it apologised for "not following" the rule and
# logged an INSTRUCTION_CHANGE_REQUEST. Those events reached DEV_BACKLOG.md as five
# user complaints and made [DB-0809-02] look like the most-repeated request in the
# system's history. The rule was being obeyed in all 22 check-ins that month.
#
# Two consequences worth keeping in view: the system was reporting itself as the
# user, and it narrated its own internals to him while doing so.
_PROACTIVE_FRAME = (
    "[SCHEDULED SESSION — the text below is a directive from the scheduler telling you "
    "to open a session. The user has not spoken yet. Act on it; do not read it as "
    "something the user said, do not reply to it as a request, and never mention it.]"
)


# --- "Over and out" sign-off: skip the Synthesizer when the user has closed the
# exchange (Mike's decision, 2026-08-27). The phrase is detected HERE, in Python,
# and never by a model: it is an exact-matchable string, and routing it through
# Coordinator judgment would add a Flash-Lite failure mode (silent when you did
# not sign off, chatty when you did) to a decision that needs none. The
# Coordinator and specialists still run — a sign-off ends the conversation, not
# the work (the diary write, the calendar entry still land). Only the Pro-tier
# Synthesizer pass is skipped — since 2026-10-26 only for a BARE sign-off, see
# _signoff_has_content() below — unless a specialist raised a safety flag, in which
# case the veto below forces the normal path. The veto is code, not instruction,
# per CLAUDE.md: a mishandled clinical flag is a hard fail regardless of how the
# turn was classified.
#
# Known, accepted gap: a skipped turn writes no [CONTEXT] block, so the context
# tracker does not see this exchange. A sign-off turn carries no new content by
# definition — the substance was in the turns before it.
# ESCALATION added by the Stage 5 review (2026-11-24): a clinical flag the specialists
# write, and the safe direction — it can only stop a skip, never cause one.
_SIGNOFF_FLAG_TOKENS = ("MUST_SURFACE", "CLINICAL_CONCERN", "MEDICATION_MISSED_CRITICAL",
                        "ESCALATION")
# A natural phrase, not an emoji — Mike's call 2026-08-27, after the pre-deploy
# Synthesizer coincidentally replied "Received. Talk to you later." to a sign-off
# and it read exactly right. A fixed string: no model call, no translation pass
# (this path returns before _translate_for_user by design), safe for TTS.
_SIGNOFF_ACK = "Received — talk to you later."


def _levenshtein(a: str, b: str) -> int:
    """
    Damerau edit distance (optimal string alignment) — transposition counts as
    ONE edit, because "adn" for "and" is the most common real typo and plain
    Levenshtein prices it at 2, which would reject exactly the misspelling this
    exists to tolerate. Two short words; no need for a dependency.
    """
    rows = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        rows[i][0] = i
    for j in range(len(b) + 1):
        rows[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cost = a[i - 1] != b[j - 1]
            rows[i][j] = min(rows[i - 1][j] + 1, rows[i][j - 1] + 1, rows[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                rows[i][j] = min(rows[i][j], rows[i - 2][j - 2] + 1)
    return rows[-1][-1]


def _is_signoff(user_text: str) -> bool:
    """
    True when the message ENDS with "over and out", tolerating slight misspelling.

    Tuned to never false-positive rather than to catch every variant:
    - The three words must be the message's final tokens — nothing after them but
      punctuation. "Over and out" mid-sentence is conversation, not a sign-off.
    - Each word tolerates at most one edit, at most two across the phrase
      ("over adn out", "ovr and out" pass; "down and out", "over and above",
      "in and out" are all ≥2 edits on a single word and fail).
    - "&" is accepted for "and".
    - A message whose raw text ends with "?" is never a sign-off — someone asking
      about the phrase is not using it.
    """
    raw = user_text.strip()
    if not raw or raw.endswith("?"):
        return False
    words = _re.findall(r"[a-z&']+", raw.lower())
    if len(words) < 3:
        return False
    last3 = list(words[-3:])
    if last3[1] == "&":
        last3[1] = "and"
    total = 0
    for word, target in zip(last3, ("over", "and", "out")):
        d = _levenshtein(word, target)
        if d > 1:
            return False
        total += d
    return total <= 2


# A sign-off that carries something runs the Synthesizer (2026-10-26). "A sign-off ends the
# conversation, not the work" above stopped holding when the task ledger (2026-10-23) made the
# Synthesizer the agent that records a task change from the user's words: skipping it drops
# whatever the message asked. Live 2026-10-26 22:05 — "the programmer job to tomorrow, the gym
# thing we're going to retire it for now … over and out" got the ack and neither change; 10-19
# ("set one for the middle of March") and 10-21 (a list to remember) went the same way. Of the
# six real sign-offs since 08-27, the three bare ones were 1-8 words and the three that carried
# something were 39-52. Mike, 2026-10-26: "Synth shouldn't skip when there's something active
# requested, even with over and out."
#
# So the skip is narrow and fails toward running. The ledger's completion note, a question in
# the message, a question in Metatron's previous reply (the user may be answering it — the shape
# of the 10-26 failure), more than 8 words, or a request, answer or time word each send the turn
# through the Synthesizer, which is told by _signoff_note() to act and answer in one line. A
# wrong run costs one short reply; a wrong skip loses what the user asked. 8 is the longest bare
# sign-off on record; the shortest that carried something was 39 (Fable review, 2026-10-26).
_SIGNOFF_MAX_WORDS = 8
# The voice tray's per-snippet stamp — not something the user said. Its format is the device
# locale's ("[Mon, Oct 26 at 9:34 PM]", "[Mon 26 Oct, 21:34]"), so it is matched by its clock time.
_VOICE_STAMP_RE = _re.compile(r"\[[^\]\n]{3,40}?\d{1,2}[:.]\d{2}[^\]\n]{0,8}\]")
_SIGNOFF_REQUEST_RE = _re.compile(
    r"\b(please|can you|could you|would you|will you|remind|remember|don'?t forget|make sure|"
    r"add|move|put|set|book|cancel|change|schedule|reschedule|send|email|text|call|ring|tell|"
    r"retire|drop|delete|remove|mark|log|note|record|update|push|pause|resume|skip|stop|"
    r"order|buy|pay|plan|check|find|look up|shift|switch|postpone|bring|wake|forget|scrap|"
    r"ignore|keep|make|instead|"
    # an answer to something Metatron proposed
    r"yes|yeah|yep|go ahead|do it|do that|confirmed|"
    # a time is almost always a scheduling instruction
    r"today|tonight|tomorrow|weekend|next week|monday|tuesday|wednesday|thursday|friday|"
    r"saturday|sunday)\b")


def _last_assistant_text(history: list[dict] | None) -> str:
    """The previous assistant message in `history`, or ""."""
    for msg in reversed(history or []):
        if isinstance(msg, dict) and msg.get("role") == "assistant":
            return msg.get("content") if isinstance(msg.get("content"), str) else ""
    return ""


def _signoff_has_content(user_input: str, task_hint: str = "",
                         prev_assistant: str = "") -> bool:
    """Does a message ending in "over and out" ask, answer or report anything before it?"""
    if task_hint or "?" in (prev_assistant or ""):
        return True
    text = _VOICE_STAMP_RE.sub(" ", user_input or "").lower()
    if "?" in text:
        return True
    words = _re.findall(r"[a-z&']+", text)[:-3]   # the last three are the sign-off itself
    if len(words) > _SIGNOFF_MAX_WORDS:
        return True
    return bool(_SIGNOFF_REQUEST_RE.search(" ".join(words)))


def _signoff_skip(spec_text: str, user_input: str, is_proactive: bool,
                  task_hint: str = "", history: list[dict] | None = None) -> bool:
    """The full skip decision: a bare user sign-off, no safety flag raised, nothing asked.

    `task_hint` is the ledger's completion note for this turn (_task_hint_block): when it
    fired, the user's words may close a task, and only the Synthesizer records that.
    `history` supplies Metatron's previous reply: if it asked something, this may be the answer.
    """
    if is_proactive or not _is_signoff(user_input):
        return False
    if any(tok in spec_text for tok in _SIGNOFF_FLAG_TOKENS):
        logger.warning("[signoff] safety flag present in specialist output — "
                       "sign-off overridden, Synthesizer runs")
        return False
    if _signoff_has_content(user_input, task_hint, _last_assistant_text(history)):
        _trace("[PIPELINE] sign-off with a request or report — synthesizer runs, one-line reply")
        return False
    _trace("[PIPELINE] sign-off detected — synthesizer skipped")
    return True


def _signoff_note(spec_text: str, user_input: str, is_proactive: bool) -> str:
    """The Synthesizer's instruction when a sign-off did not skip it because the message
    carried something. Empty when a safety flag is present — that turn runs as normal."""
    if is_proactive or not _is_signoff(user_input):
        return ""
    if any(tok in spec_text for tok in _SIGNOFF_FLAG_TOKENS):
        return ""
    return ("SIGN-OFF: the user ended this message with \"over and out\" — they are done for "
            "now. Do everything the message asks or reports, then reply in one short line "
            "confirming what was done. Ask a question only if something they asked cannot be "
            "done without one. Raise nothing new.")


def _spec_bundle(outputs: dict) -> str:
    """The specialist outputs as the Synthesizer and the sign-off veto read them (async
    fire-and-forget excluded). One join, so the veto's copy and the Synthesizer's cannot drift."""
    return "\n\n".join(
        f"--- {agent} ---\n{output}"
        for agent, output in (outputs or {}).items()
        if "dispatched (async)" not in output
    )


def _lift_requests(outputs: dict, persona: str | None, nudge: bool):
    """Stage 5 #19: lift CONSULT_NEEDED / RESEARCH_NEEDED / PROFILE_GAP into one block
    (tools/specialist_requests.py). Never on a day-plan nudge or with no outputs — then the
    outputs come back untouched and there is nothing to commit. Read-only; never raises."""
    if nudge or not outputs:
        return outputs, None
    try:
        from tools import specialist_requests as SR
        with persona_scope(resolve_persona(persona)):
            lifted = SR.lift(outputs, persona)
        if lifted.lifted:
            _trace(f"[REQUESTS] lifted {lifted.lifted}"
                   + (f", profile question from {lifted.pick['agent']}" if lifted.pick else ""))
        return lifted.outputs, lifted
    except PersonaError:
        raise
    except Exception as exc:  # noqa: BLE001 — the outputs reach the Synthesizer unlifted
        logger.warning(f"[requests] lift failed: {type(exc).__name__}: {exc}")
        return outputs, None


def _requests_text(lifted, signoff_note: str) -> str:
    """The block for the Synthesizer's input. On a sign-off-note turn (told to raise nothing
    new) the profile question is left out, and nothing is spent (review item 8)."""
    if lifted is None:
        return ""
    return lifted.text(with_gap=not signoff_note)


def _commit_requests(lifted, persona: str | None, signoff_note: str = "") -> None:
    """Spend the profile question (write the queue). Called only AFTER the Synthesizer call came
    back (review item 8), never on a sign-off skip, a nudge or an empty turn — so a held
    question is spent only on a reply that carried it. On a sign-off-note turn it is queued
    instead of spent."""
    if lifted is None:
        return
    try:
        from tools import specialist_requests as SR
        with persona_scope(resolve_persona(persona)):
            # On a sign-off-note turn the profile question was not shown: it is queued, not
            # spent, and no win is recorded (review round 3, item 7).
            SR.commit_rotation(persona, lifted.pick, lifted.losers, spent=not signoff_note)
    except PersonaError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[requests] queue not committed: {type(exc).__name__}")


# [DB-0815-11] The system claims actions it never took. Third confirmed instance
# 2026-08-21: "I have made a note to open sessions exactly that way going forward. I've
# logged the instruction change so it sticks" — and the trace for that run contains no
# config write of any kind. Mike: "False action claim is unacceptable."
#
# This is the DETECTION half only, and it is deliberately log-only: it never suppresses or
# edits a response. A pattern set aimed at the user's screen would have to be right every
# time; one aimed at a quality log only has to be right often enough to count, and a wrong
# suppression is a worse failure than a wrong log line.
#
# Precision over recall throughout. Each pattern requires a first-person claim about
# something being *persisted* — a promise ("I'll keep that in mind") is not a claim, and a
# statement about the user's own action ("you logged it yesterday") is not one either.
_PERSISTENCE_CLAIM_PATTERNS = [
    r"\bI(?:'ve|’ve| have) (?:made|taken) (?:a )?note\b",
    r"\bI(?:'ve|’ve| have) (?:logged|recorded|saved|stored|noted (?:it|that|this) down)\b",
    r"\bI(?:'ve|’ve| have) (?:updated|amended) (?:your|the)\b",
    r"\bI(?:'ve|’ve| have) (?:added|written|put) (?:it|that|this)\s+(?:in|into|to|down)\b",
    r"\bI(?:'ll|’ll| will) (?:make a note|log|record|save|note) (?:of |that|it|this)\b",
    r"\bso it sticks\b",
    r"\bit(?:'s|’s| is| has been) (?:now )?(?:logged|recorded|saved|on file)\b",
    r"\bthat(?:'s|’s| is| has been) (?:now )?(?:logged|recorded|saved|on file)\b",
]

_SCHEDULING_CLAIM_PATTERNS = [
    # Set / queued / lined up (Mike, raised 2026-10-27, ruled 2026-10-29). Live replies with
    # nothing written behind them: "the Chase and Quinn windows are set to surface…" (10-25)
    # and "dinner prep queued for 16:30" (10-27). Added HERE, to the log-only set, and not to
    # _COMPLETION_CLAIM_RES — that set REPLACES a reply in enforce_pending_receipt().
    #
    # "set to" counts only before a verb the system would perform (surface, remind, nudge…):
    # "the meeting is set to start at 3" is a calendar fact, not a claim. "set for" is left
    # out for the same reason ("the dentist is set for 3pm") — except after "reminder".
    r"\b(?:is|are|'s|’s|'re|’re|been|I(?:'ve|’ve| have)) (?:now |all )?set (?:up )?to "
    r"(?:surface|resurface|remind|nudge|ping|alert|notify|prompt|trigger|fire|pop up|"
    r"go off|come up|show up|check in)\b",
    r"\bI(?:'ve|’ve| have) set (?:it|that|this|them|you up) (?:up )?to "
    r"(?:surface|resurface|remind|nudge|ping|alert|notify|prompt|come up|show up|check in)\b",
    r"\bI(?:'ve|’ve| have) set (?:up )?(?:a|the|your|another) reminders?\b",
    r"\breminders? (?:is|are|'s|’s|'re|’re|has been|have been) (?:now |all )?set\b",
    # "queued" is never ordinary prose here; "queue" the noun ("a queue at the pharmacy") and
    # the offer ("shall I queue…") do not match.
    r"\bqueued (?:up )?(?:for|at|to)\b",
    r"\b(?:is|are|'s|’s|'re|’re|been|I(?:'ve|’ve| have)) (?:now |all )?queued\b",
    # "lined up" only with a first-person, it/that, or singular "is … for" subject: "you have
    # three calls lined up" and "your meetings are lined up" describe the user's day.
    r"\bI(?:'ve|’ve| have) (?:got )?(?:\w+ ){0,3}lined up\b",
    r"\b(?:it|that|this)(?:'s|’s| is) (?:now |all )?lined up\b",
    r"\bis (?:now |all )?lined up for\b",
]
# Only these can be backed by a plan row (below); "I've logged it" cannot, so a persistence
# claim never reads the day planner.
_PERSISTENCE_CLAIM_PATTERNS += _SCHEDULING_CLAIM_PATTERNS

# A tool call that actually persists something. Prefix-matched because the naming
# convention is consistent and a new writer should be covered the day it is registered,
# not the day someone remembers to extend a list.
_WRITE_TOOL_PREFIXES = ("write_", "update_", "create_", "merge_", "unmerge_", "delete_",
                        "import_", "log_", "teach_", "close_", "open_", "reopen_")
_WRITE_TOOL_NAMES = {"send_email"}


def find_persistence_claims(text: str) -> list[str]:
    """
    Return the sentences in `text` that claim something was written down or remembered.

    Sentence-level so the quality event carries the claim in the user's own reading of it,
    which is what makes the log readable months later. Empty list is the normal case.
    """
    import re as _re

    claims: list[str] = []
    for sentence in _re.split(r"(?<=[.!?])\s+|\n+", text or ""):
        s = sentence.strip()
        if not s:
            continue
        if any(_re.search(p, s, _re.IGNORECASE) for p in _PERSISTENCE_CLAIM_PATTERNS):
            claims.append(s)
    return claims


def _is_write_tool(name: str) -> bool:
    return name in _WRITE_TOOL_NAMES or name.startswith(_WRITE_TOOL_PREFIXES)


def _trace_tool_names(trace: object | None = None) -> set[str]:
    """Every tool called anywhere in this turn's trace, including inside subagents."""
    tr = trace if trace is not None else _tr.get_trace()
    names: set[str] = set()
    if tr is None:
        return names

    def _walk(rec) -> None:
        for turn in getattr(rec, "turns", []):
            for call in getattr(turn, "tool_calls", []):
                names.add(getattr(call, "name", ""))
        for sub in getattr(rec, "subagents", []):
            _walk(sub)

    for rec in getattr(tr, "pipeline", []):
        _walk(rec)
    return names


# A claim that today's plan backs is not false (Mike's ruling, 2026-10-29). Since the day
# planner landed, code schedules tasks and reminders with no write tool on the trace, so
# "X queued for 16:30" can be true. Plain matching, and its limits are deliberate:
#   * a row backs a claim only if a content word of its TITLE is in the claim, AND — when the
#     claim names a time — the row starts at that time. A time alone is not enough: on
#     2026-10-27 the plan's 16:30 row was "Return trip from Crossharbour" and the claim was
#     dinner prep, so a time-only match would have exempted the very incident.
#   * words are compared as written: "cook dinner" backs "dinner prep" (shared "dinner"), a
#     synonym ("supper") backs nothing. Only start times count, to the minute.
#   * a plan that cannot be read means nothing is backed — the check is log-only, so the
#     fallback costs a quality-log line, never a word to the user.
_CLAIM_TIME_RE = _re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\b|\b(\d{1,2}):(\d{2})\b",
                             _re.IGNORECASE)
_CLAIM_STOPWORDS = frozenset({
    "with", "from", "your", "this", "that", "them", "they", "then", "than", "time", "today",
    "tonight", "into", "onto", "home", "travel", "user", "user's", "own",
    "queued", "lined", "set", "reminder", "remind", "surface", "after", "before", "about",
})
# Not rows a reply would describe as something it set up.
_CLAIM_SKIP_KINDS = frozenset({"protected", "wind_down"})


def _claim_times(text: str) -> set[str]:
    """Every clock time a sentence names, as HH:MM (24h)."""
    out: set[str] = set()
    for m in _CLAIM_TIME_RE.finditer(text or ""):
        if m.group(3):
            h, mi = int(m.group(1)) % 12, int(m.group(2) or 0)
            h += 12 if m.group(3).lower() == "p" else 0
        else:
            h, mi = int(m.group(4)), int(m.group(5))
        if h < 24 and mi < 60:
            out.add(f"{h:02d}:{mi:02d}")
    return out


def _claim_words(text: str) -> set[str]:
    return {w for w in _re.findall(r"[a-z][a-z']{3,}", (text or "").lower())
            if w not in _CLAIM_STOPWORDS}


def _plan_rows_today() -> list[tuple[str, str]]:
    """(title, HH:MM start) for today's plan rows and pending reminders; [] when unreadable.

    Read through day_plan.current(for_reply=True) — the planner's own public reader, which
    never fetches the calendar synchronously and never waits on the lock. Reminders have no
    public reader, so the planner's state is read directly and only read."""
    rows: list[tuple[str, str]] = []
    try:
        import tools.day_plan as _dp
        plan = _dp.current(for_reply=True) or {}
        for b in plan.get("blocks") or []:
            if b.get("kind") in _CLAIM_SKIP_KINDS:
                continue
            rows.append((str(b.get("title") or ""), str(b.get("start") or "")[11:16]))
        for r in _dp._load_state().get("reminders") or []:
            rows.append((str(r.get("title") or ""), str(r.get("at") or "")[11:16]))
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[PIPELINE] day plan unreadable for the action-claim check: {exc}")
        return []
    return rows


def _row_backs_claim(claim: str, rows: list[tuple[str, str]]) -> bool:
    words, times = _claim_words(claim), _claim_times(claim)
    for title, start in rows:
        if not (_claim_words(title) & words):
            continue
        if not times or start in times:
            return True
    return False


def _check_filler(visible: str) -> None:
    """Stage 5 M19: count a reply that opens a sentence with a listed filler phrase
    (tools/reply_checks.py). Detection only — the reply is never changed; never raises."""
    try:
        from tools.reply_checks import check_filler
        check_filler(visible)
    except PersonaError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[filler] check failed: {type(exc).__name__}")


def _trace_filed_change_request(trace: object | None = None) -> bool:
    """True when this turn's trace shows a change request filed by tool call — a
    `write_quality_event` of a type the off-chat handoff check accepts, or a `request_build`
    ticket. Walks subagents too, like `_trace_tool_names`. A call that failed does not count."""
    from tools.reply_checks import HANDOFF_FILED_TYPES
    tr = trace if trace is not None else _tr.get_trace()
    if tr is None:
        return False

    def _walk(rec) -> bool:
        for turn in getattr(rec, "turns", []):
            for call in getattr(turn, "tool_calls", []):
                if getattr(call, "ok", True) is False:
                    continue
                name = getattr(call, "name", "")
                if name == "request_build":
                    return True
                if name == "write_quality_event":
                    args = getattr(call, "args", None) or {}
                    if str(args.get("event_type", "")).strip().upper() in HANDOFF_FILED_TYPES:
                        return True
        return any(_walk(sub) for sub in getattr(rec, "subagents", []))

    return any(_walk(rec) for rec in getattr(tr, "pipeline", []))


def _check_offchat_handoff(visible: str, user_text: str | None, filed_inline: bool) -> None:
    """A reply telling the user a change happens "outside our conversation" files a change request
    if the turn filed none (Mike, 2026-12-10; tools/reply_checks.py § handoff). Called on both
    pipeline twins after the [CONTEXT] block is persisted. Never changes the reply; never raises
    except PersonaError."""
    try:
        from tools.reply_checks import ensure_handoff_filed
        filed = filed_inline or _trace_filed_change_request()
        if ensure_handoff_filed(visible, user_text, filed):
            logger.warning("[handoff] reply sent the user outside the chat with nothing filed — "
                           "change request filed by code")
    except PersonaError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[handoff] check failed: {type(exc).__name__}")


def check_false_action_claims(response: str,
                              tool_names: set[str] | None = None) -> list[str]:
    """
    Log a FALSE_ACTION_CLAIM quality event for each persistence claim with no write behind it.

    Returns the claims that were flagged, so callers and tests can see the decision. The
    response itself is never touched — see the note above `_PERSISTENCE_CLAIM_PATTERNS`.
    A claim a row in today's plan backs is not flagged — see the note above `_plan_rows_today`.

    Known residual: the Diarist runs fire-and-forget on a daemon thread with no trace of its
    own, so a claim that only the journal satisfies can still be flagged. That is a wrong
    line in a quality log, not a wrong word to the user, which is the trade this half accepts.
    """
    claims = find_persistence_claims(response)
    if not claims:
        return []
    names = _trace_tool_names() if tool_names is None else tool_names
    if any(_is_write_tool(n) for n in names):
        return []
    scheduling = [c for c in claims
                  if any(_re.search(p, c, _re.IGNORECASE) for p in _SCHEDULING_CLAIM_PATTERNS)]
    rows = _plan_rows_today() if scheduling else []
    if rows:
        claims = [c for c in claims if c not in scheduling or not _row_backs_claim(c, rows)]
        if not claims:
            return []
    for claim in claims:
        try:
            from tools.logger import write_quality_event
            write_quality_event("FALSE_ACTION_CLAIM", "synthesizer", claim)
        except Exception as e:
            logger.warning(f"[PIPELINE] FALSE_ACTION_CLAIM log failed: {e}")
    logger.warning(
        f"[PIPELINE] {len(claims)} action claim(s) with no write in this turn: {claims[0][:120]}"
    )
    return claims


def _goal_snapshot(persona: str | None) -> dict | None:
    """Each goal's digest at the start of a turn (tools/goal_claims.py, plan § 19). None on any
    failure, which turns the goal-claim check off for that turn — never the turn itself."""
    try:
        from tools.goal_claims import snapshot
        return snapshot(persona)
    except PersonaError:
        raise
    except Exception:  # noqa: BLE001
        return None


def _amend_goal_claims(text: str, before: dict | None, persona: str | None) -> str:
    """A sentence claiming a goal change this turn did not make is replaced; internal goal and
    task ids come out (11-25 walkthrough, Mike's ruling 4 and #7). Fails open to the text."""
    try:
        from tools.goal_claims import amend
        return amend(text, before, persona)
    except PersonaError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[goal_claims] not applied: {type(exc).__name__}")
        return text


def _amend_action_receipts(text: str) -> str:
    """[DB-1128-02] A sentence reporting a write that this turn's tool results contradict —
    "cleared" when nothing was cleared, "deferred" when no defer succeeded, "it failed" when the
    retry succeeded — is replaced (tools/action_receipts.py). Fails open to the text."""
    try:
        from tools.action_receipts import amend
        return amend(text)
    except PersonaError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[action_receipts] not applied: {type(exc).__name__}")
        return text


def _goal_after_reply(text: str, persona: str | None) -> None:
    """A delivered reply: a goal back today is stamped asked once; a goal turn's question count
    is logged. Never raises."""
    try:
        from tools.goal_claims import after_reply
        after_reply(text, persona, _trace_tool_names())
    except PersonaError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[goal_claims] after-reply failed: {type(exc).__name__}")


def _stamp_routine_revisits(kind: str | None, visible: str, filtered: str) -> None:
    """
    Spend a paused routine's one check-back question (tools/routines.py) — only when the
    reply carrying it reached the user. Called after filter_output() on both twins: a reply
    the filter suppressed differs from `visible`, and the user never saw the question.
    """
    try:
        from tools.routines import mark_revisits_raised
        mark_revisits_raised(kind, delivered=bool(visible.strip()) and filtered == visible)
    except Exception as exc:
        logger.warning(f"[routines] revisit not stamped: {exc}")


def _close_turn_bookkeeping(visible: str, user_input: str, is_proactive: bool,
                            kind: str | None) -> None:
    """
    Close the asked-state loop, and stamp the scheduled run, at the end of one turn
    ([DB-0809-02]).

    A scheduled run's questions are recorded as asked-and-unanswered, so the next job does not
    put them again; a real user turn clears whatever it answered. Both directions are keyed on
    who produced the text — the scheduler prompt is the system talking to itself, and the
    Synthesizer re-asking is not the user answering. Same distinction `82d394b` drew for the
    repeated-instruction protocol and `_expire_open_threads` draws for thread grace.

    The scheduled run is stamped HERE rather than at the top of the pipeline, and that placement
    is load-bearing: see close_scheduled_run() — a stamp taken before the run would record the
    run's own writes as new information and no run could ever read as quiet.

    Best effort throughout: bookkeeping never breaks a delivered response.
    """
    try:
        from tools.context_tracker import (
            clear_answered_questions, close_scheduled_run, extract_questions,
            record_asked_questions,
        )
        if is_proactive:
            questions = extract_questions(visible)
            if questions:
                record_asked_questions(questions, kind=kind)
        else:
            clear_answered_questions(user_input)
        if kind:
            close_scheduled_run(kind)
    except Exception as exc:
        logger.warning(f"[asked_state] not updated: {exc}")

    # [DB-0822-09] Horizon findings, on the same who-produced-the-text distinction the
    # function already turns on. `mark_engaged` is given the user's own words only: a
    # scheduler prompt that happens to mention a concert must not discharge the finding
    # about that concert, which is the [DB-0822-05] confusion one layer over. Counting the
    # delivery ATTEMPT is deliberately not done here — tools/horizon.py charges it at the
    # point the block is actually served, because a finding filed mid-turn was never in the
    # block this turn built and must not be charged for it.
    try:
        from tools.horizon import mark_engaged
        if not is_proactive:
            mark_engaged(user_input)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[horizon] turn bookkeeping not updated: {exc}")

    # Task ledger raise-once (archive/plans/task_ledger_plan_2026-10-23.md § 4.3): the Now
    # items this reply mentioned are stamped, so later scheduled turns today hold them back
    # instead of re-raising them — the rule synthesizer.md states and plant watering broke 27
    # times. Stamped on every turn that delivered a reply, user turns included: a thing the
    # user has just heard about has been raised, whoever started the exchange.
    try:
        from tools.obligations import note_raised
        note_raised(visible)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[tasks] raise stamp not recorded: {exc}")
    # The day plan's say-once items — a slipped task, "takes your own time", the redo question —
    # count as said only when this reply actually mentions them (goal-network phase 1 live data,
    # 2026-11-20: four slips marked asked at the brief and close, none of them said).
    try:
        from tools.day_plan import note_said
        note_said(visible)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[day_plan] said-stamp not recorded: {exc}")
    # "It's planned", said once (goal–task network § 10 R8) — the same rule.
    try:
        from tools.project_plan import note_said as plan_said
        plan_said(visible)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[project_plan] said-stamp not recorded: {exc}")
    # Ranking Part B phase 3 (plan § 4.11): what the back burner reads as a mention is the USER's
    # own words naming a task — never Metatron's (a trivia task raised and let pass is the
    # evidence). And the weekly conversation's items count as said only once a reply says them.
    if not is_proactive:
        try:
            from tools.obligations import note_mentioned
            note_mentioned(user_input)
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[tasks] mention stamp not recorded: {exc}")
    try:
        from tools.ranking_review import note_said as weekly_said
        weekly_said(visible)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[ranking] weekly said-stamp not recorded: {exc}")


def _bind_turn_kind(kind: str | None, persona: str | None) -> None:
    """
    Write the session kind into this thread's turn, for code that renders context without it.

    The task ledger's block is built inside load_recent_context(persona), which has no `kind`,
    and it must know two things only the kind answers: is this a scheduled turn (hold back
    what was already raised today), and is it a review that repeats things on purpose (the
    evening close, or any session `carries_weekly_review()` accepts — the review rides a
    morning brief, so the kind alone would miss it). Both twins resolve `kind` before the
    Coordinator runs, so this lands before every context load of the turn; fan-out workers
    adopt the same dict by reference (tools/turn_context.py).
    """
    try:
        turn = _turn.current()
        if turn is not None:
            turn["kind"] = kind
            turn["weekly_review"] = bool(kind and carries_weekly_review(kind, persona))
    except Exception as exc:  # noqa: BLE001 — a missing kind only means nothing is held back
        logger.warning(f"[tasks] turn kind not bound: {exc}")


def _task_hint_block(user_input: str, is_proactive: bool, history: list[dict] | None,
                     persona: str | None) -> str:
    """The task ledger's possible-completion note for the Synthesizer — user turns only.

    A scheduler directive is the system talking to itself; it reports nothing done. The
    previous assistant message is passed so a bare "yes, done" can be read against what that
    reply raised.
    """
    if is_proactive:
        return ""
    prev = None
    for msg in reversed(history or []):
        if isinstance(msg, dict) and msg.get("role") == "assistant":
            prev = msg.get("content") if isinstance(msg.get("content"), str) else None
            break
    try:
        from tools.obligations import completion_hints
        return completion_hints(user_input, prev_assistant=prev, persona=persona)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[tasks] completion hint failed: {exc}")
        return ""


def _frame_proactive(user_input: str, is_proactive: bool) -> tuple[str, str]:
    """
    Return (coordinator_prefix, synthesizer_label) for one pipeline run.

    The label is load-bearing: calling scheduler text "ORIGINAL USER MESSAGE" is the
    specific thing that made it indistinguishable from user speech.
    """
    if not is_proactive:
        return "", "ORIGINAL USER MESSAGE"
    return f"{_PROACTIVE_FRAME}\n\n", "SCHEDULER DIRECTIVE (the user has not spoken yet)"


# How much of the conversation the Coordinator is shown. [DB-0826-01], 2026-09-03.
#
# It was shown NONE of it until this line existed. Both call sites below invoked
# _run_single_agent("coordinator", ...) with no `history` at all, so every referring turn
# — "undo that merge", "approved", "cancel my previous request" — was routed by an agent
# that could not see what it referred to, against a context holding only day logs and open
# threads. That is the whole of [DB-0826-01]. Measured 2026-09-03 on gemini-3.5-flash-lite,
# Suite B-hard x3: the Coordinator named the right referent in 0 of 12 referring turns with
# neither half of the fix, 6 of 12 with history alone, and 12 of 12 with history plus
# tools/turn_referent.py — which is why both halves shipped together.
#
# Six messages, not the Synthesizer's ten. Three exchanges reaches past the competing
# referent in every recorded instance (the furthest, 2026-08-26, was two exchanges back)
# and costs roughly 300-600 input tokens per turn on the bulk tier — under a cent a day at
# any plausible volume. It goes in the user message, so the cached system prefix is
# unchanged and the Vertex 4,096-token floor is not approached from either side.
#
# COPIED, never the caller's list. Every model loop in this file appends its own turn to
# the `history` object it is handed; passing the live list would splice the Coordinator's
# raw routing package into the conversation the Synthesizer then reads.
_COORD_HISTORY_MESSAGES = 6


def _coord_history(history: list[dict] | None) -> list[dict] | None:
    return [dict(h) for h in history[-_COORD_HISTORY_MESSAGES:]] if history else None


# A provider's "stopped at the output ceiling": native google-genai says MAX_TOKENS, the
# OpenAI-compat paths say "length" (AgentRecord.reply_finish_reason).
_CUT_FINISH_REASONS = frozenset({"MAX_TOKENS", "LENGTH"})
# Tools whose second run in the same request is harmless (write_quality_event no-ops a repeat
# type per trace). Any other tool on a cut first attempt blocks the retry: re-running the
# Coordinator would repeat its write (request_build files a ticket).
_COORD_RETRY_SAFE_TOOLS = frozenset({"write_quality_event"})


def _latest_record(agent: str, since: int = 0):
    """The newest top-level trace record for `agent` pushed at or after pipeline index `since`
    — None with no trace. The Coordinator is a depth-0 agent, so it is always top-level."""
    t = _tr.get_trace()
    if t is None:
        return None
    for rec in reversed(t.pipeline[since:]):
        if rec.agent == agent:
            return rec
    return None


def _record_finish(rec) -> str:
    """Why the provider stopped `rec`'s last round ("" unknown): the native loops record it per
    turn, the compat loops on the record (_note_reply)."""
    if rec is None:
        return ""
    last = rec.turns[-1].finish_reason if rec.turns else ""
    return str(last or rec.reply_finish_reason or "")


def _run_coordinator(coord_input: str, persona: str | None, provider: str | None,
                     attachments: list[dict] | None, history: list[dict] | None) -> str:
    """The Coordinator's pass, for both pipeline twins — and the one retry when its package was
    cut off before the routing survived.

    A Coordinator round stopped at the output ceiling (MAX_TOKENS / length) with no parseable
    SPECIALISTS_TO_CALL — absent, or its JSON cut mid-list — would dispatch no one, and the turn
    would run with no specialist: no medication check, no clinical flag (A4 pipeline,
    2026-12-01). That is recorded as ROUTING_PACKAGE_CUT and the Coordinator is run ONCE more
    with a small thinking budget (_COORD_RETRY_THINKING_BUDGET). The retry's package is used
    when its list parses; otherwise the first package goes on, as before, and the event says
    so. Nor is a cut round that ran a write (see _COORD_RETRY_SAFE_TOOLS).

    A package that STOPPED normally but whose SPECIALISTS_TO_CALL is present and unparseable is
    the same loss with a different finish (2026-12-02): it is recorded as
    ROUTING_PACKAGE_MALFORMED and retried once the same way. A STOP with the line absent, `[]`
    or a null-ish value ("none") is a routing decision and is never retried.

    Every package — first and retry — is first passed through _normalise_coord_package, so a
    package written as one JSON object reaches the readers in the line form they parse; the
    trace record keeps the raw text (annotations["coordinator_package"] says it was rewritten).

    The outcome is put on the trace as annotations["coordinator_cut"] (only when it happened,
    so ordinary traces carry no new key). Never raises beyond what the first call raises."""
    t = _tr.get_trace()
    since = len(t.pipeline) if t is not None else 0
    out = _coord_package(_run_single_agent("coordinator", coord_input, persona=persona,
                                           provider=provider, attachments=attachments,
                                           history=_coord_history(history)), t)
    first = _latest_record("coordinator", since)
    finish = _record_finish(first)
    cut = finish.upper() in _CUT_FINISH_REASONS
    if _specialists_parsed(out) is not None or not (cut or _specialists_line_lost(out)):
        return out

    event_type = "ROUTING_PACKAGE_CUT" if cut else "ROUTING_PACKAGE_MALFORMED"
    lost = "absent" if "SPECIALISTS_TO_CALL" not in (out or "") else "cut off or malformed"
    wrote = sorted({tc.name for turn in (first.turns if first else []) for tc in turn.tool_calls
                    if tc.name not in _COORD_RETRY_SAFE_TOOLS})
    note = {"first_finish": finish, "specialists": lost, "retried": False}
    if first is None:
        # No record of the first attempt: what it ran cannot be read, so the write guard above
        # would be void — a retry could repeat a write (12-02 review A5).
        outcome = ("not retried — the first attempt left no trace record, so whether it ran a "
                   "write cannot be checked")
    elif wrote:
        outcome = f"not retried — the first attempt ran {', '.join(wrote)}"
    else:
        note["retried"] = True
        try:
            since = len(t.pipeline) if t is not None else 0
            retry = _coord_package(_run_single_agent(
                "coordinator", coord_input, persona=persona, provider=provider,
                attachments=attachments, history=_coord_history(history),
                thinking_budget=_COORD_RETRY_THINKING_BUDGET,
                max_output_tokens=_COORD_RETRY_OUTPUT_TOKENS), t)
            note["retry_finish"] = _record_finish(_latest_record("coordinator", since))
            parsed = _specialists_parsed(retry)
            note["retry_parsed"] = parsed is not None
            if parsed is not None:
                out = retry
                outcome = (f"the retry routed to {len(parsed)} specialist(s) "
                           f"(finish {note['retry_finish'] or 'unknown'})")
            else:
                outcome = ("the retry had no parseable list either "
                           f"(finish {note['retry_finish'] or 'unknown'}) — the turn ran "
                           "with no specialist")
        except PersonaError:
            raise
        except Exception as exc:  # noqa: BLE001 — the first package still goes on
            note["retry_error"] = type(exc).__name__
            outcome = f"the retry failed ({type(exc).__name__}) — the turn ran with no specialist"
    how = f"cut at {finish}" if cut else f"finished {finish or 'unknown'}"
    note["event"] = event_type
    _trace(f"[PIPELINE] coordinator {how}, SPECIALISTS_TO_CALL {lost}: {outcome}")
    logger.warning(f"[coordinator] package {how}, SPECIALISTS_TO_CALL {lost}: {outcome}")
    try:
        if t is not None:
            t.annotations["coordinator_cut"] = note
        from tools.logger import write_quality_event
        where = (f"stopped at the output ceiling ({finish})" if cut
                 else f"finished normally ({finish or 'unknown'}) but")
        write_quality_event(
            event_type=event_type, source_agent="coordinator",
            detail=(f"the Coordinator's package {where} with SPECIALISTS_TO_CALL {lost}; "
                    f"{outcome}."),
            session_id=datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))
    except Exception as exc:  # noqa: BLE001 — instrumentation never costs a turn
        logger.warning(f"[coordinator] {event_type} not recorded: {exc}")
    return out


def _coord_package(raw: str, t=None) -> str:
    """The Coordinator's reply in the line form its readers parse (_normalise_coord_package).
    Notes a rewrite on the trace; the trace record keeps `raw`. Never raises."""
    try:
        out, rewritten = _normalise_coord_package(raw)
    except Exception as exc:  # noqa: BLE001 — a reader-side fix never costs the turn
        logger.warning(f"[coordinator] package not normalised: {type(exc).__name__}: {exc}")
        return raw
    if rewritten:
        _trace("[PIPELINE] coordinator package was one JSON object — rewritten to the line form")
        logger.info("[coordinator] package written as one JSON object; normalised")
        if t is not None:
            t.annotations["coordinator_package"] = "json_object_normalised"
    return out


def _specialists_line_lost(out: str) -> bool:
    """True when SPECIALISTS_TO_CALL is written as a label but its list cannot be read — the
    routing was lost, not decided (_specialists_field). Absent, `[]` and a null-ish value
    ("none", "- none" on the next line, "none needed — casual greeting") are decisions: False.
    Only a label at the start of a line counts; a mention inside RESOLVED_INTENT does not."""
    return _specialists_field(out)[0] == "lost"


def run_pipeline_session(user_input: str,
                         persona: str | None = None,
                         provider: str | None = None,
                         history: list[dict] | None = None,
                         received_at: datetime | None = None,
                         is_proactive: bool = False,
                         attachments: list[dict] | None = None,
                         nudge: bool = False) -> str:
    """
    Run the two-pass Coordinator → Synthesizer pipeline.

    Pass 1 (Coordinator): receives pre-loaded context, resolves intent, returns
    SPECIALISTS_TO_CALL directives in a single response (no tool calls needed).
    Python dispatches specialists in parallel from the Coordinator's output.

    Pass 2 (Synthesizer): receives original message + Coordinator routing package
    + specialist outputs, integrates, responds to user.

    received_at: actual message-arrival timestamp (UTC-aware), captured at the
    WebSocket boundary in core/server.py. More precise than the ambient system
    clock, which reflects "now" at the time each agent runs — several seconds
    to tens of seconds after the message actually arrived, once pipeline
    latency (routing + specialist dispatch + synthesis) is accounted for.
    """
    _guard_msg = _spend_gate()
    if _guard_msg:
        return _guard_msg

    _tr.start_request_trace(user_input, persona)
    _tr.note_received(received_at)      # the Book (1.6): queue wait, as the `receive` step
    # [DB-0827-01] What kind of turn this is, for the decline guard in tools/confirm.py:
    # a refused action may come back on a new trigger and never from carried context, and
    # inside the tool the two are indistinguishable without this. Cleared in the `finally`
    # below — a session runs on a pooled thread, and a turn left bound would let the NEXT
    # session inherit "the user spoke" from this one.
    _turn.adopt({"user_turn": has_real_user_turn(user_input, is_proactive, attachments),
                 "started_at": time.time(),
                 "spoken": _turn.spoken_stamps(user_input)})
    try:
        # The Book (1.6): code steps timed under design § 9's names — one lap per boundary,
        # mirrored in the streaming twin. The mapping is written down in core/trace.py § STEPS.
        _tr.lap("assemble", "context")
        # Tokens outstanding BEFORE this turn. Anything new by the end of it was raised
        # by this turn's tool calls, which is how enforce_pending_receipt() knows what
        # the reply must not claim to have finished. Compared by token rather than by
        # timestamp so a pending request left over from an earlier turn is not
        # re-announced on every subsequent reply.
        _pending_before = _pending_tokens(persona)
        _goals_before = _goal_snapshot(persona)     # goal claims are checked against this (§ 19)
        receipt_line = ""
        if received_at is not None:
            from tools.ambient import format_receipt_time
            receipt_line = f"[This message received at: {format_receipt_time(received_at)}]\n\n"

        proactive_prefix, synth_label = _frame_proactive(user_input, is_proactive)
        # [DB-0809-02] Which scheduled job this is, and what it may say — see
        # _scheduled_focus_block(). Empty on every user-typed turn. Computed here, before the
        # Coordinator runs, so both twins stamp the run at the same point.
        # A day-plan nudge binds no scheduled-run kind (review R1-2): stamping the one shared
        # "last scheduled run" slot would make the next brief or close read "nothing new".
        kind = None if nudge else session_kind(user_input, persona)
        _bind_turn_kind(kind, persona)
        _tr.set_job("day_plan_nudge" if nudge else kind)   # the Book: a scheduled turn's job
        focus_block = "" if nudge else _scheduled_focus_block(kind)

        # Pre-load Pattern Miner insights (the one context source not in the system prompt).
        coord_context = _load_coordinator_context(persona)
        # Kept identical to the streaming twin below — a feature wired into only one
        # of the two is live in tests and dead in production, or the reverse.
        attach_note = attachments_mod.describe_for_prompt(attachments or [])
        name_note = _name_note(user_input, persona, is_proactive)
        coord_input = (
            f"{proactive_prefix}{receipt_line}{user_input}{attach_note}{name_note}\n\n---\n\n[Pre-loaded context]\n{coord_context}"
            if coord_context else f"{proactive_prefix}{receipt_line}{user_input}{attach_note}{name_note}"
        )

        # Capture fidelity: the extractor reads the user's words beside the Coordinator, so the
        # Synthesizer's one pass can be shown what this turn said and nothing kept — no added
        # latency. User turns only; off unless config/modules/capture.yaml enables it.
        # archive/plans/capture_fidelity_plan_2026-11-18.md § 4.1. Kept identical to the twin.
        from tools import capture as _capture
        _capture_trace = _tr.get_trace()
        capture_job = (_capture.start(persona, user_input, history, "synthesizer", _capture_trace)
                       if not nudge and has_real_user_turn(user_input, is_proactive, attachments)
                       else None)

        # Pass 1: Coordinator — single-pass routing directive assembly. Skipped on a day-plan
        # nudge (F9 (a)), which has nothing to route.
        # 4-2: Logistics' calendar read starts now, beside the Coordinator — read-only, held on
        # the request, used for Logistics' PREFETCHED block or dropped. Mirrors the twin.
        _cal_future = None if nudge else _speculative_calendar(persona)
        _trace("[PIPELINE] coordinator  starting")
        _tr.lap("assemble", "coordinator")
        coord_output = _NUDGE_PACKAGE if nudge else _run_coordinator(
            coord_input, persona, provider, attachments, history)
        _trace(f"[PIPELINE] coordinator  done  ({len(coord_output)} chars)")
        _tr.lap("assemble", "resolve")
        # Gated behind AI_TRACE (the existing debug flag) rather than always-on:
        # this fires on every scheduled job, so unconditionally it floods
        # journalctl with routing internals and buries real errors.
        if os.environ.get("AI_TRACE"):
            print(f"\n--- COORD PACKAGE ---\n{coord_output}\n--- END COORD PACKAGE ---\n",
                  file=sys.stderr)

        # Handle any USER_CORRECTION flag in Coordinator output
        _handle_user_correction(coord_output, persona,
                                user_turn=has_real_user_turn(user_input, is_proactive, attachments))
        _handle_misheard(coord_output, persona, is_proactive, user_input)
        _handle_schedule_impact(coord_output, persona, is_proactive)
        # M7 (shadow): the Coordinator's CLARIFICATION_NEEDED, parsed once. Holds nothing
        # unless _CLARIFY_HOLD_LIVE. Mirrors the streaming twin.
        clarify = _clarify_begin(coord_output, nudge)

        # Fetch the standing knowledge the Coordinator selected, before dispatch — the
        # specialists that read those subjects get them appended to their directives.
        knowledge = {} if nudge else _resolve_knowledge(
        coord_output, persona=persona, query="" if is_proactive else user_input)
        # The user's logs this turn — started, on their way, read. Mirrors the streaming twin.
        data_turn = None if nudge else _resolve_data_objects(
            coord_output, persona=persona,
            user_turn=has_real_user_turn(user_input, is_proactive, attachments),
            hold_writes=bool(clarify) and _CLARIFY_HOLD_LIVE)
        # The user's places (phase 3) — saved by code, and the ones that fit this turn chosen
        # in code, before dispatch so Logistics sees them. Mirrors the streaming twin.
        places_turn = None if nudge else _resolve_places(
            coord_output, persona=persona, user_text="" if is_proactive else user_input,
            user_turn=has_real_user_turn(user_input, is_proactive, attachments),
            hold_writes=bool(clarify) and _CLARIFY_HOLD_LIVE)
        if data_turn is not None and places_turn is not None:
            data_turn["places"] = places_turn
        if not nudge:
            _clarify_shadow_record(coord_output, data_turn,
                                   has_real_user_turn(user_input, is_proactive, attachments))

        # Dispatch specialists from Python based on Coordinator's SPECIALISTS_TO_CALL.
        # Physical Health's code check is collected on the turn, not in its text — see
        # _open_medication_slot. Mirrors the streaming twin.
        _tr.lap("assemble", "specialists")
        _open_medication_slot()
        _trace("[PIPELINE] dispatching specialists")
        specialist_outputs = {} if nudge else _dispatch_from_coordinator(
            coord_output, persona=persona, provider=provider, knowledge=knowledge,
            user_turn=has_real_user_turn(user_input, is_proactive, attachments),
            data_turn=data_turn, user_text=user_input, session=kind, clarify=clarify,
            calendar_future=_cal_future,
        )
        _tr.lap("apply", "specialist_outputs")
        specialist_outputs = _file_wisdom_proposals(specialist_outputs, persona=persona)
        specialist_outputs = _file_horizon_items(specialist_outputs, persona=persona)
        specialist_outputs = _drop_unprompted_clinical_flags(
            specialist_outputs, has_real_user_turn(user_input, is_proactive, attachments))
        # Code's checks over the outputs (Stage 3): doses Physical Health heard were recorded
        # at its return (H1); the medication check is its own bundle line; clinical companions
        # are completed; a suicide disclosure arms the crisis line. Mirrors the streaming twin.
        _tr.lap("screen", "after_specialists")
        specialist_outputs, dose_note, med_line, crisis, counted_line = _after_specialists(
            specialist_outputs, persona, user_input,
            has_real_user_turn(user_input, is_proactive, attachments))
        crisis_text = _crisis_bundle_line(crisis, persona)
        _tr.lap("assemble", "synth_input")

        # Stage 5 #19: the sign-off veto reads the outputs as they stood BEFORE the requests are
        # lifted out of them; only the Synthesizer's copy is lifted. Mirrors the streaming twin.
        veto_spec = _spec_bundle(specialist_outputs)
        specialist_outputs, requests = _lift_requests(specialist_outputs, persona, nudge)
        # Bundle specialist outputs for Synthesizer (exclude async fire-and-forget)
        spec_text = _spec_bundle(specialist_outputs)

        # Read-only, and built before the sign-off decision: a completion note means the
        # user's words may close a task, which only the Synthesizer records.
        task_hint = _task_hint_block(user_input, is_proactive, history, persona)
        # After the specialists, so their writes this turn are already in the trace.
        capture_turn = _capture.note_for_synthesizer(persona, capture_job, _capture_trace,
                                                  _data_object_ids(data_turn))
        # Stage 4 M1: details newly saved this turn, read back by the reply. Mirrors the twin.
        readback_text = _readback_block(has_real_user_turn(user_input, is_proactive, attachments))

        # User signed off ("over and out") with nothing asked or reported, and nothing
        # pressing came back from the specialists: rest without the Synthesizer pass.
        # Code's medication line is read by the veto too, so a code-raised flag vetoes the skip.
        veto_text = f"{veto_spec}\n\n{med_line}" if med_line else veto_spec
        if _signoff_skip(veto_text, user_input, is_proactive, task_hint, history):
            _close_medication_slot()
            if history is not None:
                history.append({"role": "user", "content": user_input})
                history.append({"role": "assistant", "content": _SIGNOFF_ACK})
                del history[:-10]
            _capture.defer(capture_turn)     # no writer ran: shown on the next user turn
            _tr.lap("release", "signoff")
            _tr.finish_request_trace(_SIGNOFF_ACK)
            return _SIGNOFF_ACK
        signoff_note = _signoff_note(veto_text, user_input, is_proactive)
        # Stage 5 #19: the requests block; the held question is spent only once the
        # Synthesizer has answered (below). Mirrors the streaming twin.
        requests_text = _requests_text(requests, signoff_note)

        # Pass 2: Synthesizer — integration and user-facing response.
        # The ACTIONS block goes last, closest to the response, and is always
        # present: see _action_block().
        know_text = _knowledge_block(knowledge)
        # After the sign-off veto, so a "didn't save" note is never spent on a turn the
        # Synthesizer does not run. Mirrors the streaming twin.
        # A noticed log's card is raised HERE, after the sign-off veto and before the
        # Synthesizer, so the reply that asks the question is the one the card belongs to.
        log_offer = None if nudge else _take_log_offer(
            persona, has_real_user_turn(user_input, is_proactive, attachments))
        objects_text = _data_object_block(
            data_turn, [] if nudge else _unsaved_log_notes(
                persona, has_real_user_turn(user_input, is_proactive, attachments)), log_offer,
            changes=[] if nudge else _change_notes(
                persona, has_real_user_turn(user_input, is_proactive, attachments)))
        # After the noticed log's card, so a place card never stacks on it. Mirrors the twin.
        places_text = "" if nudge else _places_block(
            places_turn, persona, has_real_user_turn(user_input, is_proactive, attachments))
        # [DB-0822-09] Built HERE, after the sign-off veto above: a finding must not be
        # charged an offer on a turn where the Synthesizer never runs.
        # Mirrors the streaming twin: after the specialists, so this turn's writes are in it.
        plan_text = _day_plan_block(persona, kind, is_proactive, nudge=nudge)
        # Never on a day-plan nudge: a finding served there is charged an offer for a reply that
        # is told to be about one thing (goal-network phase 1 live data, 2026-11-21).
        horizon_text = "" if nudge else _horizon_block(persona, session=kind,
                                                       uncapped=not plan_text,
                                                       user_turn=not is_proactive)
        # #6 (4e): the Pattern Miner headline, once. Never on a day-plan nudge. Mirrors the twin.
        pm_headline = "" if nudge else _pattern_headline(persona)
        synthesizer_input = (
            f"{proactive_prefix}{receipt_line}{synth_label}:\n{user_input}{attach_note}\n\n"
            + (f"{requests_text}\n\n" if requests_text else "")
            + f"COORDINATOR ROUTING PACKAGE:\n{coord_output}"
            + (f"\n\n{know_text}" if know_text else "")
            + (f"\n\n{objects_text}" if objects_text else "")
            + (f"\n\n{places_text}" if places_text else "")
            + (f"\n\nSPECIALIST OUTPUTS:\n{spec_text}" if spec_text else "")
            + (f"\n\n{horizon_text}" if horizon_text else "")
            + (f"\n\n{plan_text}" if plan_text else "")
            + (f"\n\n{task_hint}" if task_hint else "")
            + (f"\n\n{dose_note}" if dose_note else "")
            + (f"\n\n{med_line}" if med_line else "")
            + (f"\n\n{counted_line}" if counted_line else "")
            + (f"\n\n{pm_headline}" if pm_headline else "")
            + (f"\n\n{crisis_text}" if crisis_text else "")
            + (f"\n\n{capture_turn.note}" if capture_turn and capture_turn.note else "")
            + (f"\n\n{readback_text}" if readback_text else "")
            + (f"\n\n{signoff_note}" if signoff_note else "")
            + (f"\n\n{focus_block}" if focus_block else "")
            + f"\n\n{_action_block(data_turn)}"
        )
        # M7: "" in shadow, so the Synthesizer's input is byte-identical. Mirrors the twin.
        synthesizer_input += _clarify_note(clarify)
        # Closed once the input is built: a consult the Synthesizer makes from here appends its
        # own check to its tool result. Mirrors the streaming twin.
        _close_medication_slot()
        _trace("[PIPELINE] synthesizer  starting")
        _tr.lap("reply", "synthesizer")
        recent_history = list(history[-10:]) if history else None
        # Files go to the Synthesizer as well as the Coordinator — see the streaming
        # twin for why a routing package is not a substitute for the picture.
        synth_result = _run_single_agent(
            "synthesizer", synthesizer_input, persona=persona, provider=provider,
            history=recent_history, attachments=attachments,
        )
        _trace(f"[PIPELINE] synthesizer  done  ({len(synth_result)} chars)")
        _tr.lap("apply", "after_reply")
        _commit_requests(requests, persona, signoff_note)
        _clarify_shadow_finish()
        # Strip the internal [CONTEXT] block before the response leaves the
        # pipeline. Without this it reaches push notifications, the scheduler's
        # terminal output and the non-streaming /session endpoint verbatim, and
        # the context tracker is never updated for proactive sessions.
        visible, _ctx = split_context_block(synth_result)
        # [DB-0815-11] Detection only, before anything else touches the text and while the
        # trace is still open — nothing here changes what the user sees.
        check_false_action_claims(visible)
        _note_place_raises(places_turn, persona, visible)   # phase 3. Mirrors the twin.
        _check_filler(visible)      # Stage 5 M19 — detection only. Mirrors the streaming twin.
        _capture.after_synthesizer(capture_turn, _capture_trace)
        # Only a real user turn keeps a thread alive. On a proactive session
        # `user_input` is the scheduler's own prompt, and passing that would
        # let the system grant its own threads a reprieve — the same mistake
        # `82d394b` fixed in the repeated-instruction protocol.
        _filed = persist_context_block(_ctx, user_text=None if is_proactive else user_input)
        # Off-chat handoff: a reply that says the change happens outside the conversation must
        # leave a backlog item. Mirrors the streaming twin.
        _check_offchat_handoff(visible, None if is_proactive else user_input, _filed)
        # [DB-0809-02] Record what this scheduled run asked, or clear what this user turn
        # answered. Mirrors the streaming twin exactly.
        _close_turn_bookkeeping(visible, user_input, is_proactive, kind)
        # Same `is_proactive` gate, and for the same reason: only a real user turn
        # can exempt a term it named. A scheduler prompt is the system's own text,
        # so letting it grant exemptions would let the system unlock its own filter.
        _tr.lap("check", "reply_checks")
        filtered = filter_output(visible, "synthesizer",
                                 user_text=None if is_proactive else user_input)
        _was_suppressed = filtered != visible
        _stamp_routine_revisits(kind, visible, filtered)
        # M9: on a turn that raised SUICIDAL_IDEATION, a reply the confidentiality filter
        # suppressed is replaced by the configured crisis line alone, never the fallback — it
        # is fixed config text and cannot leak. Mirrors the streaming twin.
        if _was_suppressed and crisis:
            filtered = _ensure_crisis("", crisis, persona)
        # After the confidentiality filter, not before: a suppressed reply has already
        # lost its text, and the pending line still needs to reach the user.
        _model_text = filtered
        filtered = enforce_pending_receipt(
            filtered, _pending_raised_since(_pending_before, persona))
        if not _was_suppressed:
            filtered = _amend_goal_claims(filtered, _goals_before, persona)
            filtered = _amend_action_receipts(filtered)
            filtered = _offer_receipt(filtered, persona, _pending_before, _model_text)
            # M9: the configured line appended only when the reply lacks its number.
            filtered = _ensure_crisis(filtered, crisis, persona)
        if not _was_suppressed:
            _goal_after_reply(filtered, persona)
        _tr.lap("release", "deliver")
        if history is not None:
            history.append({"role": "user",
                            "content": user_input + _history_attachment_note(attachments)})
            history.append({"role": "assistant", "content": filtered})
            del history[:-10]
    except Exception as _exc:
        # The Book (1.6): a turn that raised is traced — error class, step, raise site —
        # where it was only unbound before (survey fact 4). Unbinds; never raises.
        _tr.fail_request_trace(_exc)
        raise
    finally:
        _turn.adopt(None)
    _tr.finish_request_trace(filtered)
    # [DB-0810-15] Translation is the last thing that happens, after the trace and after
    # `history` above have both taken the English text. That is deliberate: the model's own
    # context and the debugging record stay in one language, and only the string handed to the
    # user changes. Running this earlier would feed translated text back as conversation
    # history and drift the Synthesizer's working language turn by turn.
    return _translate_for_user(filtered, persona)


def _translate_for_user(text: str, persona: str | None) -> str:
    """
    Render `text` in the persona's response language, if one is set. See core/translate.py.

    A no-op for every persona without `output_language` — which is all of them by default, so
    this cannot change existing behaviour. Never raises: `translate()` fails open.
    """
    from core.translate import response_language, translate

    lang = response_language(persona)
    if lang is None:
        return text
    code, name = lang
    return translate(text, code, name)


def run_pipeline_session_stream(
    user_input: str,
    persona: str | None = None,
    provider: str | None = None,
    history: list[dict] | None = None,
    is_proactive: bool = False,
    received_at: datetime | None = None,
    attachments: list[dict] | None = None,
    source: str = "ui",
    nudge: bool = False,
) -> Iterator[str]:
    """
    Streaming variant of run_pipeline_session().

    Thin wrapper that binds the persona for the whole generator. The binding is
    thread-local and is entered on the thread that iterates the generator — which
    is the executor thread in core/server.py, not the event loop — so concurrent
    requests for different personas cannot observe each other's identity.

    [DB-0827-01] The turn is bound here for the same reason and on the same thread: it is
    what tells the decline guard in tools/confirm.py whether a proposal came from the user
    or from the model re-reading carried context. A generator's `with` unbinds on exhaustion
    or on close, so an abandoned stream does not leave the turn behind.
    """
    with persona_scope(resolve_persona(persona)) as bound, _turn.turn_scope(
        user_turn=has_real_user_turn(user_input, is_proactive, attachments),
        spoken=_turn.spoken_stamps(user_input),
    ) as turn:
        # Counted from when the message arrived, not from here: the queue ahead of the pipeline
        # is part of what the user waits through.
        _waited = 0.0
        if received_at is not None:
            try:
                _waited = max(0.0, time.time() - received_at.timestamp())
            except (TypeError, ValueError, OverflowError):
                _waited = 0.0
        turn[_TURN_SOFT_DEADLINE_KEY] = time.monotonic() - _waited + (
            _SCHEDULED_SOFT_DEADLINE_S if is_proactive else _USER_SOFT_DEADLINE_S)
        # The task ledger's close gate (archive/plans/reply_latency_plan_2026-10-24.md § 12):
        # a model may mark a task done only when the user's own words name it. Opt-in here, so
        # nothing outside a pipeline turn is gated by accident. A scheduled turn carries no
        # user words, so a close attempted on one is refused.
        turn["close_gate"] = True
        turn["user_text"] = "" if is_proactive else (user_input or "")
        _prev = None
        for _m in reversed(history or []):
            if isinstance(_m, dict) and _m.get("role") == "assistant":
                _prev = _m.get("content") if isinstance(_m.get("content"), str) else None
                break
        turn["prev_assistant"] = _prev or ""
        try:
            yield from _run_pipeline_session_stream_inner(
                user_input, persona=bound, provider=provider, history=history,
                is_proactive=is_proactive, received_at=received_at,
                attachments=attachments, source=source, nudge=nudge,
            )
        except Exception as _exc:
            # Mirrors the non-streaming twin's reset (2026-11-05 review, finding 16). The inner
            # body binds a trace on this pooled thread and only finish_request_trace() unbinds
            # it, so a turn that raised — both Coordinator legs failing — left it bound, and the
            # next run_session() here read it as its caller's: no _spend_gate(), never traced.
            # Here rather than in the inner body, its only caller, so that body is not re-indented.
            # The Book (1.6): written as a failed turn, then unbound (survey fact 4).
            _tr.fail_request_trace(_exc)
            raise
        except GeneratorExit:
            # The consumer stopped reading before the end (a dropped producer, a terminal
            # marker the server breaks on). The turn's trace is written as "closed" rather
            # than left bound and lost. A finished stream has already unbound it: a no-op.
            _tr.fail_request_trace(None, outcome="closed")
            raise


def _run_pipeline_session_stream_inner(
    user_input: str,
    persona: str | None = None,
    provider: str | None = None,
    history: list[dict] | None = None,
    is_proactive: bool = False,
    received_at: datetime | None = None,
    attachments: list[dict] | None = None,
    source: str = "ui",
    nudge: bool = False,
) -> Iterator[str]:
    """
    Pass 1 (Coordinator): runs blocking, identical to run_pipeline_session().
    Pass 2 (Synthesizer): streams output as text chunks, yielding each in real-time.

    Yields text chunks during generation, then exactly one control token:
      "[DONE]"    — generation complete, filter passed
      "[RETRACT]" — filter caught a confidential term; client should discard received text

    Persona is already bound by the caller — do not set it here.

    received_at: see run_pipeline_session() docstring — actual message-arrival
    timestamp, more precise than the ambient system clock once pipeline latency
    (routing + specialist dispatch + synthesis, often tens of seconds) elapses.
    """
    _guard_msg = _spend_gate()
    if _guard_msg:
        yield _guard_msg
        yield "[DONE]"
        return

    _tr.start_request_trace(user_input, persona, is_proactive=is_proactive, source=source)
    _tr.note_received(received_at)      # the Book (1.6) — mirrors the non-streaming twin
    _tr.lap("assemble", "context")

    # See the non-streaming path: the token set before the turn is what makes a
    # confirmation raised BY this turn distinguishable from one already outstanding.
    _pending_before = _pending_tokens(persona)
    _goals_before = _goal_snapshot(persona)     # goal claims are checked against this (§ 19)
    receipt_line = ""
    if received_at is not None:
        from tools.ambient import format_receipt_time
        receipt_line = f"[This message received at: {format_receipt_time(received_at)}]\n\n"

    # Pass 1: Coordinator — single-pass routing directive assembly (blocking)
    _trace("[PIPELINE] coordinator  starting")
    coord_context = _load_coordinator_context(persona)
    proactive_prefix, synth_label = _frame_proactive(user_input, is_proactive)
    # [DB-0809-02] Mirrors the non-streaming twin: which scheduled job this is, and the
    # focus directive computed for it. Keyed on the user's own turn — see the note at the
    # load_config() call below for why the Synthesizer package cannot be used for this.
    # A day-plan nudge binds no scheduled-run kind — see the non-streaming twin (review R1-2).
    kind = None if nudge else session_kind(user_input, persona)
    _bind_turn_kind(kind, persona)
    _tr.set_job("day_plan_nudge" if nudge else kind)   # the Book — mirrors the twin
    focus_block = "" if nudge else _scheduled_focus_block(kind)
    # Names the files and states that their contents are data, never instructions —
    # the <untrusted_content> boundary applied to bytes, which cannot carry tags.
    attach_note = attachments_mod.describe_for_prompt(attachments or [])
    name_note = _name_note(user_input, persona, is_proactive)
    coord_input = (
        f"{proactive_prefix}{receipt_line}{user_input}{attach_note}{name_note}\n\n---\n\n[Pre-loaded context]\n{coord_context}"
        if coord_context else f"{proactive_prefix}{receipt_line}{user_input}{attach_note}{name_note}"
    )
    # Capture fidelity — mirrors the non-streaming twin exactly (plan § 4.1).
    from tools import capture as _capture
    _capture_trace = _tr.get_trace()
    capture_job = (_capture.start(persona, user_input, history, "synthesizer", _capture_trace)
                   if not nudge and has_real_user_turn(user_input, is_proactive, attachments)
                   else None)
    # 4-2: Logistics' calendar read beside the Coordinator — mirrors the non-streaming twin.
    _cal_future = None if nudge else _speculative_calendar(persona)
    # Skipped on a day-plan nudge (F9 (a)) — mirrors the non-streaming twin.
    _tr.lap("assemble", "coordinator")
    coord_output = _NUDGE_PACKAGE if nudge else _run_coordinator(
        coord_input, persona, provider, attachments, history)
    _trace(f"[PIPELINE] coordinator  done  ({len(coord_output)} chars) → dispatching specialists")
    _tr.lap("assemble", "resolve")
    _handle_user_correction(coord_output, persona,
                            user_turn=has_real_user_turn(user_input, is_proactive, attachments))
    _handle_misheard(coord_output, persona, is_proactive, user_input)
    _handle_schedule_impact(coord_output, persona, is_proactive)
    # M7 (shadow) — mirrors the non-streaming twin exactly.
    clarify = _clarify_begin(coord_output, nudge)
    # Knowledge fetch mirrors run_pipeline_session() exactly. THIS IS THE PATH THAT MATTERS:
    # the server streams, so a feature wired only into the non-streaming function is live in
    # tests and dead in production. Any change to the knowledge wiring changes both.
    knowledge = {} if nudge else _resolve_knowledge(
        coord_output, persona=persona, query="" if is_proactive else user_input)
    # The user's logs this turn — mirrors the non-streaming twin exactly.
    data_turn = None if nudge else _resolve_data_objects(
        coord_output, persona=persona,
        user_turn=has_real_user_turn(user_input, is_proactive, attachments),
        hold_writes=bool(clarify) and _CLARIFY_HOLD_LIVE)
    # The user's places — mirrors the non-streaming twin exactly.
    places_turn = None if nudge else _resolve_places(
        coord_output, persona=persona, user_text="" if is_proactive else user_input,
        user_turn=has_real_user_turn(user_input, is_proactive, attachments),
        hold_writes=bool(clarify) and _CLARIFY_HOLD_LIVE)
    if data_turn is not None and places_turn is not None:
        data_turn["places"] = places_turn
    if not nudge:
        _clarify_shadow_record(coord_output, data_turn,
                               has_real_user_turn(user_input, is_proactive, attachments))
    # Physical Health's code check is collected on the turn — mirrors the non-streaming twin.
    _tr.lap("assemble", "specialists")
    _open_medication_slot()
    specialist_outputs = {} if nudge else _dispatch_from_coordinator(
        coord_output, persona=persona, provider=provider, knowledge=knowledge,
        user_turn=has_real_user_turn(user_input, is_proactive, attachments),
        data_turn=data_turn, user_text=user_input, session=kind, clarify=clarify,
        calendar_future=_cal_future,
    )
    _tr.lap("apply", "specialist_outputs")
    specialist_outputs = _file_wisdom_proposals(specialist_outputs, persona=persona)
    specialist_outputs = _file_horizon_items(specialist_outputs, persona=persona)
    specialist_outputs = _drop_unprompted_clinical_flags(
        specialist_outputs, has_real_user_turn(user_input, is_proactive, attachments))
    # Code's checks over the outputs (Stage 3) — see _after_specialists. Mirrors the twin.
    _tr.lap("screen", "after_specialists")
    specialist_outputs, dose_note, med_line, crisis, counted_line = _after_specialists(
        specialist_outputs, persona, user_input,
        has_real_user_turn(user_input, is_proactive, attachments))
    crisis_text = _crisis_bundle_line(crisis, persona)
    _tr.lap("assemble", "synth_input")
    # Stage 5 #19: the veto reads the outputs before the lift — mirrors the non-streaming twin.
    veto_spec = _spec_bundle(specialist_outputs)
    specialist_outputs, requests = _lift_requests(specialist_outputs, persona, nudge)
    spec_text = _spec_bundle(specialist_outputs)
    # Kept identical to the non-streaming twin — see _task_hint_block(). Built before the
    # sign-off decision, which reads it.
    task_hint = _task_hint_block(user_input, is_proactive, history, persona)
    capture_turn = _capture.note_for_synthesizer(persona, capture_job, _capture_trace,
                                              _data_object_ids(data_turn))
    # Stage 4 M1: details newly saved this turn, read back by the reply. Mirrors the twin.
    readback_text = _readback_block(has_real_user_turn(user_input, is_proactive, attachments))
    # Sign-off skip — mirrors the non-streaming branch above; same veto, same ack.
    # The code medication line is read by the veto too — mirrors the non-streaming twin.
    veto_text = f"{veto_spec}\n\n{med_line}" if med_line else veto_spec
    if _signoff_skip(veto_text, user_input, is_proactive, task_hint, history):
        _close_medication_slot()
        if history is not None:
            history.append({"role": "user", "content": user_input})
            history.append({"role": "assistant", "content": _SIGNOFF_ACK})
            del history[:-10]
        _capture.defer(capture_turn)
        _tr.lap("release", "signoff")
        yield _SIGNOFF_ACK
        yield "[DONE]"
        _tr.finish_request_trace(_SIGNOFF_ACK)
        return
    signoff_note = _signoff_note(veto_text, user_input, is_proactive)
    # The requests block — spent only after the stream completes. Mirrors the twin.
    requests_text = _requests_text(requests, signoff_note)

    _trace("[PIPELINE] synthesizer  streaming")

    # Build Synthesizer input — ACTIONS block last and unconditional, as above.
    know_text = _knowledge_block(knowledge)
    # After the sign-off veto — mirrors the non-streaming twin.
    # A noticed log's card — mirrors the non-streaming twin.
    log_offer = None if nudge else _take_log_offer(
        persona, has_real_user_turn(user_input, is_proactive, attachments))
    objects_text = _data_object_block(
        data_turn, [] if nudge else _unsaved_log_notes(
            persona, has_real_user_turn(user_input, is_proactive, attachments)), log_offer,
        changes=[] if nudge else _change_notes(
            persona, has_real_user_turn(user_input, is_proactive, attachments)))
    # The user's places — mirrors the non-streaming twin.
    places_text = "" if nudge else _places_block(
        places_turn, persona, has_real_user_turn(user_input, is_proactive, attachments))
    # The day plan — after the specialists, so this turn's calendar writes are repaired in the
    # same reply (Q10). Kept identical to the non-streaming twin.
    plan_text = _day_plan_block(persona, kind, is_proactive, nudge=nudge)
    # [DB-0822-09] After the sign-off veto, as in the non-streaming twin above — and after the
    # plan block, which carries new findings under M2 unless it came back empty. Never on a
    # day-plan nudge (see the non-streaming twin).
    horizon_text = "" if nudge else _horizon_block(persona, session=kind,
                                                   uncapped=not plan_text,
                                                   user_turn=not is_proactive)
    # #6 (4e): the Pattern Miner headline, once — mirrors the non-streaming twin.
    pm_headline = "" if nudge else _pattern_headline(persona)
    synthesizer_input = (
        f"{proactive_prefix}{receipt_line}{synth_label}:\n{user_input}{attach_note}\n\n"
        + (f"{requests_text}\n\n" if requests_text else "")
        + f"COORDINATOR ROUTING PACKAGE:\n{coord_output}"
        + (f"\n\n{know_text}" if know_text else "")
        + (f"\n\n{objects_text}" if objects_text else "")
        + (f"\n\n{places_text}" if places_text else "")
        + (f"\n\nSPECIALIST OUTPUTS:\n{spec_text}" if spec_text else "")
        + (f"\n\n{horizon_text}" if horizon_text else "")
        + (f"\n\n{plan_text}" if plan_text else "")
        + (f"\n\n{task_hint}" if task_hint else "")
        + (f"\n\n{dose_note}" if dose_note else "")
        + (f"\n\n{med_line}" if med_line else "")
        + (f"\n\n{counted_line}" if counted_line else "")
        + (f"\n\n{pm_headline}" if pm_headline else "")
        + (f"\n\n{crisis_text}" if crisis_text else "")
        + (f"\n\n{capture_turn.note}" if capture_turn and capture_turn.note else "")
        + (f"\n\n{readback_text}" if readback_text else "")
        + (f"\n\n{signoff_note}" if signoff_note else "")
        + (f"\n\n{focus_block}" if focus_block else "")
        + f"\n\n{_action_block(data_turn)}"
    )
    # M7: "" in shadow, so the Synthesizer's input is byte-identical. Mirrors the twin.
    synthesizer_input += _clarify_note(clarify)
    # Closed once the input is built — mirrors the non-streaming twin.
    _close_medication_slot()

    # Load Synthesizer prompt — mirrors _run_single_agent internals
    agent_instructions = load_agent("synthesizer")
    # `kind` was resolved above from the user's own turn, not from synthesizer_input: the
    # latter carries the Coordinator package and specialist output, so the evening prompt's
    # words can appear in it on any turn that merely discusses the evening.
    config = load_config(persona=persona, kind=kind)
    recent = load_recent_context(persona=persona, audience="synthesizer", kind=kind)
    system_prompt = f"## Your Role for This Session\n\n{agent_instructions}\n\n---\n\n{config}"
    # Conduct sections gated on this turn's triggers (mirrors _run_single_agent).
    # kind keys on the user's turn per the note above; the BASELINE_INCOMPLETE
    # trigger keys on the package, because that is where a specialist raises it.
    extras = _synth_conditional_sections(kind, synthesizer_input)
    if extras:
        system_prompt = f"{system_prompt}\n\n---\n\n{extras}"
    augmented_input = (
        f"[Recent context]\n{recent}\n\n---\n\n{synthesizer_input}" if recent else synthesizer_input
    )
    # The user's logs, per turn — mirrors _run_single_agent (never the cached prefix).
    _objects = _data_object_manifest("synthesizer", persona)
    if _objects:
        augmented_input = f"{_objects}\n\n---\n\n{augmented_input}"
    tool_schemas, tool_handlers = register_tools()
    from core.router import get_allowed_tools
    synth_allowed = get_allowed_tools("synthesizer")
    if synth_allowed is not None:
        synth_allowed_set = set(synth_allowed)
        tool_schemas = [s for s in tool_schemas if s["name"] in synth_allowed_set]
    recent_history = list(history[-10:]) if history else None

    # Resolve Synthesizer provider/model — explicit provider arg overrides router
    if provider:
        # The routed model when routing sends the Synthesizer to this provider (_routed_model_for);
        # it ran on GEMINI_PRO_MODEL before 2026-12-02.
        synth_provider = provider
        synth_model, synth_base_url = _routed_model_for("synthesizer", provider)
    else:
        from core.router import resolve_model
        model_cfg = resolve_model("synthesizer")
        synth_provider = model_cfg.provider
        synth_model = model_cfg.model
        synth_base_url = model_cfg.base_url

    _trace(f"[PIPELINE] synthesizer  provider={synth_provider}  model={synth_model}  streaming")

    # Register synthesizer in the trace (mirrors _run_single_agent)
    _history_display = "\n\n".join(
        f"{m['role'].upper()}: {m['content']}"
        for m in (recent_history or [])
    ) if recent_history else ""
    _synth_rec = _tr.push_agent(
        "synthesizer", synth_provider, synth_model or "",
        {
            "agent_file": agent_instructions,
            "config": config,
            "recent_context": recent,
            # Conditional, so its absence is invisible without this — see the twin in
            # _run_single_agent(). This is the streaming path the live server actually uses.
            "conduct": extras,
            "conversation_history": _history_display,
        },
    )

    # Dispatch to streaming variant
    # STREAMING NOTE: All four providers stream here. If you add a new provider,
    # add a streaming branch below before routing the Synthesizer to it.
    if synth_provider == "gemini":
        # Cached AND streaming (Option A, 2026-08-18). This branch previously had to
        # choose: it streamed by never reaching _get_or_create_vertex_cache, which
        # re-billed the ~19k-token system prompt on every message Mike sent, and the
        # brief Option B fix bought the cache back by giving up the stream. The native
        # SDK does both, so neither trade is live any more.
        #
        # What streaming does NOT fix, so nobody re-measures it hoping otherwise:
        # time-to-first-token is dominated by thinking, not delivery. Probed live —
        # 14.89s of a 19.78s generation elapsed before the first delta, and 86% of what
        # the Synthesizer generates is thinking (18 real turns). The dead air Mike
        # reported is the thinking budget; this only lets the answer arrive progressively
        # once it starts, which is what makes sentence-chunked TTS possible.
        #
        # The Synthesizer gets the files too, not only the Coordinator's package.
        # The Coordinator is a router: its output is a routing decision, not a
        # transcription, so "what breed is this dog" would reach the writer of the
        # reply as prose about a dog it never saw. A second pass over an image costs
        # a few hundred tokens against a turn that costs cents, and every visual
        # follow-up ("the one on the left") depends on it.
        gen = run_session_gemini_cached_stream(
            system_prompt, augmented_input, tool_schemas, tool_handlers,
            model=synth_model, history=recent_history, attachments=attachments,
            thinking_budget=_SYNTH_THINKING_BUDGET,   # this path is the Synthesizer, always
        )
    elif synth_provider == "openai":
        api_key = os.environ.get("OPENAI_API_KEY", "")
        gen = _openai_compat_stream(
            system_prompt, augmented_input, tool_schemas, tool_handlers,
            api_key=api_key, base_url=None, model=synth_model or OPENAI_MODEL,
            history=recent_history,
        )
    elif synth_provider == "ollama":
        gen = _openai_compat_stream(
            system_prompt, augmented_input, tool_schemas, tool_handlers,
            api_key="ollama", base_url=synth_base_url or OLLAMA_BASE_URL,
            model=synth_model or OLLAMA_MODEL,
            history=recent_history,
        )
    elif synth_provider == "anthropic":
        from core.router import log_model_error
        logger.warning(f"[provider_warn] synthesizer routed to anthropic — unexpected on VM; check routing config")
        log_model_error("synthesizer", "anthropic", synth_model, "synthesizer reached anthropic streaming branch — check routing config")
        gen = _anthropic_stream(
            system_prompt, augmented_input, tool_schemas, tool_handlers,
            model=synth_model or ANTHROPIC_MODEL,
            history=recent_history,
        )
    else:
        raise NotImplementedError(f"No streaming implementation for provider: {synth_provider}")

    # Stream visible text to client; intercept [CONTEXT] block before it reaches the user.
    # The Synthesizer appends a [CONTEXT]...[/CONTEXT] block after its visible response.
    # Everything before [CONTEXT] is forwarded as SSE chunks; the block is captured,
    # parsed, and written to the context tracker directly — no tool call turn needed.
    _LOOKAHEAD = len(_CONTEXT_OPEN) - 1   # chars to hold back in case delimiter spans chunks

    # [DB-0810-15] A persona with a response language cannot be streamed token by token:
    # translation needs a complete message, so there is nothing correct to emit mid-generation.
    # Streaming English chunks and replacing them afterwards was considered and rejected — the
    # user would watch a language they did not ask for arrive and then vanish, and on the voice
    # path TTS would already have spoken it. So for these personas the text is withheld and
    # delivered once, translated, below. Everyone else streams exactly as before.
    #
    # This is the known cost of the feature, recorded rather than hidden: response latency for
    # a translated persona becomes generation + one translation call. Sentence-chunked
    # translation would recover most of the streaming feel and pairs naturally with
    # [DB-0809-13] (sentence-chunked TTS); it is not built here because correctness first.
    _out_lang = None
    try:
        from core.translate import response_language
        _out_lang = response_language(persona)
    except Exception:   # never let a profile read break a response
        logger.warning("[translate] could not resolve response language — streaming untranslated")
    _stream_to_client = _out_lang is None

    _tr.lap("reply", "synthesizer")     # the stream's generator starts on the first read below
    buffer: list[str] = []
    pending: str = ""          # buffered but not yet yielded (delimiter lookahead window)
    context_started: bool = False
    retracted: bool = False    # the provider withdrew what it streamed — see below

    for chunk in gen:
        if isinstance(chunk, str) and chunk.startswith(_REPLACE_REPLY_SENTINEL):
            # [DB-1026-01] The round was cut at MAX_TOKENS: what streamed is a fragment and
            # the provider has replaced it. Intercepted BEFORE buffering, so the sentinel never
            # reaches the client and the replacement alone becomes `complete` — everything
            # downstream (context block, false-claim check, filter, receipt, history) then
            # runs on it unchanged. Nothing streams after this; delivery is [RETRACT_WITH].
            buffer = [chunk[len(_REPLACE_REPLY_SENTINEL):]]
            pending = ""
            context_started = True
            retracted = True
            continue
        buffer.append(chunk)
        if not context_started:
            pending += chunk
            if _CONTEXT_OPEN in pending:
                idx = pending.index(_CONTEXT_OPEN)
                if idx > 0 and _stream_to_client:
                    yield pending[:idx]   # flush everything before the delimiter
                context_started = True
                pending = ""
            elif len(pending) > _LOOKAHEAD:
                safe = len(pending) - _LOOKAHEAD
                if _stream_to_client:
                    yield pending[:safe]
                pending = pending[safe:]

    # Flush any remaining visible text if the delimiter was never seen
    if not context_started and pending and _stream_to_client:
        yield pending

    complete = "".join(buffer)
    _tr.lap("apply", "after_reply")
    _clarify_shadow_finish()     # M7 — mirrors the non-streaming twin.
    _commit_requests(requests, persona, signoff_note)   # Stage 5 #19 — after the reply.

    # Same splitting logic as the non-streaming pipeline — one implementation so
    # the two paths cannot drift apart again.
    visible, _ctx = split_context_block(complete)
    if _ctx is None and _CONTEXT_OPEN not in complete:
        logger.warning("[context_block] no [CONTEXT] block in Synthesizer response")
    # [DB-0815-11] Same detection as the non-streaming twin. The text has already reached
    # the user by this point on this path, which is exactly why it only logs.
    check_false_action_claims(visible)
    _note_place_raises(places_turn, persona, visible)   # phase 3. Mirrors the twin.
    _check_filler(visible)          # Stage 5 M19 — mirrors the non-streaming twin.
    _capture.after_synthesizer(capture_turn, _capture_trace)
    # See the note at the non-streaming call site: a scheduler prompt is not
    # the user speaking, so it must not grace an open thread.
    _filed = persist_context_block(_ctx, user_text=None if is_proactive else user_input)
    # Same off-chat handoff check as the non-streaming twin. The trace is still open here.
    _check_offchat_handoff(visible, None if is_proactive else user_input, _filed)
    # [DB-0809-02] Same asked-state bookkeeping as the non-streaming twin — a feature wired
    # into only one of the two is live in tests and dead in production.
    _close_turn_bookkeeping(visible, user_input, is_proactive, kind)

    _tr.pop_agent(_synth_rec)
    _tr.lap("check", "reply_checks")
    # See the non-streaming call site: a scheduler prompt is not the user speaking,
    # so it grants no echo exemption either.
    filtered = filter_output(visible, "synthesizer",
                             user_text=None if is_proactive else user_input)
    # Suppression by the confidentiality filter and amendment by the pending-receipt
    # check are different outcomes with different delivery rules, so they are tracked
    # separately rather than both inferred from `filtered != visible`.
    _suppressed = filtered != visible
    _stamp_routine_revisits(kind, visible, filtered)
    _final = filtered if _suppressed else enforce_pending_receipt(
        filtered, _pending_raised_since(_pending_before, persona))
    # M9: a suppressed reply on a turn that raised SUICIDAL_IDEATION is replaced by the
    # configured crisis line alone, delivered through [RETRACT_WITH] below rather than the
    # bare [RETRACT]. Fixed config text; it cannot leak. Mirrors the non-streaming twin.
    _crisis_alone = bool(_suppressed and crisis)
    if _crisis_alone:
        _final = _ensure_crisis("", crisis, persona)
    if not _suppressed:
        # False goal claims and internal ids (§ 19) — a change here goes out through the same
        # replace-with marker below, so what was streamed is withdrawn, never stacked.
        _final = _amend_goal_claims(_final, _goals_before, persona)
        _final = _amend_action_receipts(_final)
        _goal_after_reply(_final, persona)
        # A noticed log's question, appended (never a replacement) when the reply did not
        # ask it — through the same replace-with marker below when it changes the text.
        # Judged on the Synthesizer's own words: the receipt line for another card above
        # also mentions the app, and must not count as asking (diff review F3).
        _final = _offer_receipt(_final, persona, _pending_before, filtered)
        # M9: the configured line appended only when the reply lacks its number; the
        # `_final != filtered` branch below then delivers it through [RETRACT_WITH].
        _final = _ensure_crisis(_final, crisis, persona)
    if history is not None:
        # History is text, so the file itself does not survive into later turns —
        # only the note that one was sent. A follow-up question about the picture
        # therefore needs the picture attached again; recording the names at least
        # stops the model contradicting a conversation that plainly had files in it.
        history.append({"role": "user", "content": user_input + _history_attachment_note(attachments)})
        history.append({"role": "assistant",
                        "content": _final if (_suppressed is False or _crisis_alone) else ""})
        del history[:-10]
    _tr.lap("release", "deliver")
    if _crisis_alone:
        # The crisis line in place of the withdrawn reply (M9). Translated like any reply when
        # a language is set — translate() fails open to the English line.
        if _out_lang:
            from core.translate import translate
            yield f"[RETRACT_WITH]{translate(_final, *_out_lang)}"
        else:
            yield f"[RETRACT_WITH]{_final}"
        yield "[DONE]"
    elif _suppressed:
        # Suppressed. Nothing is delivered in either mode, so there is nothing to translate —
        # and the canned fallback must not be translated by a model call that could itself
        # leak, which is why this branch returns before the translation step below.
        yield "[RETRACT]"
    elif nudge and _final.strip() == "[HOLD]":
        # A held nudge is a signal to the server, never text: it must not be translated, and
        # for a persona whose reply was withheld for translation it has not been streamed yet.
        if not _stream_to_client:
            yield "[HOLD]"
        yield "[DONE]"
    elif _final != filtered or (retracted and _stream_to_client):
        # Also reached when the provider replaced a reply cut at MAX_TOKENS (`retracted`):
        # the fragment is on screen and must be withdrawn the same way. A translated persona
        # was shown nothing, so the ordinary delivery below is already right for them.
        #
        # A confirmation was raised during this turn and the reply had to be amended —
        # see enforce_pending_receipt(). On the streaming path the original text is
        # already on the user's screen, so the amendment cannot be appended: what was
        # shown has to be withdrawn and the corrected message delivered in its place.
        #
        # It is ONE marker carrying its own replacement, not `[RETRACT]` followed by
        # text. Live 2026-08-27 that first shape delivered nothing: `[RETRACT]` is
        # terminal on both server paths — core/server.py breaks its read loop on it —
        # and the client nulls the bubble, so every chunk after it was discarded and
        # the user saw the canned "I can't help with that right now" in place of a
        # correct answer to a legitimate request. A refusal is the worst possible
        # rendering of this particular message, which exists to tell the user their
        # action is still waiting on them.
        #
        # `_out_lang` is None for an untranslated persona — the usual case, Mike's included —
        # and unpacking it raised TypeError here, which the server turned into [ERROR]
        # (found by the Fable review, 2026-10-29). Translate only when a language is set.
        if _out_lang:
            from core.translate import translate
            yield f"[RETRACT_WITH]{translate(_final, *_out_lang)}"
        else:
            yield f"[RETRACT_WITH]{_final}"
        yield "[DONE]"
    else:
        if not _stream_to_client:
            # Withheld above; deliver the whole translated message as one chunk. Translation
            # runs after filter_output on purpose — see core/translate.py § ORDER IS
            # LOAD-BEARING. If it fails it returns the English text, so the user still gets
            # their answer.
            code, name = _out_lang
            from core.translate import translate
            yield translate(_final, code, name)
        yield "[DONE]"

    _trace(f"[PIPELINE] synthesizer  done  ({len(visible)} chars visible)")
    _tr.finish_request_trace("" if (_suppressed and not _crisis_alone) else _final)


def run_session(agent_name: str, user_input: str,
                persona: str | None = None, provider: str | None = None,
                model_override: str | None = None,
                complexity: str | None = None,
                history: list[dict] | None = None,
                bare: bool = False, proactive: bool = False,
                thinking_budget: int | None = None,
                scheduled_job: bool = False, prefetch: str | None = None,
                evidence: str = "") -> str:
    """
    Run a single conversation session.

    `prefetch`: a specialist's PREFETCHED block already built by the caller (the pipeline's
    fire-and-forget dispatch); None builds it in _run_single_agent, as before.

    `evidence`: a run_subagent follow-up's #6 flags/headline (subagent_evidence) — passed
    through to _run_single_agent, which puts it after the directive.

    When agent_name is "coordinator", runs the full Coordinator → Synthesizer
    pipeline automatically. For all other agents, runs a single agent pass.

    Args:
        agent_name:     Agent to use. "coordinator" triggers the pipeline.
        user_input:     The user's message.
        persona:        Optional dev persona (e.g. "pepys").
        provider:       Force a specific provider ("anthropic", "openai", "ollama", "gemini").
                        When None, the router resolves the provider from routing.yaml.
        model_override: Explicit model ID, overrides both router and provider default.
        history:        Mutable list of prior turn dicts. Updated in-place each turn.
        proactive:      The system started this, not the user — a background job such as the
                        day planner's reshuffle. Traced as proactive so A9 does not count it as
                        a user session (tools/analytics.py counts every non-proactive trace).
        thinking_budget: overrides the agent's thinking cap for this one call — plain path
                        (_PLAIN_THINKING_CAPS) or cached path (_CACHED_THINKING_BUDGETS) — the day
                        planner's retry after a cut reply asks for 0 (tools/day_plan.py).
        scheduled_job:  set ONLY by the scheduler's single-agent path (core/server.py
                        /internal/session). Marks the trace with the job key when the prompt is
                        a configured job for this agent — what the weekly Pattern Miner's fixed
                        reads and code-written report key on (core/prefetch.pattern_miner_run).
    """
    with persona_scope(resolve_persona(persona)) as bound:
        if agent_name == "coordinator":
            return run_pipeline_session(
                user_input, persona=bound, provider=provider, history=history
            )

        # Own a trace only when no caller established one. Two callers arrive here
        # with none: core/scheduler.py (every scheduled job) and the fire-and-forget
        # thread in tools/subagent.py (the Diarist), whose thread-local context is
        # fresh. Both ran untraced — so neither appeared in the Book, and
        # pattern_miner and diarist were absent from every August trace file.
        #
        # The condition is load-bearing, not defensive: run_subagent's synchronous
        # path also lands here, inside the parent pipeline's trace. Starting a new
        # one there would replace the parent's thread-local trace and lose the
        # coordinator→specialist nesting the Book renders.
        _owns_trace = _tr.get_trace() is None
        if _owns_trace:
            _tr.start_request_trace(user_input, bound, is_proactive=proactive)
            if scheduled_job:
                _job = scheduled_job_for(agent_name, user_input, bound)
                _tr.get_trace().scheduled_job = _job
                # The Book (1.6): named even when no configured job matched; the job key
                # above, when there is one, is what the trace records.
                _tr.set_job(f"scheduled:{agent_name}")
                if _job is None:
                    logger.warning(f"[scheduled_job] {agent_name}: scheduled run matched no "
                                   f"configured job for this agent — run as unscheduled")
            # Gate here for the same reason: an owned trace means nothing upstream
            # ran _spend_gate(). Scheduled sessions previously bypassed the daily
            # stop entirely — the pipeline entry points were its only callers.
            _guard_msg = _spend_gate()
            if _guard_msg:
                _tr.finish_request_trace(_guard_msg)
                return _guard_msg

        _out = ""
        try:
            result = _run_single_agent(
                agent_name, user_input,
                persona=bound, provider=provider,
                model_override=model_override, complexity=complexity,
                history=history, bare=bare, thinking_budget=thinking_budget,
                prefetch=prefetch, **({"evidence": evidence} if evidence else {}),
            )
            # `user_input` is this entry point's own argument — the message being
            # answered. The filter only acts on the Synthesizer at all, and the
            # pipeline's proactive gate is applied at its own two call sites.
            _out = filter_output(result, agent_name, user_text=user_input)
            return _out
        except Exception as _exc:
            # The Book (1.6): an owned trace of a run that raised is written as failed, once.
            if _owns_trace:
                _owns_trace = False
                _tr.fail_request_trace(_exc)
            raise
        finally:
            if _owns_trace:
                _tr.finish_request_trace(_out)


# ---------------------------------------------------------------------------
# Interactive REPL
# ---------------------------------------------------------------------------

def run_interactive(agent_name: str, persona: str | None = None,
                    provider: str = "gemini") -> None:
    """Run an interactive session in the terminal."""
    label = agent_name.replace('_', ' ').title()
    if persona:
        label += f" [{persona} persona]"
    label += f" [{provider}]"
    print(f"\nLife Manager — {label}")
    print("Type your message and press Enter. Ctrl+C to exit.\n")

    history: list[dict] = []

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye.")
            break

        if not user_input:
            continue

        try:
            response = run_session(agent_name, user_input, persona=persona, provider=provider,
                                   history=history)
            if response:  # empty means already printed by streaming
                print(f"\nAssistant: {response}\n")
        except Exception as e:
            print(f"\nError: {e}\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    from core.remote_client import DEFAULT_SERVER as _DEFAULT_REMOTE_SERVER

    parser = argparse.ArgumentParser(description="Personal AI Life Manager — Runtime Orchestrator")
    parser.add_argument("--agent", default="coordinator", help="Agent to use (default: coordinator → runs full pipeline)")
    parser.add_argument(
        "--persona",
        required=True,
        help="Persona this session serves (e.g. mike, pepys). Required — every "
             "session belongs to exactly one persona.",
    )
    parser.add_argument("--provider", default=None, choices=["anthropic", "openai", "ollama", "gemini"],
                        help="Force a model provider (default: auto-routed via routing.yaml)")
    parser.add_argument("--input", help="Single-shot input (skips interactive mode)")
    parser.add_argument("--bare", action="store_true",
                        help="Load agent file only — skip constitution/config/logs (token-pressure diagnostics)")
    parser.add_argument("--local", action="store_true",
                        help="Run the pipeline in this process instead of through the server. "
                             "Writes to THIS machine's data tree and does not sync with the phone "
                             "or browser — use for offline or diagnostic work only.")
    parser.add_argument("--server", default=None,
                        help=f"Server to connect to when remote (default: {_DEFAULT_REMOTE_SERVER})")
    args = parser.parse_args()

    # Interactive coordinator sessions go through the server by default. Running
    # them in-process builds a second history for the same persona on whichever
    # machine happens to run the command — the split-brain the persona work
    # exists to prevent. --local opts out explicitly.
    _use_remote = (not args.input) and args.agent == "coordinator" and not args.local

    if _use_remote:
        from core.remote_client import run_interactive_remote
        if args.provider:
            # The server routes from routing*.yaml alone and ignores a client's choice
            # (2026-11-05 review, finding 1). --provider still applies to --local runs.
            print(f"[remote] --provider {args.provider} is ignored against the server — "
                  f"use --local to force a provider\n")
        run_interactive_remote(args.persona, server=args.server)
    elif args.input:
        result = run_session(args.agent, args.input, persona=args.persona, provider=args.provider,
                             bare=args.bare)
        print(result)
    else:
        if args.agent == "coordinator":
            print(f"[local mode] writing to this machine's data tree — "
                  f"will NOT sync with the phone or browser\n")
        run_interactive(args.agent, persona=args.persona, provider=args.provider)
