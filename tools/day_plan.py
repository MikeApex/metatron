"""
tools/day_plan.py — the day planner: a plan for the user's day that code keeps current, so the
Synthesizer can say what to do now and next instead of re-deriving it every turn.

WHY THIS EXISTS
---------------
Mike, 2026-10-24: "Metatron's primary mission via Synth is telling the user what to do at any
given moment." Until this, nothing held a plan: the morning brief proposed a sequence that lived
only in that one reply, and the Synthesizer could not even see the calendar. Plan, decisions and
the Fable review (twelve findings, all closed): archive/plans/day_planner_plan_2026-10-24.md.

THREE OWNERS, NO COPIES
-----------------------
The task ledger (tools/obligations.py) owns what must be done and whether it was. The calendar
owns commitments. This module owns WHEN — and only that. A plan block carries a ref (a ledger
occurrence id, a calendar uid, or a generated id like `meal:lunch`) and a time; its status is read
from the ledger when the plan is rendered, never stored. The plan keeps, per ref, an opaque
digest and the score it was placed with — enough for the gate to see *what* changed (review
R1-3), and nothing that could be read back as task state or re-raise a closed task.

WHAT CODE DOES, AND WHAT A MODEL DOES
-------------------------------------
"Code does as much as possible" (Mike, Q11). Code builds the skeleton (calendar events, travel,
meals, wind-down, protected time), scores the tasks, fills the free time, validates every plan,
repairs it as the day moves, and derives the nudge and check suggestions. A model (the
`day_planner` agent, Stage B) only refines the fill on a reshuffle — and its output is validated
by the same code; any failure keeps the code plan.

THE GATE
--------
Every read recomputes the digests and classifies the difference against the LIVE ledger: nothing
changed → the stored plan; timing moved or a task was done → a code repair; the day's contents or
what matters changed → a reshuffle (code now; model-refined once `reshuffle_model` is on, off the
reply path).

WHERE A NETWORK CALL MAY RUN (review R1-8, V1-N1)
-------------------------------------------------
1. A background calendar refresh, single-flight, started by any read that finds the snapshot
   stale — never awaited.
2. A synchronous fetch, boxed at 3 s, only after Metatron itself wrote the calendar this turn.
3. Nowhere else. A reply or a poll never waits on a CalDAV REPORT or a route lookup.

Every thread this module starts binds the persona first (`_spawn_bound`, review V2-N1).

Files: data/personas/{p}/day_plan/ — plan_YYYY-MM-DD.json, state.json, log.jsonl,
travel_cache.json. Written by code only, 0600, under an fcntl lock held for file I/O only.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import logging
import os
import re
import threading
import time as _time
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta
from pathlib import Path

from core.persona import persona_data_dir, persona_scope, resolve_persona

logger = logging.getLogger(__name__)

_VERSION = 1


# --- config, clock ---------------------------------------------------------------------------

def _cfg():
    from tools import day_plan_config as C
    return C


def _flag(name: str) -> bool:
    try:
        return _cfg().flag(name)
    except Exception:  # noqa: BLE001
        return False


def _limit(name: str):
    return _cfg().limit(name)


def _O():
    import tools.obligations as O
    return O


def _now() -> datetime:
    """The ledger's clock — persona-local, naive. One clock for the ledger and the plan, so a
    test that moves one moves both."""
    return _O()._now()


def _today() -> date:
    return _O()._today()


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M")


def _dt(value) -> datetime | None:
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


# --- files and the lock ----------------------------------------------------------------------

def _dir(persona: str | None = None) -> Path:
    return persona_data_dir(persona) / "day_plan"


def _plan_path(day: date, persona: str | None = None) -> Path:
    return _dir(persona) / f"plan_{day.isoformat()}.json"


def _state_path(persona: str | None = None) -> Path:
    return _dir(persona) / "state.json"


def _log_path(persona: str | None = None) -> Path:
    return _dir(persona) / "log.jsonl"


def _travel_path(persona: str | None = None) -> Path:
    return _dir(persona) / "travel_cache.json"


def _read_json(path: Path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}.{threading.get_ident()}")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str))
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)


@contextmanager
def _locked(persona: str | None = None, wait_ms: int | None = None):
    """The plan lock, across processes (the server repairs at turn time, the scheduler ticks).
    Held for file I/O only — never across a network or model call (review V1-N3).

    `wait_ms=None` blocks; otherwise it tries for that long and yields False if it could not get
    the lock, so the reply path can render the stored plan and write nothing."""
    d = _dir(persona)
    d.mkdir(parents=True, exist_ok=True)
    fh = open(d / ".lock", "a+")
    got = False
    try:
        if wait_ms is None:
            fcntl.flock(fh, fcntl.LOCK_EX)
            got = True
        else:
            deadline = _time.monotonic() + wait_ms / 1000.0
            while True:
                try:
                    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    got = True
                    break
                except OSError:
                    if _time.monotonic() >= deadline:
                        break
                    _time.sleep(0.01)
        yield got
    finally:
        if got:
            try:
                fcntl.flock(fh, fcntl.LOCK_UN)
            except OSError:
                pass
        fh.close()


def _load_state(persona: str | None = None) -> dict:
    s = _read_json(_state_path(persona), {})
    return s if isinstance(s, dict) else {}


def _log(event: str, persona: str | None = None, **fields) -> None:
    """One content-free row: ids, counts, timings — never task words."""
    row = {"at": _now().isoformat(timespec="seconds"), "event": event, **fields}
    try:
        path = _log_path(persona)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
        os.chmod(path, 0o600)
    except Exception:  # noqa: BLE001 — the log never breaks a plan
        pass


# --- threads ---------------------------------------------------------------------------------

def _spawn_bound(fn, *args, name: str = "worker") -> threading.Thread:
    """Start `fn(*args)` on a daemon thread bound to the CALLER's persona (review V2-N1).

    Identity is thread-local and fail-closed (core/persona.py), so it is resolved here, on the
    spawning thread, and bound inside the worker as its first act. A failure is logged to the
    plan log, not only to the server's — a dead refresh must be visible where the plan is."""
    persona = resolve_persona(None)

    def run():
        with persona_scope(persona):
            try:
                fn(*args)
            except Exception as exc:  # noqa: BLE001
                logger.warning(f"[day_plan] {name} failed: {exc}")
                _log(f"{name}_failed", error=type(exc).__name__)

    t = threading.Thread(target=run, name=f"day_plan_{name}", daemon=True)
    t.start()
    return t


# --- the calendar snapshot -------------------------------------------------------------------

_REFRESHING: set[str] = set()
_REFRESH_LOCK = threading.Lock()

# A meeting link is not a place anyone travels to.
_ONLINE_RE = re.compile(r"https?://|zoom|teams\.microsoft|meet\.google|webex|whereby|"
                        r"microsoft teams|google meet|\bonline\b|\bvirtual\b", re.IGNORECASE)
# "Lunch with Victoria" is an appointment with someone, not the user's own lunch break (R2-7).
_WITH_RE = re.compile(r"\bwith\s+\S", re.IGNORECASE)


def _ignore_titles() -> list[str]:
    try:
        import yaml
        path = Path(__file__).resolve().parent.parent / "config" / "modules" / \
            "calendar_reconcile.yaml"
        data = yaml.safe_load(path.read_text()) or {}
        return [str(x).strip().lower() for x in data.get("ignore_titles") or [] if str(x).strip()]
    except Exception:  # noqa: BLE001
        return ["lunch", "commute", "focus time", "break", "travel"]


def _normalise(events: list[dict]) -> list[dict]:
    """Calendar rows → one instance per occurrence: local-naive start/end, all-day flag, whether
    it is the user's own block (a calendar "Lunch" or "Focus time") and whether it is somewhere
    to travel to. Cancelled events are dropped."""
    from tools.scheduling import _instances, _is_all_day, _parse_dt
    own_words = _ignore_titles()
    out = []
    for ev in events or []:
        if str(ev.get("status") or "").upper() == "CANCELLED":
            continue
        for inst in _instances(ev):
            start, end = _parse_dt(inst.get("start", "")), _parse_dt(inst.get("end", ""))
            if start is None:
                continue
            if end is None or end <= start:
                end = start + timedelta(minutes=30)
            title = str(inst.get("title") or "").strip()
            low = title.lower()
            all_day = _is_all_day(inst) or (start.time() == time(0, 0)
                                            and end - start >= timedelta(hours=23))
            # iCalendar TEXT escapes commas and semicolons ("The Ledger Building\, West India
            # Quay"); a route lookup wants the address as written.
            loc = re.sub(r"\\([,;\\])", r"\1", str(inst.get("location") or "")).replace("\\n", ", ").strip()
            place = loc if loc and not _ONLINE_RE.search(loc) else ""
            # The user's own block only on its plain title — never one with a place or another
            # person in it (R2-7: "Lunch with Victoria" was read as a lunch break and got no travel).
            own = None if (place or _WITH_RE.search(title)) else next(
                (w for w in own_words if w and (low == w or low.startswith(w + " ")
                                                or low.startswith(w + " — "))), None)
            out.append({
                "uid": str(inst.get("uid") or ""),
                "key": f"{inst.get('uid')}@{start.isoformat()}",
                "title": title, "start": start.isoformat(), "end": end.isoformat(),
                "location": place, "all_day": bool(all_day), "own": own,
                "read_only": bool(inst.get("read_only")),
                # Which calendars it is on, by collection id and by name (R2-5, review N1).
                "calendars": [str(c) for c in inst.get("calendars") or []],
                "calendar_ids": [str(c) for c in inst.get("calendar_ids") or []],
            })
    out.sort(key=lambda e: e["start"])
    return out


def _fetch(day: date, persona: str | None) -> dict:
    """One CalDAV read of today and tomorrow (and the day after, for an evening draft that runs
    past midnight), every calendar the account exposes — read-only. Plan § 5.1: the planner is
    the one unattended reader whose whole job is the real day, so it widens deliberately."""
    from tools.caldav import _query_events
    raw = _query_events(day.isoformat(), (day + timedelta(days=2)).isoformat(),
                        persona=persona, calendars="all")
    if not isinstance(raw, dict) or raw.get("error"):
        return {"error": str((raw or {}).get("error") or "no response")[:200]}
    if raw.get("connected") is False:
        # No calendar connected (a new user — multi-user plan § 4.8, Stage 1.13): a SUCCESSFUL,
        # empty read, not a failure. Stored as one, it gets `fetched_at` and so the normal
        # freshness window; stored as an error it had no `fetched_at`, read as stale on every
        # tick and re-fetched each time, and carried a calendar error the user cannot act on.
        # Not "ok" either: `_discovery_ok` must not treat this as a poll that saw every calendar.
        return {"events": [], "discovery": "not_connected"}
    # Whether every calendar was looked for: only then can one be "new since setup" (review N1).
    return {"events": _normalise(raw.get("events") or []),
            "discovery": str(raw.get("discovery") or "ok")[:80]}


def refresh_snapshot(persona: str | None = None) -> dict:
    """Fetch and store the snapshot. Runs off the reply path (a background thread or a tick)."""
    persona = resolve_persona(persona)
    day = _today()
    t0 = _time.monotonic()
    got = _fetch(day, persona)
    with _locked(persona):
        state = _load_state(persona)
        snap = state.get("snapshot") or {}
        previous = None if snap.get("fetched_at") is None else dict(snap)
        if got.get("error"):
            snap.update(error=got["error"], failed_at=_now().isoformat(timespec="seconds"))
        else:
            snap = {"fetched_at": _now().isoformat(timespec="seconds"), "day": day.isoformat(),
                    "events": got["events"], "discovery": got.get("discovery", "ok")}
        state["snapshot"] = snap
        state.pop("calendar_dirty", None)
        _write_json(_state_path(persona), state)
    if not got.get("error") and got.get("discovery") != "not_connected":
        _journal_calendar_changes(persona, previous, snap)
    _log("snapshot", persona, ok=not got.get("error"),
         events=len(got.get("events") or []), ms=int((_time.monotonic() - t0) * 1000))
    return got


_CAL_FIELDS = ("uid", "title", "start", "end", "location", "all_day", "calendar_ids")


def _calendar_changes(previous: dict | None, current: dict) -> dict:
    """What changed between two snapshots, by occurrence key (`uid@start`).

    The snapshot covers a rolling window (today to the day after tomorrow), so an occurrence that
    simply ages out of the front is not a removal, and one first seen because the window reached
    it is `in_view`, not `added` — a reader can tell a real change from the window moving."""
    def keyed(snap: dict | None) -> dict:
        return {e.get("key"): e for e in (snap or {}).get("events") or [] if e.get("key")}

    def slim(e: dict) -> dict:
        return {k: e.get(k) for k in _CAL_FIELDS}

    old, new = keyed(previous), keyed(current)
    old_day = (previous or {}).get("day") or ""
    old_end = ""
    if old_day:
        try:
            old_end = (date.fromisoformat(old_day) + timedelta(days=2)).isoformat()
        except ValueError:
            old_end = ""
    new_day = current.get("day") or ""
    added, in_view, removed, changed = [], [], [], []
    for k, e in new.items():
        if k in old:
            before, after = slim(old[k]), slim(e)
            if before != after:
                changed.append({"before": before, "after": after})
        elif previous is None or not old_end or str(e.get("start") or "") < old_end:
            added.append(slim(e))
        else:
            in_view.append(slim(e))
    for k, e in old.items():
        if k not in new and str(e.get("end") or e.get("start") or "") > new_day:
            removed.append(slim(e))
    return {k: v for k, v in (("added", added), ("in_view", in_view), ("removed", removed),
                              ("changed", changed)) if v}


def _journal_calendar_changes(persona: str | None, previous: dict | None, current: dict) -> None:
    """The input journal (Mark 3 plan § 4, D19): the calendar is a pointer — each event's CalDAV
    uid — plus what changed. A read that changed nothing writes nothing."""
    try:
        changes = _calendar_changes(previous, current)
    except Exception:  # noqa: BLE001 — the journal never costs the refresh
        logger.error("[input_journal] WRITE FAILED — calendar diff for persona=%r", persona,
                     exc_info=True)
        return
    if not changes:
        return
    from tools import input_journal
    input_journal.calendar(persona, changes, window={
        "day": current.get("day"), "previous_day": (previous or {}).get("day"),
        "first_read": previous is None})


def _snapshot_age_minutes(state: dict) -> float | None:
    at = _dt((state.get("snapshot") or {}).get("fetched_at"))
    if at is None:
        return None
    return (_now() - at).total_seconds() / 60.0


def _refresh_in_background(persona: str) -> bool:
    """Single-flight per process: a second stale read while one refresh runs starts nothing.
    Afterwards the plan is rebuilt so the next read finds it current."""
    with _REFRESH_LOCK:
        if persona in _REFRESHING:
            return False
        _REFRESHING.add(persona)

    def work():
        try:
            refresh_snapshot(persona)
            current(persona, reason="calendar refreshed")
        finally:
            with _REFRESH_LOCK:
                _REFRESHING.discard(persona)

    try:
        with persona_scope(persona):
            _spawn_bound(work, name="refresh")
    except Exception:  # noqa: BLE001
        with _REFRESH_LOCK:
            _REFRESHING.discard(persona)
        return False
    return True


def note_calendar_write(persona: str | None = None) -> None:
    """Called by tools/caldav.py after Metatron wrote, moved or deleted an event. Marks this turn
    (so the reply's plan re-fetches inside the 3 s box) and the state (so the next tick does)."""
    try:
        from tools.turn_context import current as _turn
        turn = _turn()
        if turn is not None:
            turn["calendar_written"] = True
    except Exception:  # noqa: BLE001
        pass
    try:
        p = resolve_persona(persona)
        with _locked(p, wait_ms=200) as got:
            if got:
                state = _load_state(p)
                state["calendar_dirty"] = True
                _write_json(_state_path(p), state)
    except Exception:  # noqa: BLE001
        pass


def _calendar_written_this_turn() -> bool:
    try:
        from tools.turn_context import current as _turn
        turn = _turn()
        return bool(turn and turn.get("calendar_written"))
    except Exception:  # noqa: BLE001
        return False


def _boxed_fetch(persona: str) -> bool:
    """The one synchronous fetch (rule 2): after a calendar write this turn, boxed. On timeout
    the background refresh is left running and the stale snapshot is used."""
    done = threading.Event()

    def work():
        try:
            refresh_snapshot(persona)
        finally:
            done.set()

    with persona_scope(persona):
        _spawn_bound(work, name="boxed_fetch")
    return done.wait(timeout=float(_limit("calendar_fetch_timeout_seconds") or 3))


# --- location and travel ---------------------------------------------------------------------

def _zone_coords(name: str, persona: str | None) -> str | None:
    """A known place's public position as "lat,lon" — a zone or a saved place (data-objects
    phase 3: through `known_places()`, so arriving at a saved place moves the start point
    instead of falling back to home). Code-only: it feeds the routing call, never a prompt."""
    try:
        from tools.location import place_named
        p = place_named(name, persona)
        if p:
            return f"{float(p['lat'])},{float(p['lon'])}"
    except Exception:  # noqa: BLE001
        pass
    return None


def _place_label(zone: str, persona: str | None) -> str:
    """"the gym" for a zone; a saved place by its own name ("Bianco 43", never "the bianco
    43" — review 2026-11-26 #15a)."""
    try:
        from tools.location import place_named
        p = place_named(zone, persona)
        if p and p.get("source") == "place":
            return p["name"]
    except Exception:  # noqa: BLE001
        pass
    return f"the {zone}"


def _local_stamp(value) -> datetime | None:
    """A transitions-log stamp as local-naive. Client stamps arrive as UTC 'Z' strings stored
    verbatim, server stamps as local-naive (tools/location.py) — both are normalised here."""
    dt = _dt(str(value or "").replace("Z", "+00:00"))
    if dt is None:
        return None
    if dt.tzinfo is not None:
        try:
            from zoneinfo import ZoneInfo
            from tools.ambient import _get_timezone
            tz = _get_timezone()
            dt = dt.astimezone(ZoneInfo(tz)) if tz else dt.astimezone()
        except Exception:  # noqa: BLE001
            dt = dt.astimezone()
        dt = dt.replace(tzinfo=None)
    return dt


def _start_point(persona: str | None, day: date) -> tuple[str | None, str]:
    """Where the day starts from: the zone the user is in if they arrived there today, else
    home, else nowhere known."""
    try:
        from tools.location import current_zone
        cz = current_zone(persona) or {}
        entered = _local_stamp(cz.get("entered_at"))
        if cz.get("zone") and cz["zone"] != "away" and entered and entered.date() >= day:
            coords = _zone_coords(cz["zone"], persona)
            if coords:
                return coords, cz["zone"]
    except Exception:  # noqa: BLE001
        pass
    home = _zone_coords("home", persona)
    return (home, "home") if home else (None, "")


def _travel_minutes(origin: str, dest: str, mode: str, arrive: datetime,
                    persona: str | None, allow_lookup: bool) -> tuple[int, bool]:
    """(minutes, estimated). Cached per (origin, destination, mode, date, hour) and capped per
    day — Google Routes is billed per request and no spend meter sees it (plan § 12). A lookup
    happens only off the reply path (`allow_lookup`)."""
    assumed = int(_limit("travel_assumed_minutes") or 30)
    key = f"{origin}|{dest}|{mode}|{arrive.date().isoformat()}|{arrive.hour:02d}"
    cache = _read_json(_travel_path(persona), {})
    hit = (cache.get("entries") or {}).get(key)
    if hit is not None:
        return int(hit["minutes"]), bool(hit.get("estimated"))
    if not allow_lookup:
        return assumed, True
    day_key = _today().isoformat()
    counts = cache.get("counts") or {}
    if int(counts.get(day_key, 0)) >= int(_limit("travel_lookups_per_day") or 60):
        return assumed, True
    from tools.routing import get_travel_time
    route = get_travel_time(origin, dest, mode=mode, arrive_by=arrive.strftime("%Y-%m-%dT%H:%M"))
    counts[day_key] = int(counts.get(day_key, 0)) + 1
    journeys = (route or {}).get("journeys") or []
    minutes, estimated = (int(journeys[0]["duration_minutes"]), False) if journeys else (assumed, True)
    entries = {k: v for k, v in (cache.get("entries") or {}).items()
               if k.split("|")[3] >= day_key}      # entries expire at the day boundary
    entries[key] = {"minutes": minutes, "estimated": estimated}
    try:
        with _locked(persona):
            _write_json(_travel_path(persona), {"entries": entries,
                                                "counts": {day_key: counts[day_key]}})
    except Exception:  # noqa: BLE001
        pass
    _log("travel_lookup", persona, ok=not estimated)
    return minutes, estimated


# --- candidates and the score (plan § 5.2) ---------------------------------------------------

def _digest(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:12]


def _ramp(t: dict, due: date, today: date, table: dict, w: dict) -> int:
    """How far a deadline has climbed toward its due-day weight (2026-11-22, ranking § 16 —
    Mike: "with something so important, it's vital that it's not left to the last minute").

    Until then a deadline gained nothing until the day before (+15) and the day itself (+30), so a
    vital step due in four days scored as low as a chore and was never placed early. It now climbs
    in a straight line from where its window starts (eligible_from, else the day it was opened) to
    the full due-day weight, over at most `ramp_days`: a vital task half-way through its window
    has half its due-day weight, a missable one climbs only to its own (smaller) due-day weight.
    The basic shape only — how steeply which kinds of thing climb, and what they may never push
    aside (family time), is the ranking interview's (§ 16 Part B)."""
    span_max = int(w.get("ramp_days", 0) or 0)
    top = int(table.get("due_today", 0))
    if span_max <= 0 or top <= 0:
        return 0
    _O_ = _O()
    start = _O_._d(t.get("eligible_from")) or _O_._d(str(t.get("created_at") or "")[:10])
    span = max(1, min(span_max, (due - start).days if start else span_max))
    left = (due - today).days
    if left >= span:
        return 0
    return int(round(top * (span - left) / span))


def _score(t: dict, v: dict, today: date, goals: dict, w: dict) -> int:
    O = _O()
    pri = t.get("priority")
    if pri in (w.get("priority") or {}):
        base = int(w["priority"][pri])
    else:
        g = goals.get(str(t.get("goal_id") or ""))
        # A goal's own priority, when it was taken on at one (or is an obligation — 2026-11-22,
        # ranking § 16): what the user ranked it at reaches every task that serves it.
        gp = O._goal_priority(g) if g else None
        if gp in (w.get("priority") or {}):
            base = int(w["priority"][gp])
        else:
            base = int((w.get("goal") or {}).get(
                "essential" if g and g.get("essential") is True else ("linked" if g else "none"), 15))
    dyn = 0
    kind, state = t.get("kind"), v.get("state")
    if kind == "deadline":
        due = O._d(t.get("due"))
        # Judged vital only (2026-11-22): an unjudged task scores as missable — the back burner —
        # until the agent that opened it, or tools/task_judge.py, says otherwise.
        vital = O.stakes_of(t) == "vital"
        table = w.get("vital" if vital else "missable") or {}
        if state == "lapsed":
            dyn += int(table.get("lapsed", 0))
        elif due and due < today:
            dyn += int(table.get("overdue", 0))
        elif due and due == today:
            dyn += int(table.get("due_today", 0))
        elif due:
            fixed = int(table.get("due_tomorrow" if due == today + timedelta(days=1)
                                  else "in_lead", 0))
            dyn += max(fixed, _ramp(t, due, today, table, w))
    elif kind == "habit" and O._month_window(t):
        # A monthly habit with days of the month is a recurring deadline (review F4): overdue
        # after its last day, due on it.
        table = w.get("vital" if O.stakes_of(t) == "vital" else "missable") or {}
        if state == "overdue":
            dyn += int(table.get("overdue", 0))
        elif state == "due_today" and v.get("sort", (9,))[0] == 1:
            dyn += int(table.get("due_today", 0))
        else:
            dyn += int((w.get("habit") or {}).get("planned_day", 0))
    elif kind == "habit":
        hw = w.get("habit") or {}
        q = v.get("quota") or {}
        if (t.get("every") or "day") == "day":
            dyn += int(hw.get("daily", 0))
        if q.get("planned"):
            dyn += int(hw.get("planned_day", 0))
        if q.get("at_risk"):
            dyn += int(hw.get("at_risk", 0))
    elif kind == "interval" and state in ("due_today", "overdue"):
        dyn += int(w.get("interval_due", 0))
    # A habit linked to the medication profile is weighted by the profile's criticality (only
    # `required`); the name net stays for the rest — O.is_required_dose, shared with is_essential.
    if O.is_required_dose(t):
        dyn += int(w.get("medication", 0))
    return base + dyn


def _candidates(today: date, persona: str | None) -> list[dict]:
    """What may be placed today: what the user's Today list shows — overdue, due today, today's
    habits, a weekly or monthly quota on a planned day or its last chance — plus lapsed one-offs
    (placed low). Never `waiting` — someone else's move.

    The Today list's own rule, `_on_todays_list`, and not the head layer's wider Now (round 2,
    R2-3): on 10-25 the two-day lead put two tasks due Monday on Sunday's plan, and undated ones
    beside them. Mike: "these are FOR Monday … Metatron should focus attention on the present."
    One definition of today for the list and the plan, so they cannot disagree.

    Under `ranking_v2` (ranking Part B, § 10 R3) today is wider and ordered by the regret of
    delay: `_candidates_v2`. Off, this is Part A exactly."""
    if _flag("ranking_v2"):
        return _candidates_v2(today, persona)
    from tools.day_shape import shape_for
    O = _O()
    goals = O._goal_index()
    w = _cfg().score_weights()
    shape = shape_for(today, persona)
    out = []
    for raw in O._load(persona):
        t = O._norm(raw)
        if t.get("status") != "open" or t.get("kind") == "waiting":
            continue
        v = O._view(t, today)
        # "in_window": any day up to its date (Mike, 2026-10-27) — a candidate every day of its
        # window, placed only where there is room, and a must-do only on its last day.
        if not ((v.get("actionable") and O._on_todays_list(t, v))
                or v.get("state") in ("lapsed", "in_window")):
            continue
        out.append(_entry(t, v, today, shape, goals, _score(t, v, today, goals, w)))
    out.sort(key=lambda c: (-c["score"], str(c.get("due") or "9999"), c["minutes"]))
    return out


def _entry(t: dict, v: dict, today: date, shape: dict, goals: dict, score: int,
           stakes: str | None = None) -> dict:
    """One candidate, as the fill, the validator and the gate read it. `stakes` — the stakes to
    show and test for vital (Part A's stored value, or ranking v2's derived one)."""
    from tools.day_shape import activity_of
    O = _O()
    default_minutes = int(_limit("default_task_minutes") or 30)
    activity, attrs = activity_of(t, shape)
    target = O._habit_target(t) if t.get("kind") == "habit" else 1
    copies = 1
    if t.get("kind") == "habit" and (t.get("every") or "day") == "day":
        occ = (t.get("occurrences") or {}).get(O._period("day", today)[0]) or {}
        copies = max(1, target - int(occ.get("done") or 0))
    g = goals.get(str(t.get("goal_id") or "")) or {}
    vital_read = O.stakes_of(t) if stakes is None else stakes
    return {
        "ref": v["occ"], "task_id": t["id"], "what": t["what"], "kind": t.get("kind"),
        "domain": str(t.get("domain") or "").lower(), "state": v.get("state"),
        "minutes": int(t.get("minutes") or default_minutes),
        "length_known": bool(t.get("minutes")),
        "essential": O.is_essential(t, goals) and v.get("state") != "in_window",
        "stakes": t.get("stakes") if stakes is None else stakes,
        "after": t.get("after"), "before": t.get("before"),
        # A step of a plan or a prep for an event: code places it, no reshuffle (R5).
        "step": bool(t.get("part_of") or t.get("prep_for")),
        "vital": ((t.get("kind") == "deadline" or bool(O._month_window(t)))
                  and vital_read == "vital"),
        "due": t.get("due"), "zone": t.get("zone"), "copies": copies,
        # What kind of activity it is, and what that needs (plan § 18.3): where it may go.
        "activity": activity, "device": bool(attrs.get("device")),
        "heavy": attrs.get("concentration") == "heavy", "solo": bool(attrs.get("solo")),
        "attrs": attrs,
        # A daily habit done more than once a day (a medicine twice a day): each dose is its
        # own block, and `copies` is how many are still unrecorded (review S-2).
        "multi": t.get("kind") == "habit" and (t.get("every") or "day") == "day" and target > 1,
        "goal": {k: g.get(k) for k in ("title", "shareable_what") if g.get(k)},
        # Something the user enjoys (ranking § 4.9): placed after effort under ranking_v2.
        "enjoyed": bool(t.get("enjoyed")),
        "score": score,
        "digest": _digest(t.get("status"), v.get("state"), v.get("text"), t.get("due"),
                          t.get("minutes"), t.get("priority"), t.get("stakes"),
                          t.get("goal_id"), t.get("zone"), activity, t.get("before")),
    }


# --- ranking Part B: the regret of delay (ranking_values_plan_2026-11-23 §§ 10–11) -------------

_V2_SKIP = ("blocked", "dormant", "moot", "waiting", "waiting_due")
_LIVE_GOAL = ("active", "not_started", "at_risk")


def _not_started(g: dict, today: date | None = None) -> bool:
    try:
        from tools.goals import not_started
        return not_started(g, today)
    except Exception:  # noqa: BLE001
        return False


def _undated_steps(tasks: list[dict], goals: dict, today: date) -> set[str]:
    """The CURRENT undated step of each active goal (plan § 11a, owed 2): an open one-off with no
    date, linked to a goal that is still live (by `goal_id`, or as a step `part_of` it) — the
    earliest opened per goal, so a goal offers one next thing, not its whole list. Phase 1 never
    offered these (Fable diff review #9: with no date there was nothing to climb toward)."""
    O = _O()
    first: dict[str, tuple[str, str]] = {}
    for t in tasks:
        if t.get("status") != "open" or t.get("kind", "deadline") != "deadline" or t.get("prep_for"):
            continue
        if str(t.get("due") or "").strip() or t.get("real_due"):
            continue
        gid = str(t.get("goal_id") or "") or (str(t.get("part_of") or "")
                                              if str(t.get("part_of") or "") in goals else "")
        g = goals.get(gid)
        if not g or str(g.get("status") or "active") not in _LIVE_GOAL:
            continue
        if _not_started(g, today):
            continue        # a goal starting later offers no next thing yet (§ 19)
        if O._view(t, today).get("state") in _V2_SKIP:
            continue
        key = str(t.get("created_at") or "")
        if gid not in first or key < first[gid][0]:
            first[gid] = (key, t["id"])
    return {tid for _, tid in first.values()}


def _candidates_v2(today: date, persona: str | None, record: dict | None = None) -> list[dict]:
    """Today by the regret of delay (§ 10 R3, R9; Mike, 2026-11-23: "the time should be filled
    with something, or intentionally with nothing").

    (a) The musts: today's list (Part A's `_on_todays_list`) plus anything that must start today
        to be done in time — slack ≤ 0 with the start-late buffer. Placed by absolute cost of
        delay, largest first.
    (b) Advance work, when room remains: upcoming deadlines and the current steps of goals, by
        cost of delay per attention block, above `advance_floor`. Suggested, never a must —
        never essential, so never nudged, never into protected time, and lapsing costs nothing.
        A flexible task inside its window stays a candidate every day of it (Mike, 10-27).
    (c) Time left unfilled is the user's own (`_free_line` says so).
    A neglect clock is a candidate from `next_due`; the curve governs its rank after it.

    `record` (optional) receives {task_id: assessment} for the shadow and the buffer learner."""
    from tools import ranking as RK
    from tools.day_shape import shape_for
    O = _O()
    goals = O._goal_index()
    shape = shape_for(today, persona)
    c = RK.cfg(persona)
    try:
        st = RK.load_state(persona)
    except Exception:  # noqa: BLE001 — no state yet: no learned bias
        st = {}
    bias = RK.bias_of(st, c)
    floor = float(c.get("advance_floor", 10))
    tasks = [O._norm(raw) for raw in O._load(persona)]
    by_id = {t["id"]: t for t in tasks}
    current_steps = _undated_steps(tasks, goals, today)
    try:
        from tools.profile import stated_passions
        passions = stated_passions()
    except Exception:  # noqa: BLE001 — no profile: nothing lifts
        passions = []
    step_factor = float(c.get("undated_step_factor", 0.5))
    out = []
    for t in tasks:
        if t.get("status") != "open" or t.get("kind") == "waiting":
            continue
        v = O._view(t, today)
        state = v.get("state")
        if state in _V2_SKIP:
            continue
        on_list = bool(v.get("actionable") and O._on_todays_list(t, v))
        a = RK.assess(RK.inherit(t, by_id), v, today, c, bias, on_list=on_list, passions=passions)
        if not a["must"] and a.get("due") is None and t["id"] in current_steps:
            # The current undated step of an active goal (plan § 11a, owed 2): no date to climb
            # toward, so a fixed share of its weight — advance work, under the same floor.
            a = {**a, "factor": step_factor, "undated_step": True,
                 "cod": round(a["G"] * a["bearer"] * step_factor, 3)}
        if record is not None:
            record[t["id"]] = a
        advance = False
        if not a["must"]:
            if t.get("kind") != "deadline" or (a.get("due") is None and not a.get("undated_step")):
                continue
            if not (state == "in_window" or a["cod"] >= floor):
                continue
            advance = True
        e = _entry(t, v, today, shape, goals, 0, stakes=RK.stakes_v2(t))
        if advance:
            e["essential"] = False
            e["advance"] = True
        e["v2"] = {**a, "tier": "advance" if advance else "must"}
        out.append(e)
    blocks = RK.attention_blocks(out, c)
    scale = float(c.get("score_scale", 1.0))
    for e in out:
        r = e["v2"]
        r["blocks"] = round(blocks.get(e["ref"], 1.0), 3)
        r["rank"] = round(r["cod"] if r["must"] else r["cod"] / max(1e-6, r["blocks"]), 3)
        e["score"] = int(round(r["cod"] * scale))
    return RK.order(out)


def _hard_first(cands: list[dict], placed: list[dict], unplaced: list[dict], args: tuple,
                lead: list[str] | None = None, guard: dict | None = None,
                quick: list[str] | None = None) -> tuple[list[dict], list[dict]]:
    """Sequence (B7, § 10 R2): selection decided WHAT fits; among what fits, the harder thing goes
    first — heavy concentration, then the longer task. Filled again in that order; kept only if
    it places exactly what selection placed (a reordering may fragment the day — then
    selection's own placement stands). `lead` (phase 2, behind): refs that go before everything
    — the quick wins, then the hard task (§ 11 row 12)."""
    fit = {b.get("ref") for b in placed if b["kind"] == "task"}
    lead = [r for r in (lead or []) if r in fit]
    # The musts keep their place ahead of advance work (Fable diff review #5): hardness orders
    # within a tier, never across one.
    first = sorted((c for c in cands if c["ref"] in fit),
                   key=lambda c: (c["ref"] not in lead,
                                  lead.index(c["ref"]) if c["ref"] in lead else 0,
                                  bool(c.get("advance")), not c.get("heavy"), -int(c["minutes"])))
    rest = [c for c in cands if c["ref"] not in fit]
    quick_refs = set(quick or [])
    first = [{**c, "_lead": True} if c["ref"] in quick_refs else c for c in first]
    p2, u2 = _fill(first + rest, *args, guard=guard)

    def refs(p):
        return sorted(b.get("ref") for b in p if b["kind"] == "task")

    # Exactly what selection placed, or selection's placement stands.
    if refs(p2) == refs(placed):
        return p2, u2
    return placed, unplaced


def _shadow(today: date, persona: str, v1: list[dict], prev: dict | None) -> dict:
    """Phase 1 (§ 4.4, R4): the v2 order beside Part A's, with each term kept apart so the
    comparison can say which one moved a task — and whether v2 would have reshuffled. Code only;
    nothing here changes the plan. Task words stay out: ids and numbers, titles read at report
    time."""
    from tools import ranking as RK
    assessed: dict = {}
    v2 = _candidates_v2(today, persona, record=assessed)
    c = RK.cfg(persona)
    scores = {e["ref"]: e["score"] for e in v2}
    old = ((prev or {}).get("shadow_v2") or {}).get("scores") if prev and \
        prev.get("day") == today.isoformat() else None
    would, why = False, ""
    if old is not None:
        delta = int(c.get("reshuffle_delta", 15))
        steps = {e["ref"] for e in v2 if e.get("step")}
        added = [r for r in scores if r not in old and r not in steps]
        moved = [r for r in scores if r in old and abs(scores[r] - int(old[r])) >= delta]
        if added:
            would, why = True, f"{len(added)} task(s) added"
        elif moved:
            would, why = True, f"{len(moved)} score move(s) ≥ {delta}"
    keys = ("G", "bearer", "shape", "factor", "slack", "needed", "buffer", "blocks", "cod",
            "rank", "tier", "due", "recorded")
    return {
        "v1": [[x["ref"], x["score"]] for x in v1[:15]],
        "v2": [{"ref": e["ref"], "task_id": e["task_id"], **{k: e["v2"].get(k) for k in keys}}
               for e in v2[:15]],
        "scores": scores, "would_reshuffle": would, "why": why,
        "_assessed": assessed,
    }


# --- ranking Part B, phase 2: protected time and "behind" (plan §§ 4.5, 4.10; § 11 rows 10–13) --
# Each acts only with ranking_v2 also on — it reads v2's cost of delay and order — and is
# otherwise SHADOW: `_phase2_trace` writes what it would have done, and nothing a user sees moves.

def _protected_acting() -> bool:
    return _flag("protected_v2") and _flag("ranking_v2")


def _behind_acting() -> bool:
    return _flag("behind_v2") and _flag("ranking_v2")


def _answers_today(st: dict, day: date) -> tuple[dict[str, set], set[str]]:
    """({task id: windows the user said yes to}, {task ids the user kept out}) for `day`."""
    approved: dict[str, set] = {}
    declined: set[str] = set()
    for a in (st.get("asks") or {}).values():
        if not isinstance(a, dict) or a.get("day") != day.isoformat() or not a.get("task_id"):
            continue
        if a.get("answer") == "yes":
            approved.setdefault(a["task_id"], set()).update(a.get("windows") or [a.get("window")])
        else:
            declined.add(a["task_id"])
    return approved, declined


def _guard_for(persona: str, day: date, now: datetime) -> dict:
    from tools import ranking as RK
    try:
        st = RK.load_state(persona)
    except Exception:  # noqa: BLE001 — no state yet: no past intrusions, no answers
        st = {}
    approved, declined = _answers_today(st, day)
    return {"st": st, "c": RK.cfg(persona), "now": now, "approved": approved,
            "declined": declined}


def _ask_digest(persona: str | None, day: date) -> str:
    """Today's answers to protected-time questions — an answer rebuilds the plan (a repair)."""
    from tools import ranking as RK
    try:
        asks = RK.load_state(persona).get("asks") or {}
    except Exception:  # noqa: BLE001
        asks = {}
    return _digest(sorted((k, v.get("answer"), v.get("when")) for k, v in asks.items()
                          if isinstance(v, dict) and v.get("day") == day.isoformat()))


def _late_map(cands: list[dict], assessed: dict[str, dict] | None = None) -> dict[str, str | None]:
    """{task id: its worst grade} for each task out of slack — that cannot be done by its date
    even starting now. Phase 1's slack counts the days left AFTER today, so every task due today
    reads below 0 by its own need; "below 0" for a raise (§ 11 row 13) is therefore slack + 1 < 0
    — today's time included, it still does not fit (plan § 11b)."""
    from tools import ranking as RK
    O = _O()
    out: dict[str, str | None] = {}
    if assessed is None:
        assessed = {c["task_id"]: c["v2"] for c in cands if c.get("v2")}
    tasks = {t["id"]: O._norm(t) for t in O._load()} if assessed else {}
    for tid, a in assessed.items():
        if a.get("slack") is None or float(a["slack"]) + 1.0 >= 0 or tid not in tasks:
            continue
        out[tid] = RK.floor_grade(RK.record_of(tasks[tid], RK.cfg())["costs"])
    return out


def _behind_lead(cands: list[dict], placed: list[dict], persona: str, day: date,
                 order: list[str] | None = None) -> dict:
    """Whether the user is behind and, if so, what the day leads with (§ 11 row 12): the quick
    wins among what selection chose, then the hard task — the top-ranked must. `order` (shadow):
    task ids in v2's order, when the candidates are Part A's."""
    from tools import ranking as RK
    O = _O()
    c = RK.cfg(persona)
    try:
        st = RK.load_state(persona)
    except Exception:  # noqa: BLE001
        st = {}
    tasks = [O._norm(t) for t in O._load(persona)]
    b = RK.behind_state(tasks, day, st, c)
    out = {**b, "hard": None, "quick_wins": [], "lead": []}
    if not b["behind"]:
        return out
    fit = {x.get("ref") for x in placed if x["kind"] == "task"}
    sel = [x for x in cands if x["ref"] in fit]
    # A quick win is a one-off the user would count as done (Fable #4): never a dose or a habit,
    # never advance work.
    wins = [x for x in sel if x.get("kind") == "deadline" and not x.get("advance")]
    if order is not None:
        rank = {tid: i for i, tid in enumerate(order)}
        sel.sort(key=lambda x: rank.get(x["task_id"], len(rank)))
        musts = [x for x in sel if x["task_id"] in rank]
    else:
        musts = [x for x in sel if not x.get("advance")]
    hard = musts[0] if musts else None
    by_id = {t["id"]: t for t in tasks}
    steps = [x for x in cands if hard and x["task_id"] != hard["task_id"]
             and str((by_id.get(x["task_id"]) or {}).get("part_of") or "") == hard["task_id"]]
    qw = RK.quick_wins(wins, hard, c, [x for x in steps if x.get("kind") == "deadline"])
    out.update(hard=hard["task_id"] if hard else None,
               quick_wins=[x["task_id"] for x in qw],
               first_step=bool(qw and qw[0] in steps),
               quick_refs=[x["ref"] for x in qw],
               lead=[x["ref"] for x in qw] + ([hard["ref"]] if hard else []))
    return out


def _phase2_trace(plan: dict, persona: str, cands: list[dict], assessed: dict[str, dict],
                  v2_order: list[str]) -> None:
    """Shadow for whichever of `protected_v2` / `behind_v2` is not acting (R2): what it would have
    done, written to the plan — `shadow_protected`, `shadow_behind` — and kept by `_keep_ranking`.
    Code only; never changes a placement. Ids and numbers, no task words."""
    from tools import ranking as RK
    day = date.fromisoformat(plan["day"])
    now = _dt(plan.get("built_at")) or _now()
    if not _protected_acting():
        try:
            st = RK.load_state(persona)
        except Exception:  # noqa: BLE001
            st = {}
        c = RK.cfg(persona)
        prot = {b["id"]: b for b in plan.get("blocks") or [] if _is_protected(b)}
        rows = []
        for b in plan.get("blocks") or []:
            if b["kind"] != "task" or not b.get("displaced_protected") or b.get("history"):
                continue
            s, e = _dt(b["start"]), _dt(b["end"])
            wins = [w for w in prot.values() if _dt(w["start"]) < e and s < _dt(w["end"])]
            if not wins:
                continue
            a = assessed.get(b.get("task_id")) or {}
            total, parts = 0.0, []
            for w in wins:
                cls = RK.window_class(w)
                cost, k = RK.intrusion_cost(cls, st, now, c, (b.get("task_id"), day.isoformat()))
                total += cost
                parts.append({"window": w["id"], "class": cls, "k": k, "cost": cost})
            cod = float(a.get("cod") or 0.0)
            would = "ask" if (a.get("must") and cod > total) else "keep_out"
            rows.append({"task_id": b.get("task_id"), "at": b["start"], "windows": parts,
                         "cost": round(total, 1), "cod": round(cod, 1),
                         "must": bool(a.get("must")), "would": would,
                         **({"recommend": RK.intrusion_advice(a, day)[0]} if would == "ask" else {})})
        plan["shadow_protected"] = rows
    if not _behind_acting():
        b = _behind_lead(cands, plan.get("blocks") or [], persona, day, order=v2_order)
        late = _late_map(cands, assessed)
        try:
            st = RK.load_state(persona)
        except Exception:  # noqa: BLE001
            st = {}
        slips = (_load_state(persona).get("slips") or {})
        O = _O()
        tasks = [O._norm(t) for t in O._load(persona)]
        raises, weekly = RK.raise_candidates(tasks, slips, late, day, st, RK.cfg(persona),
                                             b["behind"])
        plan["shadow_behind"] = {k: v for k, v in b.items()
                                 if k not in ("lead", "overdue_ids", "quick_refs")} | {
            "raises": [tid for tid, _ in raises], "weekly": weekly,
            "part_a_slips": [tid for tid, _ in _slip_asks(_load_state(persona), day)]}


def _top_for_behind(order: list[str], persona: str) -> str | None:
    """The day's top task as "behind" reads it (§ 11 row 12): the first must that is a one-off
    doable within a day. A habit or a dose stays open after it is done, and a multi-day task is
    open while it is worked on — either would read "skipped" every day (Fable #2)."""
    from tools import ranking as RK
    O = _O()
    free = float(RK.cfg(persona).get("free_minutes_per_day", 120))
    by_id = {t["id"]: O._norm(t) for t in O._load(persona)}
    for tid in order:
        t = by_id.get(tid)
        if t and t.get("kind") == "deadline" and RK._minutes(t) <= free:
            return tid
    return None


def _ask_nudges(plan: dict, intrusions: list[dict], now: datetime, persona: str,
                day: date) -> list[dict]:
    """A protected-time question reaches the user as other asks do — a wake, not only a line
    waiting for them to speak (R5; Fable #3): a nudge an hour before the window, or now if that
    has passed. Only while today's prompt cap has room for it (§ 11 row 13)."""
    from tools import ranking as RK
    try:
        st = RK.load_state(persona)
    except Exception:  # noqa: BLE001
        st = {}
    have, room = RK.prompt_room(st, day, RK.cfg(persona))
    answered = set(st.get("asks") or {})
    out = []
    for x in intrusions:
        if x.get("decision") != "ask" or x["id"] in answered:
            continue
        if x["id"] not in have:
            if room <= 0:
                continue
            room -= 1
        at = max(_round_up(now), (_dt(x["at"]) or now) - timedelta(hours=1))
        out.append({"id": f"nudge:ask:{x['id']}", "kind": "nudge", "at": _iso(at),
                    "ref": x["ref"], "title": x["title"],
                    "why": f"it can only fit in {x['window_title']} today — ask whether it may "
                           f"go there (answer_ask `{x['id']}`)"})
    return out


def _keep_ranking(persona: str, plan: dict, assessed: dict[str, dict], top: str | None) -> None:
    """Part B's per-build state, in one write (inside the plan lock): a task placed in protected
    time is an intrusion (whichever rule placed it — Part A's displacements are real ones too, so
    k is honest the day the flag flips); the day's top must; the buffer learner, live only under
    ranking_v2; phase 2's shadow kept per day. Best effort."""
    from tools import ranking as RK
    try:
        O = _O()
        day = date.fromisoformat(plan["day"])
        now = _dt(plan.get("built_at")) or _now()
        st = RK.load_state(persona)
        c = RK.cfg(persona)
        prot = [b for b in plan.get("blocks") or [] if _is_protected(b)]
        placed = set()
        for b in plan.get("blocks") or []:
            if b["kind"] != "task" or b.get("history"):
                continue
            placed.add(b.get("task_id"))
            if not b.get("displaced_protected"):
                continue
            s, e = _dt(b["start"]), _dt(b["end"])
            w = next((w for w in prot if _dt(w["start"]) < e and s < _dt(w["end"])), None)
            if w is not None:
                RK.note_intrusion(st, RK.window_class(w), b["task_id"], w["id"], day, now, c)
        wake = str((plan.get("window") or {}).get("wake") or "")
        if str(plan.get("built_at") or "") >= wake:
            RK.note_top(st, day, top)
        RK.observe(st, [O._norm(t) for t in O._load(persona)], day, c, assessed,
                   placed={x for x in placed if x}, live=_flag("ranking_v2"))
        if plan.get("shadow_protected"):
            RK.keep_trace(st, day, "protected", {r["task_id"]: r for r in plan["shadow_protected"]})
        if plan.get("shadow_behind") is not None:
            RK.keep_trace(st, day, "behind", plan["shadow_behind"], first=True)
        if plan.get("intrusions"):
            RK.keep_trace(st, day, "intrusions", {x["id"]: x for x in plan["intrusions"]})
        RK.save_state(st, persona)
    except Exception as exc:  # noqa: BLE001 — the ranking state never breaks a plan
        logger.warning(f"[day_plan] ranking state not kept: {exc}")


def _keep_shadow(persona: str, plan: dict, shadow: dict) -> None:
    """Store the first build of the day at or after waking (what the three-morning comparison
    reads). The buffer learner moved to `_keep_ranking` in phase 2: it learns only live. Best
    effort."""
    from tools import ranking as RK
    try:
        day = date.fromisoformat(plan["day"])
        st = RK.load_state(persona)
        wake = str((plan.get("window") or {}).get("wake") or "")
        if str(plan.get("built_at") or "") >= wake:
            RK.keep_shadow(st, day, {"built_at": plan.get("built_at"),
                                     **{k: v for k, v in shadow.items()
                                        if k in ("v1", "v2", "would_reshuffle", "why")}})
        RK.save_state(st, persona)
    except Exception as exc:  # noqa: BLE001 — the shadow never breaks a plan
        logger.warning(f"[day_plan] ranking shadow not kept: {exc}")


# --- the timeline ----------------------------------------------------------------------------
# Placement works on a 5-minute grid from the plan's start to bedtime: simple to reason about,
# exact enough for a day, and it makes "is this run of time free and allowed?" one list scan.

_SLOT = 5
_TASKLIKE = ("task", "break")
_HARD = ("event", "own", "travel", "meal", "task", "break")


def _round_up(dt: datetime) -> datetime:
    dt = dt.replace(second=0, microsecond=0)
    extra = (-dt.minute) % _SLOT
    return dt + timedelta(minutes=extra)


class _Grid:
    def __init__(self, start: datetime, end: datetime):
        self.start = start
        self.n = max(0, int((end - start).total_seconds() // 60) // _SLOT)
        self.busy = [False] * self.n          # hard blocks: events, travel, meals, tasks
        self.task_gap = [False] * self.n      # transitions/breaks: closed to tasks only
        self.task_run = [False] * self.n      # slots holding a task (for the break rule)

    def idx(self, dt: datetime) -> int:
        return int((dt - self.start).total_seconds() // 60) // _SLOT

    def at(self, i: int) -> datetime:
        return self.start + timedelta(minutes=i * _SLOT)

    def mark(self, s: datetime, e: datetime, arr: list) -> None:
        a, b = max(0, self.idx(s)), min(self.n, -(-int((e - self.start).total_seconds() // 60) // _SLOT))
        for i in range(a, b):
            arr[i] = True

    def mask(self, windows: list[tuple[datetime, datetime]]) -> list[bool]:
        m = [False] * self.n
        for s, e in windows:
            self.mark(s, e, m)
        return m


def _windows_of(blocks: list[dict], kind: str) -> list[tuple[datetime, datetime]]:
    return [(_dt(b["start"]), _dt(b["end"])) for b in blocks if b["kind"] == kind]


# --- what an event means for the user (plan § 18.3, R2-5) ------------------------------------

_EVENT_ANSWERS = ("there", "needs_me", "someone_else", "noise")
_MEAL_WORDS = {"breakfast": ("breakfast", "brunch"), "lunch": ("lunch", "brunch"),
               "dinner": ("dinner", "supper")}


def _answers_path(persona: str | None = None) -> Path:
    return _dir(persona) / "event_answers.json"


def _event_answers(persona: str | None = None) -> dict:
    """The user's answers about events: `occurrences` keyed uid@start and `series` keyed uid —
    two maps, because every occurrence of a series shares its uid (review F1). Read in round 2;
    written by `answer_event` once Stage B grants it."""
    data = _read_json(_answers_path(persona), {})
    return data if isinstance(data, dict) else {}


def _discovery_ok(persona: str | None = None) -> bool:
    snap = _load_state(persona).get("snapshot") or {}
    return str(snap.get("discovery") or "ok") == "ok"


def _rule_matches(rule: dict, title: str) -> bool:
    low = title.lower()
    return any(re.search(r"\b" + re.escape(str(w).lower()) + r"\b", low)
               for w in rule.get("match") or [])


def _calendar_role(e: dict, shape: dict, discovery_ok: bool) -> str:
    """mine / family / feed / new. The calendar Metatron writes is always the user's; with no
    roster yet, every calendar is (D1). A calendar the roster has never seen is new — but only on
    a poll whose discovery succeeded, or one PROPFIND hiccup would blank the day (review N1).
    An event on several calendars takes its most-owned role."""
    if not e.get("read_only", False):
        return "mine"
    roster = shape.get("calendars") or {}
    if not roster:
        return "mine"
    ids = e.get("calendar_ids") or []
    roles = [roster[i]["role"] for i in ids if i in roster]
    if not roles:
        return "new" if (ids and discovery_ok) else "mine"
    return next(r for r in ("mine", "family", "feed") if r in roles)


def _triage(e: dict, shape: dict, answers: dict, discovery_ok: bool) -> dict:
    """there / needs_me / someone_else / noise — or `ask` (not known yet) or `new` (its calendar
    is new). Most specific first (review F3): the user's answer about this occurrence, then about
    the series, then a standing rule, then the calendar's role."""
    for store, key in (("occurrences", e["key"]), ("series", e["uid"])):
        a = (answers.get(store) or {}).get(key)
        if isinstance(a, dict) and a.get("answer") in _EVENT_ANSWERS:
            return {"answer": a["answer"], "duty": a.get("duty"), "load": a.get("load") or "full",
                    "source": "answer"}
    for rule in shape.get("event_rules") or []:
        if _rule_matches(rule, e["title"]):
            return {"answer": rule["answer"], "duty": rule.get("duty"),
                    "load": rule.get("load") or "full", "source": "rule"}
    role = _calendar_role(e, shape, discovery_ok)
    return {"answer": {"mine": "there", "family": "ask", "feed": "noise", "new": "new"}[role],
            "load": "full", "source": "calendar"}


def _is_protected(b: dict) -> bool:
    """A region that keeps out what does not fit: a protected window, an unanswered family event
    held for family-compatible tasks (F6), a duty that is family time (childcare)."""
    return b["kind"] in ("protected", "hold") or (b["kind"] == "duty" and bool(b.get("activities")))


def _is_hard(b: dict) -> bool:
    """A block that closes its time to tasks and meals."""
    k = b["kind"]
    if k in ("event", "own"):
        return not b.get("partial")
    if k == "duty":
        return not b.get("activities")
    return k in ("travel", "meal", "task", "break", "routine")


def _clip(s: datetime, e: datetime, spans: list[tuple[datetime, datetime]]) -> list[tuple]:
    out = []
    for a, b in spans:
        lo, hi = max(s, a), min(e, b)
        if lo < hi:
            out.append((lo, hi))
    return out


# --- the skeleton (plan § 5.3, § 18) ---------------------------------------------------------

def _skeleton(day: date, shape: dict, events: list[dict], persona: str | None,
              allow_lookup: bool, plan_start: datetime | None = None,
              answers: dict | None = None, discovery_ok: bool = True
              ) -> tuple[list[dict], list[str], dict]:
    """Events as their triage says, routines, travel, wind-down, protected windows and meals for
    ledger day `day`. Returns (blocks, notes, extra) — extra carries the event keys deliberately
    not shown (`hidden`: noise, a calendar's own focus block) and held back (`held_back`, by
    calendar: a calendar new since setup), so the validator can account for every event, and any
    windows the calendar itself supplied. A meal whose window has closed by `plan_start` is not
    placed — the plan does not claim a lunch nobody recorded (Q8: no assumptions)."""
    from tools.day_shape import OWN_TIME, anchor, window_for
    wake_dt, bed_dt = window_for(day, shape=shape)
    blocks: list[dict] = []
    notes: list[str] = []
    extra: dict = {"hidden": [], "held_back": {}, "windows": []}
    covered: dict[str, datetime] = {}         # meal → when what stands in for it ends
    answers = answers or {}
    family_allows = (shape.get("window_allows") or {}).get("family")
    duties = shape.get("duties") or {}

    def span(a: time, b: time) -> tuple[datetime, datetime]:
        s, e = anchor(day, a, shape["wake"]), anchor(day, b, shape["wake"])
        return s, (e if e > s else e + timedelta(days=1))

    children = [span(a, b) for a, b in shape.get("children_home") or []]

    for e in events:
        s, en = _dt(e["start"]), _dt(e["end"])
        if e.get("all_day") or s is None or en is None or en <= wake_dt or s >= bed_dt:
            continue
        own = e.get("own")
        if own == "focus time":
            extra["windows"].append({"activities": ["focus"], "start": s, "end": en,
                                     "strength": "preferred", "condition": None})
            extra["hidden"].append(e["key"])
            continue
        tri = _triage(e, shape, answers, discovery_ok)
        ans = tri["answer"]
        base = {"ref": e["uid"], "key": e["key"], "title": e["title"], "start": _iso(s),
                "end": _iso(en), "location": e.get("location") or "",
                "calendar": (e.get("calendars") or [""])[0], "triage": tri["source"]}
        if ans == "noise":
            extra["hidden"].append(e["key"])
            continue
        if ans == "new":
            extra["held_back"].setdefault(base["calendar"] or "a new calendar", []).append(e["key"])
            continue
        if ans == "someone_else":
            blocks.append({**base, "id": f"context:{e['key']}", "kind": "context"})
            continue
        if ans == "ask":
            # Not known yet whether it needs the user: its time is held for what may share family
            # time, so no screen work or heavy concentration lands on what may be childcare —
            # neither a false commitment nor false free time (review F6).
            blocks.append({**base, "id": f"hold:{e['key']}", "kind": "hold",
                           "activities": ["family"], "allows": family_allows})
            continue
        if ans == "needs_me":
            duty = str(tri.get("duty") or "needed").strip().lower()
            as_family = (duties.get(duty) or {}).get("as") == "family"
            spans = _clip(s, en, children) if (as_family and children) else [(s, en)]
            if not spans:
                blocks.append({**base, "id": f"context:{e['key']}", "kind": "context",
                               "note": f"no {duty} needed then"})
                continue
            for a, b in spans:
                blk = {**base, "id": f"duty:{e['key']}@{a:%H%M}", "kind": "duty", "duty": duty,
                       "start": _iso(a), "end": _iso(b)}
                if as_family:
                    blk.update(activities=["family"], allows=family_allows)
                blocks.append(blk)
            continue
        blk = {**base, "id": f"event:{e['key']}", "kind": "own" if own else "event"}
        if tri.get("load") == "partial":
            blk["partial"] = True
        blocks.append(blk)
        low = e["title"].lower()
        for meal, words in _MEAL_WORDS.items():
            if own == meal or any(w in low for w in words):
                covered[meal] = max(covered.get(meal, en), en)

    # Routines: a standing block on no calendar. Only something the user is at — a *there*
    # event or a duty — takes its place that day (review F7).
    for r in shape.get("routines") or []:
        s, en = span(r["start"], r["end"])
        if en <= wake_dt or s >= bed_dt:
            continue
        if any(b["kind"] in ("event", "own", "duty") and _dt(b["start"]) < en and s < _dt(b["end"])
               for b in blocks):
            continue
        rid = re.sub(r"[^a-z0-9]+", "-", r["what"].lower()).strip("-") or "routine"
        blocks.append({"id": f"routine:{rid}", "kind": "routine", "ref": f"routine:{rid}",
                       "key": f"routine:{rid}@{_iso(s)}", "title": r["what"], "start": _iso(s),
                       "end": _iso(en), "location": r.get("place") or ""})
        if r.get("covers"):
            covered[r["covers"]] = max(covered.get(r["covers"], en), en)

    # Travel: from wherever the user was last expected to be, to each located event or routine —
    # and home again after one when nothing located follows within two hours (plan § 5.3; Fable
    # diff review S-5: without the way back, a task could start the minute physio ended).
    origin, _name = _start_point(persona, day)
    home = _zone_coords("home", persona)
    prev = origin
    buf = int(shape["departure_buffer_minutes"])
    located = sorted((b for b in blocks if b["kind"] in ("event", "routine")
                      and (b.get("location") or "").strip()), key=lambda b: b["start"])
    for i, b in enumerate(located):
        loc = b["location"].strip()
        if prev and prev.strip().lower() != loc.lower():
            arrive = _dt(b["start"])
            mins, est = _travel_minutes(prev, loc, shape["travel_mode"], arrive, persona,
                                        allow_lookup)
            blocks.append({"id": f"travel:{b['key']}", "kind": "travel", "ref": b["ref"],
                           "for": b["id"], "title": f"travel to {b['title']}",
                           "start": _iso(arrive - timedelta(minutes=mins + buf)),
                           "end": _iso(arrive),
                           "travel": {"minutes": mins, "estimated": est,
                                      "mode": shape["travel_mode"], "buffer": buf}})
        elif not prev:
            notes.append(f"no known starting point for travel to {b['title']}")
        prev = loc
        nxt = located[i + 1] if i + 1 < len(located) else None
        if home and loc.lower() != home and (
                nxt is None or _dt(nxt["start"]) - _dt(b["end"]) >= timedelta(hours=2)):
            leave = _dt(b["end"])
            mins, est = _travel_minutes(loc, home, shape["travel_mode"],
                                        leave + timedelta(minutes=30), persona, allow_lookup)
            blocks.append({"id": f"travel_home:{b['key']}", "kind": "travel", "ref": b["ref"],
                           "for": b["id"], "title": f"travel home from {b['title']}",
                           "start": _iso(leave), "end": _iso(leave + timedelta(minutes=mins)),
                           "travel": {"minutes": mins, "estimated": est,
                                      "mode": shape["travel_mode"], "buffer": 0}})
            prev = home

    wd = int(shape["wind_down_minutes"])
    blocks.append({"id": "wind_down", "kind": "wind_down", "title": "wind down",
                   "start": _iso(bed_dt - timedelta(minutes=wd)), "end": _iso(bed_dt)})

    # Protected windows: kept clear of what does not fit there, not kept empty (ruling 10).
    for w in shape.get("windows") or []:
        if w["strength"] != "protected":
            continue
        s, en = span(w["start"], w["end"])
        name = w["activities"][0]
        blocks.append({"id": f"protected:{name}:{w['start'].strftime('%H%M')}", "kind": "protected",
                       "title": "the user's own time" if name == OWN_TIME else f"{name} time",
                       "start": _iso(s), "end": _iso(en), "activities": list(w["activities"]),
                       "allows": w.get("allows")})

    # Meals: at their stated time, sliding later within their range, else earlier; with no stated
    # time, in the largest free stretch around the middle of the window. A regular meal is never
    # dropped without a word (Mike, 10-25): with no gap it becomes a question at its time.
    grid = _Grid(wake_dt, bed_dt)
    for b in blocks:
        if _is_hard(b):
            grid.mark(_dt(b["start"]), _dt(b["end"]), grid.busy)
    # Where a meal lands inside an event that may itself be the meal — one not yet answered, or
    # one the user is only partly at (the playdate: "that should be asked of the user") — it asks.
    soft = [b for b in blocks if b["kind"] == "hold" or (b["kind"] == "event" and b.get("partial"))]
    meal_end = dict(covered)
    for m in shape["meals"]:
        name = m["name"]
        if name in covered:
            continue
        minutes = int(m["minutes"])
        if m.get("when"):
            first = meal_end.get(m["when"]["meal"])
            ends_by = datetime.combine(day, time.fromisoformat(m["when"]["ends_by"]))
            if first is None or first > ends_by:
                continue
        lo, hi = anchor(day, m["earliest"], shape["wake"]), anchor(day, m["latest"], shape["wake"])
        if hi <= lo:
            hi += timedelta(days=1)
        target = anchor(day, m["target"], shape["wake"]) if m.get("target") else None
        if plan_start is not None:
            if hi <= plan_start + timedelta(minutes=minutes):
                continue
            lo = max(lo, plan_start)
            if target is not None and target < plan_start:
                target = _round_up(plan_start)
        n = max(1, minutes // _SLOT)
        a, z = max(0, grid.idx(lo)), min(grid.n, grid.idx(hi))

        def free(i: int) -> bool:
            return a <= i and i + n <= z and not any(grid.busy[k] for k in range(i, i + n))

        start_i = None
        if target is not None:
            t_i = grid.idx(_round_up(target))
            start_i = next((i for i in list(range(t_i, z - n + 1)) + list(range(t_i - 1, a - 1, -1))
                            if free(i)), None)
        else:
            runs, i = [], a
            while i < z:
                if grid.busy[i]:
                    i += 1
                    continue
                j = i
                while j < z and not grid.busy[j]:
                    j += 1
                if j - i >= n:
                    runs.append((i, j))
                i = j
            if runs:
                i, j = max(runs, key=lambda r: r[1] - r[0])
                start_i = min(max(i, (a + z) // 2 - n // 2), j - n)
        if start_i is None:
            when = _round_up(target or lo + (hi - lo) / 2)
            cover = next((b for b in blocks if _is_hard(b) and b["kind"] != "travel"
                          and _dt(b["start"]) <= when < _dt(b["end"])), None)
            # Worded for any event: a picnic may be lunch, a GMAT session is not.
            why = (f"{cover['title']} covers it — eat during it, or when?" if cover
                   else f"no gap between {lo:%H:%M} and {hi:%H:%M} — when?")
            blocks.append({"id": f"ask:meal:{name}", "kind": "ask", "title": name, "ask": why,
                           "start": _iso(when), "end": _iso(when + timedelta(minutes=minutes))})
            continue
        s = grid.at(start_i)
        e = s + timedelta(minutes=minutes)
        grid.mark(s, e, grid.busy)
        blk = {"id": f"meal:{name}", "kind": "meal", "title": name, "start": _iso(s), "end": _iso(e)}
        # The event the meal sits most inside — the playdate spanning lunch, not the vote that
        # ends a quarter of an hour into it.
        under = max((b for b in soft if _dt(b["start"]) < e and s < _dt(b["end"])),
                    key=lambda b: min(e, _dt(b["end"])) - max(s, _dt(b["start"])), default=None)
        if under:
            blk["ask"] = f"during {under['title']} — is that also {name}?"
            blk["under"] = under["id"]      # the panel shows the ask on that event's row
        blocks.append(blk)
        meal_end[name] = e

    for cal, keys in extra["held_back"].items():
        notes.insert(0, f"New calendar “{cal}” ({len(keys)} event{'s' if len(keys) != 1 else ''} "
                        f"today) — not planned until the user says what it is: theirs, family, "
                        f"or a feed")
    return blocks, notes, extra


# --- the fill (plan § 5.4, § 18) -------------------------------------------------------------

def _effortful(c: dict) -> bool:
    """What an enjoyed item may follow (§ 4.9): heavy concentration, or exercise."""
    return bool(c.get("heavy")) or c.get("activity") == "exercise"


def _may_protect(c: dict) -> bool:
    """The life-quality rule: a missable item never takes the user's protected time; an essential
    one may, when nothing else fits — and the block says so."""
    return bool(c.get("essential"))


def _fill(cands: list[dict], blocks: list[dict], shape: dict, plan_start: datetime,
          bed_dt: datetime, extra_windows: list[dict] | None, keep: list[dict], day: date,
          guard: dict | None = None) -> tuple[list[dict], list[dict]]:
    """Each task into its kind of time (plan § 18.3): a protected region admits only what its
    filter matches; a strong window is the only place its activity goes; a preferred one is tried
    first; time belonging to another activity, or under a partly-attended event, is used last.

    `guard` (ranking Part B phase 2, `protected_v2` acting): protected time is entered only by a
    must whose cost of delay exceeds the intrusion cost, and only once the user has said yes —
    otherwise the task stays out and the question rides on its `unplaced` entry (`_intrude`)."""
    from tools.day_shape import admits, anchor
    grid = _Grid(plan_start, bed_dt)
    for b in blocks:
        if _is_hard(b) and _dt(b["end"]) > plan_start:
            grid.mark(_dt(b["start"]), _dt(b["end"]), grid.busy)
    regions = [(grid.mask([(_dt(b["start"]), _dt(b["end"]))]), b.get("activities") or [],
                b.get("allows"), b) for b in blocks if _is_protected(b)]
    any_region = [any(r[0][k] for r in regions) for k in range(grid.n)]
    wind = grid.mask(_windows_of(blocks, "wind_down"))
    partial = grid.mask([(_dt(b["start"]), _dt(b["end"])) for b in blocks
                         if b["kind"] == "event" and b.get("partial")])
    excludes = set(shape.get("wind_down_excludes") or [])

    wins = []
    for w in list(shape.get("windows") or []) + list(extra_windows or []):
        if w["strength"] == "protected":
            continue
        s, e = w["start"], w["end"]
        s = s if isinstance(s, datetime) else anchor(day, s, shape["wake"])
        e = e if isinstance(e, datetime) else anchor(day, e, shape["wake"])
        if e <= s:
            e += timedelta(days=1)
        wins.append({**w, "s": s, "e": e, "mask": grid.mask([(s, e)])})

    def union(masks: list[list[bool]]) -> list[bool] | None:
        if not masks:
            return None
        return [any(m[k] for m in masks) for k in range(grid.n)]

    def both(a: list[bool] | None, b: list[bool] | None) -> list[bool] | None:
        if a is None or b is None:
            return a if b is None else b
        return [x and y for x, y in zip(a, b)]

    profiles: dict[tuple, dict] = {}

    def profile(c: dict) -> dict:
        attrs = c.get("attrs") or {"device": c["device"],
                                   "concentration": "heavy" if c["heavy"] else "light"}
        key = (c["activity"], json.dumps(attrs, sort_keys=True))
        if key not in profiles:
            rej = [False] * grid.n
            for mask, acts, allows, _b in regions:
                if c["activity"] in acts or admits(allows, attrs):
                    continue
                for k in range(grid.n):
                    if mask[k]:
                        rej[k] = True
            mine = [w for w in wins if c["activity"] in w["activities"]]
            pref = union([w["mask"] for w in mine if w["strength"] == "preferred"])
            strong = union([w["mask"] for w in mine if w["strength"] == "strong"])
            other = union([w["mask"] for w in wins if c["activity"] not in w["activities"]])
            avoid = union([m for m in (other, partial) if m is not None])
            tiers = []
            if pref is not None:
                tiers.append((both(pref, strong), avoid))
            tiers += [(strong, avoid), (strong, partial), (strong, None)]
            profiles[key] = {"rej": rej, "tiers": tiers, "strong": strong,
                             "conds": [w for w in mine if w.get("condition")]}
        return profiles[key]

    trans = max(0, int(shape["transition_minutes"]) // _SLOT)
    brk = max(1, int(shape["break_minutes"]) // _SLOT)
    brk_after = max(1, int(shape["break_after_minutes"]) // _SLOT)

    placed: list[dict] = []
    unplaced: list[dict] = []
    counts: dict[str, int] = {}
    # Ranking Part B placement details, under `ranking_v2` only (off: Part A exactly).
    v2 = _flag("ranking_v2")
    focus = union([w["mask"] for w in wins if "focus" in (w.get("activities") or [])]) if v2 else None
    focus_min, enjoyed_gap = 15, 15
    if v2:
        from tools import ranking as _RK
        _rc = _RK.cfg()
        focus_min = int((_rc.get("attention_block") or {}).get("focus", 15))
        enjoyed_gap = int(_rc.get("enjoyed_gap_minutes", 15))
        # An enjoyed item waits for the effortful one after it in the order, so it can follow it.
        order = list(cands)
        # Only what is not a must (Fable #9): a must keeps its place in the order, and still tries
        # the slot after an effortful task already placed.
        for x in [x for x in cands if x.get("enjoyed") and not x.get("after") and not x.get("before")
                  and not (x.get("v2") or {}).get("must")]:
            i = order.index(x)
            j = next((k for k in range(i + 1, len(order)) if _effortful(order[k])), None)
            if j is not None:
                order.pop(i)
                order.insert(j, x)
        cands = order
    focus_slots = max(1, -(-focus_min // _SLOT))
    effort_ends: list[int] = []

    def put(c: dict, i: int, n: int, displaced: bool, copy: int,
            intr: dict | None = None) -> None:
        s = grid.at(i)
        e = s + timedelta(minutes=c["minutes"])
        grid.mark(s, e, grid.busy)
        grid.mark(s, e, grid.task_run)
        # The run of back-to-back work this task ends: task slots joined only by transition
        # slots. A break is a hard block (busy), so it ends a run — the walk stops at it.
        j = i + n
        run, k = 0, j - 1
        while k >= 0 and (grid.task_run[k] or (grid.task_gap[k] and not grid.busy[k])):
            run += 1 if grid.task_run[k] else 0
            k -= 1
        room = (j + brk <= grid.n
                and not any(grid.busy[g] or any_region[g] for g in range(j, j + brk)))
        if run >= brk_after and room:
            # Only where the time is free (Fable diff review S-3: a break once landed on a
            # meeting). A meeting straight after the run is itself the pause.
            bs = grid.at(j)
            be = bs + timedelta(minutes=brk * _SLOT)
            grid.mark(bs, be, grid.busy)
            placed.append({"id": f"break:{_iso(bs)}", "kind": "break", "title": "break",
                           "start": _iso(bs), "end": _iso(be)})
        else:
            for g in range(j, min(grid.n, j + trans)):
                grid.task_gap[g] = True
        attention = None
        if v2 and c["activity"] != "focus" and focus is not None and any(focus[k] for k in range(i, j)):
            # Breaking into a focus block costs a focus-sized attention block (B7, § 11 row 6,
            # owed from phase 1, § 11a deviation 7): the refocus time after it is kept free of
            # other tasks, up to `attention_block.focus` minutes from the task's start.
            attention = focus_min
            for g in range(j, min(grid.n, i + focus_slots)):
                if not grid.busy[g]:
                    grid.task_gap[g] = True
        if v2 and _effortful(c):
            effort_ends.append(j)
        cond = next((w["condition"] for w in profile(c)["conds"] if w["s"] < e and s < w["e"]), None)
        placed.append({"id": f"task:{c['ref']}@{s:%H%M}", "kind": "task", "ref": c["ref"],
                       "task_id": c["task_id"], "title": c["what"], "start": _iso(s),
                       "end": _iso(e), "essential": c["essential"], "score": c["score"],
                       "length_known": c["length_known"], "copy": copy,
                       "activity": c["activity"],
                       # Read by render_block's Important line (synth_now_next plan § 8 F4).
                       "stakes": c.get("stakes"), "due": c.get("due"),
                       # Ranking v2's advance work (§ 10 R3 b): a suggestion, never a must.
                       **({"advance": True} if c.get("advance") else {}),
                       **({"condition": cond} if cond else {}),
                       **({"attention_minutes": attention} if attention else {}),
                       **({"paired": True} if c.get("_paired") else {}),
                       **({"intrusion": {k: intr[k] for k in ("id", "window", "class")}}
                          if intr else {}),
                       **({"displaced_protected": True} if displaced else {})})
        counts[c["ref"]] = counts.get(c["ref"], 0) + 1

    def free_run(i: int, n: int, c: dict, allow_protected: bool, need: list | None,
                 avoid: list | None) -> bool:
        if i + n > grid.n or i + n > _before_idx(c, grid, day, shape):
            return False
        rej = profile(c)["rej"]
        for k in range(i, i + n):
            if grid.busy[k] or grid.task_gap[k]:
                return False
            if rej[k] and not allow_protected:
                return False
            if wind[k] and (c["kind"] == "deadline" or c["activity"] in excludes):
                return False
            if need is not None and not need[k]:
                return False
            if avoid is not None and avoid[k]:
                return False
        return True

    by_ref = {c["ref"]: c for c in cands}
    placed_starts: dict[str, list[datetime]] = {}
    # Kept placements first: a repair keeps what still fits where it was (plan § 5.6, § 5.8).
    for kb in keep:
        c = by_ref.get(kb.get("ref"))
        if not c:
            continue
        s = _dt(kb["start"])
        if s is None or s < plan_start:
            continue
        i, n = grid.idx(s), max(1, -(-c["minutes"] // _SLOT))
        if i < _after_idx(c, grid, day, shape):
            continue
        # A kept slot must still be the right kind of time: a task whose activity has an
        # only-here window (strong) is released from a slot outside it, and placed again. Found
        # live 2026-10-27: "Look up swim lessons" placed at 21:30 while it read as exercise kept
        # that slot after it became admin, with admin hours free at 16:05.
        strong = profile(c)["strong"]
        if strong is not None and not kb.get("displaced_protected") and \
                not all(strong[k] for k in range(i, min(grid.n, i + max(1, -(-c["minutes"] // _SLOT))))):
            continue
        if guard is not None and kb.get("displaced_protected") and not kb.get("intrusion"):
            continue        # placed by Part A's rule (flip day): decided again, with a question
        if counts.get(c["ref"], 0) < c["copies"] and free_run(i, n, c, kb.get("displaced_protected", False), None, None):
            put(c, i, n, bool(kb.get("displaced_protected")), counts.get(c["ref"], 0))
            placed_starts.setdefault(c["ref"], []).append(s)

    def intrude(c: dict, n: int, min_i: int) -> tuple[int | None, dict | None]:
        """Protected time under `protected_v2` (§ 4.5, R5, R6; § 11 rows 10–11). Only a must may
        enter — never advance work — and only where its cost of delay exceeds the intrusion cost
        of every window the slot takes. The cheapest such slot is chosen; one the user already
        said yes to comes first. Without a yes it stays out and the question is returned:
        `decision` ask, kept_out (the cost says no — nothing to ask), declined (answered no
        today), granted (placed)."""
        from tools import ranking as RK
        a = c.get("v2") or {}
        if not a.get("must") or c.get("advance"):
            return None, None
        attrs = c.get("attrs") or {"device": c["device"],
                                   "concentration": "heavy" if c["heavy"] else "light"}
        approved = (guard.get("approved") or {}).get(c["task_id"]) or set()
        skip = (c["task_id"], day.isoformat())
        priced: dict[str, tuple] = {}
        best = None
        for i in range(min_i, grid.n):
            if not free_run(i, n, c, True, None, None):
                continue
            hit = sorted({b["id"]: b for mask, acts, allows, b in regions
                          if any(mask[k] for k in range(i, i + n))
                          and not (c["activity"] in acts or admits(allows, attrs))}.items())
            if not hit:
                continue
            total = 0.0
            for wid, b in hit:
                if wid not in priced:
                    cls = RK.window_class(b)
                    cost, k = RK.intrusion_cost(cls, guard["st"], guard["now"], guard["c"], skip)
                    priced[wid] = (cls, cost, k, b)
                total += priced[wid][1]
            ids = [w for w, _ in hit]
            rank = (not set(ids) <= approved, total)
            if best is None or rank < best[0]:
                best = (rank, i, ids, total)
        if best is None:
            return None, None
        (unapproved, total), i, ids, _t = best
        cls, _c, k, b0 = priced[ids[0]]
        cod = float(a.get("cod") or 0.0)
        rec, when = RK.intrusion_advice(a, day)
        # The id covers every window the slot takes (Fable #10): a yes to family time alone
        # must not hide a new question about family time AND rest.
        entry = {"id": RK.ask_id(c["task_id"], "+".join(ids), day), "task_id": c["task_id"],
                 "ref": c["ref"], "title": c["what"], "window": ids[0], "windows": ids,
                 "class": cls, "window_title": b0.get("title") or cls, "at": _iso(grid.at(i)),
                 "cod": round(cod, 1), "cost": round(total, 1), "k": k, "recommend": rec,
                 **({"when": when} if when else {})}
        if not unapproved:
            return i, {**entry, "decision": "granted"}
        if cod <= total:
            return None, {**entry, "decision": "kept_out"}
        if c["task_id"] in (guard.get("declined") or set()):
            return None, {**entry, "decision": "declined"}
        return None, {**entry, "decision": "ask"}

    gap_slots = max(1, -(-int(enjoyed_gap) // _SLOT))
    for c in cands:
        n = max(1, -(-c["minutes"] // _SLOT))
        prof = profile(c)
        while counts.get(c["ref"], 0) < c["copies"]:
            copy = counts.get(c["ref"], 0)
            min_i = _after_idx(c, grid, day, shape)
            earlier = [_dt(x) for x in c.get("prior") or []] + placed_starts.get(c["ref"], [])
            if earlier and c.get("multi"):
                # Another dose later in the day: at least three hours after the last one.
                min_i = max(min_i, grid.idx(max(earlier) + timedelta(hours=3)))
            tiers = list(prof["tiers"])
            if prof["strong"] is not None and c["essential"]:
                tiers.append((None, None))      # outside its strong window, before protected time
            if c.get("_lead"):
                # Behind (§ 11 row 12): a quick win leads the day — the earliest free time, its
                # own preferred window notwithstanding; only an only-here window still binds.
                tiers = [(prof["strong"], None)] + tiers
            spot = None
            if v2 and c.get("enjoyed") and not c.get("after") and not c.get("before"):
                # Something the user enjoys, soon after something effortful (§ 4.9, § 11 row 14):
                # tried first within `enjoyed_gap_minutes` of an effortful task's end. Nothing
                # says why — it is simply where it goes (research § 5: works unframed).
                for end in effort_ends:
                    spot = next((i for i in range(max(min_i, end), min(grid.n, end + gap_slots + 1))
                                 if free_run(i, n, c, False, prof["strong"], None)), None)
                    if spot is not None:
                        c = {**c, "_paired": True}
                        break
            for need, avoid in ([] if spot is not None else tiers):
                spot = next((i for i in range(min_i, grid.n)
                             if free_run(i, n, c, False, need, avoid)), None)
                if spot is not None:
                    break
            displaced, intr = False, None
            if spot is None and guard is not None:
                spot, intr = intrude(c, n, min_i)
                displaced = spot is not None
            elif spot is None and _may_protect(c):
                spot = next((i for i in range(min_i, grid.n)
                             if free_run(i, n, c, True, None, None)), None)
                displaced = spot is not None and any(prof["rej"][k] for k in range(spot, spot + n))
            if spot is None:
                u = {"ref": c["ref"], "title": c["what"],
                     "reason": "no room" if grid.n else "outside waking hours",
                     "essential": c["essential"], "vital": c["vital"]}
                if intr:
                    u["intrusion"] = intr
                    u["reason"] = {"ask": f"only {intr['window_title']} is left — waiting on the "
                                          f"user's answer",
                                   "declined": f"the user kept {intr['window_title']} today",
                                   }.get(intr["decision"], f"kept out of {intr['window_title']}")
                unplaced.append(u)
                break
            put(c, spot, n, displaced, copy, intr)
            placed_starts.setdefault(c["ref"], []).append(grid.at(spot))
    return placed, unplaced


def _after_time(c: dict, day: date, shape: dict) -> datetime | None:
    """The earliest a candidate may start ("after 4 pm"), as a datetime on its ledger day."""
    if not c.get("after"):
        return None
    try:
        from tools.day_shape import anchor
        return anchor(day, datetime.strptime(str(c["after"]), "%H:%M").time(), shape["wake"])
    except (ValueError, KeyError):
        return None


def _before_idx(c: dict, grid, day: date, shape: dict) -> int:
    """The slot a candidate must END by ("before the 09:30 session" — Fable A1: a prep filed the
    morning of its event goes before it, not after). grid.n when it has no `before`."""
    if not c.get("before"):
        return grid.n
    try:
        from tools.day_shape import anchor
        at = anchor(day, datetime.strptime(str(c["before"]), "%H:%M").time(), shape["wake"])
    except (ValueError, KeyError):
        return grid.n
    return max(0, min(grid.n, grid.idx(at)))


def _after_idx(c: dict, grid, day: date, shape: dict) -> int:
    at = _after_time(c, day, shape)
    if not at:
        return 0
    i = max(0, grid.idx(at))
    return i + 1 if grid.at(i) < at else i


# --- the validator (plan § 5.5) --------------------------------------------------------------

def validate(plan: dict, events: list[dict], cands: list[dict], plan_start: datetime) -> list[str]:
    """Hard-rule failures as 'V<n>: detail' strings. Empty means the plan stands."""
    fails: list[str] = []
    wake_dt, bed_dt = _dt(plan["window"]["wake"]), _dt(plan["window"]["bed"])
    blocks = plan.get("blocks") or []
    ref_ok = {c["ref"] for c in cands}
    by_ref = {c["ref"]: c for c in cands}
    live = [b for b in blocks if not b.get("history")]
    solid = [b for b in live if _is_hard(b)]
    for i, a in enumerate(solid):
        for b in solid[i + 1:]:
            # Commitments may overlap each other — the calendar is the user's; the plan only
            # never puts its own blocks on top of them.
            if {a["kind"], b["kind"]} <= {"event", "own", "routine", "duty"} \
                    or "travel" in (a["kind"], b["kind"]):
                continue
            # A block already under way is the user's present (Fable verify N2): an event moved
            # onto it is an interruption to note, not a plan to reject.
            if a.get("in_progress") or b.get("in_progress"):
                continue
            if _dt(a["start"]) < _dt(b["end"]) and _dt(b["start"]) < _dt(a["end"]):
                fails.append(f"V1: {a['id']} overlaps {b['id']}")
    # V2 (R2-13): every timed event is accounted for, at its time, in its triaged form — a block
    # (there, own, a duty), a context row, a "?" hold, or deliberately not shown (noise, a
    # calendar's focus block, a calendar new since setup).
    have: dict = {}
    for b in blocks:
        if b["kind"] in ("event", "own", "context", "hold", "duty") and b.get("key"):
            have.setdefault(b["key"], b)
    unshown = set(plan.get("hidden") or []) | {
        k for keys in (plan.get("held_back") or {}).values() for k in keys}
    for e in events:
        s, en = _dt(e["start"]), _dt(e["end"])
        if e.get("all_day") or not s or en <= wake_dt or s >= bed_dt or e["key"] in unshown:
            continue
        b = have.get(e["key"])
        if b is None:
            fails.append(f"V2: event {e['key']} missing")
        elif b["kind"] != "duty" and (b["start"] != _iso(s) or b["end"] != _iso(en)):
            fails.append(f"V2: event {e['key']} moved")
    from tools.day_shape import admits
    regions = [(_dt(b["start"]), _dt(b["end"]), b.get("activities") or [], b.get("allows"))
               for b in blocks if _is_protected(b)]
    seen: dict[str, int] = {}
    for b in live:
        if b["kind"] != "task":
            continue
        if b.get("ref") not in ref_ok:
            fails.append(f"V3: unknown ref {b.get('ref')}")
            continue
        c = by_ref[b["ref"]]
        s, en = _dt(b["start"]), _dt(b["end"])
        under_way = bool(b.get("in_progress"))     # placed earlier, started already: as it was
        if not under_way and (en - s) < timedelta(minutes=c["minutes"]):
            fails.append(f"V4: {b['ref']} shorter than its {c['minutes']} min")
        if (not under_way and s < plan_start - timedelta(minutes=1)) or s < wake_dt or en > bed_dt:
            fails.append(f"V5: {b['ref']} outside the waking window or in the past")
        # V6 (R2-13): protected time admits what fits there — its own activity and what its
        # filter matches; anything else only when essential and nothing else fitted.
        attrs = c.get("attrs") or {"device": c.get("device", False),
                                   "concentration": "heavy" if c.get("heavy") else "light"}
        for p0, p1, acts, allows in regions:
            if s < p1 and p0 < en and not (c.get("activity") in acts or admits(allows, attrs)) \
                    and not c["essential"]:
                fails.append(f"V6: {b['ref']} in protected time it does not fit")
                break
        if c.get("after") and not under_way:
            try:
                earliest = datetime.combine(date.fromisoformat(plan["day"]),
                                            datetime.strptime(str(c["after"]), "%H:%M").time())
                if s < earliest:
                    fails.append(f"V10: {b['ref']} before its earliest time {c['after']}")
            except (ValueError, KeyError):
                pass
        seen[b["ref"]] = seen.get(b["ref"], 0) + 1
        if seen[b["ref"]] > max(c["copies"], 1):
            fails.append(f"V9: {b['ref']} placed {seen[b['ref']]} times")
    today = plan_start.date()
    # Any reported reason counts — "outside waking hours" after bedtime included (S-3).
    unplaced = {u["ref"] for u in plan.get("unplaced") or [] if u.get("reason")}
    history = {b.get("ref") for b in blocks if b.get("history")}
    for c in cands:
        due = _O()._d(c.get("due"))
        if c["vital"] and due and due <= today and c["ref"] not in seen \
                and c["ref"] not in unplaced and c["ref"] not in history:
            fails.append(f"V7: vital {c['ref']} neither placed nor reported unplaceable")
    for b in live:
        if b["kind"] == "travel":
            tr = b.get("travel") or {}
            if (_dt(b["end"]) - _dt(b["start"])) < timedelta(minutes=int(tr.get("minutes", 0))):
                fails.append(f"V8: {b['id']} shorter than the journey")
    return fails


# --- suggestions (plan § 5.9) ----------------------------------------------------------------

def _suggestions(blocks: list[dict]) -> list[dict]:
    """Derived in code; the Synthesizer decides which to act on (Mike, R2)."""
    out = []
    # One completion check per task per day — per dose for a dose habit (Fable verify N1): a
    # block placed again after an unconfirmed one keeps its start nudge, not a second check.
    checked: set[tuple] = set()
    for b in sorted(blocks, key=lambda x: x["start"]):
        s, e = _dt(b["start"]), _dt(b["end"])
        key = (b.get("ref"), b.get("copy", 0))
        if b["kind"] == "task" and b.get("essential"):
            if key in checked:
                # Moved after its time passed unconfirmed: it stays on the plan, quietly — the
                # first block's nudge and check were the day's two wakes for it.
                b = {**b, "_no_check": True, "_no_nudge": True}
            checked.add(key)
        if b.get("history"):
            # An ended essential block still owes its check (Fable diff review S-1) — the tick's
            # handled list makes sure it is asked once.
            if b["kind"] == "task" and b.get("essential") and not b.get("_no_check"):
                out.append({"id": f"check:{b['ref']}#{b.get('copy', 0)}@{e:%H%M}",
                            "kind": "check", "at": _iso(e), "ref": b["ref"],
                            "copy": b.get("copy", 0), "title": b["title"],
                            "why": "essential — did it happen?"})
            continue
        if b["kind"] == "travel" and not b["id"].startswith("travel_home:"):
            out.append({"id": f"nudge:{b['id']}@{s:%H%M}", "kind": "nudge", "at": _iso(s),
                        "ref": b.get("ref"), "title": b["title"],
                        "why": f"leave now — {b['travel']['minutes']} min by {b['travel']['mode']}"})
        elif b["kind"] == "task" and (b.get("essential") or b.get("displaced_protected")):
            if b.get("_no_nudge"):
                continue
            out.append({"id": f"nudge:{b['ref']}#{b.get('copy', 0)}@{s:%H%M}", "kind": "nudge",
                        "at": _iso(s), "ref": b["ref"], "copy": b.get("copy", 0),
                        "title": b["title"],
                        "why": "it takes the user's own time" if b.get("displaced_protected")
                        else "essential, starting now"})
            if b.get("essential") and not b.get("_no_check"):
                out.append({"id": f"check:{b['ref']}#{b.get('copy', 0)}@{e:%H%M}",
                            "kind": "check", "at": _iso(e), "ref": b["ref"],
                            "copy": b.get("copy", 0),
                            "title": b["title"], "why": "essential — did it happen?"})
    out.sort(key=lambda x: x["at"])
    return out


# --- the gate and the build (plan § 5.6) -----------------------------------------------------

def _event_digests(events: list[dict], day: date) -> dict:
    lo = datetime.combine(day, time(0, 0))
    hi = lo + timedelta(days=2)
    return {e["key"]: _digest(e["start"], e["end"], e["location"], e["title"])
            for e in events if _dt(e["start"]) and lo <= _dt(e["start"]) < hi}


def _zone_now(persona: str | None) -> str:
    try:
        from tools.location import current_zone
        return str((current_zone(persona) or {}).get("zone") or "")
    except Exception:  # noqa: BLE001
        return ""


def _classify(prev: dict | None, day: date, now: datetime, cands: list[dict], events: list[dict],
              shape_digest: str, zone: str, state: dict) -> tuple[str, list[str]]:
    """none / repair / reshuffle, with reasons — classified against the LIVE ledger."""
    if not prev or prev.get("version") != _VERSION or prev.get("day") != day.isoformat():
        return "reshuffle", ["first build of the day"]
    if prev.get("draft"):
        return "reshuffle", ["first build of the day (from last night's draft)"]
    req = ((state.get("reshuffle") or {}).get("requested") or {})
    if req and req.get("day") == day.isoformat():
        return "reshuffle", [f"requested: {req.get('reason', '')}"[:80]]
    reasons, mode = [], "none"
    delta = int((_cfg().score_weights() or {}).get("reshuffle_delta", 10))
    if _flag("ranking_v2"):
        # v2 scores are on their own scale, so the move that counts is its own (§ 10 R4).
        from tools.ranking import cfg as _rk_cfg
        delta = int(_rk_cfg().get("reshuffle_delta", 15))
    stored = (prev.get("digests") or {}).get("tasks") or {}
    fresh = {c["ref"]: (c["digest"], c["score"]) for c in cands}
    history = {b.get("ref") for b in prev.get("blocks") or [] if b.get("history")}
    added = [r for r in fresh if r not in stored and r not in history]
    # A step of a plan or a prep for an event is placed by code, in a repair: no reshuffle, so no
    # day_planner call on the user's daily cap (goal–task network plan § 10 R5, Fable A5).
    steps = {c["ref"] for c in cands if c.get("step")}
    if [r for r in added if r not in steps]:
        return "reshuffle", [f"{len([r for r in added if r not in steps])} task(s) added"]
    if added:
        mode, reasons = "repair", [f"{len(added)} step(s) placed"]
    for ref, (dg, sc) in fresh.items():
        if ref in stored and stored[ref][0] != dg:
            if abs(int(sc) - int(stored[ref][1])) >= delta:
                return "reshuffle", [f"what matters changed ({ref})"]
            mode, reasons = "repair", reasons + [f"task changed ({ref})"]
    if any(r not in fresh for r in stored):
        mode, reasons = "repair", reasons + ["a task left the day"]
    if (prev.get("digests") or {}).get("events") != _event_digests(events, day):
        mode, reasons = "repair", reasons + ["calendar changed"]
    if (prev.get("digests") or {}).get("shape") != shape_digest:
        mode, reasons = "repair", reasons + ["day shape changed"]
    if (prev.get("digests") or {}).get("answers") != _digest(_event_answers()):
        mode, reasons = "repair", reasons + ["an event was answered"]
    if _protected_acting() and (prev.get("digests") or {}).get("asks") != _ask_digest(None, day):
        mode, reasons = "repair", reasons + ["a question about protected time was answered"]
    if (prev.get("digests") or {}).get("zone") != zone:
        mode, reasons = "repair", reasons + ["place changed"]
    built = _dt(prev.get("built_at")) or now
    passed_ids = set(prev.get("passed") or [])
    for b in prev.get("blocks") or []:
        if b.get("history") or b["kind"] not in ("task", "event", "travel", "meal", "routine",
                                                 "duty"):
            continue
        s, e = _dt(b["start"]), _dt(b["end"])
        if built < s <= now or built < e <= now:
            mode = "repair" if mode == "none" else mode
            if "time moved" not in reasons:
                reasons.append("time moved")
        if (b["kind"] == "task" and b.get("essential") and e <= now and b["id"] not in passed_ids
                and not _ref_done(b.get("ref"), b.get("copy", 0))):
            # Only the first missed block of a task: its one re-placement (see _build) has been
            # made by then, so a second miss is a repair — it must not spend the model cap.
            earlier = [x for x in prev.get("blocks") or [] if x is not b and x.get("history")
                       and x.get("ref") == b.get("ref") and x.get("copy", 0) == b.get("copy", 0)]
            if not earlier:
                return "reshuffle", ["an essential block passed with no word"]
            mode = "repair" if mode == "none" else mode
    return mode, reasons


def _doses_done(ref: str | None) -> int:
    """How many times a habit occurrence is recorded done (a dose habit's count)."""
    tid, _, period = str(ref or "").partition("@")
    O = _O()
    t = next((O._norm(x) for x in O._load() if x.get("id") == tid), None)
    if not t or t.get("kind") != "habit" or not period:
        return 0
    return int(((t.get("occurrences") or {}).get(period) or {}).get("done") or 0)


def _ref_done(ref: str | None, copy: int = 0) -> bool:
    return _status_of(ref, copy) in ("done", "skipped", "closed")


def _status_of(ref: str | None, copy: int = 0) -> str:
    """A task block's status, read from the ledger now — the plan never stores it."""
    if not ref:
        return ""
    O = _O()
    tid, _, period = str(ref).partition("@")
    t = next((O._norm(x) for x in O._load() if x.get("id") == tid), None)
    if t is None:
        return "closed"
    if t.get("status") in O._TERMINAL:
        return "done" if t.get("status") == "done" else "closed"
    kind = t.get("kind")
    if kind == "habit" and period:
        occ = (t.get("occurrences") or {}).get(period) or {}
        if occ.get("skipped"):
            return "skipped"
        return "done" if int(occ.get("done") or 0) > copy else "open"
    if kind == "interval":
        last = O._d(t.get("last_done"))
        return "done" if last and last >= O._today() else "open"
    return "open"


def _build(day: date, persona: str, mode: str, reasons: list[str], prev: dict | None,
           now: datetime, events: list[dict], cands: list[dict], allow_lookup: bool,
           draft: bool = False, _seed: list[dict] | None = None) -> dict:
    from tools.day_shape import digest as shape_digest_fn
    from tools.day_shape import shape_for, window_for
    shape = shape_for(day, persona)
    wake_dt, bed_dt = window_for(day, shape=shape)
    plan_start = wake_dt if draft else max(_round_up(now), wake_dt)
    answers = _event_answers(persona)
    skeleton, notes, extra = _skeleton(day, shape, events, persona, allow_lookup, plan_start,
                                       answers=answers, discovery_ok=_discovery_ok(persona))

    history, inprog, keep = [], [], []
    passed = set(prev.get("passed") or []) if prev else set()
    if prev and prev.get("day") == day.isoformat() and not prev.get("draft"):
        for b in prev.get("blocks") or []:
            if b["kind"] not in ("task", "meal", "break"):
                continue
            s, e = _dt(b["start"]), _dt(b["end"])
            if e <= now:
                # Over — and only then (Fable diff review S-1: a block that had merely STARTED
                # used to become history, so the task under way was placed again later, and
                # its nudge and check moved with it on every read and never fired).
                history.append({**b, "history": True})
                if b["kind"] == "task":
                    passed.add(b["id"])
            elif s < plan_start:
                # Under way: it stays exactly where it is, and is not placed again.
                inprog.append({k: v for k, v in b.items() if k != "history"} | {"in_progress": True})
            elif mode == "repair" or (s - now) <= timedelta(minutes=int(_limit("frozen_minutes") or 20)):
                keep.append(b)
    if _seed is not None:
        # A model reshuffle: its placements are the seeds, kept wherever they fit (§ 5.7).
        keep = list(_seed)
    # A meal already eaten, or under way, is not placed again.
    eaten = {b["id"] for b in history + inprog if b["kind"] == "meal"}
    skeleton = [b for b in skeleton if b["id"] not in eaten]
    # How many more of each ref to place today (Fable diff review S-1, S-2):
    #  - a dose habit: the doses still unrecorded, less the blocks today already holding one
    #    (an ended block nobody confirmed still holds its dose — the check asks — so a missed
    #    record never plans a third dose of a twice-a-day medicine);
    #  - anything else: nothing while a block of it is under way; once every block of it has
    #    ended, one more only if it is essential and nothing records it done.
    placeable = []
    for c in cands:
        hist = [b for b in history if b["kind"] == "task" and b.get("ref") == c["ref"]]
        prog = [b for b in inprog if b["kind"] == "task" and b.get("ref") == c["ref"]]
        if c.get("multi"):
            unconfirmed = [b for b in hist if _status_of(b["ref"], b.get("copy", 0)) == "open"]
            more = c["copies"] - len(unconfirmed) - len(prog)
        elif prog:
            more = 0
        elif hist:
            # An essential task stays on the plan until it is done or the user drops it (Mike,
            # 2026-10-26: "should not expire after one re-placement. Metatron should check whether
            # they were done and keep them on or work with user to decide to remove them"). What
            # Fable verify N1 found — eight blocks and eight wakes by noon — is bounded where the
            # wakes are made instead: one start nudge and one check per task a day
            # (_suggestions), and one past row per task on the panel (_listed).
            more = 1 if (c["essential"] and not _ref_done(c["ref"])) else 0
        else:
            more = c["copies"]
        if more > 0:
            placeable.append({**c, "copies": more, "prior": [b["start"] for b in hist + prog]})
    # Ranking Part B phase 2, acting only with ranking_v2 on (each is shadow otherwise — current()).
    # Never on tomorrow's draft (Fable #10): nobody can answer a question about tomorrow yet.
    guard = _guard_for(persona, day, now) if (_protected_acting() and not draft) else None
    placed, unplaced = _fill(placeable, skeleton + history + inprog, shape, plan_start, bed_dt,
                             extra["windows"], keep, day, guard=guard)
    behind = None
    if _flag("ranking_v2"):
        if _behind_acting():
            behind = _behind_lead(placeable, placed, persona, day)
        placed, unplaced = _hard_first(placeable, placed, unplaced,
                                       (skeleton + history + inprog, shape, plan_start, bed_dt,
                                        extra["windows"], keep, day),
                                       lead=(behind or {}).get("lead"), guard=guard,
                                       quick=(behind or {}).get("quick_refs"))
    # A kept slot never outranks what matters more (Mike, 2026-10-27: "important things happen
    # first and don't get bumped in favor of less important things"). Kept placements go in
    # before anything new, so a nice-to-have placed this morning could leave a task due today
    # with no room. When an essential item did not fit, fill again keeping only what starts
    # within the frozen window or matters at least as much; take it if more essentials fit.
    need = [u for u in unplaced if u.get("essential")]
    if need and keep:
        by_ref = {c["ref"]: c for c in placeable}
        floor = max(by_ref[u["ref"]]["score"] for u in need if u["ref"] in by_ref)
        frozen_cut = now + timedelta(minutes=int(_limit("frozen_minutes") or 20))
        slim = [kb for kb in keep if (_dt(kb["start"]) or now) <= frozen_cut
                or (kb.get("ref") in by_ref and (by_ref[kb["ref"]]["essential"]
                                                 or by_ref[kb["ref"]]["score"] >= floor))]
        if len(slim) < len(keep):
            placed2, unplaced2 = _fill(placeable, skeleton + history + inprog, shape, plan_start,
                                       bed_dt, extra["windows"], slim, day, guard=guard)
            if sum(1 for u in unplaced2 if u.get("essential")) < len(need):
                placed, unplaced = placed2, unplaced2
    # Protected-time questions (phase 2): every decision is kept for the trace; only an `ask` is
    # put to the user — a must waiting on their answer is shown under Not placed even when it is
    # not essential, since it needs a decision today.
    intrusions = [u["intrusion"] for u in unplaced if u.get("intrusion")] + \
        [b["intrusion"] | {"decision": "granted", "task_id": b["task_id"], "ref": b["ref"]}
         for b in placed if b.get("intrusion")]
    # "Not placed" is for what needs a decision today (R2-9): an essential item that did not
    # fit. A non-essential leftover — a second stretching with no room — drops quietly; the log
    # and a model reshuffle still see it.
    asked = {u["ref"] for u in unplaced if (u.get("intrusion") or {}).get("decision") == "ask"}
    dropped = [u["ref"] for u in unplaced if not u.get("essential") and u["ref"] not in asked]
    unplaced = [u for u in unplaced if u.get("essential") or u["ref"] in asked]
    blocks = sorted(skeleton + history + inprog + placed, key=lambda b: (b["start"], b["kind"]))
    # A dose block's `copy` is its place in the day's order of that ref's blocks — the i-th
    # block is done once i+1 doses are recorded. Anything else is one task: copy 0.
    multi = {c["ref"] for c in cands if c.get("multi")}
    # Doses recorded with no block of today's plan behind them (done before the plan placed one)
    # come first in the count — or the dose still to do read as done (found live 2026-10-26: the
    # second stretch showed ✓ because the first was recorded off-plan).
    offset = {ref: max(0, _doses_done(ref) - sum(1 for b in history if b.get("ref") == ref))
              for ref in multi}
    order: dict[str, int] = {}
    for b in blocks:
        if b["kind"] == "task":
            if b.get("ref") in multi:
                b["copy"] = offset.get(b["ref"], 0) + order.get(b["ref"], 0)
                order[b["ref"]] = order.get(b["ref"], 0) + 1
            else:
                b["copy"] = 0
    plan = {
        "version": _VERSION, "day": day.isoformat(), "draft": draft,
        "built_at": now.isoformat(timespec="seconds"), "mode": "code", "trigger": mode,
        "reasons": reasons[:5],
        "window": {"wake": _iso(wake_dt), "bed": _iso(bed_dt),
                   "wake_source": shape["wake_source"], "bed_source": shape["bed_source"]},
        "blocks": blocks, "unplaced": unplaced, "dropped": dropped, "notes": notes,
        "passed": sorted(passed),
        # Event keys deliberately not shown, so the validator can account for every event.
        "hidden": extra["hidden"], "held_back": extra["held_back"],
        "digests": {"tasks": {c["ref"]: [c["digest"], c["score"]] for c in cands},
                    "events": _event_digests(events, day),
                    "shape": shape_digest_fn(persona), "zone": _zone_now(persona),
                    "answers": _digest(answers),
                    **({"asks": _ask_digest(persona, day)} if guard is not None else {})},
    }
    if guard is not None:
        plan["intrusion_asks"] = [x for x in intrusions if x.get("decision") == "ask"]
        plan["intrusions"] = intrusions
    if _flag("ranking_v2"):
        # What phase 2's raise reads (§ 11 row 13): the musts whose slack has run out, by grade.
        plan["late"] = _late_map(cands)
    if behind is not None:
        plan["behind"] = {k: v for k, v in behind.items() if k not in ("overdue_ids", "quick_refs")}
        if behind.get("behind") and behind.get("hard"):
            # Whether the day really leads with them — a model reshuffle's placements, or a kept
            # slot, may not (Fable #4). Read by the walkthrough, never shown.
            st_ = {b.get("task_id"): b["start"] for b in placed if b["kind"] == "task"}
            hs = st_.get(behind["hard"])
            plan["behind"]["led"] = bool(hs) and all(
                st_.get(q, "9") < hs for q in behind.get("quick_wins") or [])
    for b in inprog:
        s0, e0 = _dt(b["start"]), _dt(b["end"])
        for x in skeleton:
            if _is_hard(x) and x["kind"] in ("event", "own", "routine", "duty") \
                    and _dt(x["start"]) < e0 and s0 < _dt(x["end"]):
                notes.append(f"{x['title']} now overlaps {b['title']}, already under way")
    plan["suggestions"] = _suggestions(blocks)
    if guard is not None:
        plan["suggestions"] = sorted(plan["suggestions"] + _ask_nudges(plan, intrusions, now,
                                                                       persona, day),
                                     key=lambda x: x["at"])
    # Location evidence answers a check only once its "Mark done?" card exists — the two ship
    # together or not at all (review V1-N2). A card is filed only off the reply path.
    answered = _location_evidence(plan, cands, persona, file=allow_lookup)
    if answered:
        plan["suggestions"] = [x for x in plan["suggestions"]
                               if not (x["kind"] == "check" and x.get("ref") in answered)]
        for b in plan["blocks"]:
            if b["kind"] == "task" and b.get("ref") in answered:
                b["evidence"] = "location"
    plan["failures"] = validate(plan, events, cands, plan_start)
    return plan


def _location_evidence(plan: dict, cands: list[dict], persona: str, file: bool) -> set[str]:
    """Refs whose completion check is answered by a location card (plan § 5.9).

    Evidence is PRESENCE, never duration (review R1-4): the transitions log keeps only
    (zone, entered_at) on a change, so the rule is an arrival in the task's zone inside
    [block start − 60 min, block end], and the card says exactly that and no more."""
    zone_by_ref = {c["ref"]: c["zone"] for c in cands if c.get("zone")}
    if not zone_by_ref:
        return set()
    try:
        from tools.location import _read_transitions
        arrivals = [(str(r.get("zone") or "").lower(), _local_stamp(r.get("entered_at")))
                    for r in _read_transitions(persona)]
    except Exception:  # noqa: BLE001
        return set()
    O = _O()
    out: set[str] = set()
    for b in plan.get("blocks") or []:
        ref = b.get("ref")
        if b["kind"] != "task" or ref not in zone_by_ref or ref in out:
            continue
        zone = zone_by_ref[ref]
        s, e = _dt(b["start"]), _dt(b["end"])
        hit = next((w for z, w in arrivals
                    if z == zone and w and s - timedelta(minutes=60) <= w <= e), None)
        if hit is None:
            continue
        key = f"{zone}@{plan['day']}"
        try:
            if O.has_proposal(ref, key, persona) or (file and O.add_proposal(
                    ref, basis=f"You were at {_place_label(zone, persona)} at {hit:%H:%M}.",
                    persona=persona,
                    source="location", key=key, on_date=hit.date().isoformat())):
                out.add(ref)
        except Exception:  # noqa: BLE001
            continue
    return out


def _churn(prev: dict | None, plan: dict) -> dict:
    if not prev:
        return {"moved": 0, "added": len([b for b in plan["blocks"] if b["kind"] == "task"]),
                "dropped": 0}
    old = {b["id"]: b["start"] for b in prev.get("blocks") or [] if b["kind"] == "task"}
    new = {b["id"]: b["start"] for b in plan["blocks"] if b["kind"] == "task"}
    return {"moved": sum(1 for k in new if k in old and old[k] != new[k]),
            "added": sum(1 for k in new if k not in old),
            "dropped": sum(1 for k in old if k not in new)}


def _events_for(state: dict, day: date) -> list[dict]:
    snap = state.get("snapshot") or {}
    sd = _O()._d(snap.get("day"))
    if not sd or not (sd <= day <= sd + timedelta(days=2)):
        return []
    return snap.get("events") or []


def current(persona: str | None = None, reason: str = "", for_reply: bool = False) -> dict | None:
    """The plan for the ledger day, rebuilt only if the gate says so. Never fetches the calendar
    synchronously except after a calendar write this turn (boxed); never blocks a reply on the
    lock. Returns None when the planner is off or nothing could be built."""
    if not _flag("build"):
        return None
    persona = resolve_persona(persona)
    with persona_scope(persona):
        day, now = _today(), _now()
        state = _load_state(persona)
        age = _snapshot_age_minutes(state)
        snap_day = _O()._d((state.get("snapshot") or {}).get("day"))
        failed = _dt((state.get("snapshot") or {}).get("failed_at"))
        backoff = bool(failed and (now - failed) < timedelta(minutes=5))
        stale = not backoff and (age is None or age > float(_limit("snapshot_max_age_minutes") or 10)
                                 or bool(state.get("calendar_dirty")) or snap_day != day)
        if for_reply and _calendar_written_this_turn():
            _boxed_fetch(persona)
            state = _load_state(persona)
        elif stale:
            _refresh_in_background(persona)
        events = _events_for(state, day)
        prev = _read_json(_plan_path(day, persona), None)
        cands = _candidates(day, persona)
        from tools.day_shape import digest as shape_digest_fn
        mode, reasons = _classify(prev, day, now, cands, events, shape_digest_fn(persona),
                                  _zone_now(persona), state)
        if mode == "none":
            return prev
        t0 = _time.monotonic()
        # Built with NO lock held: a background build may look routes up, and the lock is for
        # file I/O only (review V1-N3). The write is optimistic — a plan written meanwhile by
        # someone else that is newer than ours wins, and ours is dropped.
        plan = _build(day, persona, mode, reasons, prev, now, events, cands,
                      allow_lookup=not for_reply)
        plan["snapshot_at"] = (state.get("snapshot") or {}).get("fetched_at")
        # Ranking Part B, phase 1 (shadow): with `ranking_v2` off, the v2 order is computed beside
        # Part A's and written to the plan's trace — never used to place anything.
        shadow = None
        assessed: dict = {}
        v2_order: list[str] = []
        if not _flag("ranking_v2"):
            try:
                shadow = _shadow(day, persona, cands, prev)
                plan["shadow_v2"] = {k: v for k, v in shadow.items() if k != "_assessed"}
                assessed = shadow.get("_assessed") or {}
                v2_order = [x["task_id"] for x in shadow.get("v2") or [] if x.get("tier") == "must"]
            except Exception as exc:  # noqa: BLE001 — the shadow never breaks a plan
                logger.warning(f"[day_plan] ranking shadow failed: {exc}")
        else:
            assessed = {c["task_id"]: c["v2"] for c in cands if c.get("v2")}
            v2_order = [c["task_id"] for c in cands if (c.get("v2") or {}).get("must")]
        # Phase 2 (§ 11b): the protected-time and behind shadows, for whichever is not acting —
        # off the reply path (Fable #1): the 5-minute tick's builds are enough for a trace.
        if not for_reply:
            try:
                _phase2_trace(plan, persona, cands, assessed, v2_order)
            except Exception as exc:  # noqa: BLE001 — the shadow never breaks a plan
                logger.warning(f"[day_plan] phase 2 shadow failed: {exc}")
        wait = int(_limit("reply_lock_ms") or 200) if for_reply else None
        with _locked(persona, wait_ms=wait) as got:
            if not got:
                return plan            # rendered, never written: the reply does not wait
            on_disk = _read_json(_plan_path(day, persona), None)
            if (on_disk and on_disk.get("day") == plan["day"]
                    and str(on_disk.get("built_at") or "") > plan["built_at"]):
                return on_disk
            _write_json(_plan_path(day, persona), plan)
            if shadow is not None:
                _keep_shadow(persona, plan, shadow)
            _keep_ranking(persona, plan, assessed, _top_for_behind(v2_order, persona))
            st = _load_state(persona)
            if mode == "reshuffle":
                rs = st.setdefault("reshuffle", {})
                req = rs.get("requested") or {}
                forced = bool(req.get("force")) and req.get("day") == day.isoformat()
                if req.get("day") == day.isoformat():
                    rs["requested"] = None
                if _flag("reshuffle_model"):
                    # `force` survives to the worker (Fable diff review S-7a): a request_replan
                    # inside the 15-minute gap still gets its model rework.
                    rs["pending"] = {"day": day.isoformat(), "reason": reasons[:1],
                                     "at": now.isoformat(timespec="seconds"), "force": forced}
                _write_json(_state_path(persona), st)
        _log("build", persona, trigger=mode, reason=(reasons or [""])[0][:60],
             reply=for_reply, failures=len(plan["failures"]),
             fail_rules=sorted({f.split(":")[0] for f in plan["failures"]}),
             placed=sum(1 for b in plan["blocks"] if b["kind"] == "task" and not b.get("history")),
             unplaced=len(plan["unplaced"]), **_churn(prev, plan),
             ms=int((_time.monotonic() - t0) * 1000),
             **({"v2_would_reshuffle": shadow["would_reshuffle"]} if shadow else {}))
        return plan


def request_reshuffle(reason: str, persona: str | None = None, force: bool = False) -> str:
    """Ask for a reshuffle of the rest of today. The next read rebuilds in code; with the model
    on, the tick refines it off the reply path."""
    persona = resolve_persona(persona)
    with persona_scope(persona):
        day = _today()
        with _locked(persona):
            st = _load_state(persona)
            st.setdefault("reshuffle", {})["requested"] = {
                "day": day.isoformat(), "reason": str(reason or "")[:120], "force": bool(force),
                "at": _now().isoformat(timespec="seconds")}
            _write_json(_state_path(persona), st)
    _log("reshuffle_requested", persona, force=force)
    return "noted — the rest of today will be reworked within a few minutes"


# --- rendering -------------------------------------------------------------------------------

def _hm(value) -> str:
    dt = _dt(value)
    return dt.strftime("%H:%M") if dt else "?"


def _label(b: dict) -> str:
    """A block as the Synthesizer reads it."""
    k = b["kind"]
    if k == "event":
        return f"{b['title']} (calendar{', partly attending' if b.get('partial') else ''})"
    if k == "routine":
        return f"{b['title']} (routine)"
    if k == "duty":
        return f"{b.get('duty', 'needed')} — {b['title']} (the user is needed)"
    if k == "hold":
        return (f"? {b['title']} `{b.get('key')}` — on the {b.get('calendar') or 'shared'} "
                f"calendar; not yet known whether it needs the user — ask once, record the answer "
                f"with answer_event (time held from screen and heavy work)")
    if k == "context":
        return f"{b['title']} — someone else's, nothing for the user" + (
            f" ({b['note']})" if b.get("note") else "")
    if k in ("meal", "ask") and b.get("ask"):
        return f"{b['title']} — {b['ask']}"
    if k == "travel":
        tr = b.get("travel") or {}
        est = ", estimated" if tr.get("estimated") else ""
        if b["id"].startswith("travel_home:"):
            return (f"home from {b['title'][len('travel home from '):]} "
                    f"({tr.get('minutes')} min by {tr.get('mode')}{est})")
        return f"leave for {b['title'][len('travel to '):]} ({tr.get('minutes')} min by {tr.get('mode')}{est})"
    if k == "task":
        bits = [b["title"], f"`{b['ref']}`"]
        if b.get("essential"):
            bits.append("essential")
        if b.get("displaced_protected") and b.get("rider_said"):
            # M3: said once per task, ever — not every day it is re-placed there.
            bits.append("in the user's own time — already explained once; do not repeat why")
        elif b.get("displaced_protected"):
            bits.append("takes the user's own time — say so")
        if b.get("condition"):
            bits.append(f"only {b['condition']} — ask")
        if not b.get("length_known", True):
            bits.append("length unknown")
        return " — ".join(bits)
    return b["title"]


def _panel_title(b: dict) -> str:
    """A block as the user reads it in the Today panel (the testing view, Q1)."""
    k = b["kind"]
    if k == "hold":
        return f"{b['title']} — anything needed from you?"
    if k == "context":
        return f"{b['title']} (not yours)"
    if k == "duty":
        return f"{b.get('duty', 'needed')}: {b['title']}"
    if k in ("meal", "ask") and b.get("ask"):
        return f"{b['title']} — {b['ask']}"
    if k == "task":
        return b["title"] + (f" ({b['condition']}?)" if b.get("condition") else "")
    if k in ("event", "own", "routine"):
        return b["title"]
    return _label(b)


def _task_status_text(b: dict, now: datetime) -> str:
    st = _status_of(b.get("ref"), b.get("copy", 0))
    if st == "done":
        return " ✓"
    if st == "skipped":
        return " (skipped)"
    if st == "closed":
        return " (no longer tracked)"
    if _dt(b["end"]) <= now:
        return " — no word yet" if b.get("essential") else " — unconfirmed"
    return ""


def _listed(plan: dict) -> list[dict]:
    """The blocks a reader sees. A task moved after its time passed unconfirmed shows once — at
    its latest time — not as a trail of "no word yet" rows."""
    blocks = [b for b in plan.get("blocks") or [] if b["kind"] not in ("protected", "wind_down")]
    latest: dict[tuple, str] = {}
    for b in blocks:
        if b["kind"] == "task":
            k = (b.get("ref"), b.get("copy", 0))
            latest[k] = max(latest.get(k, ""), b["start"])
    return [b for b in blocks if not (b["kind"] == "task" and b.get("history")
                                      and b["start"] < latest[(b.get("ref"), b.get("copy", 0))]
                                      and _status_of(b.get("ref"), b.get("copy", 0)) == "open")]


# What the voice may name as "next" (synth_now_next plan § 8 F7): never a break, someone else's
# event, a protected window or an unanswered hold (that goes to Asks). "First thing tomorrow" also
# skips meals and routines — breakfast is not news.
_NEXT_SKIP = ("break", "context", "protected", "wind_down", "hold")
_FIRST_SKIP = _NEXT_SKIP + ("meal", "routine")


def _calendar_caveat(plan: dict, now: datetime) -> str | None:
    """One line when the calendar behind the plan cannot be vouched for (DB-0910-02) — shared by
    the Synthesizer's block and the full read, so neither can describe a day as free on a failed
    read."""
    snap = _dt(plan.get("snapshot_at"))
    live = _load_state().get("snapshot") or {}
    failed, good = _dt(live.get("failed_at")), _dt(live.get("fetched_at"))
    if live.get("error") and failed and (good is None or failed > good):
        # The latest read failed (DB-0910-02: a remembered lecture stated as today's confirmed
        # commitment while CalDAV returned 401). A failure only stamps the old snapshot, so
        # without this line the header vouches for stale events — or for an empty day.
        # A success replaces the snapshot whole, which is what clears it.
        if good is None:
            return (f"(Calendar could not be read at {failed:%H:%M} — no events are known "
                    "for today; do not describe the day as free.)")
        at = f"{good:%H:%M}" if good.date() == now.date() else f"{good:%a %H:%M}"
        return (f"(Calendar could not be read at {failed:%H:%M} — events below are from "
                f"the last good read at {at}; do not state them as confirmed.)")
    if str(live.get("discovery") or "") == "not_connected":
        # A user with no calendar connected (plan § 4.8). Said outright, because the header
        # says the plan is kept "from the calendar" — without this line an empty day reads as
        # a free one, and "nothing on your calendar" would be the wrong answer.
        return ("(No calendar is connected — this plan has no events because none can be "
                "read, not because the day is free.)")
    if snap is None:
        return "(The calendar has not been read yet — events may be missing.)"
    if (now - snap) > timedelta(minutes=float(_limit("snapshot_max_age_minutes") or 10) + 5):
        return f"(Calendar as of {snap:%H:%M}.)"
    return None


def _is_boundary(b: dict) -> bool:
    """Where free time ends (§ 8 F5): the next thing that closes time to the user's own use — a
    hard block that is not a task or a planner's break, or a protected one. Read from the full
    block list, because `_listed` strips protected windows."""
    if b["kind"] in ("task", "break"):
        return False
    return _is_hard(b) or _is_protected(b) or b["kind"] == "wind_down"


def _free_line(plan: dict, now: datetime, now_b: dict | None) -> str | None:
    """The free window from now (or the end of what is under way) to the next boundary, when it
    is long enough to be worth saying, with what the planner already placed in it. Code names no
    task of its own here: the placement already weighed task against rest (Mike, S5)."""
    start = max(now, _dt(now_b["end"])) if now_b else now
    blocks = plan.get("blocks") or []
    # Inside family time, a hold or wind-down, the time is not the user's to spend — no Free line,
    # even though that block started before now and so is never the boundary ahead (Fable B2).
    if any(_dt(b["start"]) <= now < _dt(b["end"]) and (_is_protected(b) or b["kind"] == "wind_down")
           for b in blocks):
        return None
    bound = next((b for b in sorted(blocks, key=lambda b: b["start"])
                  if _dt(b["start"]) >= start and _is_boundary(b)), None)
    w = plan.get("window") or {}
    end = _dt(bound["start"]) if bound else _dt(w.get("bed"))
    if end is None or (end - start) < timedelta(minutes=float(_limit("free_min_minutes") or 45)):
        return None
    inside = [b for b in blocks if b["kind"] == "task" and start <= _dt(b["start"]) < end
              and _status_of(b.get("ref"), b.get("copy", 0)) == "open"]
    what = f"next: {_label(bound)} at {_hm(bound['start'])}" if bound else "then bedtime"
    line = f"Free until {_hm(end.isoformat())} ({what})"
    if inside:
        bits = []
        for b in inside[:2]:
            mins = int((_dt(b["end"]) - _dt(b["start"])).total_seconds() // 60)
            due = f", due {b['due']}" if b.get("due") else ""
            ahead = " — ahead of time, a suggestion only" if b.get("advance") else ""
            bits.append(f"{b['title']} `{b['ref']}` ({mins} min{due}){ahead}")
        line += ". Placed in it: " + "; ".join(bits) + ". The rest is the user's own time."
    else:
        line += " — nothing placed; the user's own time."
    return line


def _important(blocks: list[dict], day: date, now: datetime, exclude: set, horizon: list[str],
               findings: list[dict] | None = None, cascades: list[dict] | None = None,
               findings_max: int = 0) -> list[tuple[str, str, str]]:
    """Candidates the Synthesizer may raise (§ 8 F2), ranked and capped — often none. Calendar
    events never qualify by being on the calendar: they reach the user as Next or as a nudge.
    Habits, meals, routines, travel and chores never qualify.

    Returns (kind, text, id) — kind "task", "prep", "cascade" or "finding". New horizon findings
    and dismissal cascades join the ranking under the same cap (plan § 12 M2, § 10 R9), findings
    at most `findings_max` of it (Mike: at most one on an ordinary turn)."""
    ranked: list[tuple[float, str, str, str]] = []
    for b in blocks:
        if b.get("id") in exclude or b["kind"] != "task" or _dt(b["end"]) <= now:
            continue
        if _status_of(b.get("ref"), b.get("copy", 0)) != "open":
            continue
        if b.get("advance"):
            continue        # advance work is a suggestion, never Important (Fable diff review #6)
        due = _O()._d(b.get("due"))
        if b.get("stakes") == "vital" and due and due <= day + timedelta(days=1):
            when = "due today" if due <= day else "due tomorrow"
            ranked.append((0 if due <= day else 3, "task",
                           f"{b['title']} `{b['ref']}` — vital, {when} ({_hm(b['start'])})", b["id"]))
        elif b.get("displaced_protected") and not b.get("rider_said"):
            ranked.append((2, "task", f"{b['title']} `{b['ref']}` — takes the user's own time "
                                      f"({_hm(b['start'])}); say why, once", b["id"]))
    # A prerequisite ranks just under a vital deadline due today — it is what F3 exists to keep,
    # so the cap must not cut it first (Fable B3).
    ranked += [(0.5, "prep", f"{h} — needs something done first", "") for h in horizon]
    for f in (findings or [])[:max(0, findings_max)]:
        ranked.append((1, "finding", f["text"], f["key"]))
    ranked.sort(key=lambda r: r[0])
    cap = int(_limit("important_max") or 2)
    out = ranked[:cap]
    # A finding dated today or tomorrow is never held behind higher-ranked items: held, it is
    # past by the next day and dropped unsaid (Fable diff review #4). It takes the last slot.
    soon = {(day + timedelta(days=n)).isoformat() for n in (0, 1)}
    urgent = next((r for r in ranked if r[1] == "finding"
                   and any(f["key"] == r[3] and str(f.get("date") or "")[:10] in soon
                           for f in findings or [])), None)
    if urgent and urgent not in out and findings_max > 0 and out:
        out = out[:-1] + [urgent]
    return [(k, text, rid) for _, k, text, rid in out]


def _asks(plan: dict, now: datetime) -> list[str]:
    """Questions only the user can answer, gathered from the WHOLE day — dropping the Later list
    must not drop these (§ 8, finding 1 of the review's reading)."""
    out = []
    for b in _listed(plan):
        k = b["kind"]
        if k == "hold" and _dt(b["end"]) > now:
            out.append(f"{_hm(b['start'])} {_label(b)}")
        elif k in ("meal", "ask") and b.get("ask") and _dt(b["end"]) > now:
            out.append(f"{_hm(b['start'])} {_label(b)}")
        elif k == "task" and b.get("condition") and _dt(b["end"]) > now:
            out.append(f"{_hm(b['start'])} {b['title']} `{b['ref']}` — only {b['condition']} — ask")
        elif (k == "task" and b.get("essential") and b.get("history")
              and _status_of(b.get("ref"), b.get("copy", 0)) == "open"):
            out.append(f"{b['title']} `{b['ref']}` — essential, no word yet (now at "
                       f"{_hm(b['start'])}); ask once whether it happened")
    return out


def render_block(plan: dict | None, kind: str | None = None, due_now: list[dict] | None = None,
                 heads_up: bool = False, offer_rhythm: str | None = None,
                 allocation_gaps: list[dict] | None = None, tomorrow: dict | None = None,
                 ask_length: str | None = None, horizon: list[str] | None = None,
                 findings: list[dict] | None = None, cascades: list[dict] | None = None,
                 shown: dict | None = None, projects: list[dict] | None = None) -> str:
    """What the Synthesizer should say about the day, not the day itself (Mike, 2026-10-30:
    "REMOVE the need to be aware of the schedule"; amends R2). Now, the one thing next, free
    time, a short Important list and the questions only the user can answer. The whole day is
    `render_full`, reached through `read_day_plan` when the user asks. `horizon` is the
    findings that need something done first for today (morning) or tomorrow (evening close)."""
    if not plan:
        return ""
    now = _now()
    today = _O()._d(plan.get("day")) or now.date()
    try:
        state = _load_state()
    except Exception:  # noqa: BLE001 — no persona bound (a test, a smoke run): nothing remembered
        state = {}
    said = state.get("riders") or {}
    # M3: "takes your own time" is said once per task — a task already explained on an earlier
    # day keeps its place there, without the rider.
    plan = {**plan, "blocks": [({**b, "rider_said": True}
                                if b.get("displaced_protected") and b.get("task_id") in said
                                and said[b["task_id"]] < today.isoformat() else b)
                               for b in plan.get("blocks") or []]}
    rider_refs = {b.get("ref") for b in plan["blocks"] if b.get("rider_said")}
    record = shown if shown is not None else {}
    record.setdefault("findings", [])
    record.setdefault("cascades", [])
    record.setdefault("riders", [])
    out = ["TODAY'S PLAN — kept by code from the calendar, the tasks and the user's day shape. "
           "Authoritative for timing; whether a task is done comes from the Tasks section. "
           "What to do now, and the one thing after it. The user sees the whole day in the app "
           "— fetch it with read_day_plan only when they ask about their schedule."]
    w = plan.get("window") or {}
    if "stated" not in (w.get("wake_source"), w.get("bed_source")):
        out.append(f"(Waking hours {_hm(w.get('wake'))}–{_hm(w.get('bed'))} are assumed, not "
                   f"stated — ask once, when it fits.)")
    caveat = _calendar_caveat(plan, now)
    if caveat:
        out.append(caveat)
    try:
        from tools.day_shape import day_blocked
        if day_blocked(today):
            # [DB-1201-01] The nudge tick already stays quiet; this keeps the scheduled sessions
            # and replies from raising the same tasks themselves.
            out.append("BLOCKED DAY (from code): the user has set today aside. Do not raise a "
                       "task, ask whether one happened or suggest work today — answer what they "
                       "bring up. Their events and medicines are unaffected.")
    except Exception:  # noqa: BLE001 — never fail the block on the shape read
        pass
    listed = _listed(plan)
    now_b = next((b for b in listed if _dt(b["start"]) <= now < _dt(b["end"])
                  and b["kind"] not in _NEXT_SKIP), None)
    nxt = next((b for b in listed if _dt(b["start"]) > now and b["kind"] not in _NEXT_SKIP), None)
    ahead = " — ahead of time, a suggestion only"
    out.append(f"Now ({now:%H:%M}): " + (
        f"{_label(now_b)} (until {_hm(now_b['end'])})"
        + (_task_status_text(now_b, now) if now_b["kind"] == "task" else "")
        + (ahead if now_b.get("advance") else "")
        if now_b else "nothing planned"))
    if nxt:
        out.append(f"Next: {_hm(nxt['start'])} {_label(nxt)}" + (ahead if nxt.get("advance") else ""))
    free = _free_line(plan, now, now_b)
    if free:
        out.append(free)
    shown_ids = {b.get("id") for b in (now_b, nxt) if b}
    evening = kind == "evening_close"
    brief_or_close = kind in ("morning_brief", "evening_close")
    imp = _important(plan.get("blocks") or [], today, now, shown_ids, [] if evening else horizon or [],
                     findings=findings, cascades=cascades,
                     findings_max=int(_limit("important_max") or 2) if brief_or_close else 1)
    imp_lines = [text for k, text, _ in imp if k != "finding"]
    new_lines = [text for k, text, _ in imp if k == "finding"]
    if imp_lines:
        out.append("Important today (candidates — raise one only if it matters; often none): "
                   + "; ".join(imp_lines))
    if new_lines:
        # M2: the horizon block's delivery instruction, kept for what made the cap — the rest
        # waits for a later turn with its offers intact.
        out.append("New — the user has NOT been told yet; put it to them in this exchange, one "
                   "line, your own words, never as a list you were handed: " + "; ".join(new_lines))
    if projects:
        # A plan made out of sight (goal–task network § 10 R8): said once, next turn — stamped by
        # project_plan.note_said only once a reply says it, never on render.
        from tools.project_plan import render as _render_projects
        late = [p for p in projects if p.get("status") == "late"]
        rest = [p for p in projects if p.get("status") != "late"]
        if late:
            # A finish now past its date (§ 4.5, phase 3 § 17): Important, said once — the date
            # and one fix, code's arithmetic. Not a candidate to skip: managing the expected
            # finish is what the alert is for (§ 1, "Done").
            from tools.goal_network import render_late
            out.append("Important — the finish date has moved: "
                       + " ".join(render_late(p) for p in late))
        if rest:
            out.append("Planning, once each: " + " ".join(_render_projects(rest)))
        record["projects"] = [p["id"] for p in projects]
    record["findings"] += [rid for k, _, rid in imp if k == "finding"]
    record["cascades"] += [rid for k, _, rid in imp if k == "cascade"]
    record["riders"] += [b.get("task_id") for b in plan["blocks"]
                         if b.get("displaced_protected") and not b.get("rider_said")
                         and b.get("task_id") and (b.get("id") in shown_ids
                                                   or b.get("id") in {rid for _, _, rid in imp})]
    asks = _asks(plan, now)
    # R9's "X can't go ahead without Y — redo it?" is a question only the user can answer, so it
    # is an Ask, not an Important candidate the model may skip; it counts as asked only once a
    # brief or close has carried it (Fable diff review #5).
    # FIRST, and short (live 2026-11-22): placed last of seven asks as a paragraph that repeated
    # the whole decision tree, it was never among the two or three a reply carries — on two
    # "anything you need me to decide?" turns running. What to do with each answer is the conduct
    # module's (synthesizer_day_plan.md, "can't go ahead"), its one home; the ids are here.
    redo = []
    for c in cascades or []:
        later = ", ".join(f"`{i}`" for i, _w in (c.get("later") or [])[:4])
        if c.get("lapsed"):
            redo.append(f"\"{c['what']}\" `{c['id']}` ran out of time, so \"{c['end']}\" can't "
                        f"go ahead — ask once whether to redo it")
        else:
            # Mike, 2026-11-21: a skip may be an accident — the question is about intent.
            redo.append(f"\"{c['what']}\" `{c['id']}` was skipped, so \"{c['end']}\" can't go "
                        f"ahead — ask once whether that was on purpose"
                        + (f" (later steps {later})" if later else ""))
        record["cascades"].append(c["id"])
    asks = redo + asks
    # Phase 2 (ranking § 11 row 13): what the system starts from these paths — a protected-time
    # question, a raise — is capped at `prompts_per_day`, shared. An item already admitted today
    # shows again freely; a new one only while room is left (admitted on showing, after_render).
    # Past the cap a question simply waits, and its window stays protected.
    rst, room_ids, room = {}, set(), 0
    if _protected_acting() or _behind_acting():
        from tools import ranking as RK
        try:
            rst = RK.load_state()
        except Exception:  # noqa: BLE001 — no persona bound: nothing admitted yet
            rst = {}
        room_ids, room = RK.prompt_room(rst, today, RK.cfg())
    record.setdefault("prompts", [])

    def admit(pid: str) -> bool:
        nonlocal room
        if pid in room_ids:
            return True
        if room <= 0:
            return False
        room -= 1
        return True

    if _protected_acting():
        answered = set((rst.get("asks") or {}))
        for x in plan.get("intrusion_asks") or []:
            if x.get("id") in answered or not admit(x["id"]):
                continue
            record["prompts"].append(x["id"])
            asks.append(_intrusion_line(x))
    if brief_or_close:
        if _behind_acting():
            slips, weekly = _raises_v2(state, today, plan, rst)
            slips = [(tid, text) for tid, text in slips if admit(f"raise:{tid}")]
            record["prompts"] += [f"raise:{tid}" for tid, _ in slips]
            record["weekly"] = weekly
        else:
            slips = _slip_asks(state, today)
        asks += [text for _, text in slips]
        record.setdefault("slips", [])
        record["slips"] += [tid for tid, _ in slips]
    if asks:
        out.append("Asks — only the user can answer; one line, once each: " + "; ".join(asks))
    own = [f"{b['title']} {_hm(b['start'])}–{_hm(b['end'])}" for b in plan.get("blocks") or []
           if b["kind"] == "protected" and _dt(b["end"]) > now]
    if own:
        out.append("Protected — only what fits there (family time: light tasks with no screen): "
                   + ", ".join(own))
    if plan.get("unplaced"):
        # A protected-time question past today's cap was not put: it is not "waiting" (Fable #3).
        put = set(record.get("prompts") or [])

        def reason(u: dict) -> str:
            x = u.get("intrusion") or {}
            if x.get("decision") == "ask" and x.get("id") not in put:
                return f"kept out of {x.get('window_title') or 'protected time'} today"
            return u["reason"]
        out.append("Not placed: " + "; ".join(
            f"{u['title']} ({reason(u)})" for u in plan["unplaced"][:5]))
    if plan.get("notes"):
        # What the build could not resolve — no room for a meal, no starting point for travel,
        # a meeting moved onto something under way (Fable verify N2). Shown, never acted on.
        out.append("Notes: " + "; ".join(plan["notes"][:3]))
    proposals = rule_proposals()
    if proposals:
        out.append("Standing answers the user's own answers suggest — offer ONE, once; record it "
                   "with set_day_shape(event_rules) only on their yes: " + "; ".join(proposals[:2]))
    soon = [({**x, "why": "planned in time the user gave up once already — no need to explain again"}
             if x.get("ref") in rider_refs and "own time" in str(x.get("why")) else x)
            for x in plan.get("suggestions") or []
            if now - timedelta(minutes=5) <= _dt(x["at"]) <= now + timedelta(hours=3)
            # A protected-time wake whose question did not make today's cap is not said.
            and not (str(x.get("id") or "").startswith("nudge:ask:")
                     and x["id"][len("nudge:ask:"):] not in set(record.get("prompts") or []))]
    if soon:
        out.append("Suggested (yours to decide): " + " · ".join(
            f"{_hm(x['at'])} {x['kind']} — {x['title']}: {x['why']}" for x in soon[:6]))
    if evening:
        unconf = [f"{b['title']} `{b['ref']}`" for b in plan.get("blocks") or []
                  if b["kind"] == "task" and not b.get("essential") and _dt(b["end"]) <= now
                  and _status_of(b.get("ref"), b.get("copy", 0)) == "open"]
        if unconf:
            out.append("Unconfirmed today (non-essential) — ask about these in ONE line, once; "
                       "record what the user says; leave the rest: " + "; ".join(unconf))
        tonight = [f"{_hm(b['start'])} {_label(b)}" for b in listed
                   if _dt(b["start"]) > now and b["kind"] not in _FIRST_SKIP
                   and b.get("id") not in shown_ids]
        if tonight:
            out.append("Tonight: " + " · ".join(tonight[:3]))
        tb = _listed(tomorrow) if tomorrow else []
        first = next((b for b in tb if b["kind"] not in _FIRST_SKIP), None)
        if first:
            out.append(f"First thing tomorrow: {_hm(first['start'])} {_label(first)}")
        imp_t = _important(tomorrow.get("blocks") or [] if tomorrow else [],
                           today + timedelta(days=1), now,
                           {first.get("id")} if first else set(), horizon or [])
        if imp_t:
            out.append("Important tomorrow (candidates — raise only what needs something done "
                       "tonight or first thing): " + "; ".join(text for _, text, _ in imp_t))
    if allocation_gaps:
        out.append("Goals with no standing time this week — consult whoever owns the domain, "
                   "propose time, record it as a habit task linked to the goal: " + "; ".join(
                       f"{g['title']} ({g['id']}{', changed since its time was set' if g.get('changed') else ''})"
                       for g in allocation_gaps[:5]))
    if offer_rhythm:
        out.append(offer_rhythm)
    if brief_or_close and _flag("ranking_v2"):
        # Ranking Part B § 4.6: one intimate contact offered a keep-in-touch clock, once ever, on
        # a brief or a close — spent by showing it (after_render), so it is never asked twice.
        try:
            from tools import ranking as RK
            offer = RK.people_offer(None, today, RK.load_state())
        except Exception:  # noqa: BLE001 — no persona bound or no contacts: nothing to offer
            offer = None
        if offer:
            out.append(RK.offer_line(offer))
            record["people"] = [offer["contact_id"]]
    if ask_length:
        out.append(ask_length)
    if heads_up:
        out.append("[A fuller rework of the rest of today is under way — if it bears on your "
                   "answer, say so in one line, in everyday words.]")
    if due_now:
        out.append("DUE NOW: " + " · ".join(
            f"{_hm(x['at'])} {x['kind']} — {x['title']}: {x['why']}" for x in due_now))
    return "\n".join(out)


def render_full(plan: dict | None) -> str:
    """The whole day, as the user sees it in the app — for `read_day_plan` only (Mike, R2: "the
    whole day, including completed/missed items"). Never part of the per-turn block."""
    if not plan:
        return ""
    now = _now()
    out = ["THE DAY — the whole plan, read because the user asked about their schedule. Answer "
           "what they asked; do not read it all out."]
    caveat = _calendar_caveat(plan, now)
    if caveat:
        out.append(caveat)
    earlier, later, now_t = [], [], None
    for b in _listed(plan):
        s, e = _dt(b["start"]), _dt(b["end"])
        text = f"{_hm(b['start'])} {_label(b)}" + (_task_status_text(b, now) if b["kind"] == "task" else "")
        if e <= now:
            earlier.append(text)
        elif s <= now < e and now_t is None and b["kind"] != "break":
            now_t = text + f" (until {_hm(b['end'])})"
        else:
            later.append(text)
    if earlier:
        out.append("Earlier: " + " · ".join(earlier))
    out.append(f"Now ({now:%H:%M}): " + (now_t or "nothing planned"))
    if later:
        out.append("Later: " + " · ".join(later))
    if plan.get("unplaced"):
        out.append("Not placed: " + "; ".join(
            f"{u['title']} ({u['reason']})" for u in plan["unplaced"][:5]))
    return "\n".join(out)


def today_view(persona: str | None = None) -> dict:
    """For the app's Today panel while testing (Q1 (c)); {} when `show_in_app` is off."""
    if not _flag("show_in_app"):
        return {}
    # Reply semantics on the poll (Fable diff review S-6): no route lookup and no wait on the
    # lock — the background refresh does both, and the next poll has the result.
    plan = current(persona, reason="app", for_reply=True)
    if not plan:
        return {"blocks": [], "building": True}
    now = _now()
    rows = []
    listed = _listed(plan)
    # A meal asked about inside an event is one question on that event's row, not a second row
    # (watch day 2: "Greta and kids over for dinner" read as two entries).
    ids = {b.get("id") for b in listed}
    folded: dict[str, list[dict]] = {}
    for b in listed:
        if b["kind"] == "meal" and b.get("under") in ids:
            folded.setdefault(b["under"], []).append(b)
    for b in listed:
        if b["kind"] == "meal" and b.get("under") in folded:
            continue
        st = ""
        if b["kind"] == "task":
            st = _status_of(b.get("ref"), b.get("copy", 0))
            if st == "open" and _dt(b["end"]) <= now:
                st = "no word yet" if b.get("essential") else "unconfirmed"
        title = _panel_title(b).replace(f" — `{b.get('ref')}`", "").replace(f"`{b.get('ref')}`", "")
        for meal in folded.get(b.get("id"), []):
            title += f" · is that also {meal['title']} ({_hm(meal['start'])})?"
        rows.append({"start": _hm(b["start"]), "end": _hm(b["end"]), "kind": b["kind"],
                     "title": title,
                     "status": st, "past": _dt(b["end"]) <= now,
                     "now": _dt(b["start"]) <= now < _dt(b["end"])})
    return {"day": plan["day"], "built_at": plan.get("built_at"), "blocks": rows,
            "unplaced": [u["title"] for u in plan.get("unplaced") or []],
            "notes": list(plan.get("notes") or [])[:3],
            "calendar_read": bool(plan.get("snapshot_at"))}


# --- tomorrow, rhythm, goal time (plan § 5.10) -----------------------------------------------

def _evening_start(persona: str | None) -> time:
    try:
        import yaml
        from core.persona import persona_config_dir
        cfg = yaml.safe_load((persona_config_dir(persona) / "scheduler.yaml").read_text()) or {}
        t = ((cfg.get("schedules") or {}).get("evening_close") or {}).get("time")
        if t:
            return datetime.strptime(str(t), "%H:%M").time()
    except Exception:  # noqa: BLE001
        pass
    return time(19, 0)


def tomorrow_draft(persona: str | None = None, build: bool = False) -> dict | None:
    """Tomorrow, code-only, in the evening window. `build` makes it if missing or stale (> 2 h);
    the tick does that, never a reply."""
    persona = resolve_persona(persona)
    day = _today() + timedelta(days=1)
    path = _plan_path(day, persona)
    have = _read_json(path, None)
    now = _now()
    if not build:
        return have if have and have.get("draft") else None
    if now.time() < _evening_start(persona) and now.date() == _today():
        return have
    if have and have.get("draft") and (now - (_dt(have.get("built_at")) or now)) < timedelta(hours=2):
        return have
    if have and not have.get("draft"):
        return have
    state = _load_state(persona)
    plan = _build(day, persona, "reshuffle", ["evening draft"], None, now, _events_for(state, day),
                  _candidates(day, persona), allow_lookup=True, draft=True)
    with _locked(persona):
        _write_json(path, plan)
    _log("draft", persona, placed=sum(1 for b in plan["blocks"] if b["kind"] == "task"))
    return plan


def rhythm_offer(persona: str | None = None, mark: bool = False) -> str | None:
    """Q13: when the user's day visibly runs past midnight, offer once a fortnight to move the
    boundary. Code observes; Synth asks; only the user's yes changes it."""
    persona = resolve_persona(persona)
    O = _O()
    if O._day_starts(persona):
        return None
    state = _load_state(persona)
    last = _O()._d(state.get("rhythm_offered"))
    today = _today()
    if last and (today - last).days < 14:
        return None
    # Read the conversations once a day, not on every turn, and mark without blocking — this
    # runs on the reply path (Fable diff review S-7b).
    cached = state.get("rhythm") or {}
    if cached.get("day") == today.isoformat():
        offer = cached.get("offer")
        if offer and mark:
            _mark_rhythm(persona, today)
        return offer
    offer = _rhythm_compute(persona, today)
    with _locked(persona, wait_ms=int(_limit("reply_lock_ms") or 200)) as got:
        if got:
            st = _load_state(persona)
            st["rhythm"] = {"day": today.isoformat(), "offer": offer}
            _write_json(_state_path(persona), st)
    if offer and mark:
        _mark_rhythm(persona, today)
    return offer


def length_ask(persona: str | None, plan: dict | None, mark: bool = False) -> str | None:
    """The one task on today's plan whose length nobody has given, named for the Synthesizer to
    estimate and record — code-raised, because the instruction alone never fired (10-24 to
    10-26: 0 of 59 tasks carried a length, and nothing was asked). Since Stage 5 D12 the line
    says estimate, update on evidence, ask only for a task nobody could guess: the user is no
    longer asked how long things take. Each task is named once, ever; at most
    `length_asks_per_day` a day. `mark` records it as named."""
    if not plan:
        return None
    persona = resolve_persona(persona)
    state = _load_state(persona)
    asked = state.get("length_asked") or {}
    today = _today().isoformat()
    if sum(1 for d in asked.values() if d == today) >= int(_limit("length_asks_per_day") or 2):
        return None
    now = _now()
    pick = next((b for b in sorted(plan.get("blocks") or [], key=lambda b: b["start"])
                 if b["kind"] == "task" and not b.get("length_known", True)
                 and not b.get("history") and _dt(b["end"]) > now
                 and b.get("task_id") and b["task_id"] not in asked), None)
    if not pick:
        return None
    if mark:
        with _locked(persona, wait_ms=int(_limit("reply_lock_ms") or 200)) as got:
            if got:
                st = _load_state(persona)
                st.setdefault("length_asked", {})[pick["task_id"]] = today
                _write_json(_state_path(persona), st)
    return (f"No length on file for {pick['title']} `{pick['task_id']}` — record your estimate "
            f"with set_minutes as estimated, without announcing it. Ask in passing only if you "
            f"have no basis for a guess. No other task's length this turn.")


def _mark_rhythm(persona: str, today: date) -> None:
    with _locked(persona, wait_ms=int(_limit("reply_lock_ms") or 200)) as got:
        if got:
            st = _load_state(persona)
            st["rhythm_offered"] = today.isoformat()
            _write_json(_state_path(persona), st)


def _rhythm_compute(persona: str, today: date) -> str | None:
    late: dict[str, datetime] = {}
    conv = persona_data_dir(persona) / "conversations"
    for i in range(1, 15):
        d = today - timedelta(days=i - 1)
        path = conv / f"{d.isoformat()}.jsonl"
        try:
            lines = path.read_text().splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            ts = _dt(row.get("ts"))
            if row.get("proactive") or ts is None or ts.hour >= 5:
                continue
            key = (ts.date() - timedelta(days=1)).isoformat()
            if key not in late or ts > late[key]:
                late[key] = ts
    if len(late) < 9:
        return None
    mins = sorted(t.hour * 60 + t.minute for t in late.values())
    typical = mins[len(mins) // 2]
    end = f"{(typical // 30 + 1) * 30 // 60:02d}:{(typical // 30 + 1) * 30 % 60:02d}"
    return (f"The user's day seems to run past midnight (active after midnight on {len(late)} of "
            f"the last 14 days, usually until about {end}). Offer once, lightly, to end their "
            f"day later — update_task(task_id=\"settings\", action=\"day_starts\") on their yes.")


def allocation_gaps(persona: str | None = None) -> list[dict]:
    """Active goals with no habit task linked to them, or whose record changed since their time
    was set (Q6/F5) — for the weekly review."""
    O = _O()
    goals = O._goal_index()
    linked: dict[str, list[str]] = {}
    for t in O._load(persona):
        t = O._norm(t)
        if t.get("status") == "open" and t.get("kind") == "habit" and t.get("goal_id"):
            linked.setdefault(str(t["goal_id"]), []).append(str(t.get("goal_hash") or ""))
    out = []
    try:
        from tools.project_plan import has_plan
    except Exception:  # noqa: BLE001
        has_plan = None
    from tools.goals import not_started
    for gid, g in goals.items():
        if str(g.get("status") or "active") not in ("active", "at_risk", "not_started"):
            continue
        if not_started(g):
            continue        # taken on, starting later (§ 19): its weekly time is not due yet
        # A goal with one end date (S/M) is planned in steps, not given weekly time — the
        # "verified goal with no plan" sweep (tools/project_plan.py) covers it (§ 4.3).
        # An L goal keeps its weekly time even once planned (rolling wave, goal network § 17): its
        # steps are milestone work beside the recurring practice, not a replacement for it.
        # Only under `rolling_wave`: off, an L goal with steps (the M-then-resized route) is
        # skipped as in phase 2 (Fable diff review L9).
        size = str(g.get("size") or "").upper()
        wave_l = size == "L" and _flag("rolling_wave")
        if size in ("S", "M") or (not wave_l and has_plan and has_plan(gid, persona)):
            continue
        hashes = linked.get(gid)
        if not hashes:
            out.append({"id": gid, "title": g.get("title") or gid})
        elif O._goal_hash(g) not in hashes:
            out.append({"id": gid, "title": g.get("title") or gid, "changed": True})
    return out


# --- housekeeping ----------------------------------------------------------------------------

def prune(persona: str | None = None) -> int:
    """Plan files past retention, log rows past 90 days. Run once a day by the tick."""
    persona = resolve_persona(persona)
    today = _today()
    keep_days = int(_limit("plan_retention_days") or 3)
    removed = 0
    d = _dir(persona)
    for p in d.glob("plan_*.json") if d.exists() else []:
        day = _O()._d(p.stem[len("plan_"):])
        if day and (today - day).days > keep_days:
            try:
                p.unlink()
                removed += 1
            except OSError:
                pass
    cutoff = (today - timedelta(days=int(_limit("log_retention_days") or 90))).isoformat()
    path = _log_path(persona)
    with _locked(persona):
        try:
            rows = path.read_text().splitlines()
        except OSError:
            rows = []
        kept = [r for r in rows if r[8:18] >= cutoff or not r.startswith('{"at": "')]
        if len(kept) != len(rows):
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text("\n".join(kept) + ("\n" if kept else ""))
            os.chmod(tmp, 0o600)
            os.replace(tmp, path)
            removed += len(rows) - len(kept)
    return removed


# --- the reshuffle model (plan § 5.7) — Stage B ----------------------------------------------

_JSON_START = re.compile(r"\{")

# Tests inject a callable(payload: dict) -> str here; production calls the day_planner agent.
_MODEL_CALL = None


def _extract_json(raw: str) -> dict | None:
    """The first balanced JSON object in `raw` — not intake_extract's non-greedy `\\{.*?\\}`,
    which breaks on the nested object this contract returns."""
    if not raw:
        return None
    for m in _JSON_START.finditer(raw):
        depth, in_str, esc = 0, False, False
        for j in range(m.start(), len(raw)):
            ch = raw[j]
            if in_str:
                esc = (ch == "\\") and not esc
                if ch == '"' and not esc:
                    in_str = False
                if ch != "\\":
                    esc = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(raw[m.start():j + 1])
                        return obj if isinstance(obj, dict) else None
                    except ValueError:
                        break
    return None


def _payload(plan: dict, cands: list[dict], now: datetime, state: dict) -> dict:
    from tools.untrusted import wrap_untrusted
    # Protected windows and "?" holds carry what they admit (R2-11): the model may place only a
    # task whose activity is theirs or matches the filter there, as the validator checks.
    fixed = [{"start": b["start"], "end": b["end"], "kind": b["kind"],
              "title": wrap_untrusted(b["title"], source="calendar")
              if b["kind"] in ("event", "own", "hold", "duty") else b["title"],
              **({"admits": {"activities": b.get("activities") or [], "filter": b.get("allows")}}
                 if _is_protected(b) else {}),
              **({"partly": True} if b.get("partial") else {})}
             for b in plan["blocks"] if b["kind"] in ("event", "own", "travel", "meal", "protected",
                                                    "wind_down", "routine", "duty", "hold")
             and _dt(b["end"]) > now]
    try:
        from tools.ambient import _get_timezone
        tz = _get_timezone() or ""
    except Exception:  # noqa: BLE001
        tz = ""
    impacts = ((state.get("impact") or {}).get(plan["day"]) or [])[-3:]
    return {
        "today": plan["day"], "now": _iso(now), "timezone": tz, "window": plan["window"],
        "fixed": fixed,
        "candidates": [{k: c.get(k) for k in ("ref", "what", "minutes", "score", "essential",
                                               "stakes", "due", "domain", "goal", "copies",
                                               "activity", "device", "heavy", "solo", "after")}
                       for c in cands],
        "current_plan": [{"ref": b["ref"], "start": b["start"], "end": b["end"]}
                         for b in plan["blocks"] if b["kind"] == "task" and not b.get("history")],
        "user_notes": [i.get("text", "")[:200] for i in impacts],
    }


def _call_model(payload: dict, persona: str, thinking_budget: int | None = None) -> str:
    if _MODEL_CALL is not None:
        return (_MODEL_CALL(payload) if thinking_budget is None
                else _MODEL_CALL(payload, thinking_budget=thinking_budget))
    from core.spend_guard import check_before_session
    check_before_session()                    # raises SpendLimitExceeded — caught by the caller
    from core.orchestrator import run_session
    # bare=True gives the agent no clock, so the payload carries today, now and the timezone.
    # NOT complexity="quick": that would route it to the bulk tier (core/router.py).
    return run_session("day_planner", json.dumps(payload, ensure_ascii=False), persona=persona,
                       bare=True, proactive=True, thinking_budget=thinking_budget)


def start_reshuffle(persona: str | None = None) -> bool:
    """Start the model reshuffle on a worker, single-flight by marker (review V1-N3): the lock is
    held only to copy inputs and write the marker; the model call runs with no lock."""
    persona = resolve_persona(persona)
    if not _flag("reshuffle_model"):
        return False
    with persona_scope(persona):
        day, now = _today(), _now()
        stale_s = int(_limit("reshuffle_stale_seconds") or 180)
        with _locked(persona):
            st = _load_state(persona)
            rs = st.setdefault("reshuffle", {})
            pend = rs.get("pending") or {}
            if pend.get("day") != day.isoformat():
                return False
            inflight = rs.get("inflight") or {}
            started = _dt(inflight.get("started_at"))
            if started and (now - started).total_seconds() < stale_s:
                return False
            # Nothing to arrange, no model call (multi-user plan banner item 6; Mike: yes). The
            # first build of every day classifies as a reshuffle whatever it holds, and the worker
            # keeps only placements whose ref is a candidate — so with none, the model could only
            # hand back the code plan, at the price of a call and a daily counter slot. A new user
            # with no tasks and no calendar would pay that every morning. Checked here, under the
            # lock and before the marker or the counter is touched; the ledger read is file I/O,
            # which is what this lock is for. `pending` is cleared so the next tick does not
            # re-ask; a task added later re-classifies as a reshuffle and sets it again.
            cands = _candidates(day, persona)
            if not cands:
                rs["pending"] = None
                _write_json(_state_path(persona), st)
                _log("reshuffle", persona, outcome="skipped_empty", conflicts=0, ms=0)
                return False
            counters = st.setdefault("counters", {}).setdefault(day.isoformat(), {})
            if int(counters.get("reshuffles", 0)) >= int(_limit("reshuffles_per_day") or 12):
                rs["pending"] = None
                _write_json(_state_path(persona), st)
                _log("reshuffle_capped", persona)
                return False
            last = _dt(rs.get("last_model_at"))
            gap = int(_limit("reshuffle_gap_minutes") or 15)
            if last and (now - last) < timedelta(minutes=gap) and not pend.get("force"):
                return False
            gen = int(rs.get("gen") or 0) + 1
            rs.update(gen=gen, inflight={"gen": gen, "started_at": now.isoformat(timespec="seconds")},
                      pending=None)
            counters["reshuffles"] = int(counters.get("reshuffles", 0)) + 1
            _write_json(_state_path(persona), st)
            plan = _read_json(_plan_path(day, persona), None)
        if not plan:
            return False
        payload = _payload(plan, cands, now, st)     # `cands` as read under the lock above
        _spawn_bound(_reshuffle_worker, persona, gen, payload, name="reshuffle")
        return True


def _placements_ok(result) -> bool:
    return isinstance(result, dict) and isinstance(result.get("placements"), list)


def _reshuffle_worker(persona: str, gen: int, payload: dict) -> None:
    t0 = _time.monotonic()
    outcome, conflicts, retried = "failed", 0, False
    try:
        try:
            raw = _call_model(payload, persona)
        except Exception as exc:  # noqa: BLE001 — a spend refusal or a dead call: the code plan stands
            raw, outcome = "", f"call_failed:{type(exc).__name__}"
        result = _extract_json(raw)
        if outcome == "failed" and not _placements_ok(result):
            # Cut off or garbled: one retry with no thinking, so every reshuffle ends with a
            # complete answer or the code plan (Mike, 2026-10-28). Worst case ~16.4k + ~4k
            # tokens (~$0.075). Not after a failed call — a spend refusal must stay refused.
            # The validator below judges it exactly as it judges a full run.
            retried = True
            try:
                raw = _call_model(payload, persona, thinking_budget=0)
            except Exception as exc:  # noqa: BLE001
                raw, outcome = "", f"retry_call_failed:{type(exc).__name__}"
            result = _extract_json(raw)
        if not _placements_ok(result):
            if outcome == "failed":
                outcome = "unparseable" + ("_after_retry" if retried else "")
            return
        day, now = _today(), _now()
        state = _load_state(persona)
        prev = _read_json(_plan_path(day, persona), None)
        events = _events_for(state, day)
        cands = _candidates(day, persona)
        refs = {c["ref"] for c in cands}
        keep = [{"ref": p.get("ref"), "start": str(p.get("start") or "")[:16]}
                for p in result["placements"] if isinstance(p, dict) and p.get("ref") in refs]
        invented = sum(1 for p in result["placements"]
                       if isinstance(p, dict) and p.get("ref") not in refs)
        dropped = {d.get("ref"): str(d.get("reason") or "")[:80] for d in result.get("drop") or []
                   if isinstance(d, dict)}
        # Merge: the model's placements are kept where they fit on the CURRENT skeleton; code
        # fills anything it left out, unless it chose to drop it.
        plan = _build_from(day, persona, prev, now, events,
                           [c for c in cands if c["ref"] not in dropped], keep)
        placed_refs = {b["ref"] for b in plan["blocks"] if b["kind"] == "task" and not b.get("history")}
        kept_at = {(b["ref"], b["start"]) for b in plan["blocks"] if b["kind"] == "task"}
        conflicts = invented + sum(1 for k in keep if (k["ref"], k["start"]) not in kept_at)
        for ref, why in dropped.items():
            if ref in refs and ref not in placed_refs:
                c = next((x for x in cands if x["ref"] == ref), {})
                if c.get("essential"):
                    plan["unplaced"].append({"ref": ref, "title": c.get("what", ref),
                                             "reason": why or "left out", "essential": True,
                                             "vital": bool(c.get("vital"))})
                else:
                    plan.setdefault("dropped", []).append(ref)       # R2-9: no "Not placed" row
        plan["failures"] = validate(plan, events, cands, max(_round_up(now), _dt(plan["window"]["wake"])))
        # V3 applies to the model's own reply: a ref it invented rejects the whole refinement,
        # and so does a reply most of whose placements did not fit the current day.
        if plan["failures"] or invented or (keep and conflicts * 2 > len(keep)):
            outcome = "rejected"
            return
        plan["mode"] = "model"
        with _locked(persona):
            st = _load_state(persona)
            rs = st.setdefault("reshuffle", {})
            if int(rs.get("gen") or 0) != gen:
                outcome = "superseded"
                return
            _write_json(_plan_path(day, persona), plan)
            rs["inflight"] = None
            rs["last_model_at"] = now.isoformat(timespec="seconds")
            _write_json(_state_path(persona), st)
        outcome = "applied"
    finally:
        if outcome != "applied":
            try:
                with _locked(persona):
                    st = _load_state(persona)
                    rs = st.setdefault("reshuffle", {})
                    if int(rs.get("gen") or 0) == gen:
                        rs["inflight"] = None
                        _write_json(_state_path(persona), st)
            except Exception:  # noqa: BLE001
                pass
        # `retried` says the outcome came from the thinking-0 retry, so live use can show how
        # retries fare against full runs.
        _log("reshuffle", persona, outcome=outcome, conflicts=conflicts, retried=retried,
             ms=int((_time.monotonic() - t0) * 1000))


def _build_from(day: date, persona: str, prev: dict | None, now: datetime, events: list[dict],
                cands: list[dict], keep: list[dict]) -> dict:
    """A code build whose placements are seeded with `keep` (the model's), on today's skeleton."""
    seeded = dict(prev or {})
    plan = _build(day, persona, "reshuffle", ["model refinement"], seeded, now, events, cands,
                  allow_lookup=True, _seed=keep)
    return plan


# --- the ticks (Stage B registers them in core/scheduler.py) ---------------------------------

# --- prep tasks: the Red Book (goal–task network plan § 4.7, § 10 R2) -------------------------
# A horizon finding that needs something done first — "gather the Red Book and paperwork before
# Betty's 09:30 session" — becomes a task the plan places, nudges and checks, and that follows
# its event. Code only, in the scheduler's tick (R1 made the two ledgers safe to write from it).
# Behind `prep_tasks`; off closes the open ones with a reason and `prep_items` says them again (A3).

_PREP_SOURCE = "horizon-prep:"
_PREP_OFF = "prep tasks switched off"
_PREP_GONE = "its event was cancelled"
# Opened only this near (today + 2): the snapshot's own span, so the ledger is not filled weeks
# ahead — far precursors still reach the user as findings and in the weekly review.
_PREP_NEAR_DAYS = 2
# A6: placed from the day shape. Light, screen-free prep (packing a bag, finding a document) may
# share family time; a prep done on a screen may not.
_SCREEN_RE = re.compile(r"\b(online|e-?mail|form|website|portal|upload|submit|register|log ?in|"
                        r"print|pay|book)\b", re.IGNORECASE)


def _prep_what(pre: str) -> str:
    pre = pre.strip().rstrip(".")
    return pre[:1].upper() + pre[1:]


def _event_tokens(e: dict) -> frozenset:
    return _O()._task_tokens(f"{e.get('title', '')} {e.get('location', '')}")


def _match_event(item: dict, events: list[dict]) -> dict | None:
    """The calendar event a finding is about: same date, most shared title/venue words, at least
    one, and no tie (R2 — a finding carries no uid, so this is how the prep gets one)."""
    day = str(item.get("date") or "").strip()[:10]
    if not day:
        return None
    toks = _O()._task_tokens(f"{item.get('title', '')} {item.get('venue', '')}")
    scored = sorted(((len(toks & _event_tokens(e)), e) for e in events
                     if str(e.get("start") or "")[:10] == day), key=lambda x: -x[0])
    if not scored or scored[0][0] < 1 or (len(scored) > 1 and scored[1][0] == scored[0][0]):
        return None
    return scored[0][1]


# Words that name the KIND of event, never which one: a task saying "tomorrow's appointment"
# shares "appointment" with every appointment, so it cannot link a task to one of them alone.
_EVENT_GENERIC = frozenset({"appointment", "meeting", "session", "event", "class", "lesson",
                            "visit", "call", "party", "booking", "slot", "reservation"})


_EVENT_CUE_RE = re.compile(
    r"\b(to|for|before|at|ahead of)\s+(the|my|our|his|her|their|this|that|"
    r"(today|tomorrow|tonight|mon|tues|wednes|thurs|fri|satur|sun)\w*'?s?|\w+'s)?\s*"
    r"(appointment|meeting|session|visit|class|lesson|party|event|booking|interview|exam|"
    r"flight|trip|match|game|check-?up|consultation|hearing)\b", re.I)


def _chat_event(t: dict, events: list[dict], today: date) -> dict | None:
    """The calendar event a task the user stated is about (2026-11-21: "bring my old passport to
    tomorrow's appointment" became a plain task that did not follow the appointment). Same
    matching as `_match_event` — shared title/venue words, no tie — with the kind-of-event words
    taken out, over events on the task's due day or up to two days after it (a prep is done
    before its event), never one already started."""
    O = _O()
    text = f"{t.get('what', '')} {t.get('note', '')}"
    toks = O._task_tokens(text) - _EVENT_GENERIC
    if not toks:
        return None
    # One shared word is not enough on its own (Fable diff review #2: "Buy Matty new shoes" beside
    # a lone "Matty swim" would have moved a day earlier and closed itself when swimming started).
    # It takes two, or one plus words that point AT an event: "to tomorrow's appointment",
    # "before the visit", "for the interview".
    cue = bool(_EVENT_CUE_RE.search(text))
    due = O._d(t.get("due")) or today
    now = _now()
    scored = []
    for e in events:
        start = _dt(e.get("start"))
        if not start or start <= now or not (0 <= (start.date() - due).days <= 2):
            continue
        shared = len(toks & (_event_tokens(e) - _EVENT_GENERIC))
        if shared >= 2 or (shared == 1 and cue):
            scored.append((shared, e))
    scored.sort(key=lambda x: -x[0])
    if not scored or (len(scored) > 1 and scored[1][0] == scored[0][0]):
        return None
    return scored[0][1]


def link_prep_from_chat(task_id: str, persona: str | None = None) -> str | None:
    """Give a just-opened task `prep_for` when it is about an event in the calendar snapshot, so
    it follows the event (moves with it, closes when it starts or is cancelled) exactly as a prep
    opened from a finding does. Behind `prep_tasks`. Returns the event title linked, or None."""
    if not _flag("prep_tasks"):
        return None
    persona = resolve_persona(persona)
    O = _O()
    state = _load_state(persona)
    if not _snapshot_ok(state):
        return None
    events = (state.get("snapshot") or {}).get("events") or []
    tid = O._split_id(task_id)
    t = next((O._norm(x) for x in O._load(persona) if x.get("id") == tid), None)
    if (not t or t.get("status") != "open" or t.get("kind") != "deadline" or t.get("prep_for")
            or t.get("calendar_uid") or t.get("part_of")):
        return None
    today = _today()
    event = _chat_event(t, events, today)
    if not event:
        return None
    start = _dt(event["start"])
    # A date the user gave BEFORE the event is their own "by" and wins, as a finding's
    # `precursor_by` does; one on the event day means "before it", the prep's own default.
    stated = O._d(t.get("due"))
    by = stated if stated and stated < start.date() else None
    due, before = _prep_due(start.date(), by, start, today)
    title = str(event.get("title") or "")[:120]

    def apply(doc: dict) -> bool:
        row = O._find(doc["tasks"], tid)
        if not row or row.get("status") != "open" or row.get("prep_for"):
            return False
        row["prep_for"] = {"uid": event.get("uid") or "", "start": event["start"], "title": title,
                           "by": by.isoformat() if by else "", "chat": "1"}
        row["due"] = due.isoformat()
        row["moot_after"] = start.date().isoformat()
        if before:
            row["before"] = before
        row.setdefault("note", f"Before {title} on {start.date().isoformat()}")
        row.setdefault("history", []).append({"event": "linked_to_event", "at": O._stamp(),
                                              "title": title})
        return True

    return title if O._with_store(persona, apply) is True else None


def _prep_due(event_day: date | None, by: date | None, start: datetime | None, today: date
              ) -> tuple[date | None, str | None]:
    """(due, before) for a prep. `precursor_by` before the event wins; else the evening before;
    an event TODAY gives due today, before its start (A1) — whether or not the finding carried its
    own `precursor_by` (live data 2026-11-20: the Bupa prep lost its "before 15:30" on the day,
    because the `by` branch returned first). Never earlier than today."""
    before = (start.strftime("%H:%M") if start and event_day and event_day <= today
              and not (start.hour == 0 and start.minute == 0) else None)
    if by and (event_day is None or by < event_day):
        return max(by, today), before
    if event_day is None:
        return None, None
    if event_day <= today:
        return today, before
    return max(event_day - timedelta(days=1), today), None


def _snapshot_ok(state: dict) -> bool:
    snap = state.get("snapshot") or {}
    return bool(snap.get("fetched_at")) and not snap.get("error") and snap.get("discovery") != "not_connected"


def _prep_groups(rows: dict, today: date) -> list[list[str]]:
    """Findings that are one prep: same date, and titles that share two words — or one, when
    their precursors share two (A4/A7: three near-duplicate nursery findings open one task)."""
    O = _O()
    from tools.horizon import precursor_of
    live = []
    for key, row in sorted(rows.items()):
        item = row.get("item") or {}
        pre = precursor_of(item)
        if not pre:
            continue
        d = O._d(item.get("date"))
        if d and d < today:
            continue
        live.append((key, str(item.get("date") or "")[:10],
                     O._task_tokens(str(item.get("title") or "")), O._task_tokens(pre)))
    groups: list[list] = []
    for key, day, tt, pt in live:
        for g in groups:
            _k, gday, gtt, gpt = g[0]
            shared = len(tt & gtt)
            if day == gday and (shared >= 2 or (shared >= 1 and len(pt & gpt) >= 2)):
                g.append((key, day, tt, pt))
                break
        else:
            groups.append([(key, day, tt, pt)])
    return [[k for k, *_ in g] for g in groups]


def _prep_source(lead_key: str, pre: str) -> str:
    from tools.horizon import _norm as hnorm
    return _PREP_SOURCE + _digest(lead_key, hnorm(pre))


def _prep_sweep(persona: str, state: dict) -> str:
    """Open, follow and close prep tasks. Returns a short note for the tick's log line."""
    O = _O()
    from tools import horizon as H
    if not _flag("prep_tasks"):
        n = _prep_close_all(persona)
        return f"prep: off, {n} closed" if n else ""
    today, now = _today(), _now()
    snap_ok = _snapshot_ok(state)
    events = (state.get("snapshot") or {}).get("events") or [] if snap_ok else []
    rows = H.rows(persona)
    tasks = [O._norm(t) for t in O._load(persona)]
    by_id = {t["id"]: t for t in tasks}
    opened = moved = gone = refused = 0
    for keys in _prep_groups(rows, today):
        group = [(k, rows[k]) for k in keys]
        stamped = next((r.get("prep_task_id") for _k, r in group if r.get("prep_task_id")), None)
        if stamped or any(r.get("prep_refused") for _k, r in group):
            unstamped = [k for k, r in group if not r.get("prep_task_id") and not r.get("prep_refused")]
            if stamped and unstamped:
                H.stamp_prep(unstamped, persona, task_id=stamped)       # a sibling filed later
            continue
        lead_key, lead = group[0]
        item = lead.get("item") or {}
        pre = H.precursor_of(item)
        event = _match_event(item, events)
        start = _dt(event["start"]) if event else None
        event_day = start.date() if start else O._d(item.get("date"))
        due, before = _prep_due(event_day, O._d(item.get("precursor_by")), start, today)
        if due is None or (due - today).days > _PREP_NEAR_DAYS:
            continue                                   # not yet — a later tick opens it
        if start and start <= now:
            H.stamp_prep(keys, persona, refused="the event had already started")
            refused += 1
            continue
        what = _prep_what(pre)
        twin = O._open_duplicate(tasks, what)
        if twin:
            H.stamp_prep(keys, persona, task_id=twin["id"])            # already on the list
            continue
        # A task already linked to the same event, about the same thing (the user said "bring my
        # old passport to tomorrow's appointment" before Logistics filed the finding): adopted,
        # not twinned — the duplicate guard above only catches near-identical wording
        # (2026-11-21). Any part of the precursor the task does not say is added to its note.
        linked = _linked_prep(tasks, event, pre) if event else None
        if linked:
            _note_precursor(persona, linked, pre)
            H.stamp_prep(keys, persona, task_id=linked["id"])
            continue
        step = {"what": what, "kind": "deadline", "due": due.isoformat(), "domain": "logistics",
                "minutes": 15, "minutes_source": "estimated",
                "activity": "admin" if _SCREEN_RE.search(pre) else "errands",
                "note": f"Before {item.get('title')}" + (f" on {event_day.isoformat()}" if event_day else ""),
                "source_id": _prep_source(lead_key, pre),
                "prep_for": {"finding": lead_key, "title": str(item.get("title") or "")[:120],
                             "by": str(item.get("precursor_by") or "")[:10]}}
        if before:
            step["before"] = before
        if event_day:
            step["moot_after"] = event_day.isoformat()
        if event:
            step["prep_for"].update(uid=event.get("uid") or "", start=event["start"])
        res = O.open_plan([step], persona=persona, created_by="prep")
        if res.get("ok"):
            H.stamp_prep(keys, persona, task_id=res["ids"]["s0"])
            opened += 1
        else:
            # A8: stamped, never retried every five minutes. An open duplicate is adopted.
            dup = by_id.get(res.get("duplicate") or "")
            if dup and dup.get("status") == "open":
                H.stamp_prep(keys, persona, task_id=dup["id"])
            else:
                H.stamp_prep(keys, persona, refused=str(res.get("error") or "refused"))
                refused += 1
    moved, gone = _prep_follow(persona, state, tasks, today, snap_ok=snap_ok)
    _log("prep", persona, opened=opened, moved=moved, cancelled=gone, refused=refused)
    bits = [f"{n} {w}" for n, w in ((opened, "opened"), (moved, "moved"), (gone, "cancelled"),
                                    (refused, "refused")) if n]
    return ("prep: " + ", ".join(bits)) if bits else ""


def _linked_prep(tasks: list[dict], event: dict, pre: str) -> dict | None:
    """An open task already linked to this event whose words share one with the precursor. A
    task linked to the same event about something else ("book a taxi" beside "bring the
    passport") is a different prep, and the finding's still opens."""
    uid = event.get("uid")
    if not uid:
        return None
    O = _O()
    ptoks = O._task_tokens(pre) - _EVENT_GENERIC
    for t in tasks:
        pf = t.get("prep_for") or {}
        if (t.get("status") == "open" and pf.get("uid") == uid
                and ptoks & (O._task_tokens(t.get("what", "")) - _EVENT_GENERIC)):
            return t
    return None


def _note_precursor(persona: str, t: dict, pre: str) -> None:
    O = _O()
    pre = pre.strip().rstrip(".")
    if not pre or O._task_tokens(pre) <= O._task_tokens(f"{t.get('what', '')} {t.get('note', '')}"):
        return

    def apply(doc: dict) -> None:
        row = O._find(doc["tasks"], t["id"])
        if row and row.get("status") == "open":
            # Kept on prep_for, which `_prep_follow` carries into every note it rewrites (Fable
            # diff review #5: a note alone was overwritten on the event morning).
            pf = row.setdefault("prep_for", {})
            pf["also"] = pre[:160]
            own = row.get("note") and not str(row["note"]).startswith("Before ")
            row["note"] = (f"{row['note']}. Also: {pf['also']}" if own else _prep_note(row))

    O._with_store(persona, apply)


def _prep_note(t: dict) -> str:
    """The note a prep carries: "Before <event> on <day>", plus what else its finding asked."""
    pf = t.get("prep_for") or {}
    day = str(pf.get("start") or t.get("moot_after") or "")[:10]
    base = f"Before {pf.get('title', 'it')}" + (f" on {day}" if day else "")
    return base + (f". Also: {pf['also']}" if pf.get("also") else "")


_PREP_STARTED = "its event has started"
# After a lookup that could not tell (an error), the same event is not looked up again for this
# long — one CalDAV call per tick per unresolved prep would run for up to two days (Fable diff
# review #8).
_LOOKUP_BACKOFF = timedelta(hours=1)


def _prep_follow(persona: str, state: dict, tasks: list[dict], today: date,
                 snap_ok: bool = True) -> tuple[int, int]:
    """A9 and A1 on every tick, for every open prep linked to an event:
      - its (due, before) is re-derived from the event's start EVERY tick, not only when the
        event moves — a prep left undone the night before gets "before 09:30" on the morning
        itself, so it is never placed after the event (Fable diff review #1);
      - once the event has started it is closed moot — it can no longer help;
      - the event moved → due moves; deleted → moot, "its event was cancelled"; the calendar
        cannot tell, or the event is outside the snapshot → the stored start stands (R2)."""
    O = _O()
    now = _now()
    snap = state.get("snapshot") or {}
    sd = O._d(snap.get("day"))
    events = (snap.get("events") or []) if snap_ok else []
    lookups = dict(state.get("prep_lookups") or {})
    looked = False
    changes: dict[str, dict] = {}
    for t in tasks:
        pf = t.get("prep_for") or {}
        uid = pf.get("uid")
        # A prep opened from a finding, or a task the user stated about the event (`chat`).
        if t.get("status") != "open" or not uid or not (
                str(t.get("source_id") or "").startswith(_PREP_SOURCE) or pf.get("chat")):
            continue
        old = _dt(pf.get("start"))
        start = old
        inst = [e for e in events if e.get("uid") == uid]
        if inst:
            same = [e for e in inst if old and str(e["start"])[:10] == old.date().isoformat()]
            start = _dt((same or sorted(inst, key=lambda e: abs((_dt(e["start"]) - old).total_seconds())
                                        if old else 0))[0]["start"])
        elif snap_ok and old and sd and sd <= old.date() <= sd + timedelta(days=2):
            # Gone from a window it should be in: deleted, or moved out of the snapshot.
            last = _dt(lookups.get(uid))
            if not (last and now - last < _LOOKUP_BACKOFF):
                got = _lookup_event(uid, persona, old)
                looked = True
                if got == "gone":
                    changes[t["id"]] = {"close": _PREP_GONE}
                    lookups.pop(uid, None)
                    continue
                if isinstance(got, datetime):
                    start = got
                    lookups.pop(uid, None)
                else:
                    lookups[uid] = now.isoformat(timespec="seconds")
        if start is None:
            continue
        if start <= now:
            changes[t["id"]] = {"close": _PREP_STARTED}
            continue
        due, before = _prep_due(start.date(), O._d(pf.get("by")), start, today)
        if (start == old and due.isoformat() == t.get("due")
                and (before or None) == (t.get("before") or None)):
            continue
        changes[t["id"]] = {"start": start.isoformat(timespec="seconds"), "due": due,
                            "before": before, "day": start.date(), "moved": start != old}
    if looked:
        with _locked(persona):
            st = _load_state(persona)
            st["prep_lookups"] = lookups
            _write_json(_state_path(persona), st)
    if not changes:
        return 0, 0
    counts = {"moved": 0, "gone": 0}

    def apply(doc: dict) -> None:
        for t in doc["tasks"]:
            ch = changes.get(t.get("id"))
            if not ch or t.get("status") != "open":
                continue
            if ch.get("close"):
                t.update(status="moot", closed_at=O._stamp(), evidence=ch["close"])
                doc.setdefault("_history", []).append(O._one_off_row(t, "moot"))
                counts["gone"] += ch["close"] == _PREP_GONE
                continue
            if ch["due"].isoformat() != t.get("due"):
                t.setdefault("history", []).append({
                    "event": "rescheduled", "at": O._stamp(), "from": t.get("due"),
                    "to": ch["due"].isoformat(), "was_overdue": False,
                    "reason": "its event moved" if ch["moved"] else "its event is today"})
            t["due"], t["moot_after"] = ch["due"].isoformat(), ch["day"].isoformat()
            t["prep_for"] = {**(t.get("prep_for") or {}), "start": ch["start"]}
            if ch["before"]:
                t["before"] = ch["before"]
            else:
                t.pop("before", None)
            # A note the user gave a task they stated themselves is theirs and stays; a code-written
            # one ("Before …") is rewritten with the new day and what else the finding asked.
            if not t.get("note") or str(t["note"]).startswith("Before "):
                t["note"] = _prep_note(t)
            counts["moved"] += bool(ch["moved"])

    O._with_store(persona, apply)
    return counts["moved"], counts["gone"]


def _lookup_event(uid: str, persona: str, old: datetime | None):
    """Where the event went: its next start (the instance nearest the stored one, never before
    today), "gone" when a successful read of every calendar over the next 60 days does not hold
    it, None when the calendar cannot be read. A date-range query, not a GET by uid: a GET reads
    one calendar, assumes the resource is named by its uid, and returns a recurring series'
    FIRST start (Fable diff review #8). None never closes anything."""
    try:
        from tools.caldav import _query_events
        today = _today()
        raw = _query_events(today.isoformat(), (today + timedelta(days=60)).isoformat(),
                            persona=persona, calendars="all")
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(raw, dict) or raw.get("error") or raw.get("connected") is False:
        return None
    hits = [e for e in _normalise(raw.get("events") or []) if e.get("uid") == uid]
    if not hits:
        return "gone"
    starts = [_dt(e["start"]) for e in hits if _dt(e["start"])]
    if not starts:
        return None
    return min(starts, key=lambda s: abs((s - old).total_seconds())) if old else min(starts)


def _prep_close_all(persona: str) -> int:
    """A3: turning `prep_tasks` off closes the open prep tasks with a reason. Their findings are
    said again by `prep_items`, which only skips a converted one while the flag is on."""
    O = _O()
    if not any(t.get("status") == "open" and str(t.get("source_id") or "").startswith(_PREP_SOURCE)
               for t in O._load(persona)):
        return 0
    n = {"v": 0}

    def apply(doc: dict) -> None:
        for t in doc["tasks"]:
            if t.get("status") == "open" and str(t.get("source_id") or "").startswith(_PREP_SOURCE):
                t.update(status="moot", closed_at=O._stamp(), evidence=_PREP_OFF)
                doc.setdefault("_history", []).append(O._one_off_row(t, "moot"))
                n["v"] += 1

    O._with_store(persona, apply)
    return n["v"]


# --- tasks that slip from day to day (plan § 12 M3, Mike 2026-11-18) ---------------------------
# "Tasks pushed day to day should continue to be raised — with recognition that they've been
# missed — until completed or dismissed." Code counts: a one-off that sat on a day's plan and was
# still open at its end has slipped that day. Synth voices it, with dismissal offered.

def _record_slips(persona: str, today: date) -> int:
    O = _O()
    st = _load_state(persona)
    through = O._d(st.get("slips_through")) or (today - timedelta(days=int(_limit("plan_retention_days") or 3) + 1))
    days = []
    d = through + timedelta(days=1)
    while d < today:
        days.append(d)
        d += timedelta(days=1)
    tasks = {t["id"]: O._norm(t) for t in O._load(persona)}
    slips = dict(st.get("slips") or {})
    n = 0
    for day in days:
        plan = _read_json(_plan_path(day, persona), None) or {}
        ids = {b.get("task_id") for b in plan.get("blocks") or [] if b.get("kind") == "task"}
        # A task that did not fit at all slipped that day too (Fable diff review #2).
        ids |= {str(u.get("ref") or "").split("@", 1)[0] for u in plan.get("unplaced") or []}
        ids |= {str(r or "").split("@", 1)[0] for r in plan.get("dropped") or []}
        for tid in ids:
            t = tasks.get(tid)
            if not t or t.get("kind") not in O._ONE_OFF or t.get("kind") == "waiting":
                continue
            closed = O._stamp_day(t.get("closed_at"))
            if t.get("status") in O._TERMINAL and (closed is None or closed <= day):
                continue
            s = slips.get(tid) or {"first": day.isoformat(), "days": 0}
            if s.get("last") != day.isoformat():
                s.update(days=int(s.get("days") or 0) + 1, last=day.isoformat())
                # The dates themselves, the last fortnight's: a count cannot say whether four
                # slips fell in one week (goal network § 17, re-vet trigger 1; Fable L5).
                s["recent"] = (list(s.get("recent") or []) + [day.isoformat()])[-14:]
                slips[tid] = s
                n += 1
    slips = {k: v for k, v in slips.items()
             if k in tasks and tasks[k].get("status") == "open"}
    with _locked(persona):
        st = _load_state(persona)
        st["slips"] = slips
        st["slips_through"] = (today - timedelta(days=1)).isoformat()
        _write_json(_state_path(persona), st)
    return n


# At most this many slipped tasks are raised in one session (Fable diff review #2): the brief M2
# was built to shorten must not get them all back.
_SLIP_ASKS_MAX = 2


def _slip_asks(state: dict, today: date) -> list[tuple[str, str]]:
    """(task id, ask) for slipped tasks to raise TODAY: open, actionable today (one given a later
    day — rescheduled, deferred, "tomorrow" — is not), not already asked today, most slipped first,
    capped. Raised on the brief and the close only; stamped when shown (`after_render`), so once a
    day, every day, until done or dismissed (Mike, M3)."""
    O = _O()
    asked = state.get("slip_asked") or {}
    last_offer = state.get("slip_offered") or {}
    by_id = {t["id"]: O._norm(t) for t in O._load()}
    out = []
    # Least recently offered first, then most slipped: if the Synthesizer leaves a pair unsaid,
    # the next session offers the next pair, so every slipped task gets its turn (Fable live-fix
    # #3) — instead of the same two at every brief and close while the rest never come up.
    order = sorted((state.get("slips") or {}).items(),
                   key=lambda kv: (str(last_offer.get(kv[0]) or ""), -int(kv[1].get("days") or 0)))
    for tid, s in order:
        t = by_id.get(tid)
        if not t or t.get("status") != "open" or t.get("_blocked") or int(s.get("days") or 0) < 1:
            continue
        if asked.get(tid) == today.isoformat():
            continue
        v = O._view(t, today)
        if not ((v.get("actionable") and O._on_todays_list(t, v)) or v.get("state") in ("lapsed", "in_window")):
            continue
        if any(h.get("event") in ("rescheduled", "deferred") and O._stamp_day(h.get("at")) == today
               for h in t.get("history") or [] if isinstance(h, dict)):
            continue                            # answered today with "a set time"
        n = int(s["days"])
        out.append((tid, f"{t['what']} `{tid}` — slipped {n} day{'s' if n != 1 else ''} (first "
                         f"planned {s.get('first')}): say how long, then ask — now, a set time, or "
                         f"drop it (dismissed, their words)"))
        if len(out) >= _SLIP_ASKS_MAX:
            break
    return out


def _intrusion_line(x: dict) -> str:
    """A protected-time question (§ 4.5, B12, B29): the task, the time it would take, and a
    recommendation — answered in chat with answer_ask. No numbers: the cost is code's."""
    if x.get("recommend") == "other_time" and x.get("when"):
        when = _O()._d(x["when"])
        advice = f"suggest {when:%A} instead — it still keeps to its date" if when else \
            "suggest another day"
    else:
        advice = "suggest yes — it cannot wait"
    return (f"{x['title']} `{x['ref']}` — the only time left today is {x['window_title']} "
            f"({_hm(x['at'])}); ask once whether it may go there: yes, no, or another day "
            f"({advice}). Record the answer with answer_ask `{x['id']}`")


def _raises_v2(state: dict, today: date, plan: dict, rst: dict) -> tuple[list[tuple[str, str]], list[str]]:
    """Phase 2's raise (§ 11 row 13), replacing Part A's slipped-task asks under `behind_v2`:
    raised once when a placed task is skipped twice or its slack runs out; at most twice without
    new information, then to the weekly list (returned, written by after_render). Same caps and
    stamping as Part A: brief and close only, at most `_SLIP_ASKS_MAX`, said-once by note_said."""
    from tools import ranking as RK
    O = _O()
    tasks = [O._norm(t) for t in O._load()]
    by_id = {t["id"]: t for t in tasks}
    behind = bool((plan.get("behind") or {}).get("behind"))
    cands, weekly = RK.raise_candidates(tasks, state.get("slips") or {}, plan.get("late") or {},
                                        today, rst, RK.cfg(), behind)
    asked = state.get("slip_asked") or {}
    out = []
    for tid, why in cands:
        t = by_id[tid]
        if asked.get(tid) == today.isoformat() or t.get("_blocked"):
            continue
        if any(h.get("event") in ("rescheduled", "deferred") and O._stamp_day(h.get("at")) == today
               for h in t.get("history") or [] if isinstance(h, dict)):
            continue                            # answered today with "a set time"
        out.append((tid, f"{t['what']} `{tid}` — {why}: say so once, then ask — now, a set "
                         f"time, or drop it (dismissed, their words)"))
        if len(out) >= _SLIP_ASKS_MAX:
            break
    return out, weekly


# --- review finding #5: a nudge due near a scheduled session is no longer dropped (R10) ---------
# The recorded design (codebase_review_fixes_plan_2026-11-11.md, #5): the shield narrows to the
# conversational jobs in `shield_jobs:`, and what it carried reaches that session as DUE NOW.

def _is_travel(x: dict) -> bool:
    return str(x.get("id") or "").startswith("nudge:travel")


def _is_medication(ref: str | None) -> bool:
    """Kept on a day the user set aside: a medicine — linked to the medication profile, or caught
    by the name net the project's own dose test uses (`is_required_dose`; Fable review 2026-12-01
    #7: "Take blood pressure pills" has no link) — and a deadline due that very day, which a
    blocked day would otherwise hide until it was missed."""
    if not ref:
        return False
    try:
        from tools.obligations import _find, _load, _split_id, is_required_dose
        t = _find(_load(), _split_id(ref)) or {}
    except Exception:  # noqa: BLE001
        return False
    if not t:
        return False
    if t.get("medication") or is_required_dose(t):
        return True
    return t.get("kind") == "deadline" and str(t.get("due") or "")[:10] == _today().isoformat()


def _blocked_today(persona: str, plan: dict | None) -> bool:
    """[DB-1201-01] Whether the plan's day is one the user set aside (`day_overrides`,
    `what: blocked`). Never raises."""
    try:
        from tools.day_shape import day_blocked
        day = _O()._d((plan or {}).get("day")) or _today()
        with persona_scope(persona):
            return day_blocked(day, persona)
    except Exception:  # noqa: BLE001
        return False


def _settled(x: dict) -> bool:
    """Whether a carried suggestion no longer needs saying. A task's: done or closed. A travel
    "leave now": its moment has passed — 20 minutes after it, the nudge tick's own window — since
    "leave now" said at the meeting's start is a wrong instruction, not a late one (Fable live-fix
    review #1). `_ref_done` cannot answer for a travel ref (an event, not a task — it read the
    11-20 09:35 nudge as closed and dropped it)."""
    if _is_travel(x):
        at = _dt(x.get("at"))
        return bool(at and _now() > at + timedelta(minutes=20))
    ref = x.get("ref")
    if not ref:
        return False
    return _ref_done(ref, x.get("copy", 0))


def carried_due_now(persona: str, plan: dict | None, mark: bool = True) -> list[dict]:
    """Suggestions the nudge tick carried (a session was coming) and no session has surfaced yet,
    still worth saying — for a scheduled turn's DUE NOW. Read from what was stored at the carry,
    since the block may have ended since. Stamped as surfaced when `mark`."""
    if not plan:
        return []
    day = plan.get("day")
    state = _load_state(persona)
    handled = (state.get("handled") or {}).get(day) or {}
    now = _now()
    out = [h["item"] for h in handled.values()
           if isinstance(h, dict) and h.get("outcome") == "carried" and h.get("item")
           and not h.get("surfaced_at")
           and (_dt(h["item"].get("at")) or now) >= now - timedelta(hours=6)
           and not _settled(h["item"])]
    if out and mark:
        with _locked(persona):
            st = _load_state(persona)
            hh = (st.get("handled") or {}).get(day) or {}
            for x in out:
                if isinstance(hh.get(x["id"]), dict):
                    hh[x["id"]]["surfaced_at"] = now.isoformat(timespec="seconds")
            _write_json(_state_path(persona), st)
    return out


# --- what the block showed, recorded after it is built (M2, M3 rider, R9) ----------------------

def after_render(persona: str, shown: dict) -> None:
    """Charge the findings the block showed (M2 — a finding's two offers are spent by showing it).
    The say-once items — a slipped task, "takes your own time", the redo question (R9) — are only
    RECORDED as offered here; `note_said` stamps each once a reply actually says it. Stamping on
    render marked four slips asked on 2026-11-20 that neither the brief nor the close said.

    Offers are a LIST, one entry per render, each expiring after `_OFFER_REPLY_WINDOW`: a user
    turn rendering while a brief's Synthesizer is still running must not replace the brief's
    offer (Fable live-fix review #4). Each slip's last offer is also kept, so the next session
    offers the slips offered least recently and every one gets its turn (review #3)."""
    if not shown:
        return
    if shown.get("findings"):
        from tools.horizon import charge
        charge(shown["findings"], persona)
    if shown.get("people") or shown.get("prompts") or shown.get("weekly"):
        # A keep-in-touch offer (ranking § 4.6) is offered once: spent on showing, like a finding.
        # Phase 2's prompts are admitted under the day's cap on showing, and an item raised twice
        # with no news moves to the weekly list (§ 11 row 13).
        from tools import ranking as RK
        with _locked(persona):
            rst = RK.load_state(persona)
            po = rst.setdefault("people_offered", {})
            for cid in shown.get("people") or []:
                po.setdefault(cid, _today().isoformat())
            if shown.get("prompts"):
                RK.admit_prompts(rst, _today(), list(dict.fromkeys(shown["prompts"])), RK.cfg(persona))
            if shown.get("weekly"):
                RK.to_weekly(rst, shown["weekly"], _today())
            RK.save_state(rst, persona)
    offered = {k: list(dict.fromkeys(shown.get(k) or [])) for k in ("slips", "riders", "cascades")}
    if not any(offered.values()):
        return
    now = _now()
    O = _O()
    tasks = {t["id"]: O._norm(t) for t in O._load(persona)}
    with _locked(persona):
        st = _load_state(persona)
        live = [e for e in st.get("offered") or [] if isinstance(e, dict)
                and (_dt(e.get("at")) or now) > now - _OFFER_REPLY_WINDOW]
        live.append({"at": now.isoformat(timespec="seconds"), **offered})
        st["offered"] = live
        so = st.setdefault("slip_offered", {})
        sa = st.setdefault("slip_asked", {})
        for tid in offered["slips"]:
            so[tid] = now.isoformat(timespec="seconds")
            # A task with no identifying words can never be matched in a reply: offered is asked.
            if tid in tasks and not O._task_tokens(tasks[tid]["what"]):
                sa[tid] = now.date().isoformat()
        st["slip_offered"] = {k: v for k, v in so.items() if k in (st.get("slips") or {})}
        _write_json(_state_path(persona), st)


# How long an offer waits for its reply. A turn's reply follows its block within a minute or two;
# anything older belongs to a turn that never delivered.
_OFFER_REPLY_WINDOW = timedelta(minutes=15)

# Naming a task is not asking about it: "the VAT return is next at 2" must not count as saying it
# slipped (Fable live-fix review #2). Each item counts as said only when the reply names the task
# AND carries words of that question. A heuristic on the reply, deliberately loose on wording.
# Stems, not whole words (live check 2026-11-21): Synth asked the redo question exactly right —
# "…was dismissed earlier, which blocks step 2. Do you want step 1 reopened, or should that test
# sequence stay dropped?" — and none of `reopen`, `dismiss`, `block`, `drop` matched, so the
# cascade stayed unstamped and was re-offered every turn for three days.
_SAID_SIGNALS = {
    "slips": re.compile(r"\b(slip\w*|days?|since|put (it )?off|keeps? (getting )?(moved|pushed)|"
                        r"drop\w*|dismiss\w*|skip\w*|postpon\w*|still (not|open|waiting)|"
                        r"haven'?t|miss\w*|again)\b", re.I),
    "riders": re.compile(r"\b(own time|your time|evening\w*|family time|protect\w*|eats? into|"
                         r"cuts? into|takes? (up )?(some of )?your)\b", re.I),
    "cascades": re.compile(r"\b(redo\w*|re-?do\w*|again|without|can'?t|cannot|won'?t|go ahead|"
                           r"restart\w*|re-?open\w*|block\w*|drop\w*|dismiss\w*|skip\w*|"
                           r"bring (it |that )?back|undo\w*|on purpose|by accident|accidentally|meant to|mean to)\b", re.I),
}


_PLAN_WORDS = frozenset({"step", "part", "test", "one", "two", "three", "first", "second",
                         "next", "later", "plan", "check"})


def note_said(reply_text: str, persona: str | None = None) -> int:
    """After a delivered reply: stamp each say-once item a recent render offered that the reply
    says — its task's words (`_tokens_match`, as `obligations.note_raised`) AND a signal of that
    question (`_SAID_SIGNALS`). Stamped items leave every pending offer; the rest wait for another
    reply until their offer expires. Returns how many were stamped. Best effort."""
    reply = (reply_text or "").strip()
    if not reply:
        return 0
    persona = resolve_persona(persona)
    O = _O()
    now = _now()
    st = _load_state(persona)
    pending = [e for e in st.get("offered") or [] if isinstance(e, dict)
               and (_dt(e.get("at")) or now) > now - _OFFER_REPLY_WINDOW]
    if not pending:
        return 0
    rtoks = O._task_tokens(reply)
    tasks = {t["id"]: O._norm(t) for t in O._load(persona)}

    def names(*texts, generic: frozenset = frozenset()) -> bool:
        # The ordinary match, AND at least one shared word that is not plan scaffolding.
        return any(O._tokens_match(rtoks, O._task_tokens(x), single_ok=True)
                   and (rtoks & O._task_tokens(x)) - generic for x in texts if x)

    said: dict[str, set] = {"slips": set(), "riders": set(), "cascades": set()}
    for kind in said:
        # The redo question is the only question asked about a closed step, so a reply that
        # names the step and ends in a question has asked it, whatever words it used.
        asked = kind == "cascades" and reply.rstrip().endswith("?")
        if not (_SAID_SIGNALS[kind].search(reply) or asked):
            continue
        for e in pending:
            for tid in e.get(kind) or []:
                t = tasks.get(tid)
                if not t:
                    continue
                texts = [t["what"]]
                if kind == "cascades":
                    texts += [tasks[x]["what"] for x in (t.get("cascade") or {}).get("closed") or []
                              if x in tasks]
                # A plan's own scaffolding words name no step: on 11-22 "sequence the next
                # steps?" stamped "TEST B step 1 …" asked on the one word "step".
                if names(*texts, generic=_PLAN_WORDS if kind == "cascades" else frozenset()):
                    said[kind].add(tid)
    if not any(said.values()):
        return 0
    today = now.date().isoformat()
    with _locked(persona):
        st = _load_state(persona)
        sa = st.setdefault("slip_asked", {})
        for t in said["slips"]:
            sa[t] = today
        st["slip_asked"] = {k: v for k, v in sa.items() if k in (st.get("slips") or {})}
        r = st.setdefault("riders", {})
        for t in said["riders"]:
            r.setdefault(t, today)
        kept = []
        for e in st.get("offered") or []:
            if not isinstance(e, dict) or (_dt(e.get("at")) or now) <= now - _OFFER_REPLY_WINDOW:
                continue
            e = {**e, **{k: [x for x in e.get(k) or [] if x not in said[k]] for k in said}}
            if any(e.get(k) for k in said):
                kept.append(e)
        st["offered"] = kept
        _write_json(_state_path(persona), st)
    if said["cascades"]:
        O.mark_cascade_raised(sorted(said["cascades"]), persona)
    if said["slips"] and _behind_acting():
        # A phase 2 raise counts against its task only once said (§ 11 row 13: twice, no news).
        from tools import ranking as RK
        with _locked(persona):
            rst = RK.load_state(persona)
            RK.note_raised(rst, list(tasks.values()), sorted(said["slips"]), now.date())
            RK.save_state(rst, persona)
    return sum(len(v) for v in said.values())


def refresh_tick() -> str:
    """Every 5 minutes, silent: snapshot, gate, repair, a requested reshuffle (off the loop),
    tomorrow's draft in the evening, the ledger sweep on a day change, pruning once a day."""
    if not _flag("build"):
        return "day plan: off"
    persona = resolve_persona(None)
    state = _load_state(persona)
    age = _snapshot_age_minutes(state)
    if age is None or age > float(_limit("snapshot_max_age_minutes") or 10) or state.get("calendar_dirty"):
        refresh_snapshot(persona)
    today = _today()
    notes = []
    if state.get("last_day") != today.isoformat():
        try:
            notes.append(_O().sweep(persona))
        except Exception as exc:  # noqa: BLE001
            notes.append(f"sweep failed: {type(exc).__name__}")
        with _locked(persona):
            st = _load_state(persona)
            st["last_day"] = today.isoformat()
            _write_json(_state_path(persona), st)
        try:
            n = _record_slips(persona, today)
            if n:
                notes.append(f"{n} slip(s) recorded")
        except Exception as exc:  # noqa: BLE001
            notes.append(f"slips failed: {type(exc).__name__}")
        try:
            from tools.project_plan import sweep_unplanned
            n = sweep_unplanned(persona)
            if n:
                notes.append(f"{n} vetted goal(s) queued for a plan")
        except Exception as exc:  # noqa: BLE001
            notes.append(f"plan sweep failed: {type(exc).__name__}")
        # Ranking Part B phase 3 (plan §§ 4.11, 4.13): the back burner's daily reading — traced
        # always, parked only when live — and yesterday's signal rows. Code only.
        try:
            from tools.ranking_review import daily as _review_daily
            note = _review_daily(persona, today)
            if note:
                notes.append(note)
        except Exception as exc:  # noqa: BLE001 — never costs the day its plan
            notes.append(f"ranking review failed: {type(exc).__name__}")
        # Goal network phase 3 (§ 17): each planned goal's likely finish, and the re-vet
        # triggers — after the slips are recorded, which trigger 1 reads. Code only.
        try:
            from tools.goal_network import finish_daily, revet_daily
            n = finish_daily(persona, today)
            if n:
                notes.append(f"{n} finish alert(s)")
            n = revet_daily(persona, today)
            if n:
                notes.append(f"{n} re-vet(s) fired")
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[day_plan] goal network daily failed: {exc}")
            notes.append(f"goal network failed: {type(exc).__name__}")
    # Before `current()`, so a prep opened now is placed in this same tick (synth plan § 9).
    try:
        note = _prep_sweep(persona, _load_state(persona))
        if note:
            notes.append(note)
    except Exception as exc:  # noqa: BLE001 — a prep fault never costs the day its plan
        logger.warning(f"[day_plan] prep sweep failed: {exc}")
        notes.append(f"prep failed: {type(exc).__name__}")
    # The project planner (goal–task network § 10 R8): one queued plan at a time, off this tick,
    # on a worker; its steps are placed by the next tick's build, with no reshuffle (R5).
    planning = False
    try:
        # Rolling wave (§ 17): a milestone whose last step closed queues the next one's
        # expansion here, so it can start in this same tick, under the same cap.
        from tools.project_plan import advance_waves, start_planning
        n = advance_waves(persona)
        if n:
            notes.append(f"{n} milestone(s) queued")
        planning = start_planning(persona)
    except Exception as exc:  # noqa: BLE001 — a planner fault never costs the day its plan
        logger.warning(f"[day_plan] project planner failed to start: {exc}")
        notes.append(f"project planner failed: {type(exc).__name__}")
    if planning:
        notes.append("project planner started")
    # Ranking § 16: once a day (and on the first tick after a deploy), steps re-take their end
    # state's weight; and any task nobody judged is judged off this tick, on a worker.
    try:
        if state.get("reweighed") != today.isoformat():
            # `legacy` once, the first time: steps written under R5 carry `inferred` values.
            n = _O().reweigh_plan_steps(persona, legacy=not state.get("reweigh_legacy_done"))
            if isinstance(n, int):                 # an unreadable store returns its error text
                with _locked(persona):
                    st = _load_state(persona)
                    st["reweighed"] = today.isoformat()
                    st["reweigh_legacy_done"] = True
                    _write_json(_state_path(persona), st)
                if n:
                    notes.append(f"{n} plan step(s) reweighed")
            else:
                notes.append("reweigh skipped: the task store could not be read")
    except Exception as exc:  # noqa: BLE001 — a ranking fault never costs the day its plan
        logger.warning(f"[day_plan] reweigh failed: {exc}")
        notes.append(f"reweigh failed: {type(exc).__name__}")
    try:
        from tools.task_judge import start_judging
        if start_judging(persona):
            notes.append("task judge started")
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[day_plan] task judge failed to start: {exc}")
        notes.append(f"task judge failed: {type(exc).__name__}")
    plan = current(persona, reason="tick")
    started = start_reshuffle(persona)
    tomorrow_draft(persona, build=True)
    if state.get("pruned_on") != today.isoformat():
        prune(persona)
        with _locked(persona):
            st = _load_state(persona)
            st["pruned_on"] = today.isoformat()
            _write_json(_state_path(persona), st)
    return (f"day plan: {(plan or {}).get('trigger', 'none')}"
            + ("; model reshuffle started" if started else "")
            + (f"; {'; '.join(notes)}" if notes else ""))


def _quiet_now(persona: str) -> bool:
    try:
        from core.scheduler import _load_config, time_in_quiet_hours
        return time_in_quiet_hours(_load_config(persona), _now().time())
    except Exception:  # noqa: BLE001
        return False


def _idle_minutes(persona: str) -> float | None:
    try:
        from core.scheduler import _minutes_since_last_user_message
        return _minutes_since_last_user_message(persona)
    except Exception:  # noqa: BLE001
        return None


def _near_fixed(persona: str) -> str | None:
    """The fixed-session shield (review R1-6): `core.scheduler.near_fixed_session`, the scan the
    scheduler's own check-ins yield by, read at the planner's clock — a session still AHEAD only,
    because only one still to come can carry a nudge."""
    return _fixed_session_scan(persona, both_sides=False)


def _near_session(persona: str) -> str | None:
    """The same scan, both directions: a conversational fixed session within the window ahead
    OR just run — as the scheduler applies it to the check-in job (`_near_fixed_job_blocks`: "a
    check-in landing seven minutes after the morning brief is as redundant as one landing seven
    minutes before it"). For the empty-day check-in, which replaces that job (finding 33)."""
    return _fixed_session_scan(persona, both_sides=True)


def _fixed_session_scan(persona: str, both_sides: bool) -> str | None:
    try:
        from core import scheduler as S
        fn = getattr(S, "near_fixed_session", None)
        if not fn:
            return None
        cfg = S._load_config(persona)
        # Review finding #5 (R10): only a CONVERSATIONAL session carries a nudge — the Sunday
        # analysis jobs say nothing to the user, so yielding to them dropped it. Narrowed here,
        # from `shield_jobs:` in day_plan.yaml; core/scheduler.py is unchanged. No list = every
        # fixed job, as before.
        # A fixed job run by the Coordinator is a conversation; `shield_jobs:` in day_plan.yaml
        # only ADDS names to that. Not a name list alone: mike's VM has a child's school-run key (Sun
        # 16:00), which a list written from the template missed (2026-11-21).
        names = set(_cfg().load().get("shield_jobs") or [])
        cfg = {**cfg, "schedules": {k: v for k, v in (cfg.get("schedules") or {}).items()
                                    if isinstance(v, dict)
                                    and (v.get("agent") == "coordinator" or k in names)}}
        now = _now()
        hit = fn(cfg, now)
        if not hit or both_sides:
            return hit or None
        # Only a session still AHEAD carries the nudge (Fable diff review #3): the scan is
        # |now − session| ≤ window, so a nudge due 07:50 after a 07:30 brief was carried into a
        # session that had already run. A session ahead by d ≤ window is still within the window
        # `window` minutes from now; one already past is not. Same scan, no scheduler change.
        try:
            window = float(cfg.get("interval_near_fixed_minutes", 30))
        except (TypeError, ValueError):
            window = 30.0
        return hit if fn(cfg, now + timedelta(minutes=window)) else None
    except Exception:  # noqa: BLE001
        return None


# A carried nudge goes out as itself only this long after it was carried — the near-fixed window
# (30 min by default) plus the session's own run.
_CARRY_GRACE = timedelta(minutes=45)


_EMPTY_DAY_CHECKIN = (" Nothing is planned for the rest of today. Do not tell the user nothing "
                      "needs their attention — ask what's going on with them.")


def _checkins_paused(persona: str) -> str | None:
    """The check-in job the empty-day check-in replaces (`replaces_jobs`), when the user paused it
    in conversation ("stop the check-ins", tools/routines) — the twin of the scheduler's own gate
    for that job, which `_day_plan_owns` now skips (review finding 33). Read on every tick, so a
    resume takes effect on the next one. An unreadable pause store is not a pause, as in the
    scheduler."""
    try:
        from tools.routines import paused_checkins
        paused = paused_checkins(persona)
        return next((n for n in (_cfg().load().get("replaces_jobs") or []) if n in paused), None)
    except Exception:  # noqa: BLE001
        return None


def _checkin_prompt(persona: str) -> str:
    try:
        from core.scheduler import _load_config
        for name in (_cfg().load().get("replaces_jobs") or []):
            job = (_load_config(persona).get("schedules") or {}).get(name) or {}
            if job.get("prompt"):
                return str(job["prompt"])
    except Exception:  # noqa: BLE001
        pass
    return "Check in."


def nudge_tick() -> str | dict:
    """Every 5 minutes: wake the Synthesizer for what the plan marks due, batched into one wake
    (F2), or — on a day with nothing left planned — a check-in after a lag (Q3/F6). Gates quiet
    hours itself (the intake_sweep precedent) and never speaks over a live conversation."""
    if not (_flag("build") and _flag("nudges")):
        return "nudges: off"
    persona = resolve_persona(None)
    if _quiet_now(persona):
        return "nudges: quiet hours"
    # D2: nothing proactive during a new user's first interview — checked before anything is
    # marked handled, so what comes due meanwhile is not consumed (Stage 3 review S1).
    from core.interview import holds_proactive
    if holds_proactive(persona):
        return "nudges: holding for the first interview"
    idle = _idle_minutes(persona)
    if idle is not None and idle < 10:
        return "nudges: user is mid-conversation"
    plan = current(persona, reason="nudge tick")
    if not plan:
        return "nudges: no plan"
    now = _now()
    reminder = _due_reminders(persona, plan, now)
    if reminder:
        return reminder
    day = plan["day"]
    state = _load_state(persona)
    handled = (state.get("handled") or {}).get(day) or {}
    deferred = set(((state.get("deferred") or {}).get(day)) or [])
    due = [x for x in plan.get("suggestions") or []
           if x["id"] not in handled and x.get("ref") not in deferred and _dt(x["at"]) <= now <= _dt(x["at"]) + timedelta(minutes=20)
           and not (x["kind"] == "check" and _ref_done(x.get("ref"), x.get("copy", 0)))]
    shield = _near_fixed(persona)
    if not shield:
        # A nudge carried into a session that never surfaced it (the session was skipped, or ran
        # without a plan block) is not lost: once no session is ahead, it is sent as itself
        # (Fable diff review #3) — within the six hours `carried_due_now` would have used.
        late = [h["item"] for h in handled.values()
                if isinstance(h, dict) and h.get("outcome") == "carried" and h.get("item")
                and not h.get("surfaced_at") and not h.get("resent_at")
                # Time for the session it was carried into to run and surface it first.
                and (_dt(h.get("at")) or now) <= now - _CARRY_GRACE
                and h["item"].get("ref") not in deferred
                and (_dt(h["item"].get("at")) or now) >= now - timedelta(hours=6)
                and not _settled(h["item"])]
        if late:
            due = due + [x for x in late if x["id"] not in {d["id"] for d in due}]
    # [DB-1201-01] A day the user set aside (a birthday, a day off): task nudges and checks are
    # not said. What is kept: a "leave now" for an event they are going to, and a medicine's
    # reminder. Marked handled as "blocked" so a quiet item does not come back later that day.
    # The empty-day check-in below is also skipped. A reminder the user asked for ("remind me
    # in an hour", `_due_reminders` above) still comes.
    blocked = _blocked_today(persona, plan)
    if blocked and due:
        quiet = [x for x in due if not (_is_travel(x) or _is_medication(x.get("ref")))]
        if quiet:
            _mark(persona, day, quiet, "blocked")
        due = [x for x in due if x not in quiet]
        if not due:
            _log("nudge", persona, outcome="blocked_day", items=len(quiet))
            return f"nudges: {len(quiet)} quiet — the user set today aside"
    if due and shield:
        # A "leave now" cannot wait for the session: it goes out on time (Fable live-fix #1).
        hold = [x for x in due if not _is_travel(x)]
        if hold:
            _mark(persona, day, hold, "carried")
        due = [x for x in due if _is_travel(x)]
        if not due:
            return f"nudges: {len(hold)} carried by a fixed session ({shield})"
    text, outcome, what = "", "", ""
    if due:
        directive = ("DAY PLAN — due now. " + " ".join(
            f"({i}) {_hm(x['at'])} {x['kind']}: {x['title']} — {x['why']}."
            for i, x in enumerate(due, 1))
            + " Decide what, if anything, is worth saying to the user now. If nothing is, reply "
              "with exactly [HOLD] and nothing else.")
        from core.remote_client import send_one
        text = send_one(persona, directive, nudge=True)
        outcome, what = ("sent" if text.strip() else "held"), "nudge"
        _mark(persona, day, due, outcome)
    elif (_flag("owns_checkins") and not blocked and _empty_day(plan, now)
          and _checkin_due(state, day, now, idle)):
        # Review finding 33: a check-in the user paused stays paused here too, and one landing
        # within the window either side of a brief or close yields to it, as the fixed job did.
        paused = _checkins_paused(persona)
        if paused:
            return f"nudges: check-in paused by the user ({paused})"
        near = _near_session(persona)
        if near:
            return f"nudges: check-in yields to a fixed session ({near})"
        from core.remote_client import send_one
        # The fixed job's prompt is kept verbatim — session_kind() matches on it to load the
        # scheduled-session conduct — but it was written for a check-in that fired all day
        # ("raise it only if something matters"). This one fires only on an empty day, where
        # that reads as "say nothing matters", and it did: "nothing urgent requires your
        # attention right now" (Mike, 2026-09-05; still live 10-29). So the empty day is named.
        text = send_one(persona, _checkin_prompt(persona) + _EMPTY_DAY_CHECKIN)
        outcome, what = ("sent" if text.strip() else "empty"), "checkin"
        with _locked(persona):
            st = _load_state(persona)
            ci = st.setdefault("checkins", {}).setdefault(day, [])
            ci.append(now.isoformat(timespec="seconds"))
            _write_json(_state_path(persona), st)
    if not what:
        return "nudges: nothing due"
    _log(what, persona, outcome=outcome, items=len(due))
    if text.strip():
        # The phone offers Done / Not yet / Skipped on each ledger task the wake was about, one at
        # a time (Mike, 2026-10-28). A travel nudge carries an event, not a task — no buttons.
        tasks = [{"id": x["ref"], "title": x["title"],
                  "remind": _remind_options(plan, now, x["ref"])}
                 for x in due if x.get("ref") and "copy" in x]
        return {"notify": True, "title": "Metatron", "body": text, "tasks": tasks,
                "summary": f"{what} {outcome}"}
    return f"nudges: {what} {outcome}"


# --- "Not yet" → "remind me in …" (Stage C, Mike 2026-10-28) ---------------------------------

_REMIND_CHOICES = (30, 60, 180)
_TOMORROW_AFTER_WAKE_MIN = 60


def _remind_options(plan: dict, now: datetime, ref: str | None = None) -> list:
    """What "Not yet" offers: durations that land before bedtime, and "tomorrow" (Mike,
    2026-10-28 — "especially late in the day, end of the work day"). Android shows at most three
    buttons, so with tomorrow on offer the two shortest durations that fit keep their place.
    A daily habit gets no "tomorrow": today's dose does not carry to tomorrow, which has its own."""
    try:
        bed = _dt((plan.get("window") or {})["bed"])
        fits = [m for m in _REMIND_CHOICES if now + timedelta(minutes=m) <= bed]
    except (KeyError, TypeError, ValueError):
        fits = list(_REMIND_CHOICES)
    if ref is None or not _tomorrow_ok(ref):
        return fits[:3]
    return fits[:2] + ["tomorrow"]


def _tomorrow_ok(ref: str) -> bool:
    try:
        from tools.obligations import _find, _load, _split_id
        t = _find(_load(), _split_id(ref)) or {}
    except Exception:  # noqa: BLE001
        return False
    return bool(t) and not (t.get("kind") == "habit" and (t.get("every") or "day") == "day")


def remind_later(task_id: str, minutes: int = 0, persona: str | None = None,
                 when: str | None = None) -> str:
    """A tap on "remind me in N" — or "tomorrow" — from a notification. The reminder is sent by
    code when it comes due: the user asked for it, so the model is not asked whether to say it.
    "Tomorrow" lands an hour after tomorrow's wake (the day shape's, per weekday) and quiets the
    rest of today's nudges and checks for that task."""
    persona = resolve_persona(persona)
    tomorrow = (when or "").strip().lower() == "tomorrow"
    if not tomorrow:
        try:
            minutes = int(minutes)
        except (TypeError, ValueError):
            return "error: minutes must be a number"
        if not 5 <= minutes <= 720:
            return "error: minutes out of range"
    from tools.obligations import _find, _load, _split_id
    ref = (task_id or "").strip()[:120]          # a habit's ref keeps its "@period"
    with persona_scope(persona):
        task = _find(_load(persona), _split_id(ref))
    if not task:
        return "error: no such task"
    if tomorrow:
        from tools.day_shape import window_for
        with persona_scope(persona):
            wake, _bed = window_for(_today() + timedelta(days=1), persona)
        at = wake + timedelta(minutes=_TOMORROW_AFTER_WAKE_MIN)
    else:
        at = _now() + timedelta(minutes=minutes)
    with _locked(persona):
        st = _load_state(persona)
        if tomorrow:
            dfr = st.setdefault("deferred", {})
            for k in [k for k in dfr if k < _today().isoformat()]:
                dfr.pop(k, None)
            today_refs = dfr.setdefault(_today().isoformat(), [])
            if ref not in today_refs:
                today_refs.append(ref)
        rem = [r for r in st.get("reminders") or [] if r.get("task_id") != ref]
        rem.append({"task_id": ref, "title": str(task.get("what", ""))[:120],
                    "at": at.isoformat(timespec="seconds")})
        st["reminders"] = rem
        _write_json(_state_path(persona), st)
    # The task id is kept (an id, never words) so a goal's "not yet" taps count towards its re-vet
    # (goal network § 17, trigger 1); "not yet" otherwise leaves no lasting trace.
    _log("remind_requested", persona, minutes=None if tomorrow else minutes, tomorrow=tomorrow,
         ref=ref.split("@", 1)[0])
    return f"I'll remind you {'tomorrow ' if tomorrow else ''}at {at:%H:%M}."


def _due_reminders(persona: str, plan: dict, now: datetime) -> dict | None:
    """Reminders whose time has come, sent together. One more than 12 hours late is dropped, not
    sent — a reminder that arrives the next morning reminds of nothing."""
    with _locked(persona):
        st = _load_state(persona)
        rem = st.get("reminders") or []
        if not rem:
            return None
        due, keep = [], []
        for r in rem:
            try:
                at = _dt(r["at"])
            except (KeyError, TypeError, ValueError):
                continue
            if at > now:
                keep.append(r)
            elif now - at <= timedelta(hours=12):
                due.append(r)
        if len(keep) == len(rem):
            return None
        st["reminders"] = keep
        _write_json(_state_path(persona), st)
    if not due:
        return None
    # Done or closed meanwhile (in conversation, or in the Today panel) → nothing to remind of.
    with persona_scope(persona):
        due = [r for r in due if not _ref_done(r["task_id"])]
    _log("reminder", persona, outcome="sent" if due else "closed_meanwhile", items=len(due))
    if not due:
        return None
    body = ("Reminder: " + due[0]["title"]) if len(due) == 1 else \
        "Reminders: " + "; ".join(r["title"] for r in due)
    return {"notify": True, "title": "Metatron", "body": body,
            "tasks": [{"id": r["task_id"], "title": r["title"],
                       "remind": _remind_options(plan, now, r["task_id"])} for r in due],
            "summary": f"reminder sent ({len(due)})"}


def _mark(persona: str, day: str, items: list[dict], outcome: str) -> None:
    with _locked(persona):
        st = _load_state(persona)
        h = st.setdefault("handled", {})
        for k in [k for k in h if k < (_today() - timedelta(days=2)).isoformat()]:
            h.pop(k, None)
        h.setdefault(day, {}).update({x["id"]: {"outcome": outcome,
                                                "at": _now().isoformat(timespec="seconds"),
                                                # A carried item keeps what it was: by the time
                                                # it is surfaced its block may have ended and
                                                # left the plan's suggestions (R10).
                                                **({"item": {k: x.get(k) for k in (
                                                    "id", "kind", "at", "ref", "copy", "title",
                                                    "why") if k in x}}
                                                   if outcome == "carried" else {})}
                                      for x in items})
        _write_json(_state_path(persona), st)


def _empty_day(plan: dict, now: datetime) -> bool:
    return not any(b["kind"] in ("task", "event") and _dt(b["end"]) > now
                   for b in plan.get("blocks") or [])


def _checkin_due(state: dict, day: str, now: datetime, idle: float | None) -> bool:
    """F6 — today's numbers: idle ≥ 180 min, ≥ 180 min since the last, at most 3 a day."""
    stamps = [_dt(x) for x in ((state.get("checkins") or {}).get(day) or [])]
    stamps = [s for s in stamps if s]
    if len(stamps) >= 3:
        return False
    if stamps and (now - max(stamps)) < timedelta(minutes=180):
        return False
    return idle is None or idle >= 180


def note_schedule_impact(level: str, text: str, persona: str | None = None) -> None:
    """The Coordinator's SCHEDULE_IMPACT line (Stage B): minor is noted for the next reshuffle's
    input; major requests one now."""
    level = str(level or "").strip().lower()
    if level not in ("minor", "major") or not _flag("build"):
        return
    persona = resolve_persona(persona)
    with persona_scope(persona):
        day = _today().isoformat()
        with _locked(persona):
            st = _load_state(persona)
            st.setdefault("impact", {})
            st["impact"] = {k: v for k, v in st["impact"].items() if k >= day}
            st["impact"].setdefault(day, []).append(
                {"level": level, "text": str(text or "")[:200],
                 "at": _now().isoformat(timespec="seconds")})
            st["impact"][day] = st["impact"][day][-5:]
            _write_json(_state_path(persona), st)
    if level == "major":
        request_reshuffle("the user's day changed", persona)


def pending_heads_up(persona: str | None = None) -> bool:
    """Is a fuller rework requested or running? For the testing-phase heads-up (Q10)."""
    st = _load_state(resolve_persona(persona))
    rs = st.get("reshuffle") or {}
    day = _today().isoformat()
    return bool(((rs.get("requested") or {}).get("day") == day)
                or ((rs.get("pending") or {}).get("day") == day) or rs.get("inflight"))


# --- tools ------------------------------------------------------------------------------------

def answer_event(event: str, answer: str, evidence: str = "", scope: str = "series",
                 duty: str | None = None, load: str | None = None) -> str:
    """Record what a calendar event means for the user, on their word (plan § 18.3): there,
    needs_me (with the duty — childcare, a lift), someone_else, or noise. `scope` "series" covers
    every occurrence of a repeating event; "this_one" only the one named (review F1). Built in
    round 2, granted in Stage B."""
    answer = str(answer or "").strip().lower()
    if answer not in _EVENT_ANSWERS:
        return f"error: `answer` must be one of {', '.join(_EVENT_ANSWERS)}. Nothing was written."
    scope = str(scope or "series").strip().lower()
    if scope not in ("series", "this_one"):
        return "error: `scope` is series or this_one. Nothing was written."
    try:
        from tools.turn_context import current as _turn
        turn = _turn()
    except Exception:  # noqa: BLE001
        turn = None
    if turn is not None and not turn.get("user_turn"):
        return ("error: not recorded — what an event means for the user changes only on their "
                "own word, and this turn has nothing from them. Nothing was changed.")
    evidence = str(evidence or "").strip()
    if not evidence:
        return "error: `evidence` is required — quote what the user said. Nothing was written."
    key = str(event or "").strip()
    persona = resolve_persona(None)
    state = _load_state(persona)
    known = {e["key"]: e for e in (state.get("snapshot") or {}).get("events") or []}
    ev = known.get(key) or next((e for e in known.values() if e["uid"] == key), None)
    if ev is None:
        return (f"error: no event {key!r} in today's or tomorrow's calendar — use the id the plan "
                f"shows in backticks. Nothing was written.")
    rec = {"answer": answer, "at": _now().isoformat(timespec="seconds"),
           "evidence": evidence[:200], "title": ev["title"][:120]}
    if duty and answer == "needs_me":
        rec["duty"] = str(duty).strip().lower()[:40]
    if load in ("full", "partial"):
        rec["load"] = load
    with _locked(persona):
        data = _event_answers(persona)
        store = data.setdefault("occurrences" if scope == "this_one" else "series", {})
        store[ev["key"] if scope == "this_one" else ev["uid"]] = rec
        _write_json(_answers_path(persona), data)
    _log("event_answered", persona, answer=answer, scope=scope)
    what = {"there": "the user is there", "needs_me": f"the user is needed ({rec.get('duty', 'help')})",
            "someone_else": "someone else's, nothing for the user", "noise": "not shown"}[answer]
    return (f"recorded: {ev['title']} — {what}"
            f"{', every time' if scope == 'series' else ', this once'}. The plan follows.")


ANSWER_EVENT_SCHEMA = {
    "name": "answer_event",
    "description": (
        "Record what one of the user's calendar events means for them, when THEY say it: there "
        "(they attend), needs_me (it puts a duty on them — childcare while their partner is out, "
        "a lift), someone_else (another person's, nothing for them), or noise (a promotion, not "
        "for them). Their day is planned around it from then on. Only on their own word — quote "
        "it as evidence. `event` is the id the plan shows in backticks."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "event": {"type": "string", "description": "The event id from the plan."},
            "answer": {"type": "string", "enum": list(_EVENT_ANSWERS)},
            "duty": {"type": "string", "description": "needs_me only: what — childcare, a lift."},
            "load": {"type": "string", "enum": ["full", "partial"],
                     "description": "there only: partial when they are only partly taken up "
                                    "(a playdate where they still got an hour of work done)."},
            "scope": {"type": "string", "enum": ["series", "this_one"],
                      "description": "series (default): every occurrence; this_one: only this one."},
            "evidence": {"type": "string", "description": "The user's words that say it."},
        },
        "required": ["event", "answer", "evidence"],
    },
}


_ASK_ANSWERS = ("yes", "no", "other_time")
_ASK_KEEP_DAYS = 14


def answer_ask(ask_id: str, answer: str, when: str = "", evidence: str = "") -> str:
    """The user's answer to a protected-time question (ranking § 10 R5; plan § 4.5, B12, B29):
    yes — the task may take that time today; no — the time stays theirs today, and the task is
    not asked about again today; other_time — the task comes back on `when` (a later day, no later
    than its date: a defer, on their words). Answers come in chat only, on the user's own word;
    a question never answered leaves the window protected. The plan follows by itself."""
    if not _flag("build"):
        return "the day plan is not running"
    answer = str(answer or "").strip().lower()
    if answer not in _ASK_ANSWERS:
        return f"error: `answer` must be one of {', '.join(_ASK_ANSWERS)}. Nothing was written."
    try:
        from tools.turn_context import current as _turn
        turn = _turn()
    except Exception:  # noqa: BLE001
        turn = None
    if turn is not None and not turn.get("user_turn"):
        return ("error: not recorded — protected time is given up only on the user's own word, "
                "and this turn has nothing from them. Nothing was changed.")
    evidence = str(evidence or "").strip()
    if not evidence:
        return "error: `evidence` is required — quote what the user said. Nothing was written."
    persona = resolve_persona(None)
    day = _today()
    plan = _read_json(_plan_path(day, persona), None) or {}
    aid = str(ask_id or "").strip().strip("`")
    x = next((a for a in plan.get("intrusion_asks") or [] if a.get("id") == aid), None)
    if x is None:
        # The reply may have rendered a plan it could not write (the lock was busy): build and
        # write it now, and look again (Fable #10).
        plan = current(persona, reason="answer_ask") or {}
        x = next((a for a in plan.get("intrusion_asks") or [] if a.get("id") == aid), None)
    if x is None:
        return (f"error: no open question {aid!r} today — use the id the plan shows in backticks. "
                f"Nothing was written.")
    when_iso = None
    if answer == "other_time":
        when_iso = _O()._d(str(when or "").strip())
        if when_iso is None or when_iso <= day:
            return ("error: `when` must be a later day (YYYY-MM-DD). For a later time today, the "
                    "answer is no — the time stays theirs — and remind_later moves the task. "
                    "Nothing was written.")
        # The task is the one this plan asked about, so the answer need not name it:
        # `_defer`'s naming check is for a task the model picked from the user's words
        # (DB-1128-02). Flag off, update_task refuses `defer` exactly as before.
        O = _O()
        out = (O._defer(x["task_id"], when_iso.isoformat(), evidence, check_named=False)
               if O._ledger_fields() else
               O.update_task(x["task_id"], "defer", new_due=when_iso.isoformat(),
                             evidence=evidence))
        if str(out).startswith("error"):
            return (f"error: not moved — {out[7:].strip()} A day past its date needs a reschedule "
                    f"on the user's words first (update_task). Nothing else was written.")
    from tools import ranking as RK
    now = _now()
    with _locked(persona):
        st = RK.load_state(persona)
        asks = st.setdefault("asks", {})
        asks[aid] = {"task_id": x["task_id"], "window": x["window"],
                     "windows": list(x.get("windows") or [x["window"]]), "day": day.isoformat(),
                     "answer": answer, **({"when": when_iso.isoformat()} if when_iso else {}),
                     "at": now.isoformat(timespec="seconds"), "evidence": evidence[:200]}
        cut = (day - timedelta(days=_ASK_KEEP_DAYS)).isoformat()
        st["asks"] = {k: v for k, v in asks.items()
                      if isinstance(v, dict) and str(v.get("day") or "") > cut}
        RK.save_state(st, persona)
    _log("ask_answered", persona, answer=answer, cls=x.get("class"))
    if answer == "yes":
        return (f"recorded: {x['title']} may take {x['window_title']} today. The plan follows — "
                f"say once that it eats into that time.")
    if answer == "no":
        return (f"recorded: {x['window_title']} stays theirs today; {x['title']} is not placed "
                f"today and is not asked about again today.")
    return f"recorded: {x['title']} comes back on {when_iso.isoformat()}."


ANSWER_ASK_SCHEMA = {
    "name": "answer_ask",
    "description": (
        "Record the user's answer to a question the plan put to them about their protected time "
        "(family time, rest, exercise) — whether a task that cannot wait may take it today. yes: "
        "it may; no: the time stays theirs today; other_time: it comes back on a later day "
        "(`when`, no later than its date). Only on their own word — quote it as evidence. "
        "`ask_id` is the id the plan shows in backticks. Unanswered, the time stays protected."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "ask_id": {"type": "string", "description": "The question's id from the plan."},
            "answer": {"type": "string", "enum": list(_ASK_ANSWERS)},
            "when": {"type": "string",
                     "description": "other_time only: the day it comes back, YYYY-MM-DD."},
            "evidence": {"type": "string", "description": "The user's words that say it."},
        },
        "required": ["ask_id", "answer", "evidence"],
    },
}


_STOP = {"the", "and", "for", "with", "from", "into", "over", "time", "tbc", "day", "week"}


def rule_proposals(persona: str | None = None) -> list[str]:
    """When three answers about DIFFERENT events agree and their titles share a word, a standing
    rule is offered — as a proposal for the user, never applied on inference (Q4/F7)."""
    data = _event_answers(persona)
    groups: dict[tuple, list[str]] = {}
    for store in ("series", "occurrences"):
        for key, rec in (data.get(store) or {}).items():
            if isinstance(rec, dict) and rec.get("title"):
                uid = key.rsplit("@", 1)[0] if store == "occurrences" else key
                g = groups.setdefault((rec.get("answer"), rec.get("duty") or ""), [])
                if uid not in [u for u, _ in g]:
                    g.append((uid, rec["title"]))
    try:
        from tools.day_shape import read_shape
        ruled = {str(w).lower() for r in read_shape(persona).get("event_rules") or []
                 if isinstance(r, dict) for w in r.get("match") or []}
    except Exception:  # noqa: BLE001
        ruled = set()
    out = []
    for (answer, duty), items in groups.items():
        if len(items) < 3:
            continue
        words = [set(w for w in re.findall(r"[a-z][a-z']{2,}", t.lower()) if w not in _STOP)
                 for _, t in items]
        common = sorted(set.intersection(*words) - ruled)
        if common:
            out.append(f"events with “{common[0]}” → {answer}{f' ({duty})' if duty else ''} "
                       f"(answered so {len(items)} times)")
    return out


def request_replan(reason: str = "") -> str:
    """Synth's tool for the extraordinary case: ask for the rest of today to be reworked."""
    if not _flag("build"):
        return "the day plan is not running"
    return request_reshuffle(reason or "asked by the Synthesizer", force=True)


def read_day_plan(day: str = "today") -> str:
    """Synth's read of the whole day, for when the user asks about their schedule (synth_now_next
    plan § 3.3). The per-turn block deliberately holds only what is worth saying; this is the
    rest. Never builds anything — a reply never waits on a build (§ 8 F6)."""
    if not _flag("build"):
        return "the day plan is not running"
    persona = resolve_persona(None)
    if str(day).strip().lower() != "tomorrow":
        text = render_full(current(persona, reason="read", for_reply=True))
        return text or "Today's plan is not built yet — do not describe the day as free."
    draft = tomorrow_draft(persona)
    if draft:
        return "TOMORROW (draft — it may still change):\n" + render_full(draft).split("\n", 1)[-1]
    target = _today() + timedelta(days=1)
    # _events_for returns the whole three-day snapshot; only tomorrow's are tomorrow's (Fable B1).
    events = [e for e in _events_for(_load_state(persona), target)
              if not e.get("all_day") and str(e.get("start") or "")[:10] == target.isoformat()]
    head = (f"Tomorrow is not planned yet — it is drafted after "
            f"{_evening_start(persona):%H:%M}.")
    if not (_load_state(persona).get("snapshot") or {}).get("events") and not events:
        return head + " The calendar for tomorrow has not been read — do not describe it as free."
    if not events:
        return head + " No timed calendar events tomorrow; tasks due are under Tasks."
    return head + " Calendar for tomorrow: " + " · ".join(
        f"{_hm(e['start'])} {e['title']}" for e in events)


READ_DAY_PLAN_SCHEMA = {
    "name": "read_day_plan",
    "description": (
        "The user's whole plan for today, or tomorrow — only when they ask about their schedule "
        "(\"what's my afternoon like?\", \"what's on tomorrow?\"). Never to review the day "
        "unasked: what is worth saying is already in your input. Answer what they asked."
    ),
    "input_schema": {
        "type": "object",
        "properties": {"day": {"type": "string", "enum": ["today", "tomorrow"],
                               "description": "Which day. Defaults to today."}},
        "required": [],
    },
}


REQUEST_REPLAN_SCHEMA = {
    "name": "request_replan",
    "description": (
        "Ask for the rest of today to be reworked, now. Only for the extraordinary case — "
        "something has changed the user's day that the plan cannot see (they are unwell, the "
        "afternoon fell through, plans changed by phone). Ordinary changes — a task done, an "
        "event moved — are picked up on their own. The rework lands within a few minutes."
    ),
    "input_schema": {
        "type": "object",
        "properties": {"reason": {"type": "string",
                                  "description": "What changed, in a few words."}},
        "required": ["reason"],
    },
}


# ---------------------------------------------------------------------------
# Readers for other modules
# ---------------------------------------------------------------------------

def read_plan(day: date, persona: str | None = None) -> dict | None:
    """The stored plan for `day`, never built. None when there is none, it cannot be read, or it
    is not a JSON object. persona None is the bound persona."""
    plan = _read_json(_plan_path(day, persona), None)
    return plan if isinstance(plan, dict) else None


def read_state(persona: str | None = None) -> dict:
    """state.json as stored; {} when missing, unreadable or not an object."""
    return _load_state(persona)


def read_log_lines(persona: str | None = None) -> list[str]:
    """The day-plan event log (log.jsonl) as raw lines, oldest first; [] when missing or
    unreadable. Parsing a line is the caller's."""
    try:
        return _log_path(persona).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
