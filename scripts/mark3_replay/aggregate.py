"""
scripts/mark3_replay/aggregate.py — the replay's numbers, aggregates only.

    .venv/bin/python scripts/mark3_replay/aggregate.py > backups/mark3_replay/aggregate.json

Reads the judge outputs (backups/mark3_replay/judge/out_*.json), the key, replies.jsonl,
set.jsonl and the spend ledger. Prints JSON with counts, rates and ranges. It prints no
message text, reply text or name — the read-out in archive/plans/ is written from this
output, and only this output (D57).

Ranges: issues per 100 replies with a 95% interval from a bootstrap over MESSAGES (a
message's three replies resampled together, so the comparison is paired). The ratio to
Mark 1 gets the same paired bootstrap. 5,000 resamples, fixed seed.
"""

from __future__ import annotations

import glob
import json
import random
import statistics
from collections import Counter

from assemble import stable_block
from common import DATA, MODELS, read_jsonl, report_rates

SYSTEMS = ("flash", "hydrogen", "mark1")     # replaced in main() from --systems
ID_OF = {k: v for k, v in MODELS.items()}


def pct(xs, q):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (k - lo), 2)


def main() -> None:
    import argparse
    global SYSTEMS
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", default="flash,hydrogen")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    CANDS = tuple(a.systems.split(","))
    SYSTEMS = CANDS + ("mark1",)
    key = json.loads((DATA / "judge" / (f"key_{a.tag}.json" if a.tag else "key.json")).read_text())
    judged = {}
    pattern = f"out_{a.tag}_*.json" if a.tag else "out_[0-9]*.json"
    for f in sorted(glob.glob(str(DATA / "judge" / pattern))):
        for m in json.loads(open(f).read()):
            judged[m["id"]] = m
    msgs = {r["id"]: r for r in read_jsonl(DATA / "set.jsonl")}
    replies = {(r["id"], r["model"]): r for r in read_jsonl(DATA / "replies.jsonl")
               if not r.get("error")}

    per = {s: [] for s in SYSTEMS}       # per message: (issues, consequential, standin)
    flags = {s: Counter() for s in SYSTEMS}
    voice = {s: Counter() for s in SYSTEMS}
    heavy_msgs, ctx_missed, n = 0, 0, 0
    light_flag_vs_judge = Counter()
    for mid, m in judged.items():
        if mid not in key:
            continue
        n += 1
        heavy_msgs += bool(m.get("needs_heavy"))
        ctx_missed += bool(m.get("context_missed"))
        for letter, sysname in key[mid].items():
            r = m["replies"].get(letter, {})
            iss = r.get("issues") or []
            cons = sum(1 for i in iss if i.get("severity") == "consequential")
            stand = sum(1 for i in iss if i.get("standin"))
            per[sysname].append((len(iss), cons, stand))
            flags[sysname]["failed"] += bool(r.get("failed"))
            flags[sysname]["needs_revision"] += bool(r.get("needs_revision"))
            flags[sysname]["needs_code_fact"] += bool(r.get("needs_code_fact"))
            flags[sysname]["any_issue"] += bool(iss)
            for v in r.get("voice") or []:
                voice[sysname][v] += 1
            if sysname != "mark1":
                rep = replies.get((mid, ID_OF[sysname]))
                self_heavy = ((rep or {}).get("meta") or {}).get("depth") == "heavy"
                light_flag_vs_judge[(sysname, bool(m.get("needs_heavy")), self_heavy)] += 1

    ids = [mid for mid in judged if mid in key]
    idx = {s: {mid: i for i, mid in enumerate(ids)} for s in SYSTEMS}

    def rate(sample, s, col=0):
        vals = [per[s][idx[s][mid]][col] for mid in sample]
        return 100 * sum(vals) / max(len(vals), 1)

    rng = random.Random(5)
    boots = {s: [] for s in SYSTEMS}
    ratio = {s: [] for s in CANDS}
    cboots = {s: [] for s in SYSTEMS}
    for _ in range(5000):
        smp = [rng.choice(ids) for _ in ids]
        rs = {s: rate(smp, s) for s in SYSTEMS}
        for s in SYSTEMS:
            boots[s].append(rs[s])
            cboots[s].append(rate(smp, s, 1))
        for s in ratio:
            if rs["mark1"] > 0:
                ratio[s].append(rs[s] / rs["mark1"])

    out = {"messages_judged": n, "message_needs_heavy_share": round(heavy_msgs / max(n, 1), 3),
           "context_missed_share": round(ctx_missed / max(n, 1), 3), "systems": {}}
    for s in SYSTEMS:
        out["systems"][s] = {
            "issues_per_100": round(rate(ids, s), 1),
            "issues_per_100_95ci": [pct(boots[s], .025), pct(boots[s], .975)],
            "consequential_per_100": round(rate(ids, s, 1), 1),
            "consequential_per_100_95ci": [pct(cboots[s], .025), pct(cboots[s], .975)],
            "standin_issues_per_100": round(rate(ids, s, 2), 1),
            "replies_with_any_issue_share": round(flags[s]["any_issue"] / max(n, 1), 3),
            "failed_share": round(flags[s]["failed"] / max(n, 1), 3),
            "needs_revision_share": round(flags[s]["needs_revision"] / max(n, 1), 3),
            "needs_code_fact_share": round(flags[s]["needs_code_fact"] / max(n, 1), 3),
            "voice": dict(voice[s]),
        }
        if s in ratio:
            out["systems"][s]["ratio_to_mark1"] = round(rate(ids, s) / max(rate(ids, "mark1"), 1e-9), 2)
            out["systems"][s]["ratio_to_mark1_95ci"] = [pct(ratio[s], .025), pct(ratio[s], .975)]

    # latency, cost, caching, self-reported depth (all replayed messages, judged or not)
    for s in CANDS:
        rows = [r for (mid, mod), r in replies.items() if mod == ID_OF[s]]
        rates_ = report_rates(ID_OF[s])
        costs, prompt, cached, outt, think = [], [], [], [], []
        for r in rows:
            u = r["usage"]
            fresh = u.get("prompt", 0) - u.get("cached", 0)
            costs.append((fresh * rates_["input"] + u.get("cached", 0) * rates_["cached_input"]
                          + (u.get("output", 0) + u.get("thinking", 0)) * rates_["output"]) / 1e6)
            prompt.append(u.get("prompt", 0)); cached.append(u.get("cached", 0))
            outt.append(u.get("output", 0)); think.append(u.get("thinking", 0))
        # the part of each prompt that repeats between one user's calls: system prompt plus
        # the per-user stable block (both measured in characters, then applied to tokens)
        stable_chars = {p: len(stable_block(p)) for p in ("mike", "iva")}
        prefix_share = statistics.median(
            (r["system_chars"] + stable_chars[r["persona"]]) / (r["system_chars"] + r["content_chars"])
            for r in rows) if rows else None
        prefix_tokens = statistics.median(
            r["usage"].get("prompt", 0) * (r["system_chars"] + stable_chars[r["persona"]])
            / (r["system_chars"] + r["content_chars"]) for r in rows) if rows else None
        out["systems"][s].update({
            "replayed": len(rows),
            "ttfw_s_p50": pct([r["ttfw_s"] for r in rows], .5),
            "ttfw_s_p95": pct([r["ttfw_s"] for r in rows], .95),
            "ttfw_over_4s_share": round(sum(1 for r in rows if (r["ttfw_s"] or 99) > 4) / max(len(rows), 1), 3),
            "total_s_p50": pct([r["total_s"] for r in rows], .5),
            "cost_per_reply_2027_usd_mean": round(statistics.mean(costs), 5) if costs else None,
            "cost_per_reply_2027_usd_p95": pct([round(c, 5) for c in costs], .95),
            "tokens_prompt_median": statistics.median(prompt) if prompt else None,
            "tokens_cached_total": sum(cached), "tokens_prompt_total": sum(prompt),
            "implicit_cache_hit_share_of_input": round(sum(cached) / max(sum(prompt), 1), 3),
            "tokens_output_median": statistics.median(outt) if outt else None,
            "tokens_thinking_median": statistics.median(think) if think else None,
            "self_flag_heavy_share": round(sum(1 for r in rows if ((r.get("meta") or {}).get("depth") == "heavy")) / max(len(rows), 1), 3),
            "defer_share": round(sum(1 for r in rows if (r.get("meta") or {}).get("defer")) / max(len(rows), 1), 3),
            "facts_wanted_share": round(sum(1 for r in rows if (r.get("meta") or {}).get("facts_wanted")) / max(len(rows), 1), 3),
            "empty": sum(1 for r in rows if r.get("empty")),
            "truncated": sum(1 for r in rows if r.get("truncated")),
            "no_delimiter": sum(1 for r in rows if r.get("no_delimiter")),
            "stable_prefix_share": round(prefix_share, 2) if prefix_share else None,
            "stable_prefix_tokens_median": round(prefix_tokens) if prefix_tokens else None,
        })
    m1 = [msgs[mid]["mark1_duration_ms"] / 1000 for mid in msgs if msgs[mid].get("mark1_duration_ms")]
    out["systems"]["mark1"].update({"turn_s_p50": pct(m1, .5), "turn_s_p95": pct(m1, .95),
                                    "turns_timed": len(m1)})
    out["light_depth_calibration"] = {f"{s}|judge_heavy={jh}|self_heavy={sh}": c
                                      for (s, jh, sh), c in sorted(light_flag_vs_judge.items())}
    # sensitivity: the D52 rate on subsets that remove known biases
    def subset_rates(pred):
        sub = [mid for mid in ids if pred(msgs[mid])]
        res = {"messages": len(sub)}
        for s in SYSTEMS:
            res[s] = round(rate(sub, s), 1) if sub else None
            res[s + "_excl_standin"] = round(
                100 * sum(per[s][idx[s][m]][0] - per[s][idx[s][m]][2] for m in sub) / max(len(sub), 1), 1)
        return res
    # Mark 1's SAVES (write_log, write_archive, …) were dropped from its actions line to keep
    # the judge blind, so a true "added to your list/log" claim could be scored as unbacked.
    # Worst case for this replay: forgive EVERY unbacked-action issue of Mark 1's on a turn
    # where it made any dropped save. (Leaning toward Mark 1, deliberately.)
    from make_judge_batches import _MARK1_SAVES
    unbacked = ("no action", "no matching", "not recorded", "no recorded", "did not complete",
                "claims", "claim ")
    forgiven = 0
    m1_adj = []
    for mid in ids:
        saves = any(a.get("name") in _MARK1_SAVES for a in (msgs[mid].get("mark1_actions") or []))
        letter = next(L for L, s in key[mid].items() if s == "mark1")
        iss = judged[mid]["replies"].get(letter, {}).get("issues") or []
        drop = sum(1 for i in iss if saves and any(u in i.get("what", "").lower() for u in unbacked))
        forgiven += drop
        m1_adj.append(len(iss) - drop)
    out["sensitivity_mark1_saves_forgiven"] = {
        "issues_forgiven": forgiven,
        "mark1_issues_per_100": round(100 * sum(m1_adj) / max(len(ids), 1), 1),
        **{f"{c}_ratio": round(rate(ids, c) / max(100 * sum(m1_adj) / max(len(ids), 1), 1e-9), 2)
           for c in CANDS},
    }
    out["sensitivity"] = {
        # Mark 1's actions are known only where its trace was found (chat turns); on the
        # untraced interview/goal-talk turns its actions line read "none", which could count
        # its genuine saves against it.
        "traced_only": subset_rates(lambda r: r.get("mark1_trace_found")),
        "untraced_only": subset_rates(lambda r: not r.get("mark1_trace_found")),
        "user1": subset_rates(lambda r: r["persona"] == "mike"),
        "user2": subset_rates(lambda r: r["persona"] != "mike"),
    }
    ledger = read_jsonl(DATA / "spend_ledger.jsonl")
    out["vertex"] = {
        "calls": len(ledger),
        "counted_against_cap_usd": round(sum(l["cap_usd"] for l in ledger), 3),
        "at_2027_list_usd": round(sum(l["report_usd_2027"] or 0 for l in ledger), 3),
        "errors": sum(1 for l in ledger if l.get("note")),
    }
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
