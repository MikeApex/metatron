"""
scripts/mark3_replay/build_set.py — the replay set: last month's real user messages from
both users, from the latest VM pull, each with Mark 1's actual reply, the write actions
Mark 1's trace recorded for that turn, and Mark 1's own latency.

    .venv/bin/python scripts/mark3_replay/build_set.py [--since 2026-11-14] [--sample N] [--seed 7]

Reads backups/mark3_replay/pull_2026-12-14/ (the 12-14 12:00 pull, extracted). Writes
backups/mark3_replay/set.jsonl. No model is called.

Which messages: every non-proactive exchange for `mike` and `iva` since --since, including
interview and goal-talk channels (Mirror inherits those turns at heavy depth; the replay
shows whether light knows to flag them). Proactive openings are not user messages and are
not replayed, but they stay in each message's recent turns, because a user is often
answering one.

Sampling, if --sample is given: all of the second user's messages are kept (there are few),
and Mike's are sampled uniformly with a fixed seed, so the set is reproducible.
"""

from __future__ import annotations

import argparse
import json
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from common import DATA, PERSONAS, PULL

READ_PREFIXES = ("read_", "get_", "search_", "list_", "lookup_", "find_", "check_",
                 "query_", "recall_", "fetch_")
BOOKKEEPING = {"write_quality_event", "request_build", "run_subagent"}


def _is_write(name: str) -> bool:
    return bool(name) and name not in BOOKKEEPING and not name.startswith(READ_PREFIXES)


def _parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).replace(tzinfo=None)


def _load_traces(persona: str) -> list[dict]:
    rows = []
    tdir = PULL / "data" / "personas" / persona / "traces"
    for f in sorted(tdir.glob("*.jsonl")):
        for line in f.read_text().splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if str(r.get("is_proactive")) in ("True", "true", "1"):
                continue
            rows.append(r)
    return rows


def _actions_from_trace(trace: dict) -> list[dict]:
    """Every write tool call any Mark 1 agent made this turn, with its result preview."""
    acts = []
    for step in trace.get("pipeline") or []:
        turns = step.get("turns")
        if not isinstance(turns, list):
            continue
        for t in turns:
            calls = t.get("tool_calls")
            if isinstance(calls, str):
                try:
                    import ast
                    calls = ast.literal_eval(calls)
                except Exception:
                    calls = []
            for c in calls or []:
                if not isinstance(c, dict) or not _is_write(c.get("name", "")):
                    continue
                acts.append({"name": c.get("name"),
                             "args": c.get("args"),
                             "result": str(c.get("result_preview", ""))[:300]})
    return acts


def _dur_s(trace: dict) -> float:
    try:
        return int(trace.get("duration_ms")) / 1000
    except (TypeError, ValueError):
        return 0.0


def _match_trace(traces: list[dict], user: str, ts: datetime) -> dict | None:
    """The trace whose user_input equals the message and whose END (start + duration) is
    closest to the exchange's ts, within 2 minutes. The exchange row is written when the
    turn ENDS; the trace is stamped when it STARTS (review 12-14, finding 1b).
    Trace times are local (Europe/London) and exchange times UTC; in Nov–Dec they agree."""
    best, best_d = None, None
    for r in traces:
        if (r.get("user_input") or "").strip() != user.strip():
            continue
        end = _parse_ts(r["ts"]) + timedelta(seconds=_dur_s(r))
        d = abs((end - ts).total_seconds())
        if d <= 120 and (best_d is None or d < best_d):
            best, best_d = r, d
    return best


UNTRACED_LEAD_S = 120   # interview and goal-talk turns have no trace; assume a 2-minute turn


def _start_ts(trace: dict | None, ts: datetime) -> str:
    """When the message ARRIVED, as a UTC ISO string in the database's own format. Every
    time filter in assemble.py uses this, so Mark 1's writes in reply to this very message
    never leak into the context (review 12-14, finding 1)."""
    start = _parse_ts(trace["ts"]) if trace else ts - timedelta(seconds=UNTRACED_LEAD_S)
    return start.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-11-14")
    ap.add_argument("--sample", type=int, default=0, help="target set size (0 = all)")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()

    db = sqlite3.connect(PULL / "data" / "conversations" / "metatron.db")
    out = []
    for persona in PERSONAS:
        traces = _load_traces(persona)
        rows = db.execute(
            "SELECT exchange_id, ts, user, assistant, IFNULL(channel,''), proactive "
            "FROM exchanges WHERE persona=? AND ts>=? ORDER BY ts", (persona, a.since)
        ).fetchall()
        for eid, ts, user, assistant, channel, proactive in rows:
            if proactive:
                continue
            t = _parse_ts(ts)
            trace = _match_trace(traces, user, t)
            out.append({
                "id": eid, "persona": persona, "ts": ts, "ts_start": _start_ts(trace, t),
                "channel": channel,
                "user": user, "mark1_reply": assistant,
                "mark1_actions": _actions_from_trace(trace) if trace else None,
                "mark1_duration_ms": int(trace["duration_ms"]) if trace and
                str(trace.get("duration_ms", "")).isdigit() else None,
                "mark1_trace_found": trace is not None,
            })

    if a.sample and len(out) > a.sample:
        keep = [r for r in out if r["persona"] != "mike"]
        mike = [r for r in out if r["persona"] == "mike"]
        rng = random.Random(a.seed)
        keep += rng.sample(mike, max(a.sample - len(keep), 0))
        out = sorted(keep, key=lambda r: r["ts"])

    path = DATA / "set.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
    found = sum(r["mark1_trace_found"] for r in out)
    print(f"{len(out)} messages -> {path} "
          f"({sum(r['persona']=='mike' for r in out)} mike, "
          f"{sum(r['persona']=='iva' for r in out)} second user); "
          f"Mark 1 trace matched for {found}")


if __name__ == "__main__":
    main()
