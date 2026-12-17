"""
tools/book.py — the Book's read side: cost per user per day, step timings, failed turns and
the disk-use line, read from what core/trace.py and the input journal already wrote.

Mark 3 plan § 6 row 1.6 (archive/plans/mark3_plan_2026-12-14.md); intent record 12-11 § 4.1.9
("cost per user per day visible from the start"); plan § 17 Unseen (5) — per-user cost had no
meter, because the spend guard's file is one per host for every user (survey fact 5).

WHAT IT COUNTS. Every model turn in a persona's trace file for the day — the pipeline's agents,
their nested specialists, the translator (core/translate.py, metered from 1.6), the capture
extractor and every background job that owns a trace — priced by the model named on its record.
Tool-call token fields are never counted: no path fills them, and a nested agent's own turns
already carry its tokens.

PRICES are never written here. They are the spend guard's (`config/modules/spend_guard.yaml`
through `core.spend_guard.estimate_usd`), so the Book and the daily stop price a token the same
way. One limit, named rather than hidden: `estimate_usd` applies a model's dated rate changes as
of TODAY, so a day before a rate change is re-priced at the new rate. Exact historical pricing
needs a date argument on `estimate_usd` — `core/spend_guard.py` is Red, so that is a proposal
(see the 1.6 report), not a change made here.

Reads counts and sizes only — never a trace's text, never a journal entry's content.

CLI:
    python -m tools.book --cost   [--persona P] [--date YYYY-MM-DD]
    python -m tools.book --disk   [--persona P]
    python -m tools.book --matrix [--date YYYY-MM-DD]
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import date
from pathlib import Path
from typing import Iterable

logger = logging.getLogger(__name__)

# The three stores the disk line covers (plan § 17, "Anything that persists": the journal and
# attachments never expire by design; traces are append-only JSONL).
DISK_STORES = ("input_journal", "attachments", "traces")


def _personas_root() -> Path:
    # core.trace.ROOT, not a second path helper: it is where the trace writer puts the files,
    # so the reader cannot drift from it (and tests that move ROOT move both).
    from core import trace as _tr
    return Path(_tr.ROOT) / "data" / "personas"


def _persona_dir(persona: str) -> Path:
    # The name reaches here from a query string (/monitor/book): validated like every
    # per-user path, so "../x" never becomes a directory to read.
    from core.persona import validate_persona_name
    return _personas_root() / validate_persona_name(persona)


def personas() -> list[str]:
    """Every persona with a data directory and a valid name, sorted."""
    from core.persona import PersonaError, validate_persona_name
    root = _personas_root()
    if not root.is_dir():
        return []
    out = []
    for p in root.iterdir():
        if not p.is_dir():
            continue
        try:
            out.append(validate_persona_name(p.name))
        except PersonaError:
            continue
    return sorted(out)


def _day(day: str | None) -> str:
    """A day as YYYY-MM-DD, today (local, as the trace writer names its files) by default.
    Raises ValueError for anything else — it becomes part of a file name."""
    if not day:
        return date.today().isoformat()
    return date.fromisoformat(str(day)).isoformat()


def read_traces(persona: str, day: str) -> list[dict]:
    """One persona's trace records for one local day. A torn line is skipped, never fatal."""
    path = _persona_dir(persona) / "traces" / f"{_day(day)}.jsonl"
    out: list[dict] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (FileNotFoundError, OSError):
        return out
    for line in lines:
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict):
            out.append(rec)
    return out


def _walk(agents: Iterable[dict]):
    for a in agents or []:
        if isinstance(a, dict):
            yield a
            yield from _walk(a.get("subagents") or [])


def _price(model: str, tokens_in: int, tokens_out: int, tokens_cached: int) -> float:
    from core.spend_guard import estimate_usd
    try:
        return float(estimate_usd(model, tokens_in, tokens_out, tokens_cached=tokens_cached))
    except Exception:  # noqa: BLE001 — an unpriceable record is counted, priced at 0, logged
        logger.warning("[book] could not price model %r", model, exc_info=True)
        return 0.0


def cost_for_day(persona: str, day: str | None = None) -> dict:
    """What one persona's model calls cost on one day, from trace tokens × the spend guard's
    prices. Output tokens include thinking tokens (billed as output, as the guard does).

    Returns {"persona", "date", "usd", "traces", "turns", "failed", "closed",
             "by_model": {model: {"input", "output", "cached", "usd"}},
             "by_agent": {agent: usd}, "by_job": {job or "user": usd}}."""
    day = _day(day)
    by_model: dict[str, dict] = {}
    by_agent: dict[str, float] = {}
    by_job: dict[str, float] = {}
    traces = read_traces(persona, day)
    total = 0.0
    turns = failed = closed = 0
    for t in traces:
        outcome = t.get("outcome") or "ok"
        failed += outcome == "error"
        closed += outcome == "closed"
        job = t.get("job") or ("background" if t.get("is_proactive") else "user")
        for a in _walk(t.get("pipeline") or []):
            model = str(a.get("model") or "")
            for tr in a.get("turns") or []:
                tin = int(tr.get("input_tokens") or 0)
                tout = int(tr.get("output_tokens") or 0) + int(tr.get("thinking_tokens") or 0)
                tcache = int(tr.get("cached_tokens") or 0)
                if not (tin or tout):
                    continue
                turns += 1
                usd = _price(model, tin, tout, tcache)
                row = by_model.setdefault(model, {"input": 0, "output": 0, "cached": 0, "usd": 0.0})
                row["input"] += tin
                row["output"] += tout
                row["cached"] += tcache
                row["usd"] += usd
                agent = str(a.get("agent") or "?")
                by_agent[agent] = by_agent.get(agent, 0.0) + usd
                by_job[job] = by_job.get(job, 0.0) + usd
                total += usd
    return {"persona": persona, "date": day, "usd": round(total, 6), "traces": len(traces),
            "turns": turns, "failed": failed, "closed": closed,
            "by_model": {m: {**r, "usd": round(r["usd"], 6)} for m, r in sorted(by_model.items())},
            "by_agent": {a: round(v, 6) for a, v in sorted(by_agent.items())},
            "by_job": {j: round(v, 6) for j, v in sorted(by_job.items())}}


def _percentile(values: list[int], q: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round(q * (len(ordered) - 1)))))
    return ordered[idx]


def step_times(persona: str, day: str | None = None) -> dict:
    """Timed code steps over one persona's day: {"step/part": {"n", "p50_ms", "p95_ms"}}."""
    day = _day(day)
    samples: dict[str, list[int]] = {}
    for t in read_traces(persona, day):
        for s in t.get("steps") or []:
            if not isinstance(s, dict) or not s.get("step"):
                continue
            key = f"{s['step']}/{s.get('part') or ''}".rstrip("/")
            samples.setdefault(key, []).append(int(s.get("ms") or 0))
    return {k: {"n": len(v), "p50_ms": _percentile(v, 0.5), "p95_ms": _percentile(v, 0.95)}
            for k, v in sorted(samples.items())}


def keyed_share(persona: str, day: str | None = None) -> dict:
    """How many of the day's traces say what started them: a journal id, a job, or neither."""
    day = _day(day)
    out = {"journal": 0, "job": 0, "background": 0, "unkeyed": 0}
    for t in read_traces(persona, day):
        if t.get("journal_id"):
            out["journal"] += 1
        elif t.get("job"):
            out["job"] += 1
        elif t.get("parent_trace_id") or t.get("inputs"):
            out["background"] += 1
        else:
            out["unkeyed"] += 1
    return out


def _dir_bytes(path: Path) -> int:
    total = 0
    if not path.is_dir():
        return 0
    for p in path.rglob("*"):
        try:
            if p.is_file() and not p.is_symlink():
                total += p.stat().st_size
        except OSError:
            continue
    return total


def disk_use(persona: str) -> dict:
    """Bytes on disk for one persona's input journal (with its blobs), attachments and traces
    — the stores that never expire by design (plan § 17). Sizes only; nothing is read."""
    base = _persona_dir(persona)
    out = {store: _dir_bytes(base / store) for store in DISK_STORES}
    out["total"] = sum(out[s] for s in DISK_STORES)
    return out


def matrix(day: str | None = None, names: list[str] | None = None) -> list[dict]:
    """One row per persona for one day: cost, traces, failed and closed turns, how the traces
    are keyed, and the disk line. What the monitor's Book view and `--matrix` print."""
    day = _day(day)
    rows = []
    for p in names if names is not None else personas():
        c = cost_for_day(p, day)
        rows.append({"persona": p, "date": day, "usd": c["usd"], "traces": c["traces"],
                     "turns": c["turns"], "failed": c["failed"], "closed": c["closed"],
                     "translate_usd": round(c["by_agent"].get("translator", 0.0), 6),
                     "keyed": keyed_share(p, day), "disk": disk_use(p)})
    return rows


def _mb(n: int) -> str:
    return f"{n / 1_000_000:.1f}"


def format_matrix(rows: list[dict]) -> str:
    """The matrix as fixed-width text — the monitor and the CLI print the same thing."""
    head = (f"{'persona':<16}{'usd':>9}{'traces':>8}{'turns':>7}{'failed':>8}{'closed':>8}"
            f"{'xlate$':>8}{'keyed j/job/bg/none':>22}{'journal MB':>12}{'attach MB':>11}"
            f"{'traces MB':>11}")
    lines = [head, "-" * len(head)]
    for r in rows:
        k = r["keyed"]
        keyed = f"{k['journal']}/{k['job']}/{k['background']}/{k['unkeyed']}"
        d = r["disk"]
        lines.append(f"{r['persona']:<16}{r['usd']:>9.4f}{r['traces']:>8}{r['turns']:>7}"
                     f"{r['failed']:>8}{r['closed']:>8}{r['translate_usd']:>8.4f}{keyed:>22}"
                     f"{_mb(d['input_journal']):>12}{_mb(d['attachments']):>11}"
                     f"{_mb(d['traces']):>11}")
    return "\n".join(lines)


def format_steps(steps: dict) -> str:
    head = f"{'step/part':<32}{'n':>6}{'p50 ms':>10}{'p95 ms':>10}"
    lines = [head, "-" * len(head)]
    for key, v in steps.items():
        lines.append(f"{key:<32}{v['n']:>6}{v['p50_ms']:>10}{v['p95_ms']:>10}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="The Book — cost, steps and disk per user")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--cost", action="store_true", help="cost per user for a day")
    mode.add_argument("--disk", action="store_true", help="disk use per user")
    mode.add_argument("--matrix", action="store_true", help="every user: cost, turns, disk")
    ap.add_argument("--persona", default=None)
    ap.add_argument("--date", default=None, help="YYYY-MM-DD (default today, local)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = ap.parse_args(argv)
    names = [args.persona] if args.persona else personas()
    if args.cost:
        out = [cost_for_day(p, args.date) for p in names]
        if args.json:
            print(json.dumps(out, indent=2))
        else:
            for c in out:
                print(f"{c['persona']:<16} {c['date']}  ${c['usd']:.4f}  {c['turns']} model turns"
                      f" in {c['traces']} traces  ({c['failed']} failed, {c['closed']} closed)")
                for m, r in c["by_model"].items():
                    print(f"    {m or '(no model)':<30} in {r['input']:>9}  out {r['output']:>8}"
                          f"  cached {r['cached']:>8}  ${r['usd']:.4f}")
        return 0
    if args.disk:
        out = {p: disk_use(p) for p in names}
        if args.json:
            print(json.dumps(out, indent=2))
        else:
            for p, d in out.items():
                print(f"{p:<16} journal {_mb(d['input_journal'])} MB  attachments "
                      f"{_mb(d['attachments'])} MB  traces {_mb(d['traces'])} MB  "
                      f"total {_mb(d['total'])} MB")
        return 0
    rows = matrix(args.date, names)
    print(json.dumps(rows, indent=2) if args.json else format_matrix(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
