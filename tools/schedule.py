"""
tools/schedule.py — agent-writable scheduled jobs.

The scheduler daemon reads two files. `config/personas/{p}/scheduler.yaml` holds
the user's own standing jobs — morning brief, evening close, check-in cadence.
This module owns the other one: `data/personas/{p}/schedules.yaml`, written by
agents.

**They are deliberately separate files.** `scheduler.yaml` is gitignored config,
hand-copied Mac → VM. An agent writing into it on the VM would be destroyed the
next time the user copied their own edited copy across — silently, with no error,
and only noticed weeks later when something failed to fire.

## What belongs here, and what does not

A scheduled job wakes an agent and runs a full pipeline session (~$0.025, ~25s).
That cost is worth paying only when something must be *judged* at the time:

    "every 2 days, check rainfall and raise watering only if it has been dry"

It is not worth paying for anything with a fixed time and no judgement:

    "pay the credit card on the 15th"  → a calendar event; free, and visible in
                                         the user's own calendar app

So: fixed timing goes to `write_calendar_event`. Conditions go here.

## Why obligations are not jobs

Tracking is free; waking up is not. Twenty obligations each polling themselves
daily would be ~$15/month and twenty interruptions. The intended shape is a small
number of sweeps that read *all* tracked obligations at once, with individual
obligations living as data. Cost then stays flat whether five things are tracked
or five hundred — which is what the caps below enforce.

**That data is the task ledger (`tools/obligations.py`), since 2026-10-23** — not
`write_agent_config`, which this paragraph used to name. A recurring thing the user
has to do (water the plants every three days, gym three times a week, a bill each
month) is an `open_task` habit or interval: code records each completion and stops
asking when it is done. The live `plant_watering_check` job is what the other shape
costs — a prompt with "last watered Aug 4" frozen into it, firing daily, raised 27
times in a month after the plants had been watered. So a recurring job is answered
with a pointer to the ledger (never a refusal: the one-off `at=` reminder is the
only timed push this system has, and nothing here touches it).
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timedelta
from pathlib import Path

import yaml

from core.persona import persona_data_dir

# Caps. The scheduler polls every 30 seconds and an agent can create jobs
# autonomously, so without a ceiling this is a system that can schedule itself
# into a runaway. Refusals name what to drop rather than failing silently —
# hitting the cap is meant to force a decision, not to be worked around.
MAX_AGENT_JOBS = 6
MIN_INTERVAL_MINUTES = 360      # 6h; anything more frequent belongs in a daily sweep
MAX_LIVE_REMINDERS = 10         # concurrent user-facing; the number that forces triage

VALID_NOTIFICATIONS = {"terminal", "push", "both", "none"}


def _schedules_path() -> Path:
    return persona_data_dir() / "schedules.yaml"


def _load() -> dict:
    path = _schedules_path()
    if not path.exists():
        return {}
    try:
        return yaml.safe_load(path.read_text()) or {}
    except yaml.YAMLError:
        return {}


def _save(data: dict) -> None:
    write_schedules(data)


def _path_for(persona: str | None) -> Path:
    return _schedules_path() if persona is None else persona_data_dir(persona) / "schedules.yaml"


def read_schedules(persona: str | None = None, *, strict: bool = False) -> dict:
    """The persona's agent-written jobs, as stored (name -> job dict).

    persona None is the bound persona. Missing file -> {}. A file that is empty, not a mapping,
    or (non-strict) unreadable / invalid YAML -> {}. strict=True raises OSError / yaml.YAMLError
    instead, for the caller that must tell "none" from "unreadable"."""
    from tools.store_files import read_yaml_dict
    # strict: a non-mapping file is unreadable, so the weekly-review check keeps "assume one
    # exists, never offer twice" (12-17 Fable review, finding 3)
    return read_yaml_dict(_path_for(persona), strict=strict, non_mapping_is_error=strict)


def schedules_mtime(persona: str | None = None) -> float:
    """Last-modified time of the jobs file; 0.0 when it is missing or cannot be stat'ed."""
    try:
        return _path_for(persona).stat().st_mtime
    except OSError:
        return 0.0


def write_schedules(data: dict, persona: str | None = None) -> None:
    """Replace the persona's jobs file with `data` (mode 600, directory created)."""
    path = _path_for(persona)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.dump(data, default_flow_style=False, sort_keys=False,
                              allow_unicode=True))
    os.chmod(path, 0o600)


def _slug(name: str) -> str:
    out = "".join(c if c.isalnum() else "_" for c in name.strip().lower())
    return "_".join(filter(None, out.split("_")))[:60]


def _turn_has_user_words() -> bool:
    """True only when the current turn provably carries the user's own words (a bound turn
    whose `user_turn` is set). Unbound — a script, a scheduler job — is False, the safe
    direction: no card is raised and the reminder waits for quiet hours to end. Never raises."""
    try:
        from tools.turn_context import current
        turn = current()
        return bool(turn is not None and turn.get("user_turn"))
    except Exception:  # noqa: BLE001
        return False


def write_schedule(
    name: str,
    prompt: str,
    agent: str = "coordinator",
    interval_minutes: int | None = None,
    at: str = "",
    notification: str = "push",
    user_facing: bool = True,
    reason: str = "",
    created_by: str = "agent",
    day: str = "",
    time: str = "",
    session: str = "",
) -> str:
    """
    Create or replace a scheduled job.

    Args:
        name:             Short identifier, e.g. "water_plants_check".
        prompt:           What the agent is asked when it wakes.
        agent:            Which agent runs. "coordinator" makes it a visible
                          conversation; a specialist name makes it a background
                          analysis run.
        interval_minutes: For a repeating job. Minimum 360 (6h).
        at:               For a one-off. ISO datetime, e.g. "2026-08-04T14:00:00".
                          Fires once and deletes itself.
        notification:     terminal | push | both | none
        user_facing:      True if this surfaces to the user; counts against the
                          live-reminder cap.
        reason:           Why this exists. Shown in list_schedules.
        created_by:       "agent" or "user".
        day, time:        For a weekly job at a fixed time: a full weekday name and HH:MM
                          (ranking Part B phase 3). The scheduler already registers this shape
                          (`schedule.every().<day>.at(time)`); an interval of a week would count
                          from every daemon restart and, with deploys more often than weekly,
                          never fire.
        session:          "weekly_review" marks the job as the user's weekly review, so the turn
                          it opens is a scheduled session (core/orchestrator.py `session_kind`).
                          Weekly jobs only; the only value accepted.

    Returns:
        Confirmation, or an explanatory refusal.
    """
    key = _slug(name)
    if not key:
        return "Error: name must contain at least one alphanumeric character."
    if not str(prompt).strip():
        return "Error: prompt is required — it is what the agent is asked when it wakes."

    if notification not in VALID_NOTIFICATIONS:
        return f"Error: notification must be one of {sorted(VALID_NOTIFICATIONS)}."

    day = str(day or "").strip().lower()
    time = str(time or "").strip()
    weekly = bool(day or time)
    if sum((bool(interval_minutes), bool(at), weekly)) != 1:
        return ("Error: give exactly one of interval_minutes (repeating), at (one-off ISO "
                "datetime), or day + time (weekly at a fixed time).")
    if weekly:
        from core.scheduler import DAY_NAMES
        if day not in DAY_NAMES:
            return (f"Error: day must be a full weekday name (monday…sunday), got {day!r}.")
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", time):
            return f"Error: time must be HH:MM (24-hour), got {time!r}."
        # A weekly job inside quiet hours is skipped by the scheduler's gate every week — it
        # would never fire, and nothing would say so (Fable diff review #9). Refused here, with
        # the window named, so the user can pick another time.
        try:
            from datetime import time as _dtime
            from core.scheduler import _load_config, time_in_quiet_hours
            qcfg = _load_config()
            hh, mm = (int(x) for x in time.split(":"))
            if time_in_quiet_hours(qcfg, _dtime(hh, mm)):
                q = qcfg.get("quiet_hours") or {}
                return (f"Error: {time} is inside the user's quiet hours ({q.get('start', '')}–"
                        f"{q.get('end', '')}), when no scheduled session runs — it would never "
                        f"fire. Ask them for a time outside that window.")
        except Exception:  # noqa: BLE001 — unreadable quiet hours: the gate decides at fire time
            pass
    session = str(session or "").strip().lower()
    if session and session != "weekly_review":
        return "Error: session may only be \"weekly_review\"."
    if session and not weekly:
        return "Error: a weekly_review session needs day and time."

    entry: dict = {
        "enabled": True,
        "agent": agent,
        "prompt": str(prompt).strip(),
        "notification": notification,
        "user_facing": bool(user_facing),
        "created_by": created_by,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "reason": str(reason).strip() or "(no reason recorded)",
    }

    if weekly:
        entry["day"] = day
        entry["time"] = time
        entry["one_off"] = False
        if session:
            entry["session"] = session
    elif at:
        try:
            when = datetime.fromisoformat(at)
        except ValueError:
            return f"Error: 'at' must be ISO format (YYYY-MM-DDTHH:MM:SS), got '{at}'."
        if when <= datetime.now():
            return (f"Error: '{at}' is in the past. The system clock says "
                    f"{datetime.now().isoformat(timespec='seconds')}.")
        entry["at"] = when.isoformat(timespec="seconds")
        entry["one_off"] = True
    else:
        try:
            interval = int(interval_minutes)
        except (TypeError, ValueError):
            return "Error: interval_minutes must be a whole number of minutes."
        if interval < MIN_INTERVAL_MINUTES:
            return (
                f"Error: minimum interval is {MIN_INTERVAL_MINUTES} minutes (6h); "
                f"{interval} was requested. Each wake-up runs a full session. "
                f"Anything needing checking more often than four times a day "
                f"belongs in a daily sweep that reads all obligations at once, "
                f"not in its own job."
            )
        entry["interval_minutes"] = interval
        entry["one_off"] = False

    # Overnight permission. 2026-08-15 (Mike): a one-off the user asked for at 06:00
    # must not be held until 07:00 — but an agent-invented job never wakes anyone.
    # 2026-10-29 (Mike): the permission is no longer granted automatically. The user
    # confirms it on a card that says the time is inside their own quiet hours;
    # without that tap the reminder still comes, when quiet hours end — the one-off
    # loop in core/scheduler.py holds it rather than deleting it. Only the card's
    # approval (allow_in_quiet_hours, server-side) sets `respect_quiet_hours: false`.
    # Recurring jobs never qualify: an interval job has no single fire time to
    # consent to, and a blanket exemption is not a permission.
    # Who asked is decided in code as well as by the argument ([DB-1029-18], live 2026-11-28):
    # "remind me at 6:45 to …" at 06:15 was written with created_by left at its "agent" default,
    # so no card was raised and the user was silently held to 07:00. A one-off user-facing
    # reminder written on a turn carrying the user's own words is treated as theirs for this
    # question. That stays safe for an agent-invented one-off, because the card IS the consent:
    # nothing fires inside quiet hours unless the user taps approve.
    user_asked = created_by == "user" or (
        bool(entry.get("one_off")) and bool(user_facing) and _turn_has_user_words())
    quiet_window = None
    if entry.get("one_off") and user_asked:
        try:
            from core.scheduler import _load_config, time_in_quiet_hours
            cfg = _load_config()
            if time_in_quiet_hours(cfg, when.time()):
                quiet_window = cfg.get("quiet_hours") or {}
        except Exception:
            # Never let the overnight question fail the write. Without the flag the
            # job waits until quiet hours end, which is the safe direction.
            pass

    data = _load()
    replacing = key in data

    if not replacing:
        agent_jobs = sum(1 for v in data.values()
                         if v.get("created_by") == "agent" and not v.get("one_off"))
        if created_by == "agent" and not entry["one_off"] and agent_jobs >= MAX_AGENT_JOBS:
            existing = ", ".join(
                k for k, v in data.items()
                if v.get("created_by") == "agent" and not v.get("one_off")
            )
            return (
                f"Error: at the limit of {MAX_AGENT_JOBS} recurring agent-created "
                f"jobs. Delete one before adding another — existing: {existing}. "
                f"Consider whether this belongs in an existing sweep instead."
            )

        live = sum(1 for v in data.values()
                   if v.get("enabled") and v.get("user_facing"))
        if entry["user_facing"] and live >= MAX_LIVE_REMINDERS:
            return (
                f"Error: {MAX_LIVE_REMINDERS} user-facing reminders are already "
                f"live, which is the ceiling. Something must be dropped or "
                f"demoted before another is promoted. Use list_schedules to see "
                f"them, then delete_schedule the least important, or set "
                f"user_facing false to track this without surfacing it."
            )

    data[key] = entry
    _save(data)

    # Raised after the save: the approval edits this entry, so it must exist first.
    disturb_note = ""
    if quiet_window is not None:
        start, end = quiet_window.get("start", ""), quiet_window.get("end", "")
        at_hm = entry["at"][11:16]
        disturb_note = (f" {at_hm} is inside the user's own quiet hours ({start}–{end}), so "
                        f"as set it comes when they end, at {end}.")
        try:
            from tools import confirm
            card = confirm.request(
                "allow_quiet_hours", {"name": key, "at": entry["at"]},
                f"Wake you at {at_hm}?\nThat's inside your quiet hours ({start}–{end}). "
                f"Approve and the reminder comes at {at_hm}; otherwise it waits until {end}.")
            if card.get("status") == "PENDING_CONFIRMATION":
                disturb_note += (f" A card in the app asks them to approve {at_hm}. Tell them "
                                 "they would be interrupting their own quiet hours, and that "
                                 "the reminder is set either way.")
        except Exception:
            pass

    when_str = (f"once at {entry['at']}" if entry["one_off"]
                else f"every {entry['day']} at {entry['time']}" if entry.get("day")
                else f"every {entry['interval_minutes']} minutes")
    verb = "Replaced" if replacing else "Scheduled"
    # Keyed on the arguments, not on the prompt's wording: a recurring job is the shape that
    # nagged; a one-off `at=` reminder is the only timed push there is and is never questioned.
    ledger_note = ""
    if not entry["one_off"] and not entry.get("session"):
        ledger_note = (" Note: if this tracks whether something gets done — watering, a bill, "
                       "a habit — it belongs in the task ledger instead (open_task, kind habit "
                       "or interval), where each completion is recorded and it stops asking once "
                       "done. A recurring job fires regardless of what the user has done.")
    return (f"{verb} '{key}' — {when_str}, runs {agent}, "
            f"notification {notification}.{disturb_note}{ledger_note}")


def allow_in_quiet_hours(name: str, at: str, confirm_token: str = "") -> str:
    """
    Let one user-requested reminder fire inside quiet hours — the approval half of the
    card `write_schedule` raises (2026-10-29, Mike). Called only by `tools/confirm.execute()`
    from `POST /confirm`; no model holds this tool. The args are the job's name and its
    fire time, so an approval cannot be spent on a reminder that has since moved.
    """
    from tools import confirm
    ok, why = confirm.consume(confirm_token, "allow_quiet_hours", {"name": name, "at": at})
    if not ok:
        return f"Error: {why}"
    data = _load()
    job = data.get(name)
    if not isinstance(job, dict) or job.get("at") != at:
        return "Error: that reminder has been changed or has already fired — nothing was changed."
    job["respect_quiet_hours"] = False
    job["quiet_hours_approved_at"] = datetime.now().isoformat(timespec="seconds")
    _save(data)
    return f"The reminder will come at {at[11:16]}, inside your quiet hours, as you approved."


def list_schedules() -> str:
    """
    List every agent-written scheduled job with its provenance.

    Not a convenience. Agents create these autonomously, so without a way to see
    what exists the user gets notifications with no means of finding out where
    they came from or switching them off.
    """
    data = _load()
    if not data:
        return "No agent-written schedules. (User's own jobs live in scheduler.yaml.)"

    agent_jobs = sum(1 for v in data.values()
                     if v.get("created_by") == "agent" and not v.get("one_off"))
    live = sum(1 for v in data.values() if v.get("enabled") and v.get("user_facing"))

    lines = [
        f"{len(data)} scheduled job(s). "
        f"Recurring agent-created: {agent_jobs}/{MAX_AGENT_JOBS}. "
        f"Live user-facing: {live}/{MAX_LIVE_REMINDERS}.",
        "",
    ]
    for key, v in sorted(data.items()):
        when = (f"once at {v['at']}" if v.get("one_off")
                else f"every {v['day']} at {v.get('time')}" if v.get("day")
                else f"every {v.get('interval_minutes')} min")
        state = "enabled" if v.get("enabled") else "disabled"
        facing = "user-facing" if v.get("user_facing") else "internal"
        lines.append(f"- {key} — {when}, {v.get('agent')}, {state}, {facing}")
        lines.append(f"    created by {v.get('created_by')} on "
                     f"{v.get('created_at', 'unknown')}: {v.get('reason', '')}")
    return "\n".join(lines)


def delete_schedule(name: str) -> str:
    """
    Delete a scheduled job.

    Removes the trigger, not the history. A job definition is a mechanism; the
    record that it fired lives in the logs. Calendar events, by contrast, are
    records and are never deleted this way.
    """
    key = _slug(name)
    data = _load()
    if key not in data:
        available = ", ".join(sorted(data)) or "none"
        return f"No schedule named '{key}'. Existing: {available}."
    removed = data.pop(key)
    _save(data)
    # The input journal (Mark 3 plan § 4): a deletion made in conversation is a control entry.
    from tools import input_journal
    input_journal.control(None, "schedule_deleted", name=key, reason=removed.get("reason"))
    return (f"Deleted '{key}' ({removed.get('reason', 'no reason recorded')}). "
            f"{len(data)} schedule(s) remain.")


WRITE_SCHEDULE_SCHEMA = {
    "name": "write_schedule",
    "description": (
        "Create a recurring or one-off scheduled job that wakes an agent to check "
        "something.\n\n"
        "Use this ONLY when something must be judged at the time and is not a "
        "single thing the user has to do — 'weekly, check whether exercise logging "
        "has gone quiet'. Each wake-up runs a full session, so it costs real money "
        "and real time.\n\n"
        "Something the user has to do, once or repeatedly (water the plants every "
        "3 days, gym 3 times a week, a monthly bill), is a task: open_task. Its "
        "completions are recorded and it stops asking once done; a job does not.\n\n"
        "A one-off reminder at a set time ('remind me at 10:00 to call the bank') "
        "is still a job here — use `at`.\n\n"
        "Do NOT use this for anything with a fixed time and no judgement involved. "
        "'Pay the credit card on the 15th' and 'dentist at 2pm' are calendar "
        "entries — use write_calendar_event, which costs nothing to run and shows "
        "up in the user's own calendar.\n\n"
        "Do NOT create one job per tracked obligation. Tracked obligations live "
        "in the task ledger (open_task), which every session already reads; "
        "twenty self-polling jobs cost twenty sessions a day.\n\n"
        "Limits: 6 recurring agent-created jobs, minimum 6h interval, 10 "
        "concurrent user-facing reminders. Hitting a limit means something must "
        "be dropped — that is deliberate."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Short identifier, e.g. 'water_plants_check'."},
            "prompt": {"type": "string", "description": "What the agent is asked when it wakes."},
            "agent": {
                "type": "string",
                "description": (
                    "Which agent runs. 'coordinator' produces a visible conversation "
                    "with the user; a specialist name (e.g. 'logistics') runs a "
                    "background analysis that writes its own outputs."
                ),
            },
            "interval_minutes": {
                "type": "integer",
                "description": "Repeating job: minutes between runs. Minimum 360 (6h). Omit for a one-off.",
            },
            "at": {
                "type": "string",
                "description": "One-off job: ISO datetime, e.g. '2026-08-04T14:00:00'. Fires once, then deletes itself. Omit for recurring.",
            },
            "day": {
                "type": "string",
                "description": "Weekly job at a fixed time: a full weekday name, e.g. 'sunday'. Give with time; omit interval_minutes and at.",
            },
            "time": {
                "type": "string",
                "description": "Weekly job: HH:MM, 24-hour, e.g. '18:30'.",
            },
            "session": {
                "type": "string",
                "description": "Only 'weekly_review', and only for the user's weekly review conversation they asked for (a weekly job). Omit otherwise.",
            },
            "notification": {
                "type": "string",
                "description": "terminal | push | both | none. Use 'none' for internal checks that should stay silent unless they find something.",
            },
            "user_facing": {
                "type": "boolean",
                "description": "True if this surfaces to the user. Counts against the 10-reminder ceiling. Set false for background checks.",
            },
            "reason": {
                "type": "string",
                "description": "Why this exists, in one line. Shown to the user when they ask what is scheduled.",
            },
        },
        "required": ["name", "prompt"],
    },
}

LIST_SCHEDULES_SCHEMA = {
    "name": "list_schedules",
    "description": (
        "List every scheduled job with when it runs, who created it and why. "
        "Use before creating a new one to check nothing similar already exists, "
        "when a limit has been hit to decide what to drop, and whenever the user "
        "asks what is scheduled or where a notification came from."
    ),
    "input_schema": {"type": "object", "properties": {}, "required": []},
}

DELETE_SCHEDULE_SCHEMA = {
    "name": "delete_schedule",
    "description": (
        "Delete a scheduled job by name. Use when the user asks to stop a "
        "recurring prompt, when a limit forces a choice, or when the reason for "
        "a job has passed. Removes the trigger only — the record that it fired "
        "stays in the logs."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "Identifier of the schedule to delete."},
        },
        "required": ["name"],
    },
}
