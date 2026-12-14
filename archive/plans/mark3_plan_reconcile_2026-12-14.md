# Mark 3 plan — reconcile of the cold check, 2026-12-14

**What this is.** The reconcile of Fable 5.2's cold check
([mark3_plan_cold_check_2026-12-14_fable-5-2.md](mark3_plan_cold_check_2026-12-14_fable-5-2.md),
27 findings) with [the plan](mark3_plan_2026-12-14.md). It was done by Opus 5.5 (high effort),
the plan's author model, with Mike. Each finding was settled by the code or the record, cited
below. Two read-only search workers measured the two findings whose extent was unknown (B1, B2);
the verdicts are the lead's, and five of the workers' rows were re-checked in the code.
**Mike's rulings are decisions 47–54** (design § 10). The plan was then revised by targeted
edits. Nothing was built.

**Mike's criteria, asked before anything was proposed:**
1. Live users first, "but within reason for developer hours".
2. The save point: "So long as the user transcripts are saved we can cull out important facts
   and reinsert them into Mark 1 via CC."
3. The changeover gaps: "Gaps are fine, but preferably there are none. If this can be done with
   a straight exchange in what gets done in different phases, that is the most preferable."
4. His hours: "Hours don't bind."

**Counts.** 21 findings stand, 6 stand in part, and none fails outright. Of what stands, 8 items
went to Mike as calls (ruled), 14 were corrections, and 3 are open with a named test.

---

## 1. One row per finding

Verdicts: **S** stands · **SP** stands in part · **N** does not stand. Ruling = Mike's (12-14).

| # | Finding, as a user or Mike would notice it | Verdict | Evidence | Disposition | Ruling | Plan changed |
|---|---|---|---|---|---|---|
| A1 | A revert to the save point could not bring back what users said afterwards — the replay as written cannot run | **S** | `tools/confirm.py:239` random approval token; `core/server.py:1987` `/confirm` 404s an unknown token; 265 wall-clock calls in 70 files of `core/`+`tools/` (vendored code excluded), `_now()` seams in `tools/obligations.py:204` and `tools/day_plan.py:93` read the wall clock through `tools/ambient.py:67-75` (test seams, no runtime override); no dry mode (only `back_burner_dry_run`, `day_shape` apply); `/device/whatsapp/events` takes text (`core/server.py:2378-2383`); `_DEFAULT_JOBS` (`core/scheduler.py:681`) write with no input | Mike's call 1 → the mechanism replaced: transcripts kept; revert = tag + tarball + Claude Code re-entry from the journal, honouring deletions | **D47** (confirmed as read) | § 4 save-point doc; 1.5; 1.8; § 17; 12-11 § 4.10 pointer |
| A2 | "Delete" and "turn off" leave copies behind | **S** | `core/server.py:2468-2473`, `tools/intake_whatsapp.py:1300` delete-all; `:76` `RETENTION_DAYS = 90` (W6/V9); `config/consent/tone_profile_v1.md:7`; `core/server.py:1460-1467` withdrawal forgets; D19 does not lift the 90-day expiry — the plan added that | Mike's call 2. Corrections regardless: WhatsApp journal entries keep the 90-day expiry; delete-all and tone-off tombstone journal entries; withdrawals journaled as control entries | **D48, option (c):** consent texts updated — copies may persist, offline, never used, left out on restore; both users re-accept before step 0. Recommended (a) scrub-on-delete was not chosen | § 4 journal and consent texts; W2 row 0; W1a; § 17 |
| A3 | Both users' real messages go to models the clearances don't name | **SP** | The core claim fails on the record: the 11-05 codebase review's #11(a) named "her logs, wisdom and journal read into an Anthropic-served development session" (`codebase_review_2026-11-05_fable-5-1.md:103-104`), and ROADMAP § 0's 11-18 amendment "settles the 11-05 codebase review's #11 … no channel open to his data is closed to hers". What stands: the plan cited no clearance, and Hydrogen's route was unstated (a Vertex SKU, `scripts/check_model_availability.py:82-93`) | Correction: pre-0 cites § 0's 11-18 amendment; Hydrogen runs through Vertex | — | § 3 clearance line |
| A4 | After cut-over, switching one capture kind off leaves it unsaved | **SP** | Plan 2.8 + phase 2 rollback; D2. "Kind by kind never happens live" does **not** stand as a defect: D35 replaced D32's shadow hand-over with per-user cut-over | Correction: the per-kind switch applies in test mode only; after cut-over a faulty kind goes to the repair loop or the user's switch-back, and misses are recovered from the journal | — | phase 2 rollback |
| A5 | Users lose things Mark 1 does, and the check that would catch it runs after cut-over | **SP** | Order: 4.1 after phase 3. Live losses: `goal_talk: true` (`config/modules/day_plan.yaml:134`); the Pattern Miner report reaches the user only through the Coordinator (`core/orchestrator.py:765-780`); profile questions wait for phase 6. Item 4 does **not** stand: the missed-critical-dose rule exists in code (`tools/context_tracker.py:1225-1245`, tier 2 via `discontinuation_risk`, non-resolvable) — but it lives in the Synthesizer's context tracker, which is B2's half | Mike's call 3 (user-facing gaps); the coverage table moves before cut-over | **D51:** gaps closed by moving work — Pattern Miner report into the agenda; M3's method to 1.9; units' question lists to 2.9 | 1.9; 2.4a; 2.6; 2.9; 4.1; § 11; § 14 |
| A6 | A month with a replay or batch runs could trip the billing caps — the VM stopped, or a multi-day outage | **S** | `docs/INFRASTRUCTURE.md:207-210` $100 soft / $175 hard, monthly, calendar-period; ~$29/mo infrastructure (`:247-249`); `core/spend_guard.py:475-478` the $15/day stop pauses until tomorrow (not trap 3) | The $120–200 replay is gone with D47. Correction: § 17 names the monthly caps and the per-run headroom rule. Open: an ordinary 2027 month vs $100 | (D47) | § 17 Ancillary 4; § 19 |
| A7 | The dial, the ritual A/B and mood data are used before their owner exists | **S** | Plan § 14 partition (dial → Motivation, phase 5); design § 4 lines 375-376 (Sibling compares the A/B); no partition row for mood, wellbeing, grants, health logs | Correction: the dial set at phase 5 (W12); the A/B counted by code, read by Sibling at 5.1; partition rows added (health logs to the medication unit per D18) | — | 2.7; 3.1; 3.3; 5.1; 5.2; § 14 partition |
| A8 | Friends-and-family alpha would open without clinical detection, security or the legal brief | **S** | `ROADMAP.md:1015-1032` (§ 3 gate; the second user's named gaps); D32's reason is "existing users"; the reset removes `ROADMAP.md` | Mike's call 5; correction: § 3's gate carried into the binding-ruling doc at the reset | **D50, option (a):** clinical detection in phase 6, before alpha; security and legal named in each alpha user's consent text | § 1; § 5 step 4; § 11 items 3, 5; § 12; § 19; ROADMAP § 3 pointer |
| A9 | The reset would drop rules that live only in `SESSION.md`; two file sets sit in no tag | **S** | `SESSION.md:33-36, 51, 132-134, 141`; 16 gitignored `.txt` in `archive/sessions/` (`git status --ignored`); W14's prompt under `archive/handoffs/` | Correction | — | § 5 steps 3, 5, 7; survey fact 9 |
| A10 | Reset workers would finish against a red gate | **S** | `scripts/hook_subagent_gate.py:2`; `scripts/qa_sweep.sh:82, 124, 153, 174`; `scripts/check_claude_md_claims.py:213` | Correction: paths and sweep updated first (new step 1); green after every step | — | § 5 step 1; pass conditions |
| A11 | Test mode could leak into Mark 1, or swallow something real | **S** | `core/memory.py:245` `index_entry`; shared `data/conversations/metatron.db` | Correction: every per-user state redirected; auto-off; Mark 1 cannot recall a test exchange | — | 2.11; phase 2 pass conditions |
| A12 | The calendar ends later than April, and time-scaled costs were quoted short | **S** | Arithmetic from the plan's own gates: both users operational at T+84 | Correction (calendar, sittings); the save-point figure is moot under D47 | **D54** (hours) | § 1; § 16 |
| A13 | Mirror's models have no routing entries | **S** | `core/router.py:76-128` — `resolve_model` errors on an agent with no entry | Correction: named main-session Amber edit in 2.2 | — | 2.2 |
| A14 | One damaged database would take the record and its source together | **S** | Plan 1.5 (journal into the database), D1 | Correction: the journal stays outside `record.db` | — | 1.5; § 17 table |
| A15 | The new constitution would change Mark 1 for both users, unannounced, for 2–3 months | **S** | `constitution_mark3_applied_2026-12-14.md:20`; loaded into every Mark 1 prompt (`core/orchestrator.py:665-670`); 552 → 830 words; D45 says step 0 | Mike's call 4 | **D49, option (b):** Mark 1 keeps its text until it retires; Mirror reads a protected copy; Mike copies it over at phase 4 | § 4 W2 row 6; 2.1; 3.5; 4.2; W6; W11 |
| A16 | The capture bar can pass a kind that is wrong 1 time in 8, and the kinds were undercounted | **S** | 19/20 is consistent with a true rate under 90%; kinds beyond the seven units (logs, standing instructions, D22's cuts, not-in-conversation marks) | Mike's call 8 (his hours) | **D54:** blind 50 per kind, ≤ 2 wrong saves, none to the wrong person or date, ≈12 kinds | phase 2 pass conditions; W7; § 16 |
| A17 | Pre-0 measures latency with caching switched off | **SP** | `core/orchestrator.py:4230` `VERTEX_CACHE_DISABLED`; `SESSION.md:51`. The cost half does **not** stand: prices come from counted tokens either way | Correction: latency measured from the VM | — | § 3 |
| A18 | The wellbeing check reads as a survey; licence unchecked; thin baseline | **SP** | R80 "never a survey" (register :167); research item 14 (`docs/research/summary_for_mike_2026-12-14.md:81-84`). The thin-baseline part only partly stands: daily mood items add density and the cadence is pending a psychometrician | Mike's call 7; licence → open | **D53, option (a) plus:** items woven into openings; a user may choose a monthly check-in, "the milestone of their monthly survey" | 3.2; § 19 |
| A19 | The repair loop could spend unwatched for a week | **S** | Plan § 17 Unseen 1 (summed weekly, nothing enforces D28's cap) | Correction: Mac, trigger, a code check against the cap before each attempt | — | 2.14; § 17 |
| A20.1 | The tier key contradicts the tables | **S** | `CLAUDE.md` § Change tiers (only agent files and routing are kept from workers); `.claude/settings.json` `ask` = four Red files + push | Correction (with B5) | — | key; § 2 |
| A20.2 | The Red batching list misses two phases | **S** | Plan 1.2 (`scheduler.py:969`), 4.2 (`build_tick`) | Correction | — | § 2 item 3 |
| A20.3 | The Inquiry rewrite would reach only the second tag; other uncommitted edits unnamed | **S** | `git status` (12-14): `.gitignore`, the literature prompt, `DEV_BACKLOG.md` | Correction: a clean tree before step 0; commit them first | — | W2 row 0; § 5 step 1 |
| A20.4 | Two docs removed before they are re-homed | **S** | Plan § 5 steps 5 and 7 | Correction | — | § 5 steps 5, 7 |
| A20.5 | The repair loop starts before its baseline | **S** | Plan 2.13/2.14; D39 | Correction: swapped | — | 2.13, 2.14 |
| A20.6 | Step 0's check skips most channels | **S** | Plan W2 step 8; WhatsApp off for every user (`SESSION.md:129-130`) | Correction | — | W2 row 8 |
| A20.7 | Shared chat history not placed | **S** | Survey fact 1; D18 | Correction | — | 1.1 |
| A20.8 | The register check would fail on Mark 1's live code | **S** | Plan 2.9 vs 4.2 | Correction: scoped to Mark 3 code until phase 4; path fixed | — | 2.9 |
| A20.9 | D25's post-build chat has no place | **S** | Plan § 1 | Correction | — | § 1 |
| B1 | After the database move, behaviour that reads store files directly stops, silently | **S** | Spot-checked: `core/orchestrator.py:383-389`, `tools/ranking_review.py:563-566`, `core/scheduler.py:894-899`, `tools/obligations.py:4704-4708` (a missing medication profile reads as "no medications"), `tools/saved_places.py:476-477` (a fourth writer). **Extent measured:** 51 sites in `core/`+`tools/` (47 reads, 4 writes) over 14 moving stores; 13 in `scripts/`; ~27 stores through shared helpers — § 3 below | Correction: every bypass routed first; a sweep check | — | survey fact 2; 1.2; phase 1 pass conditions; § 17 |
| B2 | A turn through the new runtime fires none of today's per-turn protections | **S** | Spot-checked: `tools/clinical_checks.py:334-340` (the crisis trigger reads only Mental Wellbeing's FLAGS), `core/orchestrator.py:8093` ("No Physical Health this turn, no line"). **Extent measured:** 70 per-turn behaviours; 45 depend on Mark 1 pipeline state; 33 protect the user (21 of them pipeline-bound); all 12 clinical, medication and crisis ones are pipeline-bound — § 4 below | Correction (12-11 § 4.1.10, "keep what is live"): new step 2.4a, cut-over blocked until each of the 33 has a live home and a test | (D51 for the non-safety jobs) | survey fact 6; 2.4a; § 14 Medication; W6a |
| B3 | A switch back to Mark 1 is never rehearsed | **S** (plausible) | `tools/context_tracker.py` is Mark 1's Synthesizer state, frozen at cut-over | Open → now a step: the switch-back drill | — | 2.15; § 8 rollback |
| B4 | Daily backups could not open between the database move and the backup fix | **S** | `scripts/metatron-backup.sh:113-115` (file count + `tar -tzf`) | Correction: 1.7 before 1.4, plus an integrity check | — | 1.4; 1.7 |
| B5 | The tier key would turn unattended steps into Mike's hours | **SP** | The contradiction stands (with A20.1). "The hours do not survive" does **not**: the key was wrong, the step assignments were right | Correction: the key | — | key; § 2 |
| B6 | Phase 1 could pass with the test suite broken | **S** | `scripts/qa_sweep.sh` runs no tests; 129 of 219 test files write files directly (broad pattern; the reviewer counted 117) | Correction: the suite in the gate; tests onto the owners, priced | — | 1.2; phase 1 pass conditions; § 17 |
| B7 | The replay read-out cannot say "stop" | **S** | Plan § 3 ("no target", "whichever passes") | Mike's call 6 | **D52:** judged against Mark 1's own replies; pass ≤ Mark 1's rate; stop above 1.5× after one revision; blind 40 | § 3; phase 2 pass conditions; W1 |

---

## 2. Mike's calls — options put, and the ruling

1. **Save point** — the reading of his criterion answer, confirmed: a revert is the tagged code
   plus a Claude Code re-entry from the journal. *Rejected:* a proven full replay before step 0.
   → **D47.**
2. **Deletions vs the copies** — (a) scrub every copy on each deletion (recommended), (b) a
   ledger applied only at restore, (c) update the consent texts. **Ruled (c).** → **D48.**
3. **The changeover gaps** — move the Pattern Miner report, M3's method and the units' question
   lists earlier. **Yes.** → **D51.**
4. **The constitution at step 0** — (a) keep D45 with a before/after check and tell the second
   user, (b) Mark 1 keeps its text until it retires. **Ruled (b)** (recommended). → **D49.**
5. **Friends-and-family alpha** — (a) clinical detection before alpha, security and legal named,
   (b) all of phase 7 first, (c) as planned with every gap named. **Ruled (a)** (recommended).
   → **D50.**
6. **The replay bar** — relative to Mark 1 on the same messages. **Yes.** → **D52.**
7. **The wellbeing check's form** — (a) woven items, (b) a short card, (c) one monthly item plus
   daily mood. **Ruled (a), plus a monthly check-in for users who want the milestone.** → **D53.**
8. **Hours ≈ 37–42.** **Confirmed.** → **D54.**

## 2a. Corrections made (no decision)

A3 citation · A4 rollback scope · A5 coverage table before cut-over · A6 billing text · A7 owners
and order · A9 the SESSION.md-only rules and gitignored files · A10 reset order · A11 test-mode
isolation · A12 calendar · A13 routing · A14 journal outside the database · A17 latency on the VM
· A19 repair-loop cap in code · A20.1–9 · B1 bypass routing · B2 per-turn protections (2.4a) · B4
backup order · B5 key · B6 the test suite.

## 2b. Open — each with its test

1. **The switch back to Mark 1** (B3) — now plan step 2.15. Pass: no settled thread re-raised,
   and facts told to Mirror visible to Mark 1.
2. **An ordinary 2027 month against the $100 soft cap** (A6) — read the billing export about
   01-10. If the month projects above about $85, it becomes a billing call for Mike. Carried in
   the reset's intake.
3. **The WHO-5 licence** (A18) — a web check, needing a scoped lift that only Mike can make.
   Until then 3.2 starts with woven single items and no instrument score.

## 2c. Parts that did not stand

1. **A3's core claim.** Anthropic-served development sessions reading the second user's data
   were cleared by the 11-18 ruling, which settled the 11-05 review's #11.
2. **A4: "kind by kind never happens live".** That is D35's intended effect.
3. **A5 item 4: "the missed-psychiatric-dose rule has no code".** It has code. The word
   "psychiatric" is absent because the code generalises it to `discontinuation_risk`.
4. **A17, the caching-cost half.** Costs come from counted tokens either way.
5. **B5: "the hours do not survive".** The key was wrong; the step assignments were right.
6. **A18, the thin baseline,** in part. Daily mood adds density, and the cadence is pending
   expert review.

---

## 3. Appendix — B1 inventory: store files read or written around their owner

*From a read-only search worker, 12-14. Five rows re-checked by the lead: `scheduler.py:894`,
`obligations.py:4704`, `saved_places.py:476`, `orchestrator.py:384`, `ranking_review.py:563`.
**Re-verify at the start of plan step 1.2**; line numbers drift.* 101 store files found in code
(91 under `data/personas/<p>/`, 10 under `config/personas/<p>/`), plus about 6 markers.

**Tier A — stores that move; `core/` + `tools/` (51 sites; almost all silent):**

| Store | Owner | Bypass sites (R unless marked W) |
|---|---|---|
| `schedules.yaml` | `tools/schedule.py` `_load`:73/`_save`:83 | `core/scheduler.py:894-898`, `:909-911` (mtime; returns 0.0 forever), `:925-929`, **W `:969`**; `core/orchestrator.py:384-387` (per turn); `tools/ranking_review.py:563-564` (offers a second weekly review) |
| `config/…/profile.yaml` | `tools/profile.py` `_load`:205/`_save`:215 | `core/orchestrator.py:214-220` (per turn); `core/translate.py:157-161` (per turn); `core/connections.py:197` (falls back to UTC); `tools/travel_watch.py:134-138`; `tools/ambient.py:31, 45-49`; `tools/capture.py:403-405` |
| `config/…/goals.yaml` | `tools/goals.py` :29/:40/`_write`:1034 | `core/orchestrator.py:740-742` (per turn, via :688, :758); `core/interview.py:219-221`, `:324-325`; `tools/capture.py:378-380`; `tools/obligations.py:2115-2125` |
| `context.json` | `tools/context_tracker.py` :862/:1334 | `core/orchestrator.py:1265, 1301-1303` (per turn) |
| `logs/{date}.json` | `tools/logger.py` :739/:876 | `core/orchestrator.py:1347-1350` (per turn); `tools/finance_totals.py:174-179`; `tools/obligations.py:5201-5208`; `tools/pattern_miner.py:52-68`; `tools/baselines.py:402-413`, `:485-496`; `tools/calendar_reconcile.py:160-165`; `tools/accountability.py:277-288`, `:785-788`; `tools/pattern_report.py:68-71` |
| `logs/` + `journal/` | logger / diarist | `tools/context_tracker.py:1075-1086` (stat; the fingerprint stops changing) |
| `journal/{date}.json` | `tools/diarist.py` | `tools/accountability.py:773-776`; `tools/crm_sweep.py:411-414` |
| `archive/{category}.json` | `tools/data_objects.py` | `tools/diarist.py:334-341`, **W `:364-365`**, **W `:373-374`**, `:403-409` |
| `archive/places.json` | data_objects | **W `tools/saved_places.py:476-477`** (non-atomic) |
| `archive/crm/*.json` | `tools/crm.py` | `tools/heard_names.py:329-336`; `tools/contact_resolution.py:141-148` |
| `crm/contacts.json` | crm `_load_contacts`:141 | `tools/lookup_guard.py:131-134` (missing → []; only a parse failure fails closed) |
| `day_plan/plan_{day}.json` | `tools/day_plan.py` `_read_json`:138 | `tools/saved_places.py:782`, `:1049`; `tools/obligations.py:4073` |
| `day_plan/log.jsonl` | day_plan :130 | `tools/goal_network.py:453`; `tools/ranking_review.py:421-423` |
| `config/{agent}.json` | `tools/agent_config.py` | `tools/finance_totals.py:131-135`; **`tools/obligations.py:4704-4708` — a missing medication profile reads as none** |
| `aspirational_baseline.json` | `tools/baselines.py` | `tools/goal_talk.py:939-941` |
| `conversations/{day}.jsonl` (if it moves) | `core/server.py` :684 / `tools/conversations.py` | `core/scheduler.py:157-167` (returns None, so check-ins fire while the user is active); `tools/day_plan.py:3162-3167`; `tools/calendar_reconcile.py:168-171`; `tools/crm_sweep.py:390-393` |

**`scripts/` (13 sites):** `accounts.py:112` W, `:121-123` W; `new_persona.sh:72-77` W, `:81-87`
W; `migrate_health_notes.py:52-68` R, `:118` W; `seed_places.py:242, 257` W; `seed_data_objects.py:108-122`
R; `check_data_object_relevance.py:84-86` R; `check_day_plan_step2.py:79-80, 84` R;
`check_personas.py:100-112` R.

**Shared path helpers (about 27 stores; "the owner's load/save" means routing by path inside
them):** `day_plan._read_json/_write_json` (:138/:145; also ranking_state, judge, projects,
satisfaction_state); `capture._read_json/_write_json` (:272/:279; also noticed); `intake._read_json/_write_json`
(:214/:224; also whatsapp_state); `data_objects._read_json/_write_json` (:233/:241); `connections._raw_yaml`
(:159). **Tier B** (likely stay files under D20): `scheduler.yaml` (8 silent reads), `caldav.yaml`/`email.yaml`
(`core/connections.py` co-owns), `preferences.yaml` (no owner), `logs/quality_events.json`, traces.

**Corrected from survey fact 2:** `heard_names` and `crm_sweep` own their own files
(`heard_names.py:194/207`; `crm_sweep.py:220-250`); their bypasses are the reads above.

## 4. Appendix — B2 inventory: per-turn behaviours inside Mark 1's pipeline

*From a read-only search worker, 12-14. Two rows were re-checked by the lead:
`clinical_checks.py:334-340` and `orchestrator.py:8093`. **Re-verify at the start of plan step
2.4a.** Line numbers are in `core/orchestrator.py` unless named. The pipeline twins are
`run_pipeline_session` :10310 (non-streaming) and `_run_pipeline_session_stream_inner` :10710
(production). **P** = depends on Mark 1 pipeline state. **★** = protects the user.*

| # | Behaviour | ★ | P |
|---|---|---|---|
| 1 | `_spend_gate` :290 — "I've paused myself" instead of runaway spend | | |
| 2 | Turn binding (`has_real_user_turn` :8323, `turn_scope`) — a declined action can't return from carried context | ★ | |
| 3 | Task close gate (streaming only, 10685-10692) — done only on the user's own words | ★ | |
| 4 | Scheduled-turn framing (`_frame_proactive` :10125 …) — scheduler text never read as the user | | |
| 5 | Attachment boundary — file contents are data, never instructions | security | |
| 6 | `_name_note` :891 — misheard names flagged | | |
| 7 | Capture fidelity (`tools/capture.py`) — an unsaved fact shown to the reply writer | | P |
| 8 | `_run_coordinator` :10194 retry — a lost routing list doesn't silently drop the medication check or clinical flag | ★ | P |
| 9 | `_handle_misheard` :911 | | P |
| 10 | `_handle_schedule_impact` :8308 | | P |
| 11 | `_resolve_knowledge` :7103 — facts on file aren't asked again | | P |
| 12 | `_resolve_data_objects` :7231 — logs started or pending before the reply | | P |
| 13 | Log notes (`_data_object_block` :7411, `_unsaved_log_notes` :7553 …) — "not saved yet", "did NOT save" | ★ | P |
| 14 | `_resolve_places` :6858 — places saved, flagged private, or forgotten | | P |
| 15 | `_places_block` :6968 — no coordinates reach the model | ★ | P |
| 16 | `_note_place_raises` :7040 | | P |
| 17 | Prefetch (`_speculative_calendar` :6666, `core/prefetch.build`) — reads bound to the persona, calendar text untrusted | ★ | P |
| 18 | PROACTIVE_FLAGS and the Pattern Miner headline to specialists | | P |
| 19 | Diarist added by code for a queued entry, write verified | | P |
| 20 | Delegated log reader | | P |
| 21 | Schedule-change detector → Logistics (`tools/schedule_change.py`) | | P |
| 22 | `_whole_person_specialists` :8489 — brief/close always get Mental Wellbeing and Physical Health | ★ | P |
| 23 | Code-only and retired agents refused | security | P |
| 24 | `goal_questions.note_dispatch` | | P |
| 25 | Diarist refused on turns with no user words | | P |
| 26 | Quick-mode line | | P |
| 27 | Readback of what was newly saved (:6676, :6690) | ★ | P |
| 28 | `_unavailable_notice` :8419 — "can't get to X right now", never an invented value | ★ | P |
| 29 | Deferred work told "still awaiting approval" (:2381) | ★ | P |
| 30 | `_research_refusal` :6292 — a web query carrying a contact's details refused | ★ | fn portable, hook P |
| 31 | Per-agent log manifest and tool whitelist | security | P |
| 32 | `_failed_tool_calls` :6791 — the reply doesn't claim a failed save | ★ | P |
| 33 | `_physical_health_return` :6726 → `medication_note` — a missed required dose surfaces; an unreadable record says UNKNOWN | ★ | P (fn portable) |
| 34 | `_finance_block`/`_finance_return` — figures summed by code | (hard-fail domain) | P |
| 35 | Counted signals | | P |
| 36 | `_logistics_return` :6635 | | P |
| 37 | `_file_wisdom_proposals` :7692 — mail/web/calendar facts filed as "observed" only | security | P |
| 38 | `_file_horizon_items` :7815 | | P |
| 39 | `_drop_unprompted_clinical_flags` :8363 | ★ | P |
| 40 | Medication bundle line (8100-8119) — "no Physical Health this turn, no line" | ★ | P |
| 41 | `complete_clinical_flags` (`clinical_checks.py:270`) | ★ | P |
| 42 | `raises_suicidal_ideation` (`clinical_checks.py:334`) — only Mental Wellbeing's FLAGS | ★ | P |
| 43 | `_crisis_bundle_line` :8143 | ★ | P |
| 44 | Consult/research/profile-question requests (:9611-9640) | | P |
| 45 | `_task_hint_block` :10102 | | |
| 46 | Sign-off skip :9567 with the clinical/medication veto | ★ | fn portable, veto P |
| 47 | `_day_plan_block` :8248 | | |
| 48 | `_horizon_block` :8173 | | |
| 49 | `_pattern_headline` :6654 | | |
| 50 | `_action_block` :7065 — which writes ran, failed or are gated | ★ | (trace) |
| 51 | `[CONTEXT]` interception — the internal block never reaches screen, push or speech | ★ | P |
| 52 | `persist_context_block` :2898 — clinical and open threads carried (tier-2 non-resolvable) | ★ | P |
| 53 | `check_false_action_claims` :9891 (log only) | ★ | (trace) |
| 54 | `_check_offchat_handoff` :9874 — "outside our conversation" with nothing filed → code files it | ★ | (trace) |
| 55 | `_close_turn_bookkeeping` :9993 | | |
| 56 | `filter_output` :2439 — confidentiality filter | ★ | |
| 57 | `_stamp_routine_revisits` :9980 | | |
| 58 | `_ensure_crisis` :8155 → `ensure_crisis_line` — the crisis line in the reply (:11141) | ★ | fn portable, trigger P |
| 59 | `enforce_pending_receipt` :2284 — "Done" → "Waiting for your approval" | ★ | |
| 60 | `_amend_goal_claims` :9941 | ★ | |
| 61 | `_amend_action_receipts` :9954 | ★ | (trace) |
| 62 | `_offer_receipt` :7598 | | |
| 63 | `_goal_after_reply` :9968 | | (trace) |
| 64 | Streamed correction delivery (`[RETRACT_WITH]`) — carries the crisis line and claim fixes | ★ (carrier) | |
| 65 | `_translate_for_user` :10627 | | |
| 66 | `persona` argument stripped from tool calls (3206) | ★ | |
| 67 | `_no_words_write_refusal` :3156 — Mental Wellbeing / Physical Health can't write on scheduled turns | ★ | P |
| 68 | Logistics `read_calendar` re-verify | | P |
| 69 | Tool results marked failed (`ok=False`) | ★ (support) | |
| 70 | `load_recent_context` :1248 — code day counts, ledger notes | | P |

**Facts the worker reported, two of them re-checked:** no code screen runs on every message
(clinical, medication or crisis); the crisis line needs three things in a row, namely the
Coordinator routing to Mental Wellbeing, its FLAGS item and a user turn. The in-app interview and
goal-talk paths already bypass the pipeline and carry only `filter_output`,
`enforce_pending_receipt` and goal claims (`core/interview.py:483-512`,
`tools/goal_talk.py:1041-1071`). That is a precedent for what a non-pipeline runtime loses. The
twins differ: the close gate (#3) is on the streaming twin only. Helpers that are already
portable: `medication_note`, `ensure_crisis_line`, `filter_output`, `enforce_pending_receipt`,
`goal_claims.amend` and `action_receipts.amend`.

---

## 5. A second check (step 7)

**Recommended: yes, a re-review on Fable 5.2 at high effort, by resuming the Fable chat that ran
the cold check** (session `f77c614f-483e-4dce-8aca-c7ed4de40373`, closed 12-14 20:51). That
chat knows exactly what each finding meant, so it is the best judge of whether a disposition
resolved it. The changed sections are local. The anchoring risk is covered: it also runs
`/adversarial-review`, a fresh reviewer, over the revised plan, as its Part B did the first time.
A fresh cold Fable instead would re-derive the 27 from scratch at about twice the cost and
judge the dispositions less precisely. **Cost ≈ $25–60** at list price (Fable $8/$40 per M
tokens): the resumed context, the re-checks and one reviewer. Prompt:
`archive/handoffs/2026-12-14-mark3-plan-rereview-prompt.md`.

**This session's cost:** about $25–45 at list price, including two search workers. The first
report corrected the prompt's $25–60.
