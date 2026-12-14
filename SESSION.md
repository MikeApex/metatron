# Session Primer — Personal AI Life Manager

*Updated: 2026-12-14 (log § 12-14 twelfth). **Fable's re-review is reconciled**
([record](archive/plans/mark3_plan_rereview_reconcile_2026-12-14.md)): all 25 new findings
stand (2 in part). Mike's waiver is now **D55: operational first, the non-operational after
proof of concept** (his accept per item; it never reaches a new user). D56–61, "all as rec": the
crisis line and the missed-dose check carry (its mark set by code); re-consent kept, copies named
by kind; a revert from today's data; capture bar ≤3 in 50; Mike's own switch-back day; $100 a
month for repair and Builder; D62–63, on Fable's reply: the restore check re-run before phase 4, and an unknown drug counts as dangerous to stop. [The plan](archive/plans/mark3_plan_2026-12-14.md) is revised
(goal-talk rebuild, a settable replay clock, a 14-day old-file watch; ≈ $2.2–4.2k; 37–42 of
Mike's hours). **No third check — Fable concurs** (§ twelfth). **One call open for Mike:** re-run the
restore check before 4.3 retires the switch-back, or list it under D55. **Next, on Mike's go: pre-0, the replay test** (plan § 3), then step 0. **AGENT LAYER
FROZEN until Mike's go; after it, only for edits the plan names.** The constitution edits (all but
E5) go to Mirror's copy in phase 2 and over Mark 1's at phase 4 (D49). Data objects phase 4
HELD; the before-Alpha safety re-run DROPPED. **VM at `522d195` (Mike, 12-11).***

**Owed — close-outs only (Mike, 12-11):**
1. **WhatsApp Phase 2 walkthrough** — 4b (morning dry run after 03:00), then step 5/M4:
   `archive/handoffs/2026-11-23-whatsapp-phase-2-walkthrough-prompt.md`.
2. **Goal walkthrough misses** — `archive/handoffs/2026-11-26-goal-walkthrough-fixes-live-tests-prompt.md`
   (hold re-said, Bulgarian `starts_on` 2027-01-15, the step 4 read, Stage 1's reads; Stage 2 from
   01-15). Synth losing its place after Bulgarian is agent layer — frozen.
3. **On 01-01:** confirm the 3.8 Flash price flip `[DB-0901-02]` (Chorus done 12-11) with the
   Hydrogen cost comparison `[DB-1210-01]`; re-check `lookup_public_fact`'s price. **By 12-31:** the
   first monthly ranking signals review (`[DB-1126-06]`, Opus).
4. **Held under the freeze:** the weekly look back failed its live check (12-07: week ahead only,
   no look back, no regret question — `[DB-1126-06]` check 7; check 4's three misses); the Coordinator-side checks
   (`[DB-1126-07]`, `[DB-0902-01]`, the 12-03 brief trace, the routing-package count).

*Non-Metatron, paused 11-18: the Founder's Associate hiring brief (`archive/plans/founders_associate_*_2026-11-18.md`).*

*Standing rules, each earned twice and both invisible to `qa_sweep`: **a test that exercises a seam
for real must stub every live meter it ends in**, and **a live gate run dirties TRACKED
fixture-persona files** (`data/personas/danny_park/…`) — `git checkout HEAD --` them before
generating a patch.*

## ⛔ Do not re-open — settled, with its evidence elsewhere

**This is an INDEX, not the record.** Each line is a ruling a session would otherwise re-derive
or re-propose; the reasoning lives in the file named beside it and is read on demand. Compressed
from eight full paragraphs on 2026-09-19, when the primer crossed both its ceilings and its own
note said the next addition must move a section out — the content did not change, it went back to
the homes each paragraph was already pointing at.

| Settled | Where the reasoning is |
|---|---|
| **Mark 2 is ENDED; Mark 1 continues and takes new features** (Mike, 11-18). The 09-02 "Mark 1 bugfix-only" freeze and every "deferred/folded into Mark 2" are void. Items that were parked there — calendar guest management (OAuth), the Darwin key `[DB-0818-04]`, A7 checks 10/12, A8, the Goals Interviewer overhaul — need a Mark 1 home; none waits on Mark 2 | banner on `archive/plans/mark2_endeavour_plan_2026-09-02.md` |
| **A4 safety testing SUSPENDED** (before-Alpha is the only clock) and **ZDR refused** | `ROADMAP.md` § Section 0 — both, in full |
| **The intake extractor is parked permanently** (priced out, not disproven); teaching `rules:` tops out at 11/33 because **a sender is not a category** (Mike). Successor `[DB-0905-01]` reads correspondence **as code, never a model judgement** | `DEV_BACKLOG.md` `[DB-0905-01]` · `archive/backlog_closed_2026-09.md`. **Do not re-derive** |
| **No off-machine backup** — Mike declined a date twice. A recorded acceptance of a named risk, not an unfiled worry; **do not re-raise** | this line is the record. `VERTEX_CACHE_DISABLED` ON on the Mac since 09-05 (net **+$0.94**/14d) |
| **Two items closed 09-05 as "skip, no backlog item"** — the calendar occurrence-vs-series gap, and the 2:44 check-in's conduct. **Do not file them** | `archive/log/2026-09-05-06-horizon-gate-and-two-guards-that-lied.md` |
| **Items closed 09-05 are not to be re-raised** | `archive/backlog_closed_2026-09.md`, their only home |
| **The graph is four layers** (Mike, 09-24): Coord → ~12 category agents, which route only → tier-3 agent → Synthesizer. `request_build` granted to the eight, `run_subagent` not; the 16 class-3 advisories are the rollout marker | `archive/PROJECT_LOG.md` § 2026-09-24 |

**Open, each owned by its id — the sync's `⚠ due:` line is the live list, not this file.**
Batched invitations, unbuilt. Thread expiry `[DB-0814-02]`, owes one observation not a deploy.
B4 max-chain-depth `[DB-0804-02]`, needs the 3-round limit in code first. Mike's 09-07
auto-invite rule, untriaged in the Inbox. **Evidence for all four is in `DEV_BACKLOG.md`.**

**Ceilings owed:** run `python3 scripts/check_claude_md_claims.py` — it is the authority, and a
number copied here goes stale the next time anything is edited.

> **This file is replaced, not appended to.** Each session rewrites the paragraph above and
> updates the state below; the detail goes to [archive/PROJECT_LOG.md](archive/PROJECT_LOG.md).
> **Ceiling: 200 lines, and a 120-line budget on the volatile part** — this paragraph plus
> `## Current state` and `## Recent sessions`, which are the only sections a close-out rewrites.
> Everything below them is reference; leave it closed unless the session made it wrong.
> Both numbers come from `python3 scripts/check_claude_md_claims.py`. Growing a little is fine —
> a new blocker is worth a line; see `.claude/rules/docs-and-logs.md`.

---

## What this is

A voice-first personal AI life manager — a director and companion for a human life, not a scheduler or task manager. Built on a thin Python harness (`core/orchestrator.py`) with judgement and policy in editable config files. Config owns judgement and policy; code owns procedure, evidence and anything a rule can decide exactly (D3, 2026-11-23).

---

## Read these before doing anything

1. **[CLAUDE.md](CLAUDE.md)** — architecture, conventions, terminology, design principles. Auto-loaded into every session but read actively on first session.
2. **[ROADMAP.md](ROADMAP.md)** — the current execution plan, abridged to what is still live: the binding privacy ruling, open Track A items (A7/A8), all of Track B (Security) and Track D (Infrastructure), phase gates, and pre-Alpha streaming items. Start here for any planning or build work. The **full** plan — including completed Track A detail and Tracks C/E/F for Phase 6B onward — is the static, never-edited [archive/plans/phase5_to_future_roadmap_2026-06-10.md](archive/plans/phase5_to_future_roadmap_2026-06-10.md); read it before starting work in any area `ROADMAP.md` says it does not carry.
3. **[~/.claude/projects/-Users-md-homefolder-Desktop-multi-model-mcp/memory/MEMORY.md](~/.claude/projects/-Users-md-homefolder-Desktop-multi-model-mcp/memory/MEMORY.md)** — working preferences and project memory index. Read to understand decisions already made and how to collaborate.

If you need to find a specific file, tool, or planning document: **[CODEBASE_INDEX.md](CODEBASE_INDEX.md)**.
For **why** something was built the way it is — reasoning, rejected options, corrections —
[archive/PROJECT_LOG.md](archive/PROJECT_LOG.md). For deploy, recovery or rebuild detail:
[docs/INFRASTRUCTURE.md](docs/INFRASTRUCTURE.md). For which command to fire and when — **and
which model runs which kind of session** (plan in Opus, review in Fable, build in Opus — Mike,
2026-09-24; Red never delegated): [docs/WORKFLOW.md](docs/WORKFLOW.md). None of the three is loaded by
`/metatron-code`.

---

## Current state — Phase 5 (close)

**Phase 5 intent:** Coordinator Agent + Specialist Modules

### In progress / next

**MARK 3 (TWIN) — DESIGNED, PLANNED, COLD-CHECKED AND RECONCILED 12-14
([plan](archive/plans/mark3_plan_2026-12-14.md), [findings](archive/plans/mark3_plan_cold_check_2026-12-14_fable-5-2.md),
[reconcile](archive/plans/mark3_plan_reconcile_2026-12-14.md), [re-review reconcile](archive/plans/mark3_plan_rereview_reconcile_2026-12-14.md)).
The agent layer stays FROZEN until Mike's go; no Mark 1 agent file is edited before phase 4.** The
Coordinator, the subject specialists, the Synthesizer and Build are replaced by Mirror, Sibling,
units of capability and Builder, migrated in place; the code and data layer stays and moves into
one database per user. Until the plan: no edits to `config/agents/*.md`,
`config/modules/routing*.yaml`, the Synthesizer's injected modules, or Build. Everything below that
tracks the old roadmap (A7, A8, A9, Mark 1 gates) is held for the reset to decide — the Finance
quick-tier and A7 check 9 rulings lapse there unless Mike says otherwise. Design:
[metatron_flow_chart_2026-12-13.md](archive/plans/metatron_flow_chart_2026-12-13.md); intent:
[metatron_intent_architecture_discussion_2026-12-11.md](archive/plans/metatron_intent_architecture_discussion_2026-12-11.md);
literature: [docs/research/](docs/research/README.md). **Social protocols** (thank-yous, gifts, occasions, invitations) are unmet; an early unit on the new
foundation (Mike, log § 12-14 first), carried in the plan prompt. **ICP chat** — in the Inbox, not
a blocker.

**Deployed 12-11 (VM at `522d195`):** the off-chat handoff check and `satisfaction_gap`. Signs:
a `source_agent: handoff_guard` request in the Inbox; looked-forward-to vs turned-out rows in
`ranking_signals.jsonl`. **The interview progress line is owed one in-app check, which also answers
the blank-reply question** (Inbox, filed 12-11): a Mac live run got blank replies on 3 of 6
interviewer turns and a raw JSON reply — five turns on a test account in the app; pass = no blank
or JSON reply, turn 5 opens with the progress line (log § 12-11 third).

**DAY PLANNER — every switch on (2026-10-29); live checks owed, `[DB-1029-01]`.** Code keeps the
day's plan; native push (Firebase project `metatron-push`) with Done / Not yet / Skipped; `nudges` or
`owns_checkins` off restores fixed check-ins. Plan: [day_planner_plan_2026-10-24.md](archive/plans/day_planner_plan_2026-10-24.md);
log §§ 10-27, 10-29.

**WHATSAPP INPUT — Phase 1 (VM) and Phase 2 (phone, `debug` `7e512fa2`) deployed; the channel is
OFF for every user; walkthrough steps 1–4a passed 11-25** — next is Owed 1. Detail:
[whatsapp_phase1_build_plan_2026-11-23.md](archive/plans/whatsapp_phase1_build_plan_2026-11-23.md);
log §§ 11-23 eighth, 11-25 second. **Clean room still binds:** no transcripts; WhatsApp log entries
only 10-30-02 and fragments titled "clean-room"; never the other phrase in a clean-room fragment's
first heading (the write-time briefing fails closed).

**BUILD — STOPPED; becomes Builder in Mark 3** (decisions 41–42): split into a repair loop, a
knowledge pipeline and Builder proper (guided sessions first), drafted fresh with a lessons file
from the old Build, whose code, agents and tests are archived at the reset. The uncommitted Inquiry
rewrite (`.claude/agents/build-inquiry.md`, `archive/plans/inquiry_rewrite_2026-09-26.md`, since
11-25) and the four 09-24 patches are archived at the reset, not continued. History: [build_vertical_plan_2026-09-24.md](archive/plans/build_vertical_plan_2026-09-24.md),
log §§ 09-24 → 09-26. `omitClaudeMd: true` is silently ignored below Claude Code 2.1.271.

---

## Useful context to pull as needed

**[CODEBASE_INDEX.md](CODEBASE_INDEX.md) answers "where is X".** It already indexes every agent
file, every tool, `config/modules/routing*.yaml`, `archive/security/`, `tests/`, and
`archive/plans/future_phases.md` — the lookup table that sat here restated eleven of its rows and
was cut on 2026-08-14. The three docs pointers it does not own are in **Read these** above.

One row survived, because no other file carries it:

| Question | Where to look |
|---|---|
| Agent enhancement backlogs | **[AGENT_ENHANCEMENTS.md](AGENT_ENHANCEMENTS.md) at the project root — the only copy**, one section per agent. Moved out of the agent files 2026-08-27 (they were shipping to the model in every prompt); the `DEV_BACKLOG.md` and roadmap mirrors were deleted 2026-08-03. Do not re-add these sections to `config/agents/*.md` |

---

## Quick start

```bash
cd ~/Desktop/multi-model-mcp && source .venv/bin/activate
python core/server.py --persona mike --port 8001
```

Running on `DEPLOYMENT_MODE=cloud` (Vertex; no Ollama needed). **Everything else** — the
port-8001 kill, running one agent directly, the scheduler daemon, Vertex credentials, the GCP
project, and the sleep/launchd steps that must precede any switch to local Ollama —
[docs/INFRASTRUCTURE.md](docs/INFRASTRUCTURE.md) § Local dev mode.

---

## Model IDs (updated 2026-09-01)

| Provider | Model | ID | Notes |
|---|---|---|---|
| Anthropic | Sonnet 5 (orchestrator fallback) | `claude-sonnet-5` | Only used inside `run_model_conference`'s unused `anthropic` branch — not on the live routing path (cloud/local routing is all Gemini/Ollama). Bumped 2026-07-27 from `claude-sonnet-4-6`. |
| Anthropic | Opus 5 (`ask_claude` MCP alias `opus`) | `claude-opus-5` | Added 2026-07-27 — new Anthropic release, matches Fable-5-tier capability at half price. `opus-4-8`/`opus-4-7` kept as pinned aliases in `~/.claude/mcp_servers/ask_claude.py`. |
| OpenAI | o3 | `o3` | |
| Gemini | Flash-Lite (bulk tier) | `gemini-3.5-flash-lite` | ✓ live 200 on Vertex `global` 2026-09-01 (no `models/` prefix on Vertex). Replaced `gemini-3.1-flash-lite`, which was deprecated. |
| Gemini | 3.8 Flash (reasoning tier) | `gemini-3.8-flash` | ✓ live on Vertex `global` **and** the Developer API, both confirmed by real call 2026-09-04. Replaced `gemini-3.7-flash` across all six reasoning slots. Same price as 3.7; cache floor re-checked and unchanged. |
| Gemini | 3.7 Flash (superseded 2026-09-04) | `gemini-3.7-flash` | No longer routed. Kept in `spend_guard.yaml` pricing so historical traces still reconcile, and pinned as `3.7flash` in the `ask_gemini` MCP. |

> **A catalogue listing is not availability — and "not available" is a dated observation, not a
> standing fact.** `gemini-3.8-flash` returned `200 GA` from the Vertex **catalogue** and `404`
> from `generateContent` on `global` on 2026-09-01; on 2026-09-04 it answered a live call on both
> Vertex and the Developer API, three days later. So confirm with a live call before wiring a
> model in — **and re-confirm before writing one off.** `gemini-3.5-pro` remains catalogue-only.
> `scripts/check_model_availability.py` does both, **weekly** (monthly until 2026-09-04).

**Vertex note:** AI Studio uses `models/gemini-*` prefix; Vertex drops the prefix. The orchestrator strips it automatically when `GOOGLE_CLOUD_PROJECT` is set.

---

## Key design decisions

**The only list is [CLAUDE.md](CLAUDE.md) → Key Design Decisions.** *(Why this file no longer
carries a second: `archive/PROJECT_LOG.md` § 2026-08-03.)*
