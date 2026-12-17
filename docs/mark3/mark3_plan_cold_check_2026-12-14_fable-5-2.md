# Mark 3 plan — cold check, 2026-12-14 (Fable 5.2, high effort)

**Checked:** [mark3_plan_2026-12-14.md](mark3_plan_2026-12-14.md), against the design
([mark3_metatron_flow_chart_2026-12-13.md](mark3_metatron_flow_chart_2026-12-13.md)), the intent record
([mark3_metatron_intent_architecture_discussion_2026-12-11.md](mark3_metatron_intent_architecture_discussion_2026-12-11.md)),
the register ([mark3_intent_register_2026-12-14.md](mark3_intent_register_2026-12-14.md)) and the
code. Handoff: `archive/handoffs/2026-12-14-mark3-plan-cold-check-prompt.md`.

**Not read:** the discussion transcripts, the research summary, the constitution edits file. No
web access. Nothing was edited but this file.

**Two passes.** Part A is this session's pass: the plan against the design, the register, the
privacy ruling, the deploy rules, the infrastructure traps and the costs, with code spot-checks.
Part B is the `/adversarial-review` pass against the codebase (a separate read-only reviewer,
Fable, effort `high`), merged into the ranking and kept verbatim in the appendix.

**How to read a finding.** Each has what breaks, the evidence, and what a user or Mike would
notice. **CONFIRMED** = the evidence was read in the code or the record on 12-14. **PLAUSIBLE** =
reasoned from the plan and design, not run. Plan references are to the plan's own section and step
numbers; D*n*, M*n* and R*n* are as the plan uses them. This file ranks and reports; it reconciles
nothing.

---

## The combined ranking — 27 findings, most severe first

A*n* is in Part A, B*n* in Part B. The reviewer reached A1, A10 and A15 independently.

| Rank | Finding | Where it bites | Status |
|---|---|---|---|
| 1 | **A1** — a restore from the save point cannot be replayed as described | abandoning the redesign | CONFIRMED, both passes |
| 2 | **A2** — "delete" and "turn off" stop deleting | step 0 onward, silently | CONFIRMED |
| 3 | **B1** — after the database move, code that reads store files directly returns empty with no error | phase 1, both live users | CONFIRMED |
| 4 | **B2** — the units' protections fire from inside Mark 1's pipeline, so a Mirror turn fires none of them | phase 3 cut-over | CONFIRMED |
| 5 | **A3** — both users' real messages go to models the recorded clearances do not name | pre-0, the first step | gap CONFIRMED; Mike's ruling |
| 6 | **A5** — the check on what the specialists did runs after users have lost them | phases 3–6 | CONFIRMED |
| 7 | **A4** — switching one capture kind off leaves nothing saving it | after cut-over | PLAUSIBLE |
| 8 | **A6** — the save-point replay and batch runs do not fit the monthly billing caps | any month with a replay | CONFIRMED thresholds |
| 9 | **B3** — the switch back to Mark 1 is never exercised before it is needed | the 14 days after cut-over | PLAUSIBLE |
| 10 | **A7** — the dial, the ritual A/B and mood data are used before their owner exists | phases 2–5 | CONFIRMED |
| 11 | **A8** — alpha opens before clinical detection, security and the legal brief | phase 6 exit | CONFIRMED |
| 12 | **B4** — daily backups can be torn between the database move and the backup fix | 1.4 to 1.7 | CONFIRMED |
| 13 | **A9** — the reset drops silent-failure rules held only in `SESSION.md`; two file sets are in no tag | the reset | CONFIRMED |
| 14 | **A10** — reset workers run against a failing gate from step 5 to step 9 | the reset | CONFIRMED, both passes |
| 15 | **A11** — test mode isolates only the database | phase 2 | PLAUSIBLE |
| 16 | **B5** — the tier key makes the unattended Amber steps steered, and the hours do not survive that | § 16's 29–32 h | CONFIRMED |
| 17 | **B6** — phase 1 can exit green with the test suite broken or testing the old storage | phase 1 exit | CONFIRMED in part |
| 18 | **B7** — the replay read-out has no pass bar, so it cannot return "stop" | pre-0, phase 2's gate | CONFIRMED in the plan's text |
| 19 | **A12** — the gates end later than April; time-scaled costs are quoted short | calendar, § 16, § 4 | CONFIRMED arithmetic |
| 20 | **A13** — Mirror's models have no named routing edit | phase 2 | CONFIRMED in the plan's text |
| 21 | **A14** — the journal moves into the database it exists to rebuild | 1.5 onward | PLAUSIBLE |
| 22 | **A15** — the constitution applied at step 0 changes Mark 1 for both live users | step 0 to cut-over | CONFIRMED, both passes |
| 23 | **A16** — the capture bar cannot be established by the sample budgeted | phase 2 exit | PLAUSIBLE |
| 24 | **A17** — pre-0 measures speed and caching with caching switched off | pre-0 read-out | setting CONFIRMED |
| 25 | **A18** — the wellbeing instrument against "never a survey"; licence unchecked | phase 3, phase 5 gate | PLAUSIBLE |
| 26 | **A19** — the repair loop runs unattended with a cap read weekly | phase 2 onward | PLAUSIBLE |
| 27 | **A20** — nine smaller inconsistencies | various | each checked |

---

## Part A — findings from this session's pass

### A1. A restore from the save point cannot be replayed the way the plan describes — CONFIRMED

**What breaks.** The save point's whole job is that data written after it is put back on a revert
(12-11 § 4.10: *"every input that writes user data is kept verbatim and replayable"*). The plan's
mechanism is one line in § 4: *"journal entries after the tag, fed in order through the tag's
endpoints — not bit-exact, models vary."* Five things stop that from working, and none is a
model-variance problem:

1. **Approval cards cannot be answered in a replay.** A card's token is random per run
   (`tools/confirm.py:239`, `secrets.token_urlsafe(16)`). A journaled `/confirm` tap carries the
   original token; the replayed run issued a different one. Every write that sat behind an approval
   is lost.
2. **Everything is stamped with the day the replay runs.** There is no clock override: over 200
   wall-clock call sites in more than 50 files in `core/` and `tools/` (the two passes counted 281
   in 70 and about 220 in 55, on different patterns); the shared helper
   `tools/ambient.py:67-75` reads `datetime.now()`. "Remind me tomorrow", said on day 3, replays as
   tomorrow from the restore date. The day ledger, obligations and day plan all key on it.
3. **There is no dry mode at the tag.** Survey fact 3 says so; the only dry executors are built
   for Mark 3 in 2.11. A replay through Mark 1's tools runs against the live Google account and the
   user's phone unless the tag is patched — and then it is no longer the tag.
4. **Three channels have no endpoint to replay into.** Mail and calendar are swept, not delivered,
   so the journal's "pointer plus what changed" has nowhere to go and the tag's sweep reads Google
   as it is on restore day. `/device/whatsapp/events` takes message text and extracts on the server
   (`core/server.py:2378-2383`); the journal keeps only the fact, which that endpoint does not
   accept.
5. **Scheduler-started writes are not inputs.** The journal's channel list (§ 4, from D19) has no
   clock tick. Mark 1's fixed sessions, nudges and nightly jobs write user data; a journaled tap
   answers a nudge the replay never sent.

**And the order hides it.** W2 step 8 checks that journal entries are *written*. The first time
anything is *replayed* is step 1.8 — after the reset, the database move (1.4) and the journal's own
move into the database (1.5). The plan itself says "replayability is the whole save point" (§ 4).

**What Mike would notice.** Nothing, until the redesign is abandoned. Then the restore returns the
step-0 state, and the replay either cannot run or quietly drops approved actions and shifts dates.
What both users told Metatron since early January is not back-propagated.

### A2. "Delete" and "turn off" stop deleting — the journal and the never-deleted copies keep it — CONFIRMED

**What breaks.** Three promises the app already makes are contradicted by § 4 and 1.4:

1. **WhatsApp "delete everything."** `/whatsapp/delete-all` is *"the user's own opt-in deletion of
   everything WhatsApp left here (Mike, decision C)"* (`core/server.py:2468-2473`,
   `tools/intake_whatsapp.py:1300`). The journal keeps every extracted WhatsApp fact, and nothing in
   the plan wires delete-all to the journal's erasure tombstone.
2. **WhatsApp's 90-day expiry.** `RETENTION_DAYS = 90` is a ruled retention (`W6 / V9`,
   `tools/intake_whatsapp.py:76`). § 4 journals the fact *"without the store's 90-day expiry."* D19
   says "the extracted fact only, never the text"; it does not lift the expiry. The plan adds that.
3. **Tone profile.** *"Turning it off also deletes what it has learned"*
   (`config/consent/tone_profile_v1.md`). After 1.4 the old store files are renamed
   `_pre_db_<date>` and *"never deleted"*; the save-point tarball sits outside the rotation and is
   archived, *"never deleted"* (§ 4, § 17).

Withdrawals are also not replayable: `DELETE /consents/{scope}` (`core/server.py:1467`), Google
disconnect, the WhatsApp share list, pair/revoke and delete-all are none of "chat, voice, taps,
cards and phone signals." A restore plus replay would bring back deleted data and re-open a
permission the user withdrew. § 0 says the consent records gate their paths fail-closed for every
user.

**What a user would notice.** Nothing — which is the defect. The second user taps delete or turns
a permission off, the app confirms, and the material stays in the journal, the renamed files and
the save-point tarball.

### A3. A month of both users' real messages goes to models the recorded clearances do not name — CONFIRMED as a gap in the record; whether it is a breach is Mike's ruling

**What breaks.** Pre-0 (§ 3) runs *"last month's real messages from both users"* with the record
as context, judged by **Opus 5.5**; the Mirror draft is written from them by Opus 5.5; 2.8
pre-labels capture on real messages with **Sonnet 5.5**; 2.12 and 2.13 put scripted users, judges
and the repair loop on the same data. The second user's consent text names two processors — Google
Vertex AI and Microsoft's voice service — and Mike as reader (`config/consent/base_configuration_v1.md`).
The 11-18 amendment clears *"every developer channel — traces, quality events, the backlog sync,
Build's read doors, the capture-fidelity miss log"* (`ROADMAP.md` § Section 0). A bulk replay of
verbatim messages through Anthropic models is none of the five, and is a different size of flow.

One candidate model has no stated route: **Gemini 4 Hydrogen** appears only in
`scripts/check_model_availability.py:82-93`, not in either routing file. § 0 clears the Vertex path
under Google's default terms; the plan does not say the replay uses it.

§ 0's 07-28 position also still reads: *"all persona data is sensitive-tier … cloud-side testing
cannot use a persona as a stand-in."*

**What Mike would notice.** Nothing at run time. The plan's only privacy gate is in phase 6, for
new users; pre-0 is the first step of the whole plan and carries none. The plan does not ask Mike
the question.

### A4. After cut-over, switching one capture kind off leaves nothing saving it — PLAUSIBLE

**What breaks.** 2.8: *"a user is on one runtime at a time, so Mark 1's specialists keep saving
for users not cut over."* Phase 2's rollback: *"capture's saving reverts per kind by switch."* For
a user on Mark 3 there is nothing to revert to: the specialists are not running for that user and
Mirror has no save tools (D2). A reverted kind is acknowledged in conversation and not saved.

The same reading shows "kind by kind" never happens live. Through phase 2 capture saves only to
the test copy; the first save to a real record is 3.1, every kind at once. D32 step 2 and 12-11
§ 4.1.2 (*"takes over one kind of input at a time"*) describe a gradual hand-over; D35 replaced
the shadow weeks, not this.

**What a user would notice.** Told Metatron something, got a normal reply, and it is not there
later. The journal has it, so it is recoverable by a priced backfill — if someone notices.

### A5. The check on what the specialists did runs after the users have already lost them — CONFIRMED in the plan's order

**What breaks.** The coverage table is step 4.1, in phase 4. Cut-over is phase 3. 4.1 also counts
a job as covered when it maps to *"Sibling (phase 5) or curiosity (phase 6)"*, so *"the coverage
table has no gap"* can pass while a job has no live home. Jobs with no home between phase 3 and
phase 6, from the plan's own tables:

1. **A new goal gets no vetting conversation.** The Goals Interviewer stops serving a cut-over
   user at phase 3 and is archived at 4.2; goal and value question sets land in phase 6 (§ 11,
   § 14). R51: *"2 questions isn't nearly enough for an L goal."*
2. **Patterns stop reaching the user.** Pattern Miner, accountability and satisfaction become
   Sibling's parts at 5.1. The agenda builder's merge list (2.6) does not include their output, so
   from cut-over to phase 5 they report to nobody.
3. **Profile and health-limit questions** wait for phase 6 (§ 14 Questions row).
4. **The missed-psychiatric-dose rule has no code.** § 14 lists *"never closed on a reassuring
   reply (R73)"* as a Medication gate under "re-described, keeping their code." The word
   "psychiatric" appears in exactly one place in `core/`, `tools/` and `config/`:
   `config/agents/physical_health.md` — a specialist file that 4.2 archives. It is new work filed
   as re-description, in a hard-fail domain.

The sample chats (2.12) cover every *input kind*, not every specialist *job*, so they do not catch
these.

**What a user would notice.** In the weeks after cut-over, Metatron stops doing things it did —
no goal interview, no weekly pattern, a missed dose closed on "I'm fine" — with no fault recorded.

### A6. The save-point replay and the plan's batch runs do not fit inside the monthly billing caps — CONFIRMED thresholds, my arithmetic

**What breaks.** § 17 names one limit, the in-app $15/day stop. It does not name the monthly GCP
budget, which is the one whose trip is an outage (trap 3). Read from `docs/INFRASTRUCTURE.md`
§ Billing protection on 12-14: **soft $100 stops the VM; hard $175 disables billing.**

1. The plan prices the save-point replay at **$120–200** for two users after 60 days (§ 4). That
   single run is above the soft cap and, added to a normal month, at the hard cap.
2. Two users on Mark 1 at the plan's own median ($1.73 a user-day, § 17) is about **$104 a month**
   before any plan work. I did not read the actual bill.
3. The spend meter is one file per host (survey fact 5). Replay, the restore drill (1.8), sample
   chats and repair-loop replays run on the Mac, so the VM's meter never sees them. The only meter
   that does is the monthly budget.
4. *"Batch jobs run under their own budget"* (§ 17 Ancillary 4) has no build step.
   `core/spend_guard.py` is Red and is first touched in phase 7.
5. On the Mac the same $15/day stop makes a $120–200 replay take 8–13 days unless the stop is
   raised, which the plan does not mention.

§ 17 also calls a $15/day trip "an outage (trap 3)". It is a pause until tomorrow
(`core/spend_guard.py:475-478`); trap 3 is the billing cap. The plan guards the smaller one and is
silent on the larger.

**What Mike would notice.** The VM stopped mid-month, or billing disabled and a multi-day outage —
most likely during a restore, when the replay is the thing being run.

### A7. Three things are used before the part that owns them exists — CONFIRMED in the plan's order

1. **The dial.** Set at cut-over (3.1, 3.5); read by the agenda builder (2.6) and the opening gate
   (2.7, *"never zero unless the dial or pause"*). Its owner, store and "off means no push" gate are
   the Motivation unit, phase 5 (§ 14 partition table). Between phase 2 and phase 5 nothing owns it.
   **A user would notice:** the dial they set at cut-over changes nothing they can see.
2. **The ritual A/B (3.3).** D12 has *Sibling* comparing reply rate, share of the day done and
   mood. Sibling is phase 5. The test also runs inside the six-week wellbeing baseline that the
   push is later judged against (phase 5 gate, 5.4), and M7's cadence values are *"measured by the
   ritual A/B test"*.
3. **Mood and the wellbeing check (3.2).** They are written from phase 3 and read by Sibling, and
   have no row in the "who writes what" table (§ 14). § 12 rule 2 requires one owner per kind.
   Standing grants (2.5) and health logs have the same gap; logs fall to "generic lists" with no
   owner, though D18 names health as a universal cut that keeps its write rules.

### A8. Friends-and-family alpha opens before clinical detection, security hardening and the legal brief, and the gate that required them is deleted at the reset — CONFIRMED

**What breaks.** `ROADMAP.md` § Section 3 gates *"multi-user deployment"* on Phase 6 close,
security (Track B), the legal brief and a user research session. The second user was admitted
ahead of it by a named ruling that lists the gaps accepted *for her*. The plan puts clinical
detection, the safety slot, Track B and the lawyer in phase 7, after the alpha (§ 12), and removes
`ROADMAP.md` at the reset (§ 5 step 5), carrying only § 0. D32's reason is specific: clinical
detection *"is not needed for the existing users."* Alpha users are not the existing users. No
decision 1–46 waives the gate for them, and phase 6's pass conditions hold a consent check only.

Between phase 4 and phase 7 the only clinical cover is the code screen for an explicit disclosure
(2.4); `escalations.json` is archived at 4.2.

**What a user would notice.** An alpha user in distress who uses no trigger words gets nothing. A
server compromise exposes every alpha user (no per-user encryption — `ROADMAP.md` § 3 note).

### A9. The reset drops silent-failure rules that live only in `SESSION.md`, and leaves two sets of files in no tag — CONFIRMED

**What breaks.** § 5 steps 7–9 place every section of both CLAUDE.md files, the memory notes and
the hooks. Step 10 writes a new `SESSION.md` pointing at three files. Nothing places what the
current primer carries and no other file does:

1. The two standing rules *"each earned twice and both invisible to `qa_sweep`"* — stub every live
   meter; a live gate run dirties tracked fixture-persona files (`SESSION.md` lines 33–36). The
   plan runs dozens of unattended workers against exactly those seams.
2. The WhatsApp clean-room binding (lines 132–134).
3. *"`omitClaudeMd: true` is silently ignored below Claude Code 2.1.271"* (line 141).
4. The do-not-re-open index. For "no off-machine backup" it says *"this line is the record"*
   (line 51).

12-11 § 4.8.2: *"carry forward only what fails silently"* — these do.

Two more, same step:

5. **Survey fact 9 is incomplete.** `archive/sessions/` holds 16 gitignored `.txt` files
   (`git status --ignored`). No tag holds them, and § 5 step 5 names only `archive/transcripts/`
   as left in place.
6. **W14 points at a file step 5 removes.** The WhatsApp walkthrough is to run *"as its existing
   prompt"* in *"any week"*; the prompt is under `archive/handoffs/`.

**What Mike would notice.** A worker's test run spending on a live meter; fixture files in a
patch; a later session proposing off-machine backup again.

### A10. Reset workers run against a failing gate between steps 5 and 9 — CONFIRMED by Part B

**What breaks.** A worker may not report done while `scripts/qa_sweep.sh` fails
(`scripts/hook_subagent_gate.py`, which blocks on a failing sweep and only fails open when the
sweep cannot run). The sweep checks the generated project log (`qa_sweep.sh:82`), backlog ids
(`:124`), CLAUDE.md's path claims (`:153`) and Build registration (`:174`). Step 5, an unattended
worker, removes `archive/`, `ROADMAP.md` and Build's records, commands and agents. CLAUDE.md is
rewritten in step 7 (steered) and the sweep rebuilt in step 9. The reviewer confirmed the
mechanism: `scripts/check_claude_md_claims.py:213` fails on any path CLAUDE.md names that no
longer exists. By its reading the gate blocks each worker once and passes on the retry.

**What Mike would notice.** Reset workers reporting done against a red sweep, so the reset's own
verification says nothing usable until step 9 — or a worker editing the sweep or CLAUDE.md out of
scope to get past its gate.

### A11. Test mode isolates only the database, and real things said in test mode disappear — PLAUSIBLE

**What breaks.** 2.11 runs Mark 3 *"on a copy of that user's database."* The plan's own store
split (1.1) leaves the memory index, traces, the push outbox, sweep cursors and attachments as
files, and chat history is one database shared by all users (survey fact 1). Only chat history is
named as kept apart. The memory index is written through `core/memory.py:245`
(`index_entry`); a test exchange indexed there is recalled by Mark 1 afterwards.

The flag is per user and set by script, with no app change. While it is on, everything that user
sends goes to the copy, which is *"replaced on each refresh"* (§ 17), and § 4 marks test inputs
*"never replayed."* The pass condition is *"zero real-world actions,"* which does not test either
leak.

**What a user would notice.** Mark 1 referring to a test conversation; or something real, said
while the flag was left on, gone.

### A12. The calendar's own gates end later than April, and the costs that scale with time are quoted short — CONFIRMED arithmetic

Take T as Mike's cut-over. The plan's gates give: second user's cut-over ≥ T+14 days (3.5);
phase 4 exit ≥ T+28 (§ 9); push live ≥ T+42 for Mike and ≥ T+56 for the second user (phase 5
gate); phase 5's *"4 weeks live"* → **T+70 for Mike, T+84 for both.** With cut-over in February
that is mid-April at the very earliest (Mike alone, T = 1 February) and late May for both.

1. **"Operational April 2027"** (§ 1) holds only for Mike alone on the earliest date.
2. **Weekly sittings** are budgeted at 14 weeks (§ 16); the range is 14–20, so 5.5–8 h.
3. **The save point retires four weeks after phase 5's exit** — 125 to 170 days after an early
   January step 0. At § 4's own $1.0–1.7 a user-day, the replay it must be able to run is then
   about **$250–580**, not $120–200. See A6.

### A13. Mirror's models have no named routing edit — CONFIRMED in the plan's text

The plan's opening: *"the freeze lifts only for edits this plan names."* The freeze covers
`config/modules/routing*.yaml` (`SESSION.md`). The plan names `config/agents/mirror.md` (2.1) and
names routing once, to archive entries (4.2). § 18 says *"runtime models are routing config."*
Mirror light and heavy, capture, `follow_up` and `extract` cannot be called from a routing file
with no entry for them. Either an Amber, main-session edit is missing from phase 2, or the new
runtime bypasses routing and its metering. Neither pass checked which the code allows.

### A14. The journal moves into the database it exists to rebuild — PLAUSIBLE

1.5: *"The input journal moves into the database."* D1: *"every other store can be rebuilt from
it."* 1.7 concedes a live database file *"can be torn."* After 1.5 one damaged `record.db` takes
the record and its source together, and what protects both is a rotation of seven daily pulls.
§ 17 still describes the journal as *"appends survive a crash"*, which was true of the JSONL file.

### A15. The constitution applied at step 0 tells Mark 1 about a control it does not have — CONFIRMED

D45 applies the approved text at step 0 so that *"Mark 1's live agents keep the text they were
tuned on."* In the plan Mark 1 answers users for one to two months after step 0. The applied text
says *"The user sets how firmly, area by area, and can change that"*
(`mark3_constitution_applied_2026-12-14.md:20`). Nothing in Mark 1 holds that setting. The file
grows from 552 to 830 words, so the cache floor (trap 6) is not at risk. The replay runs the tag,
which has the old text.

The reviewer adds two points. The file is loaded into every Mark 1 agent prompt
(`core/orchestrator.py:666`), so § 1's *"users notice: nothing"* at step 0 has no check behind it.
And the second user is told that hiring Mirror is the consent only at 3.5, weeks after the
commitment principle starts shaping her replies.

**What a user would notice.** Mark 1 behaving differently from one day to the next with nothing
announced; asking Metatron how to change how hard it pushes, and getting an invented answer.

### A16. The capture bar cannot be established by the sample budgeted, and the kinds are undercounted — PLAUSIBLE

1. W7 is 15 minutes a kind; the bar is *"95% agreement on Mike's blind sample"* (phase 2). A
   15-minute sample is a few dozen items at most. Nineteen right out of twenty is consistent with a
   true rate well under 90%.
2. W7 counts *"≈7 kinds"*, the seven units. Capture's kinds also include logs (sleep, meals,
   mood — most of what a user says), standing instructions (M2), worldview, preferences and life
   story (D22), and not-in-conversation marks (M13). Either they are labelled, which adds hours, or
   they cut over with no bar — and *"an unpassed kind blocks cut-over"*.

### A17. Pre-0 measures speed and caching on a machine with caching switched off — CONFIRMED setting, PLAUSIBLE effect

The harness runs on the Mac (§ 3). `SESSION.md` records `VERTEX_CACHE_DISABLED` on, on the Mac,
since 09-05 (`core/orchestrator.py:4230` reads it). Design § 8 prices `reply` as *"≈15k tokens,
mostly cached."* The read-out's time to first words, and call 4 (explicit or implicit caching),
are taken from the Mac's network with the switch on. Phase 2's bars — *"cost per message within
±30% of the replay"*, *"no more wrong statements than pre-0"* — are then set against a run whose
context was a stand-in with no plan, agenda or unit cards.

### A18. The wellbeing instrument: five questions against "never a survey", an unchecked licence, and a baseline of two or three points — PLAUSIBLE

1. 3.2 uses WHO-5, a five-item questionnaire, *"fortnightly to monthly."* R80 (kept): feedback is
   *"woven naturally (never a survey)."* The plan applies "never a survey" to the daily mood item
   only. Phase 3 tells the user to expect *"a short wellbeing question"*.
2. *"If its non-commercial licence holds for personal use"* has no owner, no step and no fallback,
   and web access is denied. The phase 5 clock starts when the check starts.
3. Six weeks at that cadence is two or three readings a user. 5.4 judges the push *"against the
   user's own baseline."*

### A19. The repair loop runs unattended with a cap that is read once a week — PLAUSIBLE

From 2.13 a fault starts a replay, a fix, a QA pass and a second-agent review. § 17 (Unseen 1):
its spend is *"summed weekly from the token ledger (W13)."* D28's monthly cap is Builder's; the
plan extends it to repair in a sentence and builds nothing that enforces it. The plan does not say
what starts the loop, on which machine, or on what schedule, and the loop's trigger is not in
§ 17's table of things that persist. Its replays spend on the Mac's meter (A6).

### A20. Smaller inconsistencies, each checked

1. **The tier key contradicts the tables.** The key says Amber is *"built in the main session"*;
   step 0, 1.2, 1.6, 2.2–2.5 and 2.11 are Amber *and* unattended. `CLAUDE.md` restricts only agent
   files and routing; the key overstates, and a worker reading it literally stops. The cost to
   the hours is B5.
2. **§ 2.3's Red batching list** names `persona.py` in phase 1 and `scheduler.py` in phases 2 and
   5. The plan also edits `scheduler.py` in phase 1 (1.2, line 969) and phase 4 (4.2, `build_tick`).
3. **§ 5 step 1** commits the Inquiry rewrite and patches *"so the tag holds them."* The save-point
   tag is already cut. Only `mark1-records-<date>` holds them. The working tree also has
   uncommitted edits to `.gitignore` and
   `archive/handoffs/2026-12-14-mark3-literature-research-prompt.md` that no step names.
4. **§ 5 step 5** removes `docs/WORKFLOW.md` and `docs/CONVENTIONS.md` *"once their sections are
   re-homed in step 7"* — two steps later.
5. **2.13 before 2.14.** The repair loop starts before the replay re-run that is its regression
   baseline; D39 requires *"the fault reproduced by replay."*
6. **W2 step 8** checks a message, a tap, a calendar sweep and a location change. Voice,
   attachments, cards and mail are not checked. WhatsApp cannot be: the channel is off for every
   user (`SESSION.md`).
7. **The shared chat-history database** (`data/conversations/metatron.db`, survey fact 1) is not
   placed by 1.1's store split. D18: one database per user is *"the master for everything."*
8. **The register check** (2.9: *"no outside code names a unit"*) joins `qa_sweep.sh` in phase 2,
   while Mark 1's code — which names the same modules the units keep — stays live until phase 4.
   The path is `scripts/qa_sweep.sh`; the plan writes `qa_sweep.sh`.
9. **D25's post-build chat** has no place in § 1's sequence. It is where the backlog snapshot, the
   lapsed rulings and background location are all sent.

---

## Part B — findings the `/adversarial-review` pass added

The reviewer returned ten findings. Three match Part A (its 1 = A1, its 5 = A15, its 10 = A10)
and are merged there. The seven below are new. Its report is in the appendix, verbatim. I
re-checked the citations marked ✔ in the code on 12-14; the rest are the reviewer's.

### B1. After the database move, code that reads store files directly returns empty, with no error — CONFIRMED ✔

**What breaks.** Survey fact 2 counts three *writers* that bypass a store's owner, and 1.2 routes
only those. Direct *readers* were never listed. Two read `schedules.yaml` themselves behind an
`exists()` guard: `core/orchestrator.py:383-389` and `tools/ranking_review.py:563-566`. After 1.4
renames the files `_pre_db_<date>`, the guard is false and each returns empty. Phase 1's pass
conditions cannot see it: the round-trip check compares stores, and *"no new fault class in the
Book"* needs a fault. How many more such readers exist is not known — the plan has no step that
finds them.

**What a user would notice.** Something that depended on a moved store quietly stops. The
reviewer's example: a weekly review the user asked for in chat is no longer recognised.

### B2. The units' protections fire from inside Mark 1's pipeline, so a turn through the new runtime fires none of them — CONFIRMED ✔

**What breaks.** § 14 and 2.9 treat the seven units as self-contained code that is *"re-described,
not rebuilt."* Their per-turn behaviour is called from the pipeline being retired:
`medication_note` runs on a Physical Health return (`core/orchestrator.py:6733-6749`, and again at
`:8102-8116`); `_resolve_places` keys on the Coordinator's output (`:6858`, called at `:10427` and
`:10800`); the receipt, goal-claim and data-object checks sit in the two pipeline twins. A turn
through `core/mirror_runtime.py` runs none of them unless 2.2–2.3 re-implement each, which no step
names or prices. Phase 2 has no pass condition for the missed-critical-medication check. This is
the code half of A5 item 4.

**What a user would notice.** A cut-over user loses code protections with nothing reporting it —
or phase 2 is larger than budgeted by an extraction from an 11,000-line file.

### B3. The switch back to Mark 1 is never exercised before it is the only protection — PLAUSIBLE

**What breaks.** § 8's rollback: *"`runtime.json` → mark1; the data is shared, so Mark 1 resumes
on current state."* Test mode runs on a copy with dry executors, so the first time Mark 3 writes
the shared record is the live cut-over, and the first time Mark 1 reads Mark-3-era state is a real
switch-back. Mark 1's own state — the context tracker its Synthesizer maintains
(`tools/context_tracker.py`), open and clinical threads, session history — is frozen at the
cut-over date, and Mark 3's new kinds are unreadable to it.

**What a user would notice.** After a switch-back, Metatron re-raises threads that were settled
and has no memory of what was told to Mirror.

### B4. Daily backups can be unrestorable between the database move and the backup fix — CONFIRMED ✔

**What breaks.** 1.7 (snapshot each `record.db` before `tar`) comes after 1.4, the window that
makes `record.db` the master. In between, the daily pull runs `tar` over the live tree with the
services up. Its only integrity checks are a file count and `tar -tzf`
(`scripts/metatron-backup.sh:113-115`), which a torn SQLite file passes.

**What Mike would notice.** Nothing until a restore: the seven-pull rotation can fill with copies
of both users' whole record that do not open.

### B5. The tier key turns the unattended Amber steps into steered ones, and the hours do not survive that — CONFIRMED ✔

**What breaks.** The key defines Amber as *"built in the main session"* and § 2 item 1 lists
*"Red and Amber files"* as steered work. The journal (§ 4), the Book (1.6), the turn (2.2),
`assemble` (2.3), the crisis screen (2.4) and test mode (2.11) are all Amber and all assigned to
unattended workers. § 16's 29–32 h is computed on the unattended reading, and is already at the
edge of D45's 20–35 h.

**What Mike would notice.** Either his hours rise well past the target, or the plan's working
method is broken at its first step.

### B6. Phase 1 can exit green with the test suite broken, or still testing the storage production no longer uses — CONFIRMED in part ✔

**What breaks.** 1.2 changes the storage under every store module. The reviewer counts 117 files
under `tests/` that seed or inspect stores by writing JSON or YAML directly (count not re-checked).
Phase 1's gate is `scripts/qa_sweep.sh`, which runs no test (✔ — no `pytest` or `unittest` in
it). § 14 names *"existing ledger tests"* and *"existing day-plan tests"* as the units' proof. The
rewrite is in no estimate.

**What Mike would notice.** Nothing at the gate. Later, tests that pass while proving nothing
about the database.

### B7. The replay read-out has no pass bar, so it cannot return "stop" — CONFIRMED in the plan's text

**What breaks.** § 3: the light model is *"whichever passes"*, time to first words has *"no
target"*, and *"whether to stop"* has no threshold. The baseline comes from a draft Mirror file
and a stand-in `assemble`, scored by a judge calibrated on 20 items. Phase 2's gate — *"no more
wrong statements than pre-0"* — inherits whatever that run produced. A17 is the measurement half
of the same weakness.

**What Mike would notice.** The cheapest point to change or stop the design produces a read-out
that licenses any outcome.

---

## Appendix — the reviewer's report, verbatim

*Plan reviewed: `docs/mark3/mark3_plan_2026-12-14.md`. Reviewer: `adversarial-reviewer`, Fable,
effort `high`, 2026-12-14.*
*Its numbers are its own combined rank across the two blocks. Nothing below is edited.*

## STRUCTURAL

1. [§ 4 save-point doc "how replay works"; § 6 step 1.8; § 17] [core/server.py](/Users/md-homefolder/Desktop/multi-model-mcp/core/server.py):confirm_action · [tools/confirm.py](/Users/md-homefolder/Desktop/multi-model-mcp/tools/confirm.py):request · [deploy.sh](/Users/md-homefolder/Desktop/multi-model-mcp/deploy.sh)
Wrong: The save point's revert path — journal entries "fed in order through the tag's endpoints" — is stated in one clause, and nothing step 0 builds before the tag makes the tagged Mark 1 code replayable.
Fails: The tagged code reads the wall clock directly (about 220 `datetime.now()`/`date.today()` calls across 55 `core/` and `tools/` files, no override), runs its executors and pushes against the live accounts, and approves actions by a server-minted token, so a replay files months of history under the replay date, 404s every journalled approval tap, and never reproduces scheduler-fired sessions and nightly sweeps, which are not journal inputs.
Costs: The only route for abandoning the redesign is first exercised at 1.8, after the tag is cut and the journal format is fixed, so a failure there leaves every post-tag day of both users' data with no way back into Mark 1 — high.

2. [§ 7 steps 2.2, 2.3, 2.9 and pass conditions; § 14; § 9 step 4.2] [core/orchestrator.py](/Users/md-homefolder/Desktop/multi-model-mcp/core/orchestrator.py):_run_single_agent, _resolve_places, run_pipeline_session_stream · [tools/clinical_checks.py](/Users/md-homefolder/Desktop/multi-model-mcp/tools/clinical_checks.py):medication_note
Wrong: § 14 and 2.9 treat the seven units as self-contained code that is "re-described, not rebuilt", but their per-turn behaviour is triggered from inside Mark 1's agent pipeline, not from the unit modules.
Fails: `medication_note` runs on a Physical Health return inside `_run_single_agent`, `_resolve_places` keys on the Coordinator's output, and the receipt, goal-claim and data-object checks sit in the two pipeline twins (158 lines referencing `tools.*` in `core/orchestrator.py`), so a turn through `core/mirror_runtime.py` fires none of them unless 2.2–2.3 re-implement them, which no step names or prices.
Costs: Either phase 2's scope and budget are understated by an extraction from an 11,000-line file, or a cut-over user silently loses code protections including the missed-critical-medication check, for which phase 2 has no pass condition — high.

3. [§ 6 steps 1.4, 1.7 and pass conditions] [scripts/metatron-backup.sh](/Users/md-homefolder/Desktop/multi-model-mcp/scripts/metatron-backup.sh)
Wrong: The fix for torn database backups (1.7) is sequenced after the move window (1.4) that makes `record.db` the master.
Fails: Between the two, the daily pull keeps running `tar` over the live tree with the services up, and its only integrity check is `tar -tzf` plus a file count, which a torn SQLite file passes.
Costs: For that interval the 7-pull rotation can fill with unrestorable copies of both users' whole record, found only when a restore is attempted — medium.

5. [§ 1 step 0 "users notice: nothing"; § 4 W2 step 6; § 8 step 3.5] [core/orchestrator.py](/Users/md-homefolder/Desktop/multi-model-mcp/core/orchestrator.py):666 (constitution load) · [docs/mark3/mark3_constitution_edits_2026-12-14.md](/Users/md-homefolder/Desktop/multi-model-mcp/docs/mark3/mark3_constitution_edits_2026-12-14.md)
Wrong: W2 step 6 deploys the Mark 3 constitution at step 0, yet Mark 1's agents keep serving both users until phases 3–4, against D45's stated reason that Mark 1's live agents keep the text they were tuned on.
Fails: `config/constitution.md` is loaded into every Mark 1 agent prompt, so from that deploy the Synthesizer and specialists run on E1's commitment principle and E2/E7's "runs the day… may gather more and do more" with no dial and no check behind "users notice: nothing", while the second user is told that hiring Mirror is the consent only at 3.5.
Costs: Both live users get weeks of unverified behaviour change in Mark 1, and one is held to a commitment principle before she has been told of it — medium.

6. [§ 7 step 2.11 and pass conditions; § 8 rollback] [core/orchestrator.py](/Users/md-homefolder/Desktop/multi-model-mcp/core/orchestrator.py):persist_context_block · [tools/context_tracker.py](/Users/md-homefolder/Desktop/multi-model-mcp/tools/context_tracker.py)
Wrong: The cut-over's safety net — "`runtime.json` → mark1; the data is shared, so Mark 1 resumes on current state" — is asserted and never exercised before it is needed.
Fails: Test mode runs on a copy with dry executors, so the first time Mark 3 writes the shared record is the live cut-over and the first time Mark 1 reads Mark-3-era state is a real switch-back, with Mark 1's own state (the context tracker its Synthesizer maintains, open and clinical threads, session history) frozen at the cut-over date and Mark 3's new kinds unreadable to it.
Costs: A switch-back inside the 14-day window can land a user on a Mark 1 that re-raises stale threads and ignores what was told to Mirror, at the moment the fallback is the only protection from a faulty runtime — medium.

8. [key "Tiers"; § 2 item 1; § 4 "Build first (U…)"; § 6 step 1.6; § 7 steps 2.2, 2.3, 2.4, 2.11; § 16] [.claude/settings.json](/Users/md-homefolder/Desktop/multi-model-mcp/.claude/settings.json)
Wrong: The plan defines Amber files as built in the main session and lists "Red and Amber files" as steered work, then assigns the journal, the Book, the turn, `assemble`, the crisis screen and test mode — all tagged A — to unattended workers.
Fails: The two rules cannot both hold, so each of those steps either breaks the plan's working method or becomes a steered session.
Costs: The 29–32 h figure in § 16, already at the edge of the 20–35 h target, is computed on the unattended reading and does not survive the other — medium.

10. [§ 5 steps 4–5, 7, 9 and pass conditions] [scripts/check_claude_md_claims.py](/Users/md-homefolder/Desktop/multi-model-mcp/scripts/check_claude_md_claims.py):213 · [scripts/qa_sweep.sh](/Users/md-homefolder/Desktop/multi-model-mcp/scripts/qa_sweep.sh) (check 8) · [scripts/hook_subagent_gate.py](/Users/md-homefolder/Desktop/multi-model-mcp/scripts/hook_subagent_gate.py):main
Wrong: Step 5 removes `archive/` and `ROADMAP.md` before step 7 rewrites the CLAUDE.md that names them and step 9 rebuilds the sweep and hooks that read them.
Fails: `qa_sweep.sh` fails on any path CLAUDE.md names that no longer exists, and that sweep is the gate every worker must pass to report done, so the unattended steps from 5 to 9 run with the gate red.
Costs: Those workers finish against a failing gate that blocks each once and then passes on the retry, so the reset's own verification reports nothing usable until its last step — medium.

## LOCAL

4. [survey fact 2; § 6 steps 1.2, 1.4 and pass conditions] [core/orchestrator.py](/Users/md-homefolder/Desktop/multi-model-mcp/core/orchestrator.py):384 · [tools/ranking_review.py](/Users/md-homefolder/Desktop/multi-model-mcp/tools/ranking_review.py):563 · [core/scheduler.py](/Users/md-homefolder/Desktop/multi-model-mcp/core/scheduler.py):969
Wrong: The survey counts three writers that bypass a store's owner and 1.2 routes only those, but code that reads store files directly was not enumerated.
Fails: `core/orchestrator.py:384` and `tools/ranking_review.py:563` open `schedules.yaml` themselves behind an `exists()` guard, so once 1.4 renames the files `_pre_db_<date>` such readers return empty without an error, and neither the round-trip check nor "no new fault class in the Book" can see a silent empty read.
Costs: Behaviour that depends on a moved store disappears for both live users with nothing reporting it — a user-requested weekly review stops being recognised, for one — and is found only by a user noticing — high.

7. [§ 6 step 1.2 and pass conditions; § 14 "existing ledger tests", "existing day-plan tests"] [tests/](/Users/md-homefolder/Desktop/multi-model-mcp/tests) · [scripts/qa_sweep.sh](/Users/md-homefolder/Desktop/multi-model-mcp/scripts/qa_sweep.sh)
Wrong: 1.2 changes the storage under every store module without accounting for the existing test suite, which § 14 relies on as the units' tests.
Fails: 117 files under `tests/` seed or inspect stores by writing JSON or YAML files directly, and phase 1's gate is `qa_sweep.sh`, which compiles and lints but runs no test.
Costs: Phase 1 can exit green with the suite either broken or still exercising a file backend production no longer uses, and the rewrite is in no estimate — medium.

9. [§ 3 read-out and decisions; § 7 pass conditions; § 19 call 2]
Wrong: The replay read-out has no pass bar — the light model is "whichever passes", time to first words has "no target", "whether to stop" has no threshold — while its baseline comes from a draft Mirror file and a stand-in `assemble`.
Fails: Phase 2's gate, "no more wrong statements than pre-0", inherits whatever number that stand-in run produced, scored by a judge calibrated on 20 items.
Costs: The test meant to be the cheapest point to change or stop the design cannot return "stop", and a poor baseline licenses an equally poor runtime to cut over — medium.
