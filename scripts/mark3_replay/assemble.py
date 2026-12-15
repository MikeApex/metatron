"""
scripts/mark3_replay/assemble.py — the replay's stand-in for Mark 3's `assemble` step
(design § 2): code builds the context Mirror light answers from.

THIS IS A STAND-IN, AND THAT IS MEASURED. Mark 3's assemble reads the agenda and Mirror's
plan, which do not exist yet. Here code reads TODAY'S stores (the 12-14 pull) and filters
each to the message's own moment wherever a store carries a timestamp:
  - tasks: created at or before the message, and not yet closed at it;
  - coming up: horizon ledger items first seen at or before the message, dated -1..+14 days;
  - open threads and held items: added at or before the message;
  - the day plan: NOT included — the pull keeps only each day's final plan, re-plans and all;
  - people: contact cards for names in the message or the last turns (today's cards;
    only their interaction log is cut to the message's moment);
  - recent turns: the real chat before the message, openings included.
Stores with no timestamps (profile, goals, prime directive, mission, day shape) are today's
version. What leaks from the future, or is missing, is what the judge reports as a stand-in
miss.

Order is stable-first (constitution and Mirror's file are the system prompt; then the
per-user block; then the moment), so a repeated prefix can hit Vertex's implicit cache.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from common import PULL

LONDON = ZoneInfo("Europe/London")
TURN_CHARS = 1200
MAX_TASKS = 45
MAX_COMING = 30
RECENT_TURNS = 8
RECENT_WINDOW_H = 48


def _p(persona: str) -> Path:
    return PULL / "data" / "personas" / persona


def _c(persona: str) -> Path:
    return PULL / "config" / "personas" / persona


def _utc(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).replace(tzinfo=None)


def _local_naive(dt_utc: datetime) -> datetime:
    return dt_utc.replace(tzinfo=ZoneInfo("UTC")).astimezone(LONDON).replace(tzinfo=None)


def _to_dt(v) -> datetime | None:
    if not v:
        return None
    try:
        return datetime.fromisoformat(str(v).replace("Z", "")[:19])
    except ValueError:
        try:
            return datetime.fromisoformat(str(v)[:10])
        except ValueError:
            return None


def _yaml(path: Path):
    try:
        return yaml.safe_load(path.read_text())
    except Exception:
        return None


def _json(path: Path):
    try:
        return json.loads(path.read_text())
    except Exception:
        return None


# --------------------------------------------------------------------- stable block

def stable_block(persona: str) -> str:
    """Per-user, changes rarely: profile, purpose, goals, the day's usual shape."""
    parts = []
    prof = _yaml(_c(persona) / "profile.yaml") or {}
    for k in ("account_email", "contact"):
        prof.pop(k, None)
    parts.append("## About them\n" + yaml.safe_dump(prof, sort_keys=False, allow_unicode=True))
    for name, title in (("prime_directive.md", "Their purpose, in their words"),
                        ("mission.md", "Their guiding star")):
        f = _c(persona) / name
        if f.exists():
            parts.append(f"## {title}\n{f.read_text().strip()}")
    goals = _yaml(_c(persona) / "goals.yaml") or {}
    lines = []
    for horizon, items in goals.items():
        if not isinstance(items, list):
            continue
        for g in items:
            if not isinstance(g, dict) or g.get("status") in ("removed", "archived", "done"):
                continue
            lines.append(f"- [{horizon} {g.get('id')}] {g.get('title')} ({g.get('status')}): "
                         f"{g.get('shareable_what', '')}"
                         + (f" — why: {g['private_why']}" if g.get("private_why") else "")
                         + (f" — revisit {g['revisit_on']}" if g.get("revisit_on") else ""))
    parts.append("## Their goals\n" + ("\n".join(lines) or "(none recorded)"))
    shape = _yaml(_p(persona) / "day_shape.yaml")
    if shape:
        parts.append("## Their usual day\n" + yaml.safe_dump(shape, sort_keys=False,
                                                              allow_unicode=True)[:6000])
    return "\n\n".join(parts)


# --------------------------------------------------------------------- the moment

def _tasks(persona: str, t: datetime) -> tuple[str, int]:
    data = _yaml(_p(persona) / "tasks.yaml") or {}
    rows = []
    for x in data.get("tasks", []):
        created = _to_dt(x.get("created_at"))
        closed = _to_dt(x.get("closed_at"))
        if created and created > t:
            continue
        status = x.get("status")
        if status != "open" and not (closed and closed > t):
            continue
        rows.append(x)
    rows.sort(key=lambda x: str(x.get("due") or "9999"))
    out = []
    for x in rows[:MAX_TASKS]:
        bits = [f"- {x.get('what')}", f"due {x.get('due')}" if x.get("due") else None,
                x.get("kind"), f"id {x.get('id')}"]
        if x.get("note") and x.get("note") != x.get("what"):
            bits.append(f"note: {str(x['note'])[:120]}")
        out.append(" · ".join(b for b in bits if b))
    more = f"\n(+{len(rows) - MAX_TASKS} more)" if len(rows) > MAX_TASKS else ""
    return ("\n".join(out) or "(none open)") + more, len(rows)


def _coming(persona: str, t: datetime) -> tuple[str, int]:
    led = _json(_p(persona) / "horizon" / "ledger.json") or {}
    lo, hi = (t - timedelta(days=1)).date(), (t + timedelta(days=14)).date()
    rows = []
    for v in led.values():
        if not isinstance(v, dict):
            continue
        seen = _to_dt(v.get("first_seen"))
        item = v.get("item") or {}
        d = _to_dt(item.get("date"))
        if not d or (seen and seen > t) or not (lo <= d.date() <= hi):
            continue
        rows.append((d, item))
    rows.sort(key=lambda r: r[0])
    out = [f"- {d:%a %d %b}: {it.get('title')}"
           + (f" — {it['detail']}" if it.get("detail") and it.get("detail") != it.get("title")
              else "")
           + (f" @ {it['venue']}" if it.get("venue") else "")
           for d, it in rows[:MAX_COMING]]
    return "\n".join(out) or "(nothing on record)", len(rows)


def _threads(persona: str, t: datetime) -> str:
    ctx = _json(_p(persona) / "context.json") or {}
    out = []
    for key, label, date_key in (("open_threads", "open", "added"),
                                 ("held_items", "held", "held_since")):
        for x in ctx.get(key, []) or []:
            if isinstance(x, dict):
                d = _to_dt(x.get(date_key))
                if d and d.date() > t.date():
                    continue
                out.append(f"- ({label}) {x.get('text')}")
    return "\n".join(out) or "(none)"


def _plan(persona: str, t: datetime) -> str:
    f = _p(persona) / "day_plan" / f"plan_{t:%Y-%m-%d}.json"
    pl = _json(f)
    if not pl:
        return ""
    out = []
    for b in pl.get("blocks", []) or []:
        s, e = str(b.get("start", ""))[11:16], str(b.get("end", ""))[11:16]
        out.append(f"- {s}–{e} {b.get('title')} ({b.get('kind')})")
    return "\n".join(out)


def _names_in(text: str, contact: dict) -> bool:
    cands = {contact.get("name"), contact.get("first_name"), contact.get("nickname")}
    rt = contact.get("referred_to_as")
    if isinstance(rt, list):
        cands.update(rt)
    for n in cands:
        if n and len(str(n)) >= 3 and re.search(rf"\b{re.escape(str(n))}\b", text, re.I):
            return True
    return False


def _people(persona: str, text: str, t: datetime) -> tuple[str, int]:
    contacts = _json(_p(persona) / "crm" / "contacts.json") or []
    out = []
    for c in contacts:
        if not isinstance(c, dict) or not _names_in(text, c):
            continue
        log = [e for e in (c.get("interaction_log") or [])
               if isinstance(e, dict) and (_to_dt(e.get("date")) or t) <= t][-3:]
        card = {k: c.get(k) for k in ("name", "relationship_type", "referred_to_as",
                                      "important_dates", "kids_names", "spouse_name",
                                      "occupation") if c.get(k)}
        if c.get("notes"):
            card["notes"] = str(c["notes"])[:500]
        if log:
            card["recent"] = [str(e)[:160] for e in log]
        out.append("- " + json.dumps(card, ensure_ascii=False))
    return "\n".join(out[:8]) or "(no one named)", len(out)


def recent_turns(db: sqlite3.Connection, persona: str, ts: str) -> list[tuple[str, str, str]]:
    t = _utc(ts)
    lo = (t - timedelta(hours=RECENT_WINDOW_H)).isoformat()
    rows = db.execute(
        "SELECT ts, user, assistant, proactive FROM exchanges WHERE persona=? AND ts<? "
        "AND ts>=? ORDER BY ts DESC LIMIT ?", (persona, ts, lo, RECENT_TURNS)).fetchall()
    out = []
    for rts, user, assistant, proactive in reversed(rows):
        when = _local_naive(_utc(rts)).strftime("%a %H:%M")
        if proactive:
            out.append((when, "", assistant[:TURN_CHARS]))   # an opening: no user words
        else:
            out.append((when, user[:TURN_CHARS], assistant[:TURN_CHARS]))
    return out


def assemble(db: sqlite3.Connection, row: dict) -> dict:
    """Context as of the message's ARRIVAL (`ts_start`), not the exchange row's `ts`, which
    is written when Mark 1's turn ends — by then Mark 1 had already written the tasks and
    events it made from this message (review 12-14, finding 1).

    The day plan is NOT included: the pull holds only each day's final plan file, which
    includes re-plans made after (and because of) the message (finding 2)."""
    persona, ts = row["persona"], row.get("ts_start") or row["ts"]
    t_local = _local_naive(_utc(ts))
    turns = recent_turns(db, persona, ts)
    name_text = row["user"] + " " + " ".join(u + " " + a for _, u, a in turns[-3:])
    tasks, n_tasks = _tasks(persona, t_local)
    coming, n_coming = _coming(persona, t_local)
    people, n_people = _people(persona, name_text, t_local)
    plan = ""
    moment = [
        f"## Now\n{t_local:%A %d %B %Y, %H:%M} (Europe/London)",
        f"## Open tasks\n{tasks}",
        f"## Coming up (next two weeks)\n{coming}",
        f"## Open threads and held items\n{_threads(persona, t_local)}",
        f"## People this touches\n{people}",
    ]
    if plan:
        moment.append(f"## Today's plan\n{plan}")
    return {
        "stable": stable_block(persona),
        "moment": "\n\n".join(moment),
        "turns": turns,
        "meta": {"n_tasks": n_tasks, "n_coming": n_coming, "n_people": n_people,
                 "has_plan": bool(plan), "n_turns": len(turns)},
    }
