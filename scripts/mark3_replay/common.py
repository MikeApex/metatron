"""
scripts/mark3_replay/common.py — shared paths, prices and the spend ledger for the
Mark 3 pre-0 replay test (plan § 3; archive/plans/mark3_plan_2026-12-14.md).

DATA NEVER LIVES IN THE REPO. Every real message, reply, judge note and Mike's blind pack
goes under backups/mark3_replay/, which is git-ignored (`backups/` in .gitignore). D57.

THE $15 STOP. Every Vertex call this harness makes is priced from its counted tokens and
appended to backups/mark3_replay/spend_ledger.jsonl BEFORE the next call is allowed.
`check_budget()` refuses a call once the ledger, plus the worst case of one more call,
would pass HARD_CAP_USD. The cap is a constant, not an argument: nothing on the command
line can raise it (handoff: "do not raise any stop").

Cap counting is deliberately pessimistic:
  - Gemini 3.8 Flash is counted at its 2027 list rates (the `from: 2027-01-01` override in
    config/modules/spend_guard.yaml), although December's bill is still at the 50% promo.
  - Gemini 4 Hydrogen has no entry in spend_guard.yaml, so the cap counts it at that file's
    `default` rates ($2/$12), which over-count its $1.50/$7.50 list price
    (DEV_BACKLOG [DB-1210-01]).
The REPORTED per-reply cost uses each model's 2027 list price instead (report_rates()).
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "backups" / "mark3_replay"
PULL = DATA / "pull_2026-12-14"
LEDGER = DATA / "spend_ledger.jsonl"
SPEND_GUARD_YAML = ROOT / "config" / "modules" / "spend_guard.yaml"

HARD_CAP_USD = 15.0           # Mike, 2026-12-14. Never raised by any argument.
WORST_CALL_USD = 0.20         # headroom kept for one more call before refusing

MODELS = {
    "flash": "gemini-3.8-flash",
    "hydrogen": "gemini-4-hydrogen",
    # Added 12-14 at Mike's ask ("test an even lighter model to find the sweet spot"): the
    # only Gemini tier lighter than 3.8 Flash callable on Vertex `global` (Gemini 4's other
    # tiers cost 2-4x Hydrogen). List rates, no promotion, already in spend_guard.yaml.
    "flashlite": "gemini-3.5-flash-lite",
}
PERSONAS = ("mike", "iva")


def _guard_pricing() -> dict:
    return yaml.safe_load(SPEND_GUARD_YAML.read_text())["pricing"]


def cap_rates(model_id: str) -> dict:
    """Rates used to COUNT toward the $15 stop: spend_guard.yaml, 2027 overrides applied,
    unknown models on `default`. Pessimistic by design."""
    pricing = _guard_pricing()
    entry = dict(pricing.get(model_id) or pricing["default"])
    override = (entry.pop("from", None) or {}).get("2027-01-01") or {}
    entry.update(override)
    return entry


def report_rates(model_id: str) -> dict:
    """Rates used to REPORT cost per reply at 2027 prices.
    3.8 Flash: spend_guard.yaml's 2027 override (verified SKU rates).
    Hydrogen: list $1.50/$7.50 per DEV_BACKLOG [DB-1210-01]; its cached-input rate is not in
    any file here, so it is ESTIMATED at 10% of input, the ratio every Gemini SKU in
    spend_guard.yaml carries. Labelled as estimated in the read-out."""
    if model_id == "gemini-4-hydrogen":
        return {"input": 1.50, "output": 7.50, "cached_input": 0.15,
                "cache_storage_per_hour": 1.00, "_estimated": ["cached_input",
                                                                "cache_storage_per_hour"]}
    return cap_rates(model_id)


def price(usage: dict, rates: dict) -> float:
    """USD for one call. Thinking tokens bill as output. Cached tokens are a subset of the
    prompt tokens and bill at the cached rate."""
    prompt = usage.get("prompt", 0) or 0
    cached = usage.get("cached", 0) or 0
    out = (usage.get("output", 0) or 0) + (usage.get("thinking", 0) or 0)
    fresh = max(prompt - cached, 0)
    return (fresh * rates["input"] + cached * rates["cached_input"] + out * rates["output"]) / 1e6


def ledger_total() -> float:
    if not LEDGER.exists():
        return 0.0
    return sum(json.loads(l)["cap_usd"] for l in LEDGER.read_text().splitlines() if l.strip())


def check_budget() -> float:
    """Raise if one more call could pass the cap. Returns the running total."""
    spent = ledger_total()
    if spent + WORST_CALL_USD > HARD_CAP_USD:
        raise SystemExit(f"STOP: ${spent:.4f} counted against the ${HARD_CAP_USD:.2f} cap; "
                         f"one more call could pass it. Nothing further is called.")
    return spent


def record_spend(key: str, model_id: str, usage: dict, note: str = "") -> float:
    """Append one call to the ledger, priced both ways. A failed call that returned no usage
    is still recorded, at the worst case, so an error loop cannot spend unseen."""
    if usage:
        cap = price(usage, cap_rates(model_id))
        rep = price(usage, report_rates(model_id))
    else:
        cap, rep = WORST_CALL_USD, None
    DATA.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a") as f:
        f.write(json.dumps({"t": time.time(), "key": key, "model": model_id, "usage": usage,
                            "cap_usd": round(cap, 6),
                            "report_usd_2027": (round(rep, 6) if rep is not None else None),
                            "note": note}) + "\n")
    return cap


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def append_jsonl(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
