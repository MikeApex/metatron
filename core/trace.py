"""
core/trace.py — per-request trace collection for The Book monitor.

Captures the full internal flow of each pipeline run: agent sequence,
per-turn token counts, tool calls, and context sections loaded.

Writes to data/traces/YYYY-MM-DD.jsonl (or data/personas/{persona}/traces/)
one JSON line per completed request. The monitor tool reads these files
via the /monitor API endpoints on the FastAPI server.

Usage is entirely passive — callers emit events; nothing here blocks.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

logger = logging.getLogger(__name__)

# Matches absolute paths that contain /data/... and relative data/... paths,
# both ending in a recognisable file extension.
_DATA_PATH_RE = re.compile(
    r'(?:/[^\s]+/)?(data/[a-zA-Z0-9._/\-]+\.(?:json|jsonl|md|txt|yaml|csv))'
)

ROOT = Path(__file__).parent.parent
# The code tree, never patched: a failed turn's raise site is named relative to it. ROOT is
# where traces are WRITTEN, and tests point it at a temp tree.
_CODE_ROOT = Path(__file__).resolve().parent.parent

# Thread-local storage — one trace context per thread.
# Worker threads (parallel subagent dispatch) inherit the parent trace
# reference manually via _set_trace() before running.
_ctx = threading.local()


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class ToolCallRecord:
    name: str
    args: dict
    result_preview: str
    duration_ms: float
    input_tokens: int = 0
    output_tokens: int = 0
    ok: bool = True


@dataclass
class TurnRecord:
    turn: int
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    # The part of input_tokens served from a Vertex context cache — INCLUDED in
    # input_tokens, never added to it. `record_turn_tokens` has always received
    # this and forwarded it to the spend guard, but dropped it here, so nothing
    # reading a trace could tell a cache hit from a miss: every Book entry and
    # every test looked identical whether caching worked or not. That is the
    # exact shape of the 2026-06-24 failure (a month of silently uncached calls),
    # so the number the guard prices on is now also the number a reader can see.
    cached_tokens: int = 0
    output_text: str = ""
    thinking_text: str = ""
    # Why the provider stopped (e.g. STOP, MAX_TOKENS). Empty where a path does not report
    # it. Absent until 2026-10-26, which hid a month of replies cut at the output ceiling.
    finish_reason: str = ""
    tool_calls: list[ToolCallRecord] = field(default_factory=list)


@dataclass
class AgentRecord:
    agent: str
    provider: str
    model: str
    context_sections: dict = field(default_factory=dict)
    turns: list[TurnRecord] = field(default_factory=list)
    subagents: list[AgentRecord] = field(default_factory=list)
    output_files: list[str] = field(default_factory=list)
    # Server-side retrieval (Vertex-native Google Search grounding). Populated only
    # by the grounded path, which produces no tool calls — so these two lists are the
    # only record that retrieval happened. See is_grounded() below.
    search_queries: list[str] = field(default_factory=list)
    retrieved_sources: list[str] = field(default_factory=list)
    retrieval_recorded: bool = False
    start_mono: float = field(default_factory=time.monotonic)
    duration_ms: int = 0
    # The agent that was current when this one was pushed, so pop_agent() can put
    # it back. Held on the record rather than returned to the caller because the
    # two cannot then desynchronise: whatever record you pop restores whatever was
    # current when that same record was pushed. Never serialised (see
    # _agent_to_dict) and kept out of repr/compare so a parent chain cannot recurse.
    parent: AgentRecord | None = field(default=None, repr=False, compare=False)
    # Stage 4 #20 (Fable review C/D): what the loop's returned text IS — "model" (a model reply),
    # "tool_result" (the rounds ran out and the loop returned its last tool result) or "none" (a
    # final round that failed) — and the provider's stop reason for it ("length" = cut off).
    # Set by the loop that ran this agent; read by tools/pattern_report. Never serialised.
    reply_source: str = ""
    reply_finish_reason: str = ""

    def ensure_turn(self, turn_num: int) -> TurnRecord:
        while len(self.turns) < turn_num:
            self.turns.append(TurnRecord(turn=len(self.turns) + 1))
        return self.turns[turn_num - 1]

    def total_input_tokens(self) -> int:
        return sum(t.input_tokens for t in self.turns)

    def total_output_tokens(self) -> int:
        return sum(t.output_tokens for t in self.turns)

    def total_thinking_tokens(self) -> int:
        return sum(t.thinking_tokens for t in self.turns)

    def total_cached_tokens(self) -> int:
        """Input tokens served from a Vertex context cache. A zero here across a
        whole run means caching is not happening, not that it is free."""
        return sum(t.cached_tokens for t in self.turns)

    def has_tool_calls(self) -> bool:
        return any(t.tool_calls for t in self.turns) or any(s.has_tool_calls() for s in self.subagents)

    def is_grounded(self) -> bool | None:
        """Did this agent's answer rest on something retrieved from outside the model?

        Returns None when the question does not apply — which is most agents. Grounding
        is a claim about *retrieval*, and only an agent that can retrieve can fail it.

        This replaced `any(has_tool_calls())`, which measured the wrong thing in both
        directions: Vertex-native grounded search fires server-side and produces zero
        tool calls, so a genuinely grounded Research answer scored false, while an agent
        that merely called `write_log` scored true. That is why the flag added in
        `cb9f459` did not catch the fabricated-sources exchange it was built for.

        Note what is deliberately *not* here: a `has_tool_calls()` fallback. An agent
        that called `write_log` is active, not grounded, and folding tool activity back
        in would rebuild the same false signal one level down.

        Nor is it `sources or search_queries`, which the 2026-08-10 plan specified and
        a live run disproved: asking six questions and retrieving nothing scored as
        grounded while the response it accompanied said `[RETRIEVAL: NONE]`. Two
        provenance signals disagreeing about the same answer is the failure this whole
        change exists to remove. Searching and finding nothing means the answer came
        from training knowledge — that is ungrounded, and it is the more dangerous
        shape of the two, because the model has *tried* and may still assert freely.
        The queries remain on the record as diagnostics: they explain a wrong answer
        that was nonetheless grounded, which the source list alone cannot.
        """
        if not self.retrieval_recorded:
            return None
        return bool(self.retrieved_sources)


class RequestTrace:
    def __init__(self, user_input: str, persona: str | None, is_proactive: bool = False,
                 source: str = "ui"):
        self.trace_id = str(uuid.uuid4())[:8]
        self.ts = datetime.now().isoformat()
        self.persona = persona
        self.user_input = user_input
        self.synth_response: str = ""
        self.is_proactive = is_proactive
        # How the turn was started: "ui" (typed or on-screen mic), "headset" (a press
        # on a Bluetooth headset button). Recorded from the first line rather than
        # derived later, because a turn's origin cannot be reconstructed after the
        # fact and a headset press is the one origin that can happen by accident —
        # in a pocket, at ~26k input tokens a turn. Nothing else distinguishes a
        # stray press from a deliberate question once the trace is written.
        self.source = source
        self.pipeline: list[AgentRecord] = []
        # Per-request measurements code records for later reading (Stage 2 M7's shadow:
        # `annotations["clarification"]`). Serialised only when non-empty, so ordinary turns
        # carry no new key. Counts and shapes only — never user text.
        self.annotations: dict = {}
        # Stage 4 review L3: the agents whose PREFETCHED block put outsider text (calendar events)
        # in front of them this request. Prefetch leaves no tool-call record, so
        # _file_wisdom_proposals reads this to force those agents' proposals to `observed`.
        self.prefetched_untrusted_agents: set[str] = set()
        # Stage 4 #20 (Fable review B): the scheduler's job key when this request IS a scheduled
        # single-agent job, set by run_session(scheduled_job=True) — the /internal/session path —
        # and only when the persona's scheduler.yaml names this agent for that job. None on every
        # other request, proactive or not (a Coordinator pipeline, a fire-and-forget run).
        self.scheduled_job: str | None = None
        # Stage 4 M1: what was on file before dispatch (contact and profile values as comparison
        # keys), so the reply reads back only what this request newly saved. Never serialised.
        self.readback_snapshot: dict | None = None
        # Stage 4 M14: calendar uids whose [VERIFY] conflict check code re-ran this request, and
        # the result — re-used, never re-run, by a second read. Never serialised.
        self.reverified: dict = {}
        # Request-scoped memo for code that would otherwise repeat a read within one request
        # (Stage 4: the CRM archive scan behind contact resolution). Never serialised.
        self.request_cache: dict = {}
        self.start_mono = time.monotonic()
        self._lock = threading.Lock()  # guards pipeline/subagent list mutations from worker threads
        # The Book (Mark 3 plan 1.6). What started this request, read from the origin its
        # caller bound on this thread (origin_scope): the input journal id of the user's input
        # (`ij_…`) where one exists, the client's exchange id, or the named job for scheduled
        # work. `inputs` and `parent_trace_id` are carried by background work (a fire-and-forget
        # specialist) so its output can be followed back to the input that caused it.
        origin = current_origin()
        self.journal_id: str | None = origin.get("journal_id")
        self.exchange_id: str | None = origin.get("exchange_id")
        self.job: str | None = origin.get("job")
        self.inputs: list[str] = list(origin.get("inputs") or [])
        self.parent_trace_id: str | None = origin.get("parent_trace_id")
        # Code steps, timed with design § 9's step names (see lap()): one dict per step,
        # {"step", "part", "at_ms", "ms"}. `_lap` is the step open now — on a failed turn, the
        # step the turn failed in.
        self.steps: list[dict] = []
        self._lap: tuple[str, str, float] | None = None


# ---------------------------------------------------------------------------
# Thread-local accessors
# ---------------------------------------------------------------------------

def get_trace() -> RequestTrace | None:
    return getattr(_ctx, "trace", None)


def set_trace(t: RequestTrace | None) -> None:
    _ctx.trace = t


def get_current_agent() -> AgentRecord | None:
    return getattr(_ctx, "current_agent", None)


def _set_current_agent(rec: AgentRecord | None) -> None:
    _ctx.current_agent = rec


def get_subagent_depth() -> int:
    """How deep in run_subagent delegation this thread is (0 = a top-level session)."""
    return getattr(_ctx, "subagent_depth", 0)


def set_subagent_depth(depth: int) -> None:
    """Thread-local, propagated at the same fan-out sites as the trace. It lived in
    os.environ until 2026-10-28 — process-global, so with two users served at once one
    request's nested specialist made the other's Coordinator refuse to delegate, and a
    `finally` reset the other's depth to its own (Stage 3 review S2; the same class of
    leak as persona_scope's removed env mirror)."""
    _ctx.subagent_depth = depth


# ---------------------------------------------------------------------------
# Origin — what started a request (Mark 3 plan 1.6: "traces keyed by journal id")
# ---------------------------------------------------------------------------

_ORIGIN_KEYS = ("journal_id", "exchange_id", "job", "inputs", "parent_trace_id")


def current_origin() -> dict:
    """The origin bound on this thread by origin_scope(), or {}. A copy."""
    return dict(getattr(_ctx, "origin", None) or {})


@contextlib.contextmanager
def origin_scope(**origin) -> Iterator[None]:
    """Bind what started the work about to run on this thread, for every trace it starts.

    A scope, not a setter: the server's pools reuse threads, and an origin left bound would
    key the next request on that thread to someone else's input. Unknown keys and empty
    values are dropped."""
    prev = getattr(_ctx, "origin", None)
    _ctx.origin = {k: v for k, v in origin.items() if k in _ORIGIN_KEYS and v}
    try:
        yield
    finally:
        _ctx.origin = prev


def adopt_origin(origin: dict | None) -> None:
    """Bind an origin for the rest of this thread's life — ONLY for a fresh thread that ends
    with the work it was started for (a fire-and-forget dispatch). A pooled thread uses
    origin_scope(), which unbinds."""
    _ctx.origin = {k: v for k, v in (origin or {}).items() if k in _ORIGIN_KEYS and v}


def inherited_origin() -> dict:
    """The origin that background work started from the current request carries: the same
    starting input and job, the ids of the inputs read, and the request it came from."""
    out = current_origin()
    try:   # bookkeeping: evaluated as a default argument on the dispatch path, so never raise
        t = get_trace()
        if t is None:
            return out
        for key in ("journal_id", "exchange_id", "job"):
            if getattr(t, key, None):
                out[key] = getattr(t, key)
        inputs = list(getattr(t, "inputs", None) or [])
        jid = getattr(t, "journal_id", None)
        if jid and jid not in inputs:
            inputs.append(jid)
        if inputs:
            out["inputs"] = inputs
        out["parent_trace_id"] = getattr(t, "trace_id", None)
    except Exception:  # noqa: BLE001
        pass
    return out


def set_job(job: str | None) -> None:
    """Name the job this request runs for (a scheduled session's key). The pipeline knows it
    more exactly than its caller, so it replaces a job the origin bound. No-op without a trace
    or a job."""
    t = get_trace()
    if t is not None and job:
        t.job = str(job)


# ---------------------------------------------------------------------------
# Code steps — timed, named with design § 9's vocabulary
# ---------------------------------------------------------------------------
#
# STEPS — how Mark 1's pipeline maps onto the design's step names
# (docs/mark3/mark3_metatron_flow_chart_2026-12-13.md § 9). Both twins in core/orchestrator.py
# lap at the same boundaries, so a streamed and a blocking turn read the same:
#
#   receive/queue               arrival to pipeline start (the server's received_at)
#   assemble/context            pending-token and goal snapshots, scheduled kind, the
#                               Coordinator's pre-loaded context, notes, capture start
#   assemble/coordinator        the Coordinator's model call (§ 9: "Coordinator and context
#                               loading" is today's assemble)
#   assemble/resolve            corrections, misheard, schedule impact, clarification,
#                               knowledge, logs and places resolved from the package
#   assemble/specialists        the specialists' dispatch (model calls, parallel)
#   apply/specialist_outputs    wisdom proposals and horizon items filed; unprompted clinical
#                               flags dropped
#   screen/after_specialists    code's checks over the outputs: medication, clinical
#                               companions, the crisis line (§ 9 `screen`, agent-based today)
#   assemble/synth_input        requests lifted, task hint, capture note, read-back, sign-off
#                               decision, the Synthesizer's input built
#   reply/synthesizer           the Synthesizer's model call (streamed: it includes the chunks
#                               released as they arrive)
#   apply/after_reply           requests committed, context block persisted, bookkeeping
#   check/reply_checks          leak filter, pending receipt, goal and action claim amendments,
#                               the crisis line ensured
#   release/deliver             history, delivery, translation on the streamed path
#   release/signoff             the sign-off reply, in place of the Synthesizer
#
# Not yet timed: `journal` (written by core/server.py before the trace exists), `transcribe`
# (a separate request), and the background steps (`capture` runs on its own thread with the
# extractor recorded as an agent; `tick`, `sweep`, `count` run in the scheduler, which is Red).

def _close_lap(t: RequestTrace, now: float) -> None:
    if t._lap is None:
        return
    step, part, began = t._lap
    t.steps.append({"step": step, "part": part,
                    "at_ms": int((began - t.start_mono) * 1000),
                    "ms": int((now - began) * 1000)})
    t._lap = None


def lap(step: str, part: str = "") -> None:
    """Close the step open now and open `step` — a lap timer, so a pipeline marks each
    boundary with one line and nothing is re-indented. `step` is a step name from
    docs/mark3/mark3_metatron_flow_chart_2026-12-13.md § 9; `part` names the Mark 1 piece inside
    it. The open step closes at finish or failure. Never raises: timing never fails a turn."""
    t = get_trace()
    if t is None:
        return
    try:
        now = time.monotonic()
        with t._lock:
            _close_lap(t, now)
            t._lap = (step, part, now)
    except Exception:  # noqa: BLE001
        logger.warning("[trace] lap failed", exc_info=True)


def note_received(received_at: datetime | None) -> None:
    """Record the wait between the message arriving and the pipeline starting, as the
    `receive` step (its `at_ms` is negative: it ended when the trace began). Never raises."""
    t = get_trace()
    if t is None or received_at is None:
        return
    try:
        waited_ms = int((datetime.now(timezone.utc) - received_at).total_seconds() * 1000)
        if waited_ms >= 0:
            with t._lock:
                t.steps.append({"step": "receive", "part": "queue",
                                "at_ms": -waited_ms, "ms": waited_ms})
    except Exception:  # noqa: BLE001 — a naive datetime or a clock jump: no step, no failure
        pass


def _raise_site(exc: BaseException | None) -> str:
    """The innermost traceback frame in this project's own code, as
    `core/orchestrator.py:1234 _run_coordinator` — where the turn actually failed."""
    tb = getattr(exc, "__traceback__", None)
    site = ""
    while tb is not None:
        try:
            rel = Path(tb.tb_frame.f_code.co_filename).resolve().relative_to(_CODE_ROOT)
            if not str(rel).startswith((".venv", "tests")):
                site = f"{rel}:{tb.tb_lineno} {tb.tb_frame.f_code.co_name}"
        except (ValueError, OSError):
            pass
        tb = tb.tb_next
    return site


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------

def start_request_trace(user_input: str, persona: str | None, is_proactive: bool = False,
                        source: str = "ui") -> RequestTrace:
    t = RequestTrace(user_input, persona, is_proactive, source)
    set_trace(t)
    return t


def finish_request_trace(synth_response: str) -> dict | None:
    t = get_trace()
    if t is None:
        return None
    t.synth_response = synth_response
    data = None
    try:
        now = time.monotonic()
        _close_lap(t, now)
        data = _serialize(t, int((now - t.start_mono) * 1000))
        _write(data, t.persona)
    except Exception:  # noqa: BLE001 — a trace that cannot be written never fails the turn
        logger.error("[trace] could not write the trace", exc_info=True)
    finally:
        set_trace(None)
        _set_current_agent(None)
    return data


def fail_request_trace(exc: BaseException | None = None, outcome: str = "error") -> dict | None:
    """Write the trace of a request that did not finish, then unbind it.

    Mark 3 plan survey fact 4: a turn that raised was never traced — the pipelines only
    unbound the trace — so the Book showed nothing for the turns most worth reading.
    `outcome` is "error" (it raised) or "closed" (its stream was abandoned before the end).
    The record says what was raised and where: the code step open at the time (lap()), the
    agent running, and the raise site in this project's code. Never raises."""
    t = get_trace()
    if t is None:
        return None
    data = None
    try:
        now = time.monotonic()
        agent = get_current_agent()
        step, part = (t._lap[0], t._lap[1]) if t._lap else ("", "")
        _close_lap(t, now)
        data = _serialize(t, int((now - t.start_mono) * 1000))
        data["outcome"] = outcome
        data["error"] = {
            "class": type(exc).__name__ if exc is not None else None,
            "message": str(exc)[:300] if exc is not None else "",
            "step": step,
            "part": part,
            "agent": agent.agent if agent is not None else None,
            "at": _raise_site(exc),
        }
        _write(data, t.persona)
    except Exception:  # noqa: BLE001
        logger.error("[trace] could not write a failed turn's trace", exc_info=True)
    finally:
        set_trace(None)
        _set_current_agent(None)
    return data


# ---------------------------------------------------------------------------
# Agent lifecycle
# ---------------------------------------------------------------------------

def push_agent(agent: str, provider: str, model: str, context_sections: dict | None = None) -> AgentRecord:
    """
    Register the start of an agent execution. Returns the AgentRecord —
    callers should pass it to pop_agent() when the agent finishes.

    Push/pop are a stack, not a set-and-forget. The record remembers whoever was
    current at push time so pop_agent() can restore it. Before 2026-08-18 it did
    not: `pop_agent()` only stamped the duration, leaving the thread-local
    pointing at the *child* that had just returned, so every tool call after a
    nested `run_subagent` was attributed to the wrong agent in the Book
    (`[DB-0810-02]`). Callers must not restore the parent by hand — that
    workaround is what this replaces.
    """
    rec = AgentRecord(agent=agent, provider=provider, model=model,
                      context_sections=context_sections or {},
                      parent=get_current_agent())
    t = get_trace()
    if t is not None:
        depth = get_subagent_depth()
        with t._lock:
            # `or not t.pipeline`: a depth>0 agent with no parent to nest under
            # was silently dropped from the trace. That is the fire-and-forget
            # Diarist, which runs on its own thread at subagent depth 1 but
            # owns a fresh trace with an empty pipeline. Root it instead.
            if depth == 0 or not t.pipeline:
                t.pipeline.append(rec)
            else:
                # Subagent — nest under the first pipeline entry (coordinator)
                t.pipeline[0].subagents.append(rec)
    _set_current_agent(rec)
    return rec


def pop_agent(rec: AgentRecord) -> None:
    """Close out an agent execution and hand the thread-local back to its parent.

    Restoring is unconditional rather than guarded on `get_current_agent() is rec`:
    a nested agent that raised before its own pop would otherwise pin the
    thread-local on a dead child forever, which is the failure this is here to
    end. Popping a top-level agent restores None, which is what it was.
    """
    rec.duration_ms = int((time.monotonic() - rec.start_mono) * 1000)
    _set_current_agent(rec.parent)


# ---------------------------------------------------------------------------
# Per-turn event recording
# ---------------------------------------------------------------------------

def record_turn_tokens(rec: AgentRecord | None, turn_num: int,
                       input_tokens: int, output_tokens: int,
                       thinking_tokens: int = 0,
                       output_text: str = "", thinking_text: str = "",
                       cached_tokens: int = 0, finish_reason: str = "") -> None:
    if rec is None:
        return
    tr = rec.ensure_turn(turn_num)
    tr.finish_reason = finish_reason
    tr.input_tokens = input_tokens
    tr.output_tokens = output_tokens
    tr.thinking_tokens = thinking_tokens
    tr.cached_tokens = cached_tokens
    tr.output_text = output_text
    tr.thinking_text = thinking_text

    # Every provider path already reports here, so this is the one place the
    # spend guard needs to observe. It never raises.
    try:
        from core.spend_guard import record_tokens
        # Thinking tokens are billed as output tokens by every provider that
        # reports them separately — spend_guard needs the combined figure.
        #
        # cached_tokens is the part of input_tokens served from a Vertex context
        # cache — it is INCLUDED in the provider's prompt_token_count, not added
        # to it, and it bills at roughly a tenth of the standard input rate.
        # Passing it is what lets the guard stop pricing a cache hit as a miss.
        record_tokens(rec.model or "", input_tokens, output_tokens + thinking_tokens,
                      tokens_cached=cached_tokens)
    except Exception:
        pass

    # Build's per-job meter sat here until 2026-09-24 and is REMOVED, not moved.
    # It existed because a v3 Build job ran models on the VM against a per-job
    # dollar tripwire. Build is development now (plan v4.11 ruling 1): it runs
    # in Claude Code on the subscription, bills nothing per token, and makes no
    # Vertex call at all — so there is no per-job spend for this to meter. What
    # a build costs is measured after the fact from the transcript by
    # scripts/worker_ledger.py.


def record_retrieval(rec: AgentRecord | None,
                     search_queries: list[str] | None,
                     sources: list[str] | None) -> None:
    """Record server-side retrieval for an agent, from the SDK's own report.

    Called once, after the grounded loop finishes. `retrieval_recorded` is set even
    when both lists are empty — "we asked and nothing was retrieved" is a different
    and much more useful state than "this agent never retrieves", and collapsing the
    two is what made the old flag unreadable.
    """
    if rec is None:
        return
    rec.search_queries = list(search_queries or [])
    rec.retrieved_sources = list(sources or [])
    rec.retrieval_recorded = True


def record_tool_call(rec: AgentRecord | None, turn_num: int,
                     name: str, args: dict, result: str, duration_ms: float,
                     input_tokens: int = 0, output_tokens: int = 0,
                     ok: bool = True) -> None:
    if rec is None:
        return
    preview = result[:800] if len(result) > 800 else result
    tr = rec.ensure_turn(turn_num)
    tr.tool_calls.append(ToolCallRecord(
        name=name, args=args, result_preview=preview, duration_ms=duration_ms,
        input_tokens=input_tokens, output_tokens=output_tokens, ok=ok,
    ))
    # Extract any file paths written by this tool call (from args values + result)
    candidates: set[str] = set()
    for v in args.values():
        if isinstance(v, str):
            for m in _DATA_PATH_RE.finditer(v):
                candidates.add(m.group(1))
    for m in _DATA_PATH_RE.finditer(result):
        candidates.add(m.group(1))
    for path in candidates:
        if path not in rec.output_files:
            rec.output_files.append(path)


# ---------------------------------------------------------------------------
# Serialisation and persistence
# ---------------------------------------------------------------------------

def _agent_to_dict(a: AgentRecord) -> dict:
    return {
        "agent": a.agent,
        "provider": a.provider,
        "model": a.model,
        "context_sections": a.context_sections,
        "turns": [
            {
                "turn": tr.turn,
                "input_tokens": tr.input_tokens,
                "output_tokens": tr.output_tokens,
                "thinking_tokens": tr.thinking_tokens,
                "cached_tokens": tr.cached_tokens,
                "output_text": tr.output_text,
                "thinking_text": tr.thinking_text,
                "finish_reason": tr.finish_reason,
                "tool_calls": [
                    {
                        "name": tc.name,
                        "args": tc.args,
                        "result_preview": tc.result_preview,
                        "duration_ms": tc.duration_ms,
                        "input_tokens": tc.input_tokens,
                        "output_tokens": tc.output_tokens,
                        "ok": tc.ok,
                    }
                    for tc in tr.tool_calls
                ],
            }
            for tr in a.turns
        ],
        "subagents": [_agent_to_dict(s) for s in a.subagents],
        "output_files": a.output_files,
        "search_queries": a.search_queries,
        "retrieved_sources": a.retrieved_sources,
        # None = grounding does not apply to this agent. The monitor renders the
        # three states differently; do not collapse it to a bool here.
        "grounded": a.is_grounded(),
        "total_input_tokens": a.total_input_tokens(),
        "total_output_tokens": a.total_output_tokens(),
        "total_thinking_tokens": a.total_thinking_tokens(),
        "total_cached_tokens": a.total_cached_tokens(),
        "duration_ms": a.duration_ms,
    }


def _serialize(t: RequestTrace, duration_ms: int) -> dict:
    data = {
        "trace_id": t.trace_id,
        "ts": t.ts,
        "persona": t.persona,
        "user_input": t.user_input,
        "synth_response": t.synth_response,
        "is_proactive": t.is_proactive,
        "source": t.source,
        "duration_ms": duration_ms,
        "pipeline": [_agent_to_dict(a) for a in t.pipeline],
        # Trace-level roll-up, for the one-line header tag only. False means an agent
        # that *can* retrieve did not — the state worth flagging. It is deliberately
        # NOT `any(has_tool_calls())`: see AgentRecord.is_grounded().
        "grounded": _trace_grounded(t),
        # The Book (plan 1.6): what started this request, and its code steps timed. The
        # scheduler's own job key wins over a job the caller bound.
        "journal_id": getattr(t, "journal_id", None),
        "exchange_id": getattr(t, "exchange_id", None),
        "job": getattr(t, "scheduled_job", None) or getattr(t, "job", None),
        "steps": list(getattr(t, "steps", None) or []),
        "outcome": "ok",
    }
    if getattr(t, "inputs", None):
        data["inputs"] = list(t.inputs)
    if getattr(t, "parent_trace_id", None):
        data["parent_trace_id"] = t.parent_trace_id
    annotations = getattr(t, "annotations", None)
    if annotations:
        data["annotations"] = annotations
    return data


def _walk_agents(agents: list[AgentRecord]):
    for a in agents:
        yield a
        yield from _walk_agents(a.subagents)


def _trace_grounded(t: RequestTrace) -> bool | None:
    """True if every retrieval-capable agent retrieved something; False if any did not.

    None when no agent in the pipeline performs retrieval at all — the ordinary case,
    and one the monitor must not render as a warning. Most conversations never touch a
    live source and there is nothing wrong with that.
    """
    states = [a.is_grounded() for a in _walk_agents(t.pipeline)]
    applicable = [s for s in states if s is not None]
    if not applicable:
        return None
    return all(applicable)


def _write(data: dict, persona: str | None) -> None:
    if persona:
        traces_dir = ROOT / "data" / "personas" / persona / "traces"
    else:
        traces_dir = ROOT / "data" / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    trace_file = traces_dir / f"{date_str}.jsonl"
    with open(trace_file, "a") as f:
        f.write(json.dumps(data, ensure_ascii=False) + "\n")
