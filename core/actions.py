"""
core/actions.py — did this request change anything, and did it work?

One question, answered from the trace and nowhere else. The Synthesizer used to
receive the Coordinator's *directives* and the specialists' *prose*, and nothing
about which tools actually ran — so on 2026-08-10 it told Mike an email to
Cathrine was "sent" when `relationships` had aborted before ever calling
`send_email`. Nothing in its context could have contradicted the prose.
[DB-0810-13]; diagnosis in
archive/plans/db081013_action_provenance_design_2026-08-15.md.

This is the same shape as the retrieval-provenance line built for the fabricated
sources incident (core/orchestrator.py `SOURCES (N retrieved)` /
`[RETRIEVAL: NONE]`): Python generates it from what the runtime observed, so it is
**evidence rather than a claim**. No model is asked whether an action happened.

Two design points that are load-bearing:

1. **Actions are not tool calls.** A line listing `search_contacts` and
   `list_tasks` would repeat the `is_grounded()` mistake documented at
   core/trace.py:107-118 — an agent that called `write_log` is *active*, not
   grounded, and an agent that read the calendar has not changed it. Reads are
   excluded here, in one place, so no agent file has to know the difference.
2. **Failures are louder than silence.** A `send_email` that was attempted and
   failed is precisely the Cathrine case, and it is more informative to the
   Synthesizer than an empty line.

Scope is the **request**, not the agent. `pop_agent()` does not restore the prior
thread-local `current_agent` ([DB-0810-02]), so a nested `run_subagent` can
misattribute a call to the wrong specialist — "which specialist sent it" is not
reliable today, "was it sent at all this request" is. Do not add per-agent
attribution here until [DB-0810-02] is fixed.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# The classification. Every tool in core/orchestrator.py's register_tools()
# handlers dict appears in exactly one of these two sets, and
# tests/test_action_provenance.py fails if a new one appears in neither.
# ---------------------------------------------------------------------------

# State-changing: after this ran, the world (or the user's data) is different.
# Mike's scoping decision, 2026-08-15: the class, not send_email — calendar
# create/move/delete, contact writes, log writes, obligations, schedules.
ACTION_TOOLS: frozenset[str] = frozenset({
    # Messaging
    "send_email",
    # send_calendar_invite mails an invitation to a real attendee (tools/mail.py:707).
    # It sends the user's words to a third party and cannot be recalled — the most
    # clearly outward-facing tool in the fleet, and it shipped 2026-09-07 unclassified.
    # Found 2026-09-18 by the test below, not by anyone reading the file.
    "send_calendar_invite",
    # Calendar
    "write_calendar_event", "update_calendar_event", "delete_calendar_event",
    # Contacts / CRM
    "write_contact", "log_interaction",
    # merge_contacts archives one record into another; import_contacts_file creates many.
    # Both change stored contact state, so both are actions the user would otherwise do
    # by hand. Added 2026-08-18 — they shipped 08-18 unclassified, and an unclassified
    # state-changing tool runs without appearing on the ACTIONS line, which is exactly
    # the [DB-0810-13] failure this module exists to prevent.
    # unmerge_contacts reverses a merge from the pre-merge snapshot — state-changing
    # in both directions, so it is an action like the merge it undoes. [DB-0822-03].
    "merge_contacts", "unmerge_contacts", "import_contacts_file",
    # apply_crm_proposals writes the accepted rows into the contact store behind the
    # batch confirm gate (tools/crm_sweep.py:918) — the model maps the user's words to
    # ledger ids and never supplies a value, but the write is real. Added 2026-09-03;
    # it had been unclassified since the sweep shipped, which is the same gap the two
    # tools above were added to close.
    "apply_crm_proposals",
    # Commitments and scheduled jobs
    # The task ledger (2026-10-23; replaced open/close/reopen_obligation). update_task covers
    # done, dismissed, reschedule and note — every one changes the record.
    "open_task", "update_task",
    # The day planner (2026-10-24): the user's stated day shape, and a request to rework today.
    "set_day_shape", "request_replan", "answer_event",
    # Ranking Part B phase 2 (2026-11-23): the user's yes/no/another day to a protected-time
    # question — it lets a task into their time, or defers it.
    "answer_ask",
    # Ranking Part B phase 3 (2026-11-23): the user's own words about how it is going (regret,
    # how things feel, overload, nagging, satisfaction), appended to their signals file — a
    # persisted record of what they said, so an action on the same reading as
    # record_wisdom_response. Nothing downstream should tell the user it was "done".
    "record_signal",
    # Goal network part B (eb07241, 2026-11-24): the user's words on looking forward to something,
    # or how it turned out, kept with a 1–5 read (tools/satisfaction.py) — a persisted record of
    # what they said, so an action on the same reading as record_signal.
    "note_expectation",
    # Routine pause (2026-10-26): what runs in the user's check-ins changes until resumed.
    "pause_routine", "resume_routine",
    # The in-app interview (2026-10-27): pausing or finishing it changes where her next
    # message goes and whether proactive sessions hold — her state, so an action.
    "pause_interview", "finish_interview",
    "write_schedule", "delete_schedule",
    # A taught intake rule permanently changes what mail the user sees — a standing
    # config write behind the confirm gate, and unambiguously an action.
    "teach_intake",
    # record_horizon_item files a finding into the horizon ledger [DB-0822-09]. Classified
    # as an action on the same reading as write_quality_event: it persists a record, and the
    # honest failure direction here is over-reporting a name Mike can query rather than a
    # silent write. It is bookkeeping about what to SHOW, not a change to the user's own
    # data, so nothing downstream should describe it to the user as something that was done.
    "record_horizon_item",
    # request_build files a durable ticket on the VM. Classified as an action on
    # the same reading as record_horizon_item: it persists a record, and the
    # honest failure direction is over-reporting a name Mike can query rather
    # than a silent write. Nothing downstream should describe it to the user as
    # something that was *done* — request_build explicitly did not build
    # anything. (`answer_interview_item` sat beside it until 2026-09-24: the
    # interview now happens in the build session, in chat, with Mike in front
    # of it, so there is no tool to classify.)
    "request_build",
    # Logs, journal, wisdom — the user asks for these directly ("log that")
    "write_log", "write_quality_event",
    "write_journal", "write_archive",
    # The user's logs: an entry, a new log, a change kept with its history, an archive.
    "write_data_object", "amend_data_object",
    # plan_project queues a sized goal for the planner — a persisted record. Unclassified
    # since it shipped 2026-11-21 (goal–task network phase 2); found 2026-11-22.
    "plan_project",
    "write_wisdom", "merge_wisdom_entries",
    # record_wisdom_response stores the user's reaction to an observation, keeping their
    # pushback VERBATIM (tools/wisdom.py:808). It persists their own words and changes what
    # the store says about them, so it is an action on the same reading as write_wisdom —
    # not a read that happens to leave a trace. Unclassified since 2026-09-05.
    "record_wisdom_response",
    # retire_wisdom_entries removes a remembered fact from the store (archived, not destroyed)
    # when the user asks Metatron to forget it — granted to the Synthesizer 2026-12-01.
    "retire_wisdom_entries",
    "write_insight_report",
    # Goals, config, identity
    "write_goals", "update_goal",
    "write_config", "write_agent_config",
    "write_persona", "write_profile",
    "write_wishes",
    # Analysis artefacts that persist
    "write_baseline_period", "write_retrospective",
    "create_semantic_anchor", "write_aspirational_baseline",
    "write_context_tracker",
})

# Read-only: looks something up, computes, or fetches. Nothing persists.
# `run_subagent` / `run_model_conference` are dispatch plumbing — the actions
# taken *inside* a subagent are recorded on its own trace record and counted
# there, so counting the dispatch itself would double-count nothing useful.
# `generate_emergency_card` formats stored data into a string and writes nothing
# (tools/wishes.py:119).
READ_TOOLS: frozenset[str] = frozenset({
    "read_log", "read_goals", "read_journal", "read_journal_range",
    "read_data_object", "list_data_objects", "read_wisdom",
    # read_plan / read_day_plan only look up; both unclassified since they shipped
    # (2026-11-21 goal–task phase 2; the day planner) — found 2026-11-22.
    "read_plan", "read_day_plan",
    "find_duplicate_wisdom", "search_memory", "read_context_tracker",
    # search_conversations reads the conversation JSONL and advances no cursor —
    # unlike read_intake_queue below, it leaves no presentation state behind.
    "search_conversations",
    "get_log_window", "read_recent_insights",
    "list_routines",
    "read_baseline_periods", "get_baseline_context",
    "shuffled_null_score", "score_against_anchors",
    "run_subagent", "run_model_conference",
    "read_contact", "list_contacts", "search_contacts", "get_tone_shape",
    "read_agent_config", "read_profile",
    "read_wishes", "generate_emergency_card",
    "read_calendar", "check_calendar_conflicts",
    "get_weather", "get_environmental_snapshot", "get_pollen_forecast",
    "get_tfl_status", "get_flight_status", "get_travel_time",
    "get_regional_transit_info", "find_places",
    "list_schedules", "list_tasks",
    "fetch_url", "read_email",
    # lookup_public_fact (2026-11-23, ranking Part B phase 2) asks the Research Agent one public
    # fact through the code guard; it changes nothing but its own daily count.
    "lookup_public_fact",
    # fetch_rendered is fetch_url with a headless browser for JS-heavy pages — it reads
    # the outside world and changes nothing. Added 2026-08-18 alongside the two above.
    "fetch_rendered",
    # read_intake_queue advances that domain's cursor — bookkeeping about what has been
    # shown, same class as read_email's BODY.PEEK avoidance of \Seen: presentation
    # state, not world state. Nothing a user would call "something the tool did".
    "read_intake_queue",
})

# Fallback for a tool registered after this file was last updated. The test
# above is the real guard; this is what happens if it is ignored. An unknown
# tool is reported as an action, not dropped: over-reporting shows Mike a name he
# can query, under-reporting is the silent failure this whole file exists to fix.
_READ_PREFIXES = ("read_", "get_", "list_", "search_", "find_", "check_", "fetch_")


def is_action(tool_name: str) -> bool:
    """Does calling this tool change state? Reads are False."""
    if tool_name in ACTION_TOOLS:
        return True
    if tool_name in READ_TOOLS:
        return False
    return not tool_name.startswith(_READ_PREFIXES)


def is_classified(tool_name: str) -> bool:
    """False when `is_action` is guessing from the name rather than knowing."""
    return tool_name in ACTION_TOOLS or tool_name in READ_TOOLS


# ---------------------------------------------------------------------------
# Line generation
# ---------------------------------------------------------------------------

_HEADER = (
    "ACTIONS EXECUTED THIS REQUEST — generated by the system from the tool calls "
    "that actually ran. This is a record of what happened, not a claim by any agent."
)

_NONE = (
    f"[{_HEADER}]\n"
    "NONE — nothing was sent, saved, scheduled, created, moved or deleted this "
    "request. Only lookups ran, or no tools at all."
)


def _walk(agents):
    for a in agents:
        yield a
        yield from _walk(getattr(a, "subagents", []) or [])


# Designed refusals (Stage 2, core/orchestrator.dispatch_tool's pre-call refusals). Not failures:
# nothing went wrong, the system declined the write on purpose, and nothing was written. Shown
# on their own row so the reply never apologises for a save nobody asked for — and never
# claims one happened (build-time amendment 1). Keyed on the refusal's exact opening, which
# core/orchestrator.py builds from these constants.
NO_WORDS_REFUSAL = ("Error: not recorded — this session carries no words from the user, so "
                    "nothing from it is written. Report what you found instead.")
CLARIFY_REFUSAL = ("Error: not recorded — this turn is waiting for the user's answer to a "
                   "question. Ask it; nothing is recorded or sent until they answer.")
_DESIGNED_REFUSALS = (
    (NO_WORDS_REFUSAL[:60], "not recorded (scheduled session)"),
    (CLARIFY_REFUSAL[:60], "not recorded (waiting on the user's answer)"),
)


def designed_refusal(tc_or_preview) -> str | None:
    """The ACTIONS label for a designed pre-call refusal, or None for anything else."""
    preview = (tc_or_preview if isinstance(tc_or_preview, str)
               else str(getattr(tc_or_preview, "result_preview", "")))
    for prefix, label in _DESIGNED_REFUSALS:
        if preview.startswith(prefix):
            return label
    return None


def _failed(tc) -> bool:
    """A tool call that did not do what it was asked.

    `ok` is False only when dispatch itself raised or the arguments would not
    bind (core/orchestrator.py:1390-1415). A tool that returns the string
    "Error: ..." from its own body — a CardDAV rejection, a missing contact —
    still records ok=True, so the result has to be read as well. Same test as
    `_failed_tool_calls()`, which reports upward for the same reason.
    """
    if not getattr(tc, "ok", True):
        return True
    return str(getattr(tc, "result_preview", "")).startswith("Error")


# A gated call is neither of the two states this file used to have. tools/confirm.py
# returns these statuses INSTEAD of performing the action: the tool ran, it did not
# fail, and nothing happened. [DB-0829-01], live 2026-08-29 — `send_email` raised the
# confirm gate at 13:00, was reported here as `send_email — completed` to both the
# Synthesizer and the journal (journalctl 13:00:18), and Mike declined the send five
# minutes later. "Completed" is the one word this line must never apply to an action
# the user has not yet approved, because the whole point of the block is that it is
# read as evidence rather than as a claim.
_NOT_PERFORMED_STATUSES = ("PENDING_CONFIRMATION", "DECLINED_RECENTLY")


def _gated(tc) -> bool:
    """A tool call the confirm gate intercepted — nothing was performed.

    Read from the tool's own returned status, not from the confirmation store: the
    store is shared mutable state that a later turn can drain, while the trace record
    is what this request actually observed. Matched as a substring because the status
    arrives inside a JSON payload (`{"status": "PENDING_CONFIRMATION", ...}`) that
    core/trace.py truncates to 800 characters — the status is the first field, so the
    truncation cannot hide it.
    """
    preview = str(getattr(tc, "result_preview", ""))
    return any(s in preview for s in _NOT_PERFORMED_STATUSES)


def action_provenance_block(trace, extra: list[str] | None = None) -> str:
    """The ACTIONS block for one request, ready to paste into Synthesizer input.

    Always returns a block, including when nothing ran: an absent line would be
    indistinguishable from "no information", which is the state that produced the
    false confirmation in the first place.

    `extra`: rows for things code did this request off the tool trace — the user's logs
    (core/orchestrator.py _data_object_action_rows): a log started by code, an entry queued
    for the Diarist's thread. Without them the line said NONE while the logs block said
    "started", and synthesizer.md's "absent means it did not happen" made the two disagree
    (Fable review, 2026-11-22). Each row states its own status; nothing here infers one.
    """
    extra = [r for r in (extra or []) if r]
    if trace is None:
        return f"[{_HEADER}]\n" + "\n".join(extra) if extra else _NONE

    # (name, failed) → count. Aggregated because three identical calendar writes
    # is one fact, and the args are not echoed: an email body or a journal entry
    # pasted here would cost hundreds of tokens and add nothing the specialist
    # prose does not already carry.
    # Three outcomes, not two: a gated call ran without failing and without doing
    # anything, and collapsing it into either neighbour states something false.
    tally: dict[tuple[str, str], int] = {}
    unclassified: set[str] = set()

    for agent in _walk(getattr(trace, "pipeline", []) or []):
        for turn in getattr(agent, "turns", []) or []:
            for tc in getattr(turn, "tool_calls", []) or []:
                name = getattr(tc, "name", "")
                if not name or not is_action(name):
                    continue
                if not is_classified(name):
                    unclassified.add(name)
                # Order matters: a gated call is checked first because it is the
                # narrower, positively-identified state. `_failed` is the fallback.
                refused = designed_refusal(tc)
                if refused:
                    outcome = refused
                elif _gated(tc):
                    outcome = "gated"
                elif _failed(tc):
                    outcome = "failed"
                else:
                    outcome = "done"
                key = (name, outcome)
                tally[key] = tally.get(key, 0) + 1

    if not tally:
        return f"[{_HEADER}]\n" + "\n".join(extra) if extra else _NONE

    # Failures first, then gated, then completions — the two the Synthesizer most
    # needs to see are the two where it would otherwise tell the user it worked.
    _RANK = {"failed": 0, "gated": 1, "done": 3}
    rows = sorted(tally.items(), key=lambda kv: (_RANK.get(kv[0][1], 2), kv[0][0]))
    lines = []
    for (name, outcome), count in rows:
        times = f" x{count}" if count > 1 else ""
        mark = " (unrecognised tool — reported as an action)" if name in unclassified else ""
        if outcome.startswith("not recorded"):
            lines.append(f"- {name} — {outcome}{times}: nothing was written, by design. It is "
                         f"not a failure; do not mention it to the user{mark}")
        elif outcome == "failed":
            lines.append(f"- {name} — ATTEMPTED AND FAILED{times}: did NOT complete{mark}")
        elif outcome == "gated":
            lines.append(
                f"- {name} — AWAITING THE USER'S APPROVAL{times}: NOT performed. The "
                f"user has not approved it yet and may decline it. Do not report it as "
                f"done, and do not record it anywhere as having happened{mark}")
        else:
            lines.append(f"- {name} — completed{times}{mark}")

    return f"[{_HEADER}]\n" + "\n".join(lines + extra)
