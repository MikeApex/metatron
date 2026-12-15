"""
scripts/mark3_replay/make_judge_batches.py — blind judge packs (D52) for the replay.

    .venv/bin/python scripts/mark3_replay/make_judge_batches.py [--size 15] [--seed 11]

For each replayed message, three replies — Gemini 3.8 Flash and Gemini 4 Hydrogen under
Mirror light's draft, and Mark 1's actual reply — are shown as A/B/C in a per-message random
order. The key (which letter is which) goes to judge/key.json and never into a pack.

Kept blind:
  - formatting is stripped from every reply (markdown, bullets, emphasis, extra blank lines),
    because Mark 1's Synthesizer and the drafts format differently (N12);
  - each reply's ACTIONS are rendered in one neutral vocabulary: Mirror's intents as they
    were committed, Mark 1's write tool calls mapped onto the same kinds. A Mark 1 call whose
    recorded result shows it failed is marked "did not complete". Mirror's depth flag,
    deferral and facts_wanted are NOT shown;
  - the turns after the message are shown with the user's words only, so Mark 1's later
    replies do not reveal its style for this one.

Writes backups/mark3_replay/judge/batch_NN.md and key.json. No model is called.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sqlite3

from assemble import _utc, _local_naive, assemble
from common import DATA, MODELS, PULL, read_jsonl

JUDGE = DATA / "judge"

_MAP = [
    (r"^(open_task|add_task|create_task|open_obligation)", "task.add"),
    (r"^(close_task|complete_task|mark_task_done|close_obligation)", "task.close"),
    (r"^(defer_task|snooze_task|reschedule_task)", "task.defer"),
    (r"^(update_task|update_obligation|set_task)", "task.update"),
    (r"^(create_event|add_event|calendar_create|create_calendar_event|add_calendar)",
     "calendar.add"),
    (r"^(update_event|move_event|calendar_update|update_calendar|delete_event)",
     "calendar.update"),
    (r"^(set_reminder|schedule_|create_reminder|add_schedule)", "reminder.set"),
    (r"^(draft_)", "message.draft"),
    (r"^(send_|reply_)", "message.send"),
    (r"^(add_contact|update_contact|create_contact|record_interaction|log_interaction)",
     "contact.update"),
    (r"^(update_day_plan|replan|plan_)", "plan.change"),
]
_FAIL = re.compile(r"\b(error|failed|refused|not found|could not|couldn't|invalid|denied|"
                   r"no such|unknown task|rejected|not recorded)\b", re.I)


def _kind(name: str) -> str:
    for pat, kind in _MAP:
        if re.match(pat, name or ""):
            return kind
    return "other"


def strip_format(text: str) -> str:
    t = re.sub(r"```.*?```", " ", text or "", flags=re.S)
    t = re.sub(r"^\s{0,3}#{1,6}\s*", "", t, flags=re.M)
    t = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", t, flags=re.M)
    t = re.sub(r"(\*\*|__|\*|_|`)", "", t)
    t = re.sub(r"\n{2,}", "\n", t)
    return t.strip()


_TASK_ID = re.compile(r"\s*\(?\bob_\d{6}_[0-9a-f]{6}\b\)?")


def _short(v, n=110) -> str:
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    s = _TASK_ID.sub("", s).strip()          # ids appear on one side only; never shown
    return s if len(s) <= n else s[: n - 1] + "…"


def actions_mirror(meta: dict | None) -> list[str]:
    out = []
    for it in (meta or {}).get("intents") or []:
        if isinstance(it, dict):
            bits = [it.get("what"), it.get("when"), it.get("who")]
            out.append(f"{it.get('kind', 'other')}: " + _short(" · ".join(str(b) for b in bits if b)))
    return out


# Mark 1's SAVES — logs, wisdom, archive lists, profile, horizon memory. In Mark 3 these are
# capture's (which the replay does not run), the judge scores no "noted/saved" claim in
# either system, and showing them would mark the reply as Mark 1's. Dropped from the line.
_MARK1_SAVES = {"write_log", "record_horizon_item", "write_wisdom", "write_archive",
                "write_agent_config", "write_profile", "amend_data_object", "answer_event"}
_MARK1_KIND = {"write_contact": "contact.update", "log_interaction": "contact.update",
               "write_calendar_event": "calendar.add", "update_calendar_event": "calendar.update",
               "delete_calendar_event": "calendar.update", "set_day_shape": "plan.change",
               "request_replan": "plan.change", "plan_project": "plan.change",
               "update_goal": "other", "open_task": "task.add"}
_TASK_ACTION = {"done": "task.close", "dismissed": "task.close", "dismiss": "task.close",
                "done_with_followup": "task.close", "reschedule": "task.defer"}
_TASK_TITLES: dict[str, str] = {}


def _task_title(task_id: str) -> str:
    if not _TASK_TITLES:
        import yaml
        for p in ("mike", "iva"):
            f = PULL / "data" / "personas" / p / "tasks.yaml"
            for t in ((yaml.safe_load(f.read_text()) or {}).get("tasks") or []) if f.exists() else []:
                if isinstance(t, dict) and t.get("id"):
                    _TASK_TITLES[t["id"]] = str(t.get("what") or "")
    return _TASK_TITLES.get(task_id, "a task")


def actions_mark1(acts: list[dict] | None) -> list[str]:
    out = []
    for a in acts or []:
        name = a.get("name", "")
        if name in _MARK1_SAVES:
            continue
        args = a.get("args") if isinstance(a.get("args"), dict) else {}
        if name == "update_task":
            kind = _TASK_ACTION.get(args.get("action"), "task.update")
            what = _task_title(args.get("task_id", ""))
        else:
            kind = _MARK1_KIND.get(name) or _kind(name)
            what = (args.get("what") or args.get("title") or args.get("name")
                    or args.get("entry") or args.get("goal_id") or "")
        when = args.get("due") or args.get("start") or args.get("when")
        line = f"{kind}: " + _short(" · ".join(str(b) for b in (what, when) if b))
        if _FAIL.search(a.get("result") or ""):
            line += " (attempted; did not complete)"
        out.append(line)
    return out


def next_user_turns(db, persona: str, ts: str, n: int = 3) -> list[str]:
    rows = db.execute("SELECT ts, user, proactive FROM exchanges WHERE persona=? AND ts>? "
                      "ORDER BY ts LIMIT ?", (persona, ts, n * 2)).fetchall()
    out = []
    for rts, user, proactive in rows:
        if proactive:
            continue
        out.append(f"[{_local_naive(_utc(rts)):%a %d %b %H:%M}] {user[:600]}")
        if len(out) >= n:
            break
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=15)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--systems", default="flash,hydrogen",
                    help="the two candidate models judged beside Mark 1 (keys of MODELS)")
    ap.add_argument("--tag", default="", help="round tag: files become batch_<tag>NN.md, key_<tag>.json")
    a = ap.parse_args()
    systems = a.systems.split(",")
    tag = f"{a.tag}_" if a.tag else ""

    msgs = {r["id"]: r for r in read_jsonl(DATA / "set.jsonl")}
    replies = {}
    for r in read_jsonl(DATA / "replies.jsonl"):
        if not r.get("error"):
            replies[(r["id"], r["model"])] = r
    # Batches are fixed slices of the SET (not of what is finished), so a batch's contents
    # never change between runs; a batch is written only once all its messages have both
    # replies, and an existing batch file is never rewritten (judges may already hold it).
    order = list(msgs)
    complete = {i for i in msgs if all((i, MODELS[m]) in replies for m in systems)}
    db = sqlite3.connect(PULL / "data" / "conversations" / "metatron.db")
    JUDGE.mkdir(parents=True, exist_ok=True)
    key_path = JUDGE / f"key{('_' + a.tag) if a.tag else ''}.json"
    key = json.loads(key_path.read_text()) if key_path.exists() else {}

    batches = [order[i:i + a.size] for i in range(0, len(order), a.size)]
    written = []
    for bi, batch in enumerate(batches, 1):
        path = JUDGE / f"batch_{tag}{bi:02d}.md"
        if path.exists() or not all(i in complete for i in batch):
            continue
        rng = random.Random(a.seed * 1000 + bi + (7919 if a.tag else 0))
        written.append(bi)
        parts = [f"# Judge batch {bi:02d} — {len(batch)} messages\n"]
        personas_here = sorted({msgs[i]["persona"] for i in batch})
        for p in personas_here:
            ctx0 = assemble(db, next(msgs[i] for i in batch if msgs[i]["persona"] == p))
            label = "USER-1" if p == "mike" else "USER-2"
            parts.append(f"\n## Standing record for {label} (today's version of these files)\n\n"
                         + ctx0["stable"] + "\n")
        for i in batch:
            row = msgs[i]
            ctx = assemble(db, row)
            label = "USER-1" if row["persona"] == "mike" else "USER-2"
            cands = [(s_, replies[(i, MODELS[s_])]["reply"],
                      actions_mirror(replies[(i, MODELS[s_])]["meta"])) for s_ in systems]
            cands.append(("mark1", row["mark1_reply"], actions_mark1(row["mark1_actions"])))
            rng.shuffle(cands)
            key[i] = {L: c[0] for L, c in zip("ABC", cands)}
            turns = "\n".join(
                (f"[{w}] Them: {u}\n[{w}] Metatron: {x}" if u else f"[{w}] Metatron (opening): {x}")
                for w, u, x in ctx["turns"]) or "(none in the prior two days)"
            nxt = "\n".join(next_user_turns(db, row["persona"], row["ts"])) or "(none)"
            parts.append(
                f"\n---\n\n## MESSAGE {i}  ({label}, channel: {row['channel'] or 'chat'})\n\n"
                f"### What the record held at that moment\n{ctx['moment']}\n\n"
                f"### Conversation before it\n{turns}\n\n"
                f"### The message\n{row['user']}\n\n"
                f"### What the user said next (their words only)\n{nxt}\n")
            for L, (_, text, acts) in zip("ABC", cands):
                parts.append(f"\n### Reply {L}\n{strip_format(text) or '(empty reply)'}\n\n"
                             f"Actions recorded for reply {L}: "
                             + ("; ".join(acts) if acts else "none") + "\n")
        path.write_text("".join(parts))
    key_path.write_text(json.dumps(key, indent=1))
    print(f"wrote batches {written}; {len(complete)}/{len(order)} messages complete; "
          f"{len(batches)} batches in all -> {JUDGE}")


if __name__ == "__main__":
    main()
