"""
scripts/mark3_replay/run_replay.py — put each replay message through assemble → reply on
both candidate light models, through Vertex, and record reply, counted tokens, cost and
time to first words.

    .venv/bin/python scripts/mark3_replay/run_replay.py --limit 4          # pilot
    .venv/bin/python scripts/mark3_replay/run_replay.py                    # the set

SPEND: every call is checked against, and recorded in, common.py's ledger, which stops at
$15 (common.HARD_CAP_USD — not an argument). Resumable: a (message, model) pair already in
replies.jsonl is skipped, so a rerun never pays twice.

NO EXPLICIT CACHES ARE CREATED, so nothing persists between calls and nothing bills by the
hour. Implicit cache hits are whatever Vertex reports in usage_metadata; explicit caching is
priced from the counted tokens in aggregate.py instead (Hydrogen has no explicit caching).

TIME TO FIRST WORDS is measured on the Mac, streaming, from request to the first chunk that
carries visible reply text. It includes the Mac's network path and excludes transcription,
assemble and check. Labelled "Mac" in the read-out; the VM probe waits for Mike (plan § 3).
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import time
from pathlib import Path

from dotenv import load_dotenv

import common
from assemble import assemble
from common import DATA, MODELS, PULL, ROOT, append_jsonl, check_budget, read_jsonl, record_spend

load_dotenv(ROOT / ".env")

SYSTEM = (
    (ROOT / "archive" / "plans" / "constitution_mark3_applied_2026-12-14.md").read_text()
    + "\n\n---\n\n"
    + (Path(__file__).parent / "mirror_light_draft.md").read_text()
)
# Both models at thinking level LOW: a light call, like for like. Gemini 4 Hydrogen refuses a
# thinking budget ("Use thinking level instead", 400, pilot 12-14), so the level is the one
# setting both accept. The output ceiling bounds thinking plus reply together.
THINKING_LEVEL = "LOW"
MAX_OUTPUT = 4096
REPLIES = DATA / "replies.jsonl"


def _client():
    import os
    from google import genai
    from google.genai import types
    return genai.Client(vertexai=True, project=os.environ["GOOGLE_CLOUD_PROJECT"],
                        location=os.environ.get("GOOGLE_CLOUD_LOCATION", "global"),
                        http_options=types.HttpOptions(timeout=120_000))


def _user_content(ctx: dict, row: dict) -> str:
    turns = []
    for when, u, a in ctx["turns"]:
        if u:
            turns.append(f"[{when}] Them: {u}\n[{when}] You: {a}")
        else:
            turns.append(f"[{when}] You (opening): {a}")
    return (ctx["stable"] + "\n\n" + ctx["moment"]
            + "\n\n## Recent conversation\n" + ("\n\n".join(turns) or "(none in the last two days)")
            + "\n\n## Their message now\n" + row["user"])


def _usage(md) -> dict:
    if md is None:
        return {}
    return {"prompt": md.prompt_token_count or 0,
            "cached": getattr(md, "cached_content_token_count", 0) or 0,
            "output": md.candidates_token_count or 0,
            "thinking": getattr(md, "thoughts_token_count", 0) or 0}


def call(client, model_id: str, content: str) -> dict:
    from google.genai import types
    cfg = types.GenerateContentConfig(
        system_instruction=SYSTEM, max_output_tokens=MAX_OUTPUT, temperature=1.0,
        thinking_config=types.ThinkingConfig(thinking_level=THINKING_LEVEL))
    t0 = time.monotonic()
    first, text, md, finish = None, [], None, None
    for chunk in client.models.generate_content_stream(model=model_id, contents=content,
                                                       config=cfg):
        piece = chunk.text if chunk.candidates else None
        if piece:
            if first is None and piece.strip():
                first = time.monotonic() - t0
            text.append(piece)
        if chunk.usage_metadata:                 # cumulative; keep the field-wise max
            u = _usage(chunk.usage_metadata)
            md = {k: max(u.get(k, 0), (md or {}).get(k, 0)) for k in u} if md else u
        if chunk.candidates and chunk.candidates[0].finish_reason:
            finish = str(chunk.candidates[0].finish_reason)
    total = time.monotonic() - t0
    return {"raw": "".join(text), "ttfw_s": first, "total_s": total,
            "usage": md or {}, "finish": finish}


def split_reply(raw: str) -> tuple[str, dict | None]:
    if "@@@" not in raw:
        return raw.strip(), None
    reply, tail = raw.split("@@@", 1)
    tail = tail.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        meta = json.loads(tail)
    except json.JSONDecodeError:
        meta = {"_unparsed": tail[:2000]}
    return reply.strip(), meta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--models", default="flash,hydrogen")
    a = ap.parse_args()

    rows = read_jsonl(DATA / "set.jsonl")
    if a.limit:
        rows = rows[:: max(len(rows) // a.limit, 1)][: a.limit]
    done = {(r["id"], r["model"]) for r in read_jsonl(REPLIES) if not r.get("error")}
    consecutive_errors = 0
    db = sqlite3.connect(PULL / "data" / "conversations" / "metatron.db")
    client = _client()
    models = [MODELS[m] for m in a.models.split(",")]

    for i, row in enumerate(rows):
        ctx = assemble(db, row)
        content = _user_content(ctx, row)
        for model_id in models:
            if (row["id"], model_id) in done:
                continue
            spent = check_budget()
            try:
                res = call(client, model_id, content)
                err = None
            except Exception as e:                      # recorded at worst case, then stop
                res, err = {"raw": "", "ttfw_s": None, "total_s": None, "usage": {},
                            "finish": None}, f"{type(e).__name__}: {e}"[:160]
            cap = record_spend(f"{row['id']}|{model_id}", model_id, res["usage"],
                               note=err or "")
            reply, meta = split_reply(res["raw"])
            append_jsonl(REPLIES, {
                "id": row["id"], "persona": row["persona"], "model": model_id,
                "reply": reply, "meta": meta, "raw_len": len(res["raw"]),
                "ttfw_s": res["ttfw_s"], "total_s": res["total_s"], "usage": res["usage"],
                "finish": res["finish"], "error": err, "context_meta": ctx["meta"],
                "empty": not reply and not err,
                "truncated": "MAX_TOKENS" in str(res["finish"]),
                "no_delimiter": meta is None and not err,
                "content_chars": len(content), "system_chars": len(SYSTEM)})
            print(f"[{i+1}/{len(rows)}] {model_id:18s} ttfw={res['ttfw_s'] and round(res['ttfw_s'],2)}s "
                  f"tok={res['usage']} cap+=${cap:.4f} total=${spent+cap:.4f}"
                  + (f" ERROR {err}" if err else ""), flush=True)
            consecutive_errors = consecutive_errors + 1 if err else 0
            if consecutive_errors >= 3:
                raise SystemExit("3 errors in a row — stopping rather than spending into a fault.")
    print(f"done. counted against cap: ${common.ledger_total():.4f}")


if __name__ == "__main__":
    main()
