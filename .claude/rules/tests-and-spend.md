---
paths:
  - "tests/**"
  - "config/modules/spend_guard.yaml"
  - "core/spend_guard.py"
  - "config/modules/routing*.yaml"
  - "scripts/check_model_availability.py"
  - "scripts/new_worktree.sh"
---

# Tests and spend — anything that spends model money or runs a live suite

Created at the reset (2026-12-17, placement rows S-T1, S-T2, W-T2, C-T1, C-T2, C-T5 and memory
M4). Its rules came from the docs files CONVENTIONS and WORKFLOW, which were never loaded and
were removed that day, and from `SESSION.md`, which step 10 rewrote. Every rule here fails
silently: the money is spent, or the test passes against the wrong thing, and nothing errors.

## Before a live run

**Projected cost above $1.00 needs Mike's explicit approval before the suite runs.** Under $1.00,
proceed and report the actual cost afterwards. Anchor the projection to the most recent comparable
run's real cost (its report, or `core/spend_guard.py`'s `today_summary()`); if none exists,
estimate from calls × tokens × the rate in `config/modules/spend_guard.yaml`, and say which kind
of estimate it is. State it when proposing the run, not afterwards. This is separate from
`stop_usd_per_day`, which catches a runaway mid-session. *Why (08-09):* test suites were half of a
week's Vertex spend — one test persona cost as much as eight days of real use.

**The start gate is code:** every live script under `tests/` opens `__main__` with `require_live()`
from `tests/support/live_gate.py` (exits 2 when started non-interactively without
`METATRON_LIVE=1`). A new live script adds the same two lines, passing any offline flag it has.
The $1 approval above is not code; it is this rule.

**A live run is evidence only for the model it actually called.** Before it, check each agent's
model and set the runner's cap to the remaining authorisation. Report spend from the meter's
deltas, and suspect the estimate first. Never let a subagent run a live script, and never run one
from a worktree: with no `.env` it routes to Ollama (12-01/02: a run verified the wrong model and
overspent ~50%).

## Writing tests

- **A test that exercises a seam for real must stub every live meter it ends in.** Earned twice,
  and invisible to `qa_sweep.sh`.
- **A live gate run dirties TRACKED fixture-persona files** (`data/personas/danny_park/…`):
  `git checkout HEAD --` them before generating a patch, or they ride into it.
- **`scripts/new_worktree.sh --with-personas`** when the work runs the safety or security suites.
  Without it the fixtures in the new copy are hollow rather than absent: the folders exist, most
  files don't, and a suite runs to completion against incomplete data instead of failing loudly.

## Three quantities are called "tokens" — never compare across them

| Quantity | What it counts | Where it comes from |
|---|---|---|
| `subagent_tokens` | one specialist dispatch only | `tools/subagent.py` |
| raw | every token the provider billed, all agents, all turns | provider usage fields |
| weighted | raw adjusted for cached vs. uncached input rates | `core/spend_guard.py` |

**State which quantity a number is whenever you quote one**; a figure from one read against a
budget set in another is wrong by a large factor, silently. (The table names Mark 1's meters;
rewrite it when Mark 3's replace them.)

## Adopting or checking a model

- **`scripts/check_model_availability.py`** answers "is a newer model callable" in ~20 s for under
  $0.001, **weekly** (`[DB-0901-01]` carries the date), and on any credible signal a model shipped.
- **A catalogue listing is not availability.** On 09-01 `gemini-3.8-flash` read `200 GA` in the
  Vertex catalogue and `404`'d on the `global` endpoint we call; three days later it answered. Only
  a live call settles it — and re-confirm before writing a model off.
- **Adopting a model is never only a string swap.** It needs the `routing*.yaml` entry, a
  `config/modules/spend_guard.yaml` price — an unpriced model bills at the Pro-rate `default`, and
  an entry that omits `cache_storage_per_hour` bills cache storage at **zero** — and a re-check of
  the Vertex cache token floor, which is per model. The public pricing page is not the billing SKU
  catalogue. `routing*.yaml` is the only copy of the live model IDs.
- **A Gemini 4 (or newer) model carries a caching change from 2027-01-12** (Google notice to
  Mike, read 2026-12-19). On these models only, the project's ephemeral implicit cache will
  (a) store one-way prompt-prefix hashes, token counts and timestamps at rest (no prompt text;
  deleted ≤4 days after TTL; no residency promise on the `global` endpoint we call), and (b) bill
  **cache writes**, so price any Gemini 4 candidate with them. Whether the hashes are acceptable
  under the 09-25 ruling that declined durable prefix storage is **Mike's call, raised before
  adoption** (recommendation: accept; a hash is not content). To refuse, send per-request
  `cacheControl.mode: "OFF"` on Gemini 4 calls only, at 1.0× input. **Never the project switch
  `cacheConfig` `disableCache: true`**: it turns caching off for every model, 3.8 Flash
  included, whose implicit hits Mirror's prompt order is built for (plan § 19 call 4).
