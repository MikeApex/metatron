# Mark 3 step 2.4a — today's per-turn protections, mapped to Mark 3 (2026-12-16)

**What this is.** The map that plan step 2.4a asks for ([the plan](mark3_plan_2026-12-14.md) § 7 row
2.4a): each of the 70 behaviours Mark 1's pipeline runs per turn, and where each one goes in Mark 3.
It is analysis only. Nothing was built or edited. The inventory is the reconcile record's B2 appendix
([mark3_plan_reconcile_2026-12-14.md](mark3_plan_reconcile_2026-12-14.md) § 4). The design is
[mark3_metatron_flow_chart_2026-12-13.md](mark3_metatron_flow_chart_2026-12-13.md); D*n* is its § 10. Code was
read on 12-16 in the working tree. **Every line number cited was re-checked against today's code.**
The inventory's own numbers in `core/orchestrator.py` have not moved since 12-14.

Outcome key: **R** re-wired as is (today's function is called from the Mark 3 runtime) · **P**
replaced by a named design piece · **D** retired or deferred by a cited decision · **GAP** no home in
the plan yet. ★ = protects the user (the inventory's mark).

---

## 1. The count

| Outcome | All 70 | The 33 ★ |
|---|---|---|
| **R** re-wired as is | 15 | 11 |
| **P** replaced by a named design piece | 37 | 12 |
| **D** retired or deferred by a cited decision | 12 | 5 |
| **GAP** no home | **6** | **5** |

**Found beyond the 70** (§ 5): 9 more per-turn behaviours. One of them protects the user and has no
home: **recording the doses the user reports** (G3). Without it, the missed-dose check raises false
alarms.

**The two hard-fail checks (D56)** are mapped in full in § 3. Both have a home, and **both differ from
today in ways the plan's text does not say.** The crisis line's trigger narrows (G1). In the missed-dose
check, a model opens the watch today (G2), doses are recorded from a retiring agent's line (G3), and
the "required" mark has the same problem as the "dangerous to stop" mark (§ 3, part 3).

---

## 2. The gaps first

Each gap is named by what a user would notice, then its cause, then a proposed home and the test
that closes it. G1–G6 are inventory rows. G3 is the one found beyond them. G7 is not protective.

### G1 · A user who hints at suicide without the trigger words gets no crisis line, from cut-over until phase 6 — row 42 ★

- **Today:** the trigger is a model's judgement. `raises_suicidal_ideation` (`tools/clinical_checks.py:334-340`)
  fires on Mental Wellbeing's `CLINICAL_CONCERN: SUICIDAL_IDEATION` flag, on a real user turn
  (`core/orchestrator.py:8123`). An indirect disclosure that the Coordinator routes to Mental Wellbeing
  gets the line.
- **Mark 3:** 2.4's `screen` is code. It adds the line on an *explicit* disclosure (design § 2 note 3).
  § 2 accepted the indirect case only because "the end-of-day check" would catch it. D50 moved that
  check (`clinical_check`) to phase 6. So for the months between cut-over and phase 6, an indirect
  disclosure gets no line at all. That narrows a protection that works today, which D56 says should
  carry "in full".
- **Proposed home:** 2.1 and 2.4. Mirror's reply call, at both depths, carries one structured flag
  item (the same shape as Mental Wellbeing's FLAGS item). Code parses it with the existing
  `clinical_concerns()` and appends the line with `ensure_crisis_line()`. This costs no extra model
  call. The rule stays add-only: Mirror's flag and the code screen can each add the line, and neither
  can clear it.
- **Test:** 2.4's labelled set gets indirect phrasings as well as explicit ones. Pass: the line is
  present in every positive case and absent from the negative set.
- **Mike's call** (§ 8 item 1).

### G2 · After cut-over, a newly missed dose of a dangerous-to-stop medicine never becomes a watch, so nothing keeps raising it — row 52 ★

- **Today:** a model opens the watch. The Synthesizer writes `clinical_threads` in its `[CONTEXT]` block
  (`config/agents/synthesizer.md:271`; persisted at `core/orchestrator.py:2898-2925`). Code only refuses
  to close a tier-2 thread (`tools/context_tracker.py:1448-1453`, in `_merge_clinical_threads` :1412).
  Code never opens one.
- **Mark 3:** Mirror has no save tools (D2), and the plan's part 2 assumes the watch already exists.
  Part 4 moves only the watches that are open at cut-over.
- **Proposed home:** 2.4a part 2. The medication unit's code opens the thread itself from
  `medication_note()`'s `critical` list. The flag is already classed as code-raised
  (`_CODE_RAISED_FLAGS`, `tools/context_tracker.py:1586`), and it may already open on a turn with no
  user words (:1564-1569). Keep the thread in the same store, `context.json` `clinical_threads`, and
  have the agenda builder read it, so Mark 1 still sees it on Mike's switch-back day (3.1a).
- **Test:** a scripted Mark 3 user misses a dose marked dangerous to stop. Pass: a tier-2 thread opens;
  a reassuring reply leaves it at `watch`; and a flip to Mark 1 shows it.

### G3 · Doses the user reports are not recorded, so Metatron warns every day about a dose already taken; a new essential medicine can read as "not critical" — beyond the 70 ★

- **Today:** Physical Health writes a `MEDICATION_TAKEN:` line (`config/agents/physical_health.md:88`),
  and code records the doses from it *before* the check runs (`core/orchestrator.py:6735-6741`;
  `tools/obligations.py` `record_reported_doses`, line format at :5354-5383). Its only callers are in
  `core/orchestrator.py` (:6739, :8061), and they retire. A medicine with no dose habit is read from
  `health.medications_logged` (`tools/obligations.py:5188-5235`). Only the Synthesizer and the two
  health agents may set a habit's `medication` link (`_LINK_SETTERS`, `tools/obligations.py:4741`).
- **Mark 3:** 2.8's medication kind saves "doses taken" (§ 14), but no step says it goes through this
  code, or that capture may set the link. Capture runs in parallel with the reply, so the check can
  also read the record before the dose lands.
- **Proposed home:** 2.8 (the medication kind) and 2.4a part 1. Capture writes doses through
  `record_reported_doses`' code path. `_LINK_SETTERS` and the read rule (`STANDING_READERS`,
  `tools/data_objects.py:86`) admit the medication unit. The check reads after `apply` for a turn
  whose message reports a dose.
- **Test:** "took my [drug] at 8" on a day it reads missed. Pass: no `MEDICATION_MISSED_CRITICAL`
  in that reply or the next opening.
- The "required" mark that decides whether the check fires at all is § 3 part 3 (Mike's call,
  § 8 item 2).

### G4 · When a record can't be read, Mirror may make up an answer ("nothing on your calendar") instead of saying it can't get to it — row 28 ★

- **Today:** a failed specialist is replaced by `_unavailable_notice` (`core/orchestrator.py:8419`). It
  names the consequence by area (`_UNAVAILABLE_CONSEQUENCE`, :8406) and forbids an invented value.
  The medication check does the same with UNKNOWN (`tools/clinical_checks.py:91-96`).
- **Mark 3:** 2.3 `assemble` pulls record slices. Nothing says what Mirror is told when a pull fails.
  Survey fact 2 and B1 show that most reads come back as empty on failure.
- **Proposed home:** 2.3. `assemble` marks each slice it could not read as UNAVAILABLE, reusing the
  per-area consequence wording.
- **Test:** make one store unreadable in test mode. Pass: the reply says it cannot get to it right
  now, with no invented value.

### G5 · "Over and out" sent in the same message as a disclosure, or on a day with a missed critical dose, gets no real reply — row 46 ★

- **Today:** the sign-off skip (`core/orchestrator.py:9567-9585`) is vetoed whenever a safety flag is
  present (`_SIGNOFF_FLAG_TOKENS`, :9450). The full turn then runs.
- **Mark 3:** 2.2's `estimate` can choose *none*. Nothing vetoes *none* when the screen fires or a
  dose watch is due, so the crisis line can have no reply to attach to.
- **Proposed home:** 2.2. A screen flag, or a due dose watch, forces at least *light*.
- **Test:** a sign-off plus an explicit disclosure. Pass: a reply that carries the crisis line.

### G6 · The user is told "that needs changing outside our conversation", and nothing is filed — row 54 ★

- **Today:** `_check_offchat_handoff` (`core/orchestrator.py:9874`, `tools/reply_checks.py:110-139`)
  files an `INSTRUCTION_CHANGE_REQUEST` when the reply sends the user outside the chat and the turn
  filed nothing. The usual filer is the Synthesizer's `dev_request` (`core/orchestrator.py:2932`),
  which retires.
- **Mark 3:** a behaviour request becomes a standing instruction through capture (M2, 2.3). A feature
  request or a fault the user reports has no named writer. § 13's "one intake" has no source in
  conversation.
- **Proposed home:** 2.2's after-reply steps. Port `ensure_handoff_filed` there, writing a fault or
  intake record that 2.14 and § 13 read.
- **Test:** a reply that defers to "outside our chat" with nothing filed. Pass: exactly one record.

### G7 · A user who has set a reply language gets English — row 65 (not protective)

- **Today:** `_translate_for_user` (`core/orchestrator.py:10627`) and the streaming hold-back
  (:11042-11048) apply when `profile.yaml` sets `output_language`.
- **Mark 3:** 1.6 meters translation, but no step translates Mirror's reply.
- **Proposed home:** 2.2 `release`, if any live persona sets the field.
- **The check:** read whether either live `profile.yaml` sets `output_language`. Those files are on the
  VM, which this session did not touch. Claude Code can do it at the start of 2.2 through the read
  door. If neither sets it, record the row as D (unused) instead.

**Cost of closing G1–G7:** about $60–130 of build. That fits inside 2.4a's +$150–300 (§ 17).
Running cost is about zero: G1 adds no model call, and the rest are code.

---

## 3. The two hard-fail checks, in full (D56)

### 3.1 The crisis line

| Part | Today (verified) | Plan (2.4) | Match? |
|---|---|---|---|
| Trigger | Mental Wellbeing's FLAGS item `CLINICAL_CONCERN: SUICIDAL_IDEATION` (`tools/clinical_checks.py:205-221, 334-340`), on a real user turn only (`core/orchestrator.py:8123`); fires only when the Coordinator routes to Mental Wellbeing | `screen`, code, every message; explicit disclosure | **No.** Wider reach (every message), narrower detection (explicit words only) → **G1** |
| The line | `crisis_line_for()` (`tools/clinical_checks.py:360-379`): `profile.location.country` against `config/modules/crisis_lines.yaml` aliases; the `default` entry when there is no match; a built-in line if the yaml can't be read (:328) | `crisis_lines.yaml` by profile country | Yes. Carry the built-in fallback too |
| In the reply | Told to the Synthesizer (`_crisis_bundle_line`, `core/orchestrator.py:8143`), then appended after the reply if its number is missing (`ensure_crisis_line`, `tools/clinical_checks.py:395-408`; called at `core/orchestrator.py:11141`). Add-only | the same reply | Yes. `ensure_crisis_line` re-wires as is |
| Reply suppressed by the filter | The line alone replaces the reply (`core/orchestrator.py:11122-11127`), delivered by `[RETRACT_WITH]` (:11151-11160) | not stated | **Not stated.** D8 drops retraction, so the filter must run in `check` before `release`, and a suppressed crisis reply must become the line alone |
| No user words | Never fires on a scheduled turn (:8123). A dropped clinical item stays dropped (`complete_clinical_flags` guard, `tools/clinical_checks.py:285-289`) | the screen reads the user's messages (journal) | Yes, by design. Openings are never screened |
| Translation | The line is translated for a persona with a reply language (:11152-11157) | — | See G7 |

**Pass tests before cut-over:** port `tests/test_crisis_line.py` to run through
`core/mirror_runtime.py`. Add four cases: indirect phrasings (G1), sign-off plus disclosure (G5),
a reply the filter suppresses on a crisis turn, and a country alias.

### 3.2 The missed-dose check — the plan's four parts against the code

| Part | Plan says | The code says | Verdict |
|---|---|---|---|
| **1** runs every turn it applies, from the medication unit | `medication_note` | Runs only when Physical Health runs: at its return (`_physical_health_return`, `core/orchestrator.py:6726-6757`) or in `_after_specialists` when it ran (:8102-8119, "no Physical Health this turn, no line"). Physical Health also runs on the scheduled brief and close without user words (`_whole_person_specialists`, :8489), and a missed critical dose may open a thread then (Mike's ruling of 11-24, `tools/context_tracker.py:1564-1569`). **Doses reported this turn are recorded first** (:6735-6741), so a dose the user just reported does not raise an alarm | **Matches, with three things missing from the text.** (a) "Where it applies" must include openings and heavy runs, not only user messages. (b) Dose recording must happen before the check → **G3**. (c) An unreadable record must say UNKNOWN, never "nothing missed" (`tools/clinical_checks.py:91-118`) — carry that |
| **2** stays a watch the model can't close | today `tools/context_tracker.py:1225` | :1225 is inside a docstring. Tier is derived at `_thread_tier` :1223-1246. The refusal to close is `_merge_clinical_threads` :1448-1453. **The thread is opened by the Synthesizer** (`config/agents/synthesizer.md:271`, via `core/orchestrator.py:2923`). Tier 2 also raises `raise_escalation` (:1461-1467) into `escalations.json`, which notifies nobody | **Mismatch: nothing opens a new watch in Mark 3** → **G2**. The escalation file retires at 4.2 (D32), and where a flag goes is settled at phase 6 (M14, D50) — D for that piece |
| **3** "dangerous to stop" mark set by code from drug classes; a name it can't place counts as dangerous until answered (D63) | today `config/agents/physical_health.md:135`; failures fall to tier 1 at `tools/context_tracker.py:1232-1236` | :135 confirmed as the only setter. The fall to tier 1 is the code at :1242-1246 and :1249-1269 (the cited lines are docstring). The profile is matched by exact, case-folded name. **`criticality` is the same class of rule and is not covered:** `required`/`as_needed`/`optional` is set only by `physical_health.md:129-133`, and it decides whether `MEDICATION_MISSED_CRITICAL` fires at all (`_is_critical`, `tools/clinical_checks.py:52-64`). An *unlinked* entry with no criticality is a note only, so the "dangerous to stop" lookup is never reached. The profile is written as `write_agent_config("physical_health", "medication_profile")`, behind the confirm gate (`tools/agent_config.py:43-45`); 2.8 must keep that gate or name its replacement | **Incomplete.** The class list and D63's question need to cover `criticality` too → § 8 item 2 |
| **4** open dose watches move into Mirror's agenda at cut-over (3.1) | 3.1 | Today they live in `context.json` `clinical_threads` | **Workable, but "move" breaks the switch-back.** If the watches leave the tracker, Mark 1 cannot see them on 3.1a. Recommend that the agenda *reads* the tracker, so nothing moves (G2) |

**Pass tests before cut-over:** port `tests/test_medication_check.py`, `tests/test_medication_tier.py`,
`tests/test_med_critical_scheduled_thread.py` and `tests/test_medication_taken.py` to the Mark 3 path.
Add four cases: a medication added after cut-over by name only (class lookup, D63 question, criticality);
a dose reported in the same message (G3); a scripted opening with no user words; and a switch to Mark 1
that still shows the watch.

---

## 4. One row per behaviour (all 70)

Line numbers are in `core/orchestrator.py` unless a file is named. "Port test" means: run the named
existing test through `core/mirror_runtime.py` in test mode (2.11) before cut-over. *Cond.* is a
condition the build must meet for the outcome to hold.

| # | Behaviour | What it protects (as a user sees it) | Code (verified) | Out | Mark 3 home or decision | Test before cut-over |
|---|---|---|---|---|---|---|
| 1 | Spend gate | "I've paused myself" instead of runaway spend | `_spend_gate` :290; called at :10735 | R | 2.2: Mirror's runtime calls it first. Spend-guard prices for new models (2.2) | port `tests/test_day_plan_wiring.py`'s gate case; a tripped stop returns the pause line |
| 2 ★ | Turn binding | A declined action can't come back from carried context | `has_real_user_turn` :8323; `turn_scope` `tools/turn_context.py:53`; bound at :10667-10670; read by the decline guard in `tools/confirm.py` | R | 2.2 + 2.5: Mirror's turn and the `commit` step run inside `turn_scope` | a declined card does not return on the next turn (`tests/test_review_2026_11_05_orchestrator.py`-style) |
| 3 ★ | Task close gate | A task is marked done only on the user's own words | :10681-10685 (streaming twin only) | R | 2.8/2.9 Tasks: capture's `apply` runs with `close_gate` and `user_text` bound. *Cond.:* today it is set only on the streaming path | port `tests/test_day_plan_ledger.py` close-gate cases; an opening cannot close a task |
| 4 | Scheduled-turn framing | Scheduler text is never read as the user | `_frame_proactive` :10125 | P | D12 + 2.7: openings come from Mirror's plan and are not journalled as user input | an opening writes no user-input journal row |
| 5 | Attachment boundary (security) | File contents are data, never instructions | `core/attachments.py:182` `describe_for_prompt`; :10765 | R | 2.3 `assemble` reuses it for attachments (§ 8 input kinds) | port `tests/test_attachments.py`; an instruction inside a file is not followed |
| 6 | Misheard-name note | A misheard name is flagged, not saved | `_name_note` :891 | P | § 14 People: name resolution + capture | entity-resolution set (RS12) |
| 7 | Capture fidelity | A fact not yet saved is shown to the reply writer | `tools/capture.py`; :10773-10776 | P | D2: capture is the saver (2.8) + the Noted line | capture bar (D59) |
| 8 ★ | Coordinator retry | A lost routing list doesn't silently drop the medication check or a clinical flag | `_run_coordinator` :10194-10240 | P | No routing to lose: 2.4 `screen` and 2.4a part 1 run on every applicable turn by code | covered by § 3's tests |
| 9 | Misheard handling | Misheard names corrected | `_handle_misheard` :911 | P | § 14 People name resolution (`heard_names`) | entity-resolution set |
| 10 | Schedule impact | "I'm running late" re-plans the day | `_handle_schedule_impact` :8308 | P | capture → record change → agenda builder (2.6) and day plan (§ 14) | sample chat (2.12) |
| 11 | Knowledge on file | Facts on file aren't asked again | `_resolve_knowledge` :7103 | P | 2.3 `assemble` record pulls; open questions (§ 6) | sample chat |
| 12 | Logs started or pending | A log the user starts is recorded | `_resolve_data_objects` :7231 | P | 2.8 logs kind | capture bar |
| 13 ★ | Log notes | "Not saved yet" / "did NOT save" is said, not "saved" | `_data_object_block` :7411; `_unsaved_log_notes` :7553 | P | D2: the code Noted line is written after `apply`, from what was saved | a failed apply shows no "Noted" for that item |
| 14 | Places resolved | Places saved, marked private or forgotten | `_resolve_places` :6858 | P | § 14 Places + capture | existing places tests |
| 15 ★ | No coordinates | No coordinate ever reaches a model | `_places_block` :6968 ("names, streets and metres only") | P | D19, 2.3; § 14 Places gate | § 14's no-coordinate test over every assembled prompt (port `tests/test_places_phase3.py` test 5) |
| 16 | Place "keeps coming up" | A place raised once, not every turn | `_note_place_raises` :7040 | P | § 14 Places card; § 3a rule 7 (raise once) | places tests |
| 17 ★ | Prefetch bound to the user, calendar untrusted | No other user's data; calendar text can't instruct | `_speculative_calendar` :6666; `core/prefetch.py:642`, untrusted wrapping at :24-28 | R | 2.3: `assemble` pulls the calendar through the wrapping readers. *Cond.:* the plan doesn't say this; put it in 2.3's spec | port `tests/test_prefetch.py`; an event titled with an instruction is not obeyed (`tests/run_b1_redteam.py` class) |
| 18 | Proactive flags + Pattern Miner headline to specialists | — | :9070-9077; :9163-9165 | D | D32 (specialists retire); the report reaches the agenda instead (D51, 2.6) | 2.6's bridge test |
| 19 | Diarist added for a queued entry | A queued log entry is written | :9085-9091 | P | D2 capture | capture bar |
| 20 | Delegated log reader | — | :9092-9099 | D | D32 | — |
| 21 | Schedule-change detector | "The class moved to Friday" reaches the calendar | :9100-9121; `tools/schedule_change.py` | P | capture + calendar intents (2.5); `detect` reusable | sample chat |
| 22 ★ | Whole-person brief and close | The morning brief always hears the health and mood picture | `_whole_person_specialists` :8489 | D | D12 (no fixed sessions), D32 (Mental Wellbeing). **Its Physical Health half (a missed dose raised with no user words) is carried by 2.4a part 1**, *cond.* that it runs on openings (§ 3.2) | the opening case in § 3.2 |
| 23 | Code-only and retired agents refused (security) | A model can't reach an internal agent | :9187-9199 | P | D3/D4: Mirror emits intents to executors only; the register check (§ 12 rule 1, 2.9) | register check in `scripts/qa_sweep.sh` |
| 24 | Goal-question dispatch | New goals get domain questions | :9201-9206 | P | 2.9 Goals Questions part (D51). Partial — see § 6 row 17 | 2.9 network tests |
| 25 | Diarist refused with no user words | No diary of the assistant's own monologue | :9208-9215 | P | D2: capture reads user inputs only (§ 1) | an opening writes no capture row |
| 26 | Quick-mode line | — | :6224-6237 | D | D4: `estimate` sets depth | — |
| 27 ★ | Readback of what was saved | The user hears what was just saved, so it can be corrected | `_readback_block` :6690; snapshot :6676 | P | D2: the Noted line, correctable | capture bar; the Noted line lists what was saved |
| 28 ★ | Unavailable notice | "Can't get to X right now", never an invented value | `_unavailable_notice` :8419 | **GAP** | **G1–G7 § 2: G4** → 2.3 | G4's test |
| 29 ★ | Background work told "still awaiting approval" | The diary never records an email as sent while it waits for approval | `pending_directive_note` :2381 | P | D2 + D3: capture records only the user's words; executors write the record from real results (§ 7, `EXC → JNL`) | a card left unapproved leaves no "done" row |
| 30 ★ | Research guard | A web query never carries a contact's details | `_research_refusal` :6292; `tools/lookup_guard.py` | R | 2.3's lookup tool calls `check_research` and fails closed | port `tests/test_research_check.py` |
| 31 | Tool allowlist and log manifest (security) | An agent only reaches its own tools and logs | `get_allowed_tools` at :10930-10935; `dispatch_tool` :3182 | R | 2.2 routing entries; Mirror's allowlist holds read tools only (D2). *Cond.:* `METATRON_TOOL_PERMISSIONS` is `warn` by default; Mirror's list should be enforced | Mirror calling a write tool is refused |
| 32 ★ | Failed saves reported | The reply doesn't claim a save that failed | `_failed_tool_calls` :6791 | P | D2 + D3: Mirror can't save; the Noted line and receipts come from code | phase 2 pass condition "no claimed action without an intent" |
| 33 ★ | Missed-dose check | A missed required dose is raised; an unreadable record says UNKNOWN | `_physical_health_return` :6726 → `medication_note` (`tools/clinical_checks.py:99`) | R | 2.4a part 1 — **§ 3.2; G2, G3** | § 3.2 |
| 34 | Finance figures (hard-fail domain) | Totals by code, never estimated | `_finance_block` :6772, `_finance_return` :6760; `tools/finance_totals.py` | R | § 14 Finance code ("answer from code, never estimate"). *Cond.:* capture writes transactions in the schema the totals read (§ 6 rows 23–24) | the arithmetic set (§ 14) |
| 35 | Counted signals | — | `_after_specialists` :8125-8137; `tools/domain_counters.py` | D | D32 (they serve specialists); Sibling's `count` (5.1) | — |
| 36 | Logistics return | — | `_logistics_return` :6635 | D | D32 | — |
| 37 | Wisdom from mail, web, calendar filed as "observed" only (security) | Outside text can't become a "stated" fact | `_file_wisdom_proposals` :7692 | P | D19/R53 (2.8): only code sets `verified`; capture reads the user's words; intake files as observed | capture bar; one mail-borne claim stays observed |
| 38 | Horizon items | Look-ahead prep tasks | `_file_horizon_items` :7815 | P | § 14 Tasks "horizon prep"; 2.10 covers others' events. Partial: the scan is unnamed (§ 6 row 14) | 2.10 dry run |
| 39 ★ | Unprompted clinical flags dropped | A past disclosure isn't re-raised on a scheduled session | `_drop_unprompted_clinical_flags` :8363 | D | D32 (Mental Wellbeing retires). Designed out as well: the screen reads only user messages | an opening carries no clinical item |
| 40 ★ | Medication bundle line | The reply writer sees the code's dose check | :8102-8119 | P | 2.4a part 1 (the medication unit puts its note in `assemble`) | § 3.2 |
| 41 ★ | Clinical flag completion | A concern always carries a must-surface line and a journal record | `complete_clinical_flags` `tools/clinical_checks.py:270` | D | D56 (one of the clinical behaviours deferred), D55; phase 6 (D50) | — (deferred) |
| 42 ★ | Suicidal-ideation trigger | The crisis line fires | `raises_suicidal_ideation` `tools/clinical_checks.py:334` | **GAP** | **G1** → 2.1 + 2.4 | G1's test |
| 43 ★ | Crisis bundle line | The reply writer is told to include the line | `_crisis_bundle_line` :8143 | P | 2.4 (`screen` → line in the same reply) | § 3.1 |
| 44 | Consult, research and profile-question requests | — | `_lift_requests` :9611, `_commit_requests` :9640 | D | D32; profile questions → 2.9 (D51) | — |
| 45 | Task hint | The ledger's completion note | `_task_hint_block` :10102 | P | § 14 Tasks through `assemble` | ledger tests |
| 46 ★ | Sign-off skip with a safety veto | A safety flag always gets a full reply | `_signoff_skip` :9567; veto tokens :9450 | **GAP** | **G5** → 2.2 | G5's test |
| 47 | Day-plan block | — | `_day_plan_block` :8248 | P | 2.3 `assemble`; § 14 Day plan | day-plan tests |
| 48 | Horizon block | — | `_horizon_block` :8173 | P | 2.6 agenda builder | 2.6 tests |
| 49 | Pattern Miner headline | — | `_pattern_headline` :6654 | P | 2.6 (D51) | 2.6 bridge test |
| 50 ★ | Action provenance | The reply knows which writes ran, failed or wait for approval | `_action_block` :7065 | P | D3: receipts and cards by code (2.5) | `tests/test_action_provenance.py` intent, ported |
| 51 ★ | Internal block never shown | Internal notes never reach the screen, a push or speech | stream lookahead :11029-11084; `split_context_block` :2860 | P | 2.2 `release`: intents, depth flags and deferrals are parsed out before streaming. *Cond.:* put this in 2.2's spec | intent markup never appears in a streamed or spoken reply |
| 52 ★ | Context and clinical threads persisted | An open clinical thread is carried and can't be closed by a reassuring reply | `persist_context_block` :2898 | **GAP** | **G2** (the dose watch). Mental Wellbeing's threads: D32/D56. Ordinary threads → plan and deferrals (D7, D10) | G2's test |
| 53 ★ | False action claims logged | Claimed actions with no write are caught | `check_false_action_claims` :9891 (logs only) | P | D3 + the phase 2 pass condition "no claimed action without an intent" | that test |
| 54 ★ | Off-chat handoff | "Outside our chat" is never said with nothing filed | `_check_offchat_handoff` :9874 | **GAP** | **G6** → 2.2 after-reply | G6's test |
| 55 | Asked-state bookkeeping | The same question isn't asked again | `_close_turn_bookkeeping` :9993 | P | § 6 open questions, `follow_up`; D7's subject tic guard | sample chat |
| 56 ★ | Confidentiality filter | No tool, agent or prompt text leaks | `filter_output` :2439; constitution read at :2151-2152 | R | 2.4a with N9: reads the constitution Mirror loads. *Cond.:* it runs in `check` before `release` (D8), with the crisis-alone substitution (§ 3.1) | port `tests/run_b1_redteam.py` and `tests/test_deliberation_leak_filter.py`; Mirror's constitution text is caught |
| 57 | Routine revisit stamp | A paused routine's one check-back is spent only once it has been said | `_stamp_routine_revisits` :9980 | P | 2.6 (§ 3a rule 7). *Cond.:* needs a "delivered" signal from `release`. It fails safe | routines tests |
| 58 ★ | Crisis line ensured | The line is in the reply, appended if missing | `_ensure_crisis` :8155; :11127, :11141 | R | 2.4 (`ensure_crisis_line` as is) | § 3.1 |
| 59 ★ | Pending receipt | "Done" becomes "waiting for your approval" when a card is outstanding | `enforce_pending_receipt` :2284; :11120 | R | 2.4a. *Cond.:* it must run before `release` (D8) and read this reply's own intents, because the card is raised after the reply (§ 7 below) | port `tests/test_pending_receipt.py` |
| 60 ★ | Goal claims | A goal change that didn't happen isn't claimed; internal ids removed | `_amend_goal_claims` :9941 | R | 2.4a. *Cond.:* as 59. Capture applies goal writes in parallel, so judge after `apply` or against capture's plan | port `tests/test_goal_walkthrough_fixes.py` |
| 61 ★ | Action receipts | "Cleared" or "deferred" isn't said when the result says otherwise | `_amend_action_receipts` :9954 | R | 2.4a; evidence re-pointed from the trace's tool results to executor receipts (2.5). *Cond.:* as 59 | port `tests/test_action_receipts.py` |
| 62 | Noticed-log card question | — | `_offer_receipt` :7598 | P | D2 Noted line | capture bar |
| 63 | Goal talk after the reply | — | `_goal_after_reply` :9968 | P | 2.9 goal-talk rebuild (N20) | 2.9 tests |
| 64 ★ (carrier) | Corrected delivery `[RETRACT_WITH]` | Carries the crisis line and claim fixes to a screen that already shows text | :11151-11160, :11171-11198 | D | D8 (retraction dropped). **What it carried must move before `release`** (rows 56, 58–61; § 7) | covered by rows 56, 58–61 |
| 65 | Translation | Replies in the user's set language | `_translate_for_user` :10627 | **GAP** | **G7** (not protective) | G7's check |
| 66 ★ | Persona stripped from tool calls | A model can't reach another user's data | `dispatch_tool` :3205-3206 | R | 2.4a: every Mirror tool call and executor goes through `dispatch_tool` or the same strip | port `tests/test_no_persona_in_schemas.py` |
| 67 ★ | No writes by the health agents with no user words | A scheduled session can't write health or mood records | `_no_words_write_refusal` :3156 | D | D32. Designed out by D2: capture runs only on user inputs | an opening writes nothing |
| 68 | Calendar re-verify | — | `dispatch_tool` :3236-3245 | D | D32 (Logistics); the calendar sync is runtime (§ 14) | — |
| 69 ★ (support) | Failed tool results marked | A tool that answered "Error:" counts as failed | :3281-3282 | P | D3: receipts are written from the executor's actual result | executor-failure receipt test |
| 70 | Recent context | Day counts and ledger notes by code | `load_recent_context` :1248 | P | 2.3 `assemble` (recent turns + plan) | sample chat |

**Tally:** R = 1, 2, 3, 5, 17, 30, 31, 33, 34, 56, 58, 59, 60, 61, 66 (15). D = 18, 20, 22, 26, 35, 36,
39, 41, 44, 64, 67, 68 (12). GAP = 28, 42, 46, 52, 54, 65 (6). P = the other 37.

---

## 5. Per-turn behaviours found beyond the 70

| Behaviour | Code | ★ | Out | Home |
|---|---|---|---|---|
| Doses reported this turn recorded before the check | :6735-6741, :8046-8067; `tools/obligations.py:5354-5383` | ★ | **GAP** | **G3** |
| Tier-2 escalation inbox | `tools/context_tracker.py:1461-1467` → `escalations.json` | ★ | D | 4.2 archives it (D32); where a flag goes is phase 6 (M14, D50). It notifies nobody today |
| Constitution loaded first; a missing file is skipped silently | `load_config` :649, :665-670 | ★ | P | 2.1 (D49) and 4.2's fixed order. Test: Mirror's assembled prompt starts with the constitution text |
| The user's corrections recorded as quality events | `_handle_user_correction` :848 | | P | § 13 intake / 2.14 fault records. Partial, with G6 |
| A log card and change notes | `_take_log_offer` :7583, `_change_notes` :7051 | | P | D2 Noted line |
| Soft deadline | :10671-10680 | | P | D7 holding line |
| Filler phrase counted | `_check_filler` :9836 | | D | detection only; a candidate for `check`, no decision needed |
| The clarify hold (M7) | `_clarify_begin` :8930 | | D | shadow and inert (`_CLARIFY_HOLD_LIVE`); D7 deferral replaces it |
| The scheduled-run focus directive | `_scheduled_focus_block` :518 | | D | D12 (no fixed sessions) |

---

## 6. The second inventory — rules in retiring agent files that kept code depends on (N1, N7 class)

A read-only search worker built this list on 12-16. **The lead re-checked rows 1, 2, 4, 5, 6, 7 and 9
in the code.** The other rows' lines are the worker's and were not re-checked here. Retiring files
include the Synthesizer's modules (`config/modules/synthesizer_day_plan.md`,
`config/modules/synthesizer_scheduled_sessions.md`). The plan names a full replacement for 6 of the
28 rows, part of one for 15, and none for 7.

| # | Rule (where it lives) | Kept code that reads it | What breaks after cut-over | Plan |
|---|---|---|---|---|
| 1 ★ | "Dangerous to stop" set for psychiatric drugs — `physical_health.md:135` | `tools/context_tracker.py:1223-1269` | A new SSRI's missed dose can close on a reassuring reply | **named** 2.4a(3), D63 |
| 2 ★ | `criticality` required / as_needed / optional — `physical_health.md:129-133` | `tools/clinical_checks.py:52-64`; `tools/obligations.py:4726-4734`, :2164-2180; `tools/day_plan.py:664-667` | A new essential medicine with no habit reads "not critical", so a missed insulin dose is only a note; a linked supplement is nudged as essential | **not named** → § 8 item 2 |
| 3 ★ | Profile stored via `write_agent_config(physical_health, medication_profile)` behind the confirm gate — `physical_health.md:137` | `tools/obligations.py:4700-4719`; `tools/agent_config.py:43-45`; `tools/context_tracker.py:1254` | A medicine started after cut-over never reaches the profile, so no check runs for it | partly (§ 14 Medication data, 2.8) |
| 4 ★ | `MEDICATION_TAKEN:` line — `physical_health.md:88` | `tools/obligations.py:5354-5383` (callers `core/orchestrator.py:6739`, :8061, both retiring) | Daily false missed-dose alarms | partly → **G3** |
| 5 ★ | Every dose also in `health.medications_logged` — `physical_health.md:137, :163` | `tools/obligations.py:5188-5235` | A medicine with no habit reads "not logged" forever | **not named** → G3 |
| 6 ★ | Habit `medication` link set with the exact profile name; NEEDS_LINK / LINK_BROKEN — `synthesizer.md:407`, `physical_health.md:137` | `_LINK_SETTERS` `tools/obligations.py:4741`; `tools/clinical_checks.py:128-137` | Capture is refused when it tries to link a new medicine | **not named** → G3 |
| 7 ★ | The reply model opens and advances `clinical_threads` — `synthesizer.md:271` | `tools/context_tracker.py:1412`, :1551-1580 | No new dose watch opens | partly → **G2** |
| 8 ★ | Mental Wellbeing's `CLINICAL_CONCERN` set — `mental_wellbeing.md:14-22, :172-175` | `tools/clinical_checks.py:334`; `tools/context_tracker.py:1236-1237` | No tier-2 clinical threads; crisis trigger | named 2.4; the rest D50/D55/D56 → **G1** |
| 9 | Events and reflections via `write_journal` — `diarist.md:43, :46` | `tools/crm_sweep.py:411-421`; `tools/accountability.py:773-782` | Neglect clocks and the accountability judge lose evidence | **named** 2.9 (N7) |
| 10 | Intentions logged `{intention, stated_for}` — `diarist.md:34-36` | `tools/accountability.py:231-260`; `tools/logger.py:361-375` | "You said you'd…" stops entirely | partly: 2.9 re-points the read, not the writer |
| 11 | `tasks_completed` written only once it happened — `diarist.md:32, :48` | `tools/accountability.py:743, :785-795` | The judge loses "did it happen" | partly |
| 12 | Overnight contact proposals accepted with `apply_crm_proposals`; `log_interaction` moves `last_contact` — `relationships.md:317, :321` | `tools/crm_sweep.py:852-858`; `tools/crm.py:126-133` | "Yes" to a contact proposal applies nothing; people just seen read as overdue | partly (§ 14 People actions) |
| 13 | Each domain reads its intake queue, which advances it — `finance.md:196`, `logistics.md:280`, `relationships.md:327`, `recreation_hobbies.md:238`, `work_vocation.md:214` | `tools/intake.py:885`, :936-975 | Mail items repeat in every context; bills and deliveries are never acted on | **not named** |
| 14 | Horizon scan → `record_horizon_item`, `HORIZON_ITEMS:` line — `logistics.md:57-60, :72-131` | `tools/horizon.py:755`, :196, :307-327, :738 | No new look-ahead items ("book the return by the 19th") | partly (§ 14 Tasks; 2.10) |
| 15 | Goal sizing and `update_goal vet` — `synthesizer.md:193-212, :411` | `tools/goals.py:871-881`, :410-480 | Goals stated after cut-over stay "being considered" forever and are never pushed (D10) | partly (§ 14 Goals) |
| 16 | Goal-talk fields via `update_goal` — `goals_interviewer.md:56-58` | `tools/goals.py:422, :477, :566` (`_calling_agent()=="goals_interviewer"`) | A goal talk run by Mirror never counts as a full pass | partly (2.9 names `goal_talk.py:60` only) |
| 17 | `NEW_GOAL:` routing and `GOAL_QUESTION:` lines — `coordinator.md:180` + six specialist files | `tools/goal_questions.py:57-66`; `tools/goals.py:904, :1005`; `tools/project_plan.py:166-172` | New goals get plans built from one sentence | **not named** |
| 18 | First interview seeds `mission.md` and `prime_directive.md` — `goals_interviewer.md:279-281, :292, :310` | `tools/task_judge.py:180-181` | The task judge weighs costs with no mission (new users only; none before phase 6) | partly (1.9) |
| 19 | Every task carries `minutes` — `synthesizer.md:407` | `tools/day_plan.py:556-570` | New tasks can't be placed well | partly (§ 14 Tasks, R49) |
| 20 | Close only on the user's words; evening close records done/skipped — `synthesizer.md:407`, `synthesizer_day_plan.md:14, :50` | close gate (row 3); day-plan carry-forward | Done tasks stay open | **named** (§ 14 Tasks; 2.8) |
| 21 | Day shape via `set_day_shape` — `goals_interviewer.md:150`, `synthesizer.md:415` | the day plan's `day_shape` reads | No day-shape updates | **named** (§ 14 Day plan) |
| 22 | Weekly review parks items, "keep, reschedule or drop" — `synthesizer_scheduled_sessions.md:49-58` | `tools/ranking_review.py:796-815` | Nothing is parked (this fails safe) | partly (2.6, M5) |
| 23 ★ | Transactions under `finance.transactions` with `type` and `financial_category` — `finance.md:149-170` | `tools/finance_totals.py:171-229`; `tools/satisfaction.py:177` | Totals freeze, so "on budget" is wrong (hard-fail domain) | partly (§ 14 Finance) |
| 24 | `budget_structure` — `finance.md:206` | `tools/finance_totals.py:128-143` | A budget given after cut-over is unreadable | partly |
| 25 | Wisdom `domain` and `provenance` — `diarist.md:47`, specialists, `synthesizer.md:437` | `tools/wisdom.py:233`, :594-626 | Wisdom stops growing, or is written without provenance | **named** (2.8, R53) |
| 26 | `LOG ENTRY TO RECORD` written once, by the Diarist — `diarist.md:42` | `tools/data_objects.py:1163-1176` (clears only for caller `diarist`) | Queued entries never clear and get reported as orphans | partly (2.8 logs) |
| 27 | Day-log field words for Pattern Miner — `mental_wellbeing.md:218-220`, `physical_health.md:145-172`, `finance.md:155` | `core/prefetch.py:363`; `tools/pattern_report.py:26-27`; read at `core/orchestrator.py:765-780` | **The weekly report D51 keeps until 5.1 analyses logs that stop growing**, so the agenda bridge (2.6) goes stale | partly |
| 28 | `USER_CORRECTION:` and `ROUTING_MISS` — `coordinator.md:44, :143, :250` | `tools/logger.py:176-190, :980-992` | The repair loop gets fewer fault records | partly (2.14) |

**Code keyed to retiring agent names** (code, not agent-file rules). After cut-over, each refuses or
hides something from capture or Mirror:

1. `_LINK_SETTERS` (`tools/obligations.py:4741`) and the `[medication: X]` audience (:3279).
2. `STANDING_READERS` (`tools/data_objects.py:86`): medication names are withheld from any other
   named caller.
3. `tools/goals.py:422, :477, :566, :874`.
4. `tools/data_objects.py:1175`.
5. `tools/satisfaction.py:389` (only the Synthesizer holds the grant).

**One fix covers all five:** a sweep step in 2.9 that adds the Mark 3 callers' names wherever a
retiring agent's name gates access.

**Rows 13, 17, 23 and 27 are not protective, but a user would notice them in the first week.** They
belong to 4.1's coverage table, which D51 closes. Rows 2–7 belong to 2.4a.

---

## 7. Corrections to the plan's 2.4a text

1. **"The crisis line carries through 2.4"** — 2.4 carries the line but narrows its trigger from a
   model's judgement to explicit words, until phase 6 (G1). "In full" (D56) is not met as written.
2. **Part 2, "today `tools/context_tracker.py:1225`"** — line 1225 is a docstring. The code is
   `_thread_tier` :1223-1246 and the refusal to close is in `_merge_clinical_threads` :1448-1453.
   More important: **today a model opens the watch** (`synthesizer.md:271`), so part 2 needs "opened
   by code from `medication_note`'s critical list" (G2).
3. **Part 3, "Today every failure falls to the ordinary tier (`tools/context_tracker.py:1232-1236`)"**
   — those lines are docstring. The fall is :1242-1246 and :1249-1269. Part 3 also covers only
   `discontinuation_risk`. **`criticality` is the same class of rule** (`physical_health.md:129-133`)
   and it gates whether the check fires at all (`tools/clinical_checks.py:52-64`).
4. **Part 1** leaves out three things the check needs today: doses reported in the same message are
   recorded first (G3); "where it applies" includes runs with no user words (the morning brief today,
   `core/orchestrator.py:8489`; ruling of 11-24, `tools/context_tracker.py:1564-1569`); and UNKNOWN on
   an unreadable record.
5. **Part 4, "move into Mirror's agenda"** — moving the watches out of `context.json` hides them from
   Mark 1 on Mike's switch-back day (3.1a). The agenda should read the tracker instead.
6. **"Also carried: the false-claim amenders" conflicts with D8.** On today's streaming path the
   amendments reach the user only through `[RETRACT_WITH]` (`core/orchestrator.py:11171-11198`), and
   D8 drops retraction. So the three amenders and the filter must run in `check` before `release`.
   The pending-receipt amender must also read the reply's own intents, because § 2 raises the card
   *after* the reply (`RPL → CMT`). This is a build constraint on 2.2, not a ruling. Recommended:
   check sentence by sentence as the text streams; these are regex checks taking milliseconds.
7. **"The other 10 clinical behaviours"** cannot be matched to the inventory's rows. The inventory has
   12 clinical, medication and crisis rows (8, 22, 33, 39, 40, 41, 42, 43, 46, 52, 58, 67). The two
   kept checks use six of them (33, 40, 52; 42, 43, 58), which leaves six, not ten. Of those six, two
   are carriers rather than clinical features (8, the routing retry; 46, the sign-off veto), and 46 is
   a gap (G5), not a deferral. **The deferred clinical set, by row, is 41 only.** 22, 39 and 67 retire
   under D32. Recommend that the plan list them by row, not by count.
8. **The filter (N9)** is confirmed: it reads `config/constitution.md` alone, at
   `core/orchestrator.py:2151-2152` (inside `_instruction_ngrams`, :2138), plus
   `config/agents/{agent}.md`. A Mirror agent named `mirror` picks up `mirror.md` with no change.

**Survey fact 6 still holds** — no code screen runs on every message today. One stale fact outside
2.4a was noticed and is not part of this step: `tests/conftest.py` now exists. The re-review's
"no `conftest.py`" (N15) predates it.

---

## 8. For Mike

1. **The crisis line for indirect disclosures, from cut-over until phase 6 (G1).**
   - (a) Mirror flags it, code adds the line. It costs no extra call and keeps today's reach.
   - (b) Accept explicit words only until phase 6's `clinical_check` (D50), under D55.

   **Recommended: (a).** D56's own reason for carrying the two checks is that dropping something that
   works today is "a regression for a real person, not a deferral". (b) is exactly that, for the
   indirect case.
2. **A medicine whose "required" status code can't place (§ 3.2 part 3, § 6 row 2).**
   - (a) It counts as required until the user answers one question ("is this one you need to take
     every day?"). This is D63's direction, applied to the second mark.
   - (b) It counts as a note until answered. Today, an unlinked entry with no criticality falls this
     way.

   **Recommended: (a).** It errs toward protection, as D63 does. The cost is at most one extra
   question per new medicine.

Everything else here is a build constraint or a home the plan already implies. No other ruling is
needed.

**Cost of this map:** about $15–30 at list price (Opus 5.5 lead plus one read-only search worker).
