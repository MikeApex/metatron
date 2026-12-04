### 2026-12-04 (Gemini 4 and the Decisions API reviewed — models stay as they are, the watcher learns the new names, Hydrogen rides the owed safety re-run)

**Incoming handoff:** the instructions-to-code residue was deployed (VM at `e0597ed`) and live-tested on `mike` 12-02; the 12-03 07:31 brief read and the before-Alpha safety re-runs on the routed models were owed. This session touched none of that — Mike brought two Google launch emails (Gemini Decisions API / `gemini-decision-1`; Gemini 4 Neon, with Carbon and Hydrogen) and asked what they offer the project.

**What changed:**
1. **The model watcher sees Gemini 4 (`c6ebc9f`).** Gemini 4 dropped Flash/Pro naming for named tiers (`gemini-4-hydrogen`, `-neon`, `-carbon`, `-argon`). `scripts/check_model_availability.py::_tier_of` filed every name not ending `-flash`/`-flash-lite`/`-pro` as `"other"`, and `run()` discards `"other"` — so it would have reported "nothing newer" while a generation shipped. The 10-24 run that "checked 4.x for Flash and Flash-Lite" was blind to exactly this. Now: a named tier from major 4 up is accepted from the SKU catalogue and from guesses of the four announced names; the free metadata lookup still filters before any billable probe. **First run: all four live on Vertex `global`.** Not deployed — dev tool, Mac only.
2. **`~/.claude/mcp_servers/ask_gemini.py` (outside the repo):** aliases `hydrogen`, `neon`, `carbon`; `pro` → `gemini-4-carbon` (3.1 Pro stays pinned as `3.1`). Each verified through `chats.create`. `gemini-4-argon` is 404 "no longer available to new users" on the Developer API although Vertex serves it — dated observation. Needs `/mcp` reconnect to load.

**Findings (outbound calls Mike authorised: one Search-grounded Gemini query, a routing pilot, latency probes — fictional/generic text only, < $0.15):**
- **Real 30-day Vertex volume (BigQuery billing export):** 3.8 Flash $66.53 list, **halved by a "Gemini 3.8 Flash Price Promotion – 50% off" credit (−$33.27)** — so the guard's $0.75/$3.75 is the effective rate and the 2027-01-01 doubling is real. Flash-Lite $12.03. 3.1 Pro preview $4.75 (28 of 30 days, ~$0.05/day baseline plus the 12-01 A4 spike).
- **Reasoning tier per month at that volume:** 3.8 Flash today $33 → $67 from 01-01; **Hydrogen (Google's stated 3.8 Flash successor, $1.50/$7.50, no intro) $62–77**, or $118 if implicit caching misses; Neon $124–204; Carbon $165–273. Flash-Lite has no Gemini 4 counterpart — Google says keep it.
- **Gemini 4 has no explicit context caching** (no `createCachedContent`; implicit only, 4,096-token floor, no storage charge). `run_session_gemini_cached` is built on explicit caches — **a migration is a code change, not a routing edit.**
- **Latency (5 calls each, short reply):** Hydrogen 7.6 s vs 3.8 Flash 9.2 s median, but ~1.7× the thinking tokens (billed as output) at default budget. Carbon took 25 s to say "OK".
- **Routing pilot — 40 fictional, hand-labelled messages, per-specialist yes/no gates on `gemini-decision-1` vs one Flash-Lite call:** Flash-Lite 2 misses / 2 needless of 48 required; Decision-1 at p≥0.5 1 miss / 12 needless (half of them Recreation & Hobbies), at p≥0.3 0 / 15; 0.21 s vs 0.48 s median. **The price advantage vanished in this shape** — nine questions each carrying instructions read 39k input tokens vs Flash-Lite's 16k; ~equal per message. Answers are calibrated probabilities, so per-gate thresholds are the real asset.
- **Decision-1 is Developer-API-only ("Vertex coming soon")** — outside the § 0 basis; no personal data goes through it.

**Corrected in conversation:** Mike's premise that binary answers restrict what Google sees — they don't; the input (and the question text) is sent in full. Binary gates matter for privacy only as the easiest job to move onto local hardware.

**Decisions (Mike, "as rec"):**
- **Models stay as they are.** Neon/Carbon earn no runtime place (2–4× cost, Carbon's latency).
- **Hydrogen is evaluated inside the owed before-Alpha safety re-run, in December**, so it is paid once — 3.8 Flash doubles 01-01 regardless. Recorded on ROADMAP § 0's owed line.
- **No runtime Decision-1 gates until it is on Vertex**; first use then = a shadow recall net beside the Coordinator (a confident gate the Coordinator did not dispatch → add/log), never a replacement. Rejected: sequential gate chains (errors compound, 0.95⁵ ≈ 0.77) and decomposing judgement agents (task judge, day planner, Synthesizer) — enumerating the questions *is* the judgement.
- **Privacy ruling unchanged.** Two-track (commercial cloud vs premium private) discussed: segment by data class as well as user; "premium = more private but weaker local model" is a hard sell today; the per-user routing seam is small (routing per deployment + per-user consent records exist) but doubles safety testing. Put the willingness-to-pay question to Alpha users before building anything. **Speech output stays local (Mike).**
- **The intake corpus was not used** for the Decisions test — it is real mail (gitignored); the synthetic pilot replaced it.

**Seen, not filed:** the 3.1 Pro preview is still called most days (~$0.05/day) via the `GEMINI_PRO_MODEL` fallback for calls that pass no model (`core/orchestrator.py:113`); no routed agent is the caller. Cheap, but it fails when Google withdraws the preview.

