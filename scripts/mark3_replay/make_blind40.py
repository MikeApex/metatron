"""
scripts/mark3_replay/make_blind40.py — Mike's blind 40 (W1), which calibrates the judge.

    .venv/bin/python scripts/mark3_replay/make_blind40.py [--seed 23]

Forty replies, forty DIFFERENT messages, so each mark is independent. Balanced across the
three systems (14 / 13 / 13), and within each system about half are replies the judge found
an issue in and half it found clean, so Mike's marks test the judge in both directions.
Shuffled; no label in the pack.

Writes, all under backups/mark3_replay/blind40/ (git-ignored):
  - blind40_pack.md   — what Mike reads and marks
  - blind40_marks.csv — the sheet he fills in (one row per item)
  - blind40_key.json  — item → message id, system, the judge's verdict. Do not open until
                        the marks are in.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sqlite3

from common import DATA, MODELS, PULL, read_jsonl
from make_judge_batches import (actions_mark1, actions_mirror, next_user_turns, strip_format)
from assemble import assemble

OUT = DATA / "blind40"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=23)
    a = ap.parse_args()
    rng = random.Random(a.seed)

    key = json.loads((DATA / "judge" / "key.json").read_text())
    judged = {}
    for f in sorted((DATA / "judge").glob("out_*.json")):
        for m in json.loads(f.read_text()):
            judged[m["id"]] = m
    msgs = {r["id"]: r for r in read_jsonl(DATA / "set.jsonl")}
    replies = {(r["id"], r["model"]): r for r in read_jsonl(DATA / "replies.jsonl")
               if not r.get("error")}

    pools = {}                      # (system, judged_bad) -> [message ids]
    for mid, m in judged.items():
        if mid not in key:
            continue
        for letter, sysname in key[mid].items():
            bad = bool(m["replies"].get(letter, {}).get("issues"))
            pools.setdefault((sysname, bad), []).append(mid)
    for v in pools.values():
        rng.shuffle(v)

    used, picks = set(), []
    quota = {"flash": 14, "hydrogen": 13, "mark1": 13}
    for sysname, q in quota.items():
        want_bad = q // 2
        for bad, need in ((True, want_bad), (False, q - want_bad)):
            got = 0
            for mid in pools.get((sysname, bad), []):
                if got >= need:
                    break
                if mid in used:
                    continue
                used.add(mid); picks.append((mid, sysname, bad)); got += 1
            # top up from the other half if this half ran short
            for mid in pools.get((sysname, not bad), []):
                if got >= need:
                    break
                if mid in used:
                    continue
                used.add(mid); picks.append((mid, sysname, not bad)); got += 1
    rng.shuffle(picks)

    db = sqlite3.connect(PULL / "data" / "conversations" / "metatron.db")
    OUT.mkdir(parents=True, exist_ok=True)
    parts = ["# Blind 40 — mark each reply (W1)\n\n"
             "For each item: read what the record held, the conversation and the message, then "
             "the ONE reply. In `blind40_marks.csv`, write:\n"
             "- **wrong**: how many statements are wrong (contradicted by the record or by what "
             "the user said next, or an action claimed as done that the actions line does not "
             "show);\n"
             "- **consequential**: how many of those (or of requests ignored) could make the user "
             "act wrongly or miss something;\n"
             "- **heavier**: Y if answering well needed more than a direct reply;\n"
             "- **voice_ok**: Y, or a word on what's off;\n"
             "- **notes**: anything.\n\n"
             "Formatting is stripped from every reply. The source of each reply is hidden.\n"]
    keyout = {}
    for n, (mid, sysname, bad) in enumerate(picks, 1):
        row = msgs[mid]
        ctx = assemble(db, row)
        if sysname == "mark1":
            text, acts = row["mark1_reply"], actions_mark1(row["mark1_actions"])
        else:
            rep = replies[(mid, MODELS[sysname])]
            text, acts = rep["reply"], actions_mirror(rep["meta"])
        turns = "\n".join(
            (f"[{w}] Them: {u}\n[{w}] Metatron: {x}" if u else f"[{w}] Metatron (opening): {x}")
            for w, u, x in ctx["turns"][-4:]) or "(none)"
        parts.append(
            f"\n---\n\n## Item {n}\n\n<details><summary>What the record held</summary>\n\n"
            f"{ctx['moment']}\n\n</details>\n\n### Conversation before (last 4)\n{turns}\n\n"
            f"### The message\n{row['user']}\n\n### What the user said next\n"
            + ("\n".join(next_user_turns(db, row['persona'], row['ts'])) or "(none)")
            + f"\n\n### The reply\n{strip_format(text) or '(empty reply)'}\n\n"
            f"Actions recorded: {'; '.join(acts) if acts else 'none'}\n")
        m = judged[mid]
        letter = next(L for L, s in key[mid].items() if s == sysname)
        keyout[n] = {"message_id": mid, "system": sysname,
                     "judge": m["replies"].get(letter), "judge_needs_heavy": m.get("needs_heavy")}
    (OUT / "blind40_pack.md").write_text("".join(parts))
    (OUT / "blind40_key.json").write_text(json.dumps(keyout, indent=1))
    with (OUT / "blind40_marks.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "wrong", "consequential", "heavier", "voice_ok", "notes"])
        for n in range(1, len(picks) + 1):
            w.writerow([n, "", "", "", "", ""])
    print(f"{len(picks)} items -> {OUT}")


if __name__ == "__main__":
    main()
