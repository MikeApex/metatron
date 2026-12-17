# Mark 3 plan — re-review after the reconcile, 2026-12-14 (Fable 5.2, high effort)

**Checked:** the revised [plan](mark3_plan_2026-12-14.md) (commit `cfce923`), against the
[reconcile record](mark3_plan_reconcile_2026-12-14.md), decisions 47–54
([design](mark3_metatron_flow_chart_2026-12-13.md) § 10), my own
[cold check](mark3_plan_cold_check_2026-12-14_fable-5-2.md) and the code. Handoff:
`archive/handoffs/2026-12-14-mark3-plan-rereview-prompt.md`. Same session as the cold check.

**Two passes, as before.** Mine judged each of the 27 dispositions and read the revisions for new
defects. `/adversarial-review` ran a fresh read-only reviewer (Fable, `high`) scoped to the
sections the reconcile changed; its report is in the appendix, verbatim.

**Ground rules kept.** Decisions 47–54 are Mike's rulings: this file reports what each causes and
argues for no other option. It says what breaks, not how to fix it. **CONFIRMED** = read in the
code or the record on 12-14. **PLAUSIBLE** = reasoned, not run. Nothing was edited but this file.

**The six parts judged not to stand (record § 2c).** I checked each against its evidence and
accept five outright: A3's core claim (the 11-05 review's item 11 named the read doors serving a
second user's data to a Claude Code session, and the 11-18 amendment settles that item — review
`:103-104`); A4's "kind by kind"; A17's caching-cost half (cached tokens are read from each
response, `core/orchestrator.py:5136`); B5's hours; A18's baseline, in part. **The sixth I accept
as stated and dispute in its conclusion:** the missed-dose rule does have code
(`tools/context_tracker.py:1222-1246`), so "has no code" was wrong — but the code only reads a
mark that nothing except a retiring agent file ever sets. That is finding N1.

**Budget, corrected:** the prompt estimated $25–60. Not metered inside the session; my estimate is
$35–60, the reviewer included.

**Counts.** Of the 27 originals: 12 resolved, 3 resolved by a fix that breaks something, 12
partly resolved, none unresolved. 25 new findings, 6 of them the reviewer's alone.

---

## 1. The combined ranking

25 new findings: N1–N19 are mine, N20–N25 are the reviewer's. The reviewer also reached N3, N4,
N13 and N14 independently, and its mechanism for B1's remainder is N23. The 27 originals are in § 2.

**Mike's waiver (this chat, 12-14, not yet recorded as a decision):** safety and consent checks are
put off, for the two existing users, until a viable Mark 3 is built. The last column shows what
that sets aside. It clears 6 of the 25, the top one included.

| Rank | Finding — what a user or Mike would notice | Where it bites | Status | Under the waiver |
|---|---|---|---|---|
| 1 | **N1** — a medication added after cut-over never gets its "dangerous to stop" mark | phase 3 onward | CONFIRMED | set aside |
| 2 | **N20** — a goal talk is answered by a Mark 1 agent, and breaks when that agent is archived | cut-over; phase 4 | CONFIRMED | stays |
| 3 | **N4** — material deleted after step 0 comes back on a revert | a revert | CONFIRMED, both passes | set aside |
| 4 | **N3** — the revert's source holds only the user's half of each conversation | a revert | CONFIRMED, both passes | stays |
| 5 | **N21** — the revert cannot be run on the VM with what exists | a revert | CONFIRMED | stays |
| 6 | **N2** — phase 2's gate requires protections the same step retires | phase 2 exit | CONFIRMED | set aside; the gate shrinks to 21 |
| 7 | **N23** — a direct file read the inventory missed has nothing that can detect it | phase 1, both live users | CONFIRMED | stays |
| 8 | **N13** — the repair loop's spend cap cannot be computed, and has no figure | phase 2 onward | CONFIRMED, both passes | stays |
| 9 | **N14** — the reset cannot be green after every step in the order given | the reset | CONFIRMED, both passes | stays |
| 10 | **N5** — the new consent texts name two kept copies; six more exist | step 0 onward | CONFIRMED | set aside |
| 11 | **N22** — the replay re-run answers old messages against today's date and today's record | phase 2 exit; every repair | CONFIRMED | stays |
| 12 | **N7** — two kept background jobs read a diary nothing writes | phase 3 onward | reads CONFIRMED | stays |
| 13 | **N10** — the switch-back drill cannot produce what it is meant to test | before cut-over | PLAUSIBLE | stays, less its open-thread part |
| 14 | **N24** — a real tap, location change or mail while test mode is on is treated as a test | phase 2 | PLAUSIBLE | stays |
| 15 | **N25** — the alpha opens on a budget written for two users | phase 6 exit | CONFIRMED figures | stays |
| 16 | **N11** — the ruled capture bar blocks cut-over unless every kind is near 99% | phase 2 exit | CONFIRMED arithmetic | stays |
| 17 | **N12** — the ruled replay bar: an undefined zone, and a verdict that is noise near the thresholds | pre-0 | PLAUSIBLE | stays |
| 18 | **N6** — step 0's deletion matching depends on links built in 1.5 | step 0 to 1.5 | CONFIRMED order | set aside |
| 19 | **N8** — Mirror is told about the dial six to eight weeks before it exists | phase 3 to 5 | CONFIRMED in text | stays |
| 20 | **N9** — the confidentiality filter does not know Mirror's constitution | phase 2 to 4 | mechanism CONFIRMED | stays |
| 21 | **N15** — "the test suite passes" has no suite | phase 1 exit | CONFIRMED | stays |
| 22 | **N16** — latency measured from the VM puts the replay on the live users' daily stop | pre-0 | PLAUSIBLE | stays |
| 23 | **N17** — the wellbeing clock can run six weeks with nothing scored | phase 3 to 5 | PLAUSIBLE | set aside only if Mike counts the baseline as a safety check |
| 24 | **N18** — phase 6 depends on two costs the plan does not name | phase 6 | CONFIRMED in text | stays |
| 25 | **N19** — stale leftovers | various | CONFIRMED | stays |

---

## 2. The 27 findings — did the disposition resolve each?

**R** resolved · **RB** resolved, but the fix breaks something · **P** partly resolved · **N** not
resolved. Totals: **12 R, 3 RB, 12 P, 0 N.**

| # | Finding, as a user or Mike would notice it | Status | What remains, or what the fix causes | Evidence |
|---|---|---|---|---|
| A1 | A revert could not bring back what users said afterwards | **P** | D47 replaces the replay with a Claude Code re-entry, which removes the five mechanical blockers. Two things remain: the source holds only the user's side (N3), and the restore itself brings back what was deleted (N4) | plan § 4 save-point doc; 1.8 |
| A2 | "Delete" and "turn off" leave copies behind | **P** | D48 changes the promise and the plan tombstones journal entries and keeps the 90-day expiry. The new promise is not kept for material already in the copy (N4); the copies it names are two of at least eight (N5); the matching it needs is built a phase later (N6) | § 4; `scripts/backup.sh:76-84` |
| A3 | Real messages go to models the clearances don't name | **R** | The clearance line is in § 3 and Hydrogen runs through Vertex. Rejection accepted | § 3; review `:103-104`; ROADMAP § 0, 11-18 |
| A4 | Switching one capture kind off leaves it unsaved | **R** | The per-kind switch is test-mode only. After cut-over a faulty kind keeps saving until repaired or the user switches back | phase 2 rollback |
| A5 | Users lose things Mark 1 does, and the check runs too late | **P** | D51 moves three jobs earlier, but the goal talks it relies on are the Goals Interviewer itself (N20). "Built before Mike's cut-over" is stated in 4.1 only — phase 2 has no step and no pass condition for the coverage table. Rules held in specialist files that kept code depends on are in neither inventory (N1, N7) | 4.1; phase 2 pass conditions |
| A6 | A month with batch runs could trip the billing caps | **P** | § 17 now names both limits. The headroom rule is prose: nothing checks a run's Vertex cost against the month, and the repair loop's replays start from a fault record with only a token check (N13). The $100 question is open by design | § 17 Ancillary 4; 2.14 |
| A7 | The dial, the A/B and mood data used before their owner exists | **RB** | Owners and order are fixed. Moving the dial to phase 5 leaves Mirror running, from its first answer, on a constitution that says the user sets firmness by area (N8) | 3.1; 5.2; `mark3_constitution_applied_2026-12-14.md:20` |
| A8 | Alpha would open without clinical detection, security or legal | **R** | By D50. What it causes: the psychologist's fee and the clinical check's daily cost land on phase 6 with no figure (N18) | § 11 items 3, 5; § 17 |
| A9 | The reset would drop rules held only in `SESSION.md` | **R** | Placed in § 5 step 7; the two gitignored sets left in place; W14's prompt copied | § 5 steps 3, 5, 7 |
| A10 | Reset workers would finish against a red gate | **P** | Step 1 updates the paths before anything moves. The same check fails on a path named before it exists as on one named after it is gone (N14) | § 5 step 1; `scripts/check_claude_md_claims.py:213` |
| A11 | Test mode could leak into Mark 1, or swallow something real | **P** | The redirects and the auto-off are in. Something real said in test mode is now kept in the journal, flagged, and still reaches no live record; real taps, location changes and mail in that window are treated as tests too (N24) | 2.11 |
| A12 | The calendar ends later than April | **R** | § 1 and § 16 corrected; D54 accepts the hours. § 16's sum checks (37.05–41.55) | § 1; § 16 |
| A13 | Mirror's models have no routing entries | **R** | Named in 2.2 as a main-session Amber edit, with spend-guard prices | 2.2; `core/router.py:76-128` |
| A14 | One damaged database takes the record and its source | **R** | The journal stays outside `record.db` | 1.5; § 17 table |
| A15 | The new constitution would change Mark 1 unannounced | **RB** | By D49, Mark 1 keeps its text. Two constitutions now exist, and the confidentiality filter fingerprints only Mark 1's (N9) | 2.1; 4.2; `core/orchestrator.py:2146-2156` |
| A16 | The capture bar can pass a kind that is wrong 1 time in 8 | **R** | By D54. What the ruled bar causes is in N11 | phase 2 pass conditions; W7 |
| A17 | Pre-0 measures latency with caching off | **RB** | Latency is now measured from the VM, which puts a batch run on the $15/day stop both live users share (N16). Rejection of the cost half accepted | § 3; § 17 Ancillary 4 |
| A18 | The wellbeing check reads as a survey; licence unchecked | **P** | By D53 the items are woven. The licence is open, so the check starts with no score while the six-week clock runs (N17) | 3.2; § 19 |
| A19 | The repair loop could spend unwatched for a week | **P** | A code check before each attempt is in. The cap it checks has no figure, and the ledger it reads has no date and no label (N13) | 2.14; `.claude/token_ledger.jsonl` |
| A20 | Nine smaller inconsistencies | **R** | All nine corrected. Stale leftovers are in N19 | key; § 1; § 2; § 5; W2; 1.1; 2.9; 2.13–2.14 |
| B1 | Behaviour that reads store files directly stops, silently | **P** | Every inventoried bypass is routed first and a sweep check added. The check is static, the inventory came from one search worker with five rows re-checked, and nothing at run time reports an empty read it missed (N23) | 1.2; record § 3 |
| B2 | A new-runtime turn fires none of today's protections | **P** | 2.4a maps all 70 and gates cut-over on the 33. The gate contradicts the same step (N2), and the inventory covers code, not the rules in agent files that code reads (N1) | 2.4a; phase 2 pass conditions |
| B3 | A switch back to Mark 1 is never rehearsed | **P** | 2.15 adds a drill. It cannot produce the staleness the finding was about, and needs a Mark 1 sandbox that does not exist (N10) | 2.15; survey fact 3 |
| B4 | Backups could not open after the database move | **R** | 1.7 comes first, with an integrity check | 1.4; 1.7 |
| B5 | The tier key turns unattended steps into Mike's hours | **R** | Key corrected. Rejection accepted | key; § 2 |
| B6 | Phase 1 could pass with the suite broken | **P** | The suite is in the gate and the rewrite is priced. "The test suite" has no defined runner or green baseline (N15) | phase 1 pass conditions |
| B7 | The replay read-out cannot say "stop" | **R** | By D52. What the ruled bar causes is in N12 | § 3; W1 |

---

## 3. New findings — from the revisions and the rulings

### N1. A medication added after cut-over never gets its "dangerous to stop" mark, so a missed dose can be closed on a reassuring reply — CONFIRMED

**What breaks.** 2.4a carries two readers: the missed-dose check, and the watch thread a model
cannot close. Both act on one field, `discontinuation_risk`, in the stored medication profile
(`tools/context_tracker.py:1249-1267`). Nothing in `core/` or `tools/` sets that field. The only
thing that does is one instruction in the Physical Health agent's file — *"record
`discontinuation_risk: true` on medications whose abrupt stop is itself a clinical risk —
psychiatric medications…"* (`config/agents/physical_health.md:135`). That agent stops answering a
user at cut-over and its file is archived at 4.2. When the field is absent the code falls back to
the ordinary tier (`context_tracker.py:1232-1236`, *"absent field"*), which a reassuring reply can
close. The plan names no home for the classification: the Medication unit's playbook is "—", and
its Questions row covers *"profile and health limits"*.

**Why the inventories missed it.** B2's lists per-turn code; B1's lists file paths. A rule that
lives in a specialist's instructions and feeds code that is kept is in neither. This is the one I
found by following a citation; the plan has no step that looks for the others.

**What a user would notice.** Nothing. A psychiatric medication started after cut-over is tracked
like a vitamin: a missed dose is raised once and dropped on "I'm fine" — R73's failure, in a
hard-fail domain, with every carried test passing.

### N2. Phase 2's gate requires all 33 protections to have a live home, and the same step retires some of them — CONFIRMED in the plan's text

**What breaks.** Pass condition: *"each of the 33 user-protecting behaviours has a live home and
passes its test (2.4a)."* 2.4a itself: *"Mental Wellbeing's background clinical flag retires at
cut-over (D32)."* Of the 33, the record marks 12 as clinical, medication or crisis, all bound to
Mark 1's agents (record § 4: e.g. #22, #39, #41, #42, #52, #67). Several cannot have a live home
once Mental Wellbeing stops. So the gate either blocks cut-over for good or is passed by counting
"retired by a cited decision" as a home — and the plan does not say how many of the 33 retire.

Two things follow that no pass condition covers:
1. **The crisis line's trigger changes kind.** Today it fires on a model's reading of the
   conversation (`tools/clinical_checks.py:334-340`, Mental Wellbeing's flags). From cut-over to
   phase 6 it fires on 2.4's code screen for an explicit disclosure. D32 rules that; the gate's
   wording hides it.
2. **Threads open at the moment of cut-over.** Mark 1 carries clinical and open threads in its
   context tracker (record § 4 #52). 3.1 flips a flag. No step moves an open, non-closable thread
   into anything Mirror reads.

**What a user would notice.** A user with an open missed-critical-dose watch on cut-over day stops
being asked about it.

### N3. The revert's source holds only the user's half of each conversation — CONFIRMED

**What breaks.** D47 rests on Mike's criterion: *"so long as the user transcripts are saved."* The
plan equates that with the input journal (§ 4: *"the journal is the users' transcript"*). The
journal is inputs only (D1, D19): messages, taps, card answers. What Metatron asked or proposed is
in the chat history. A journaled "yes, do that" or an approval tap cannot be re-entered without
it. The revert as written also destroys the only copy: *"the tag is deployed with the tarball
restored"*, and the tarball contains the step-0 `data/conversations/metatron.db`
(`scripts/metatron-backup.sh`, tar list). The save-point doc tells the session to read the journal
and nothing else. 1.8's drill runs in phase 1, when every journaled week is a Mark 1 week whose
replies the restored base already half-holds, so it cannot show this.

**What Mike would notice.** In a real revert, a re-entry session guessing what the user was
agreeing to — or re-entering little beyond free-standing statements.

### N4. "Anything deleted is left out if a copy is restored" is not kept for what the copy already holds — CONFIRMED in the plan's text

**What breaks.** The v2 consent texts promise it (§ 4, D48). The mechanism covers one direction:
the re-entry session *"leaves out everything tombstoned or withdrawn"* — material said after the
tag. Material that existed at step 0 and was deleted afterwards is inside the tarball, and
restoring the tarball puts it back in the working stores. No step applies the journal's control
entries to the restored base. 1.8 tests only that *"an entry tombstoned after the tag stays out."*

**What a user would notice.** After a revert, a tone profile she turned off in February, or
WhatsApp facts she deleted, are live again — against a text she accepted weeks earlier.

### N5. The new consent texts name two kept copies; the plan makes or keeps six more, and one is in regular use — CONFIRMED

**What breaks.** The texts name *"the save-point copy and the files kept from before the database
move"* and say copies are *"never used."* Also holding the same material:
1. the external-drive backups, kept 7 daily, 4 weekly and 12 monthly (`scripts/backup.sh:76-84`);
2. the seven daily pulls on the Mac;
3. the Mac's replay set — a month of both users' messages (§ 3) — which 2.13 turns into *"the
   repair loop's regression baseline."* It is used on every repair;
4. the labelled capture samples, a blind 50 across about 12 kinds (W7);
5. the restore drill's copy on the Mac (1.8);
6. Claude Code's own session transcripts, which hold whatever a session read and are never
   deleted.

Deletions tombstone the journal on the VM. Nothing reaches these. The plan also does not say
where the replay set and the labelled samples live, or that they are kept out of the pushed
repository.

**What a user would notice.** Nothing. The text she accepts is the one that is supposed to make
this honest.

### N6. Step 0 builds "a deletion tombstones the matching entries" two steps before anything links a record to its entries — CONFIRMED in the plan's order

§ 4 (step 0): *"every other user deletion tombstone[s] the matching entries."* The link from a
stored record to the input that caused it is 1.5: *"every write records the journal id."* Until
1.5 only a whole channel can be matched (all WhatsApp entries). A place the user asks Metatron to
forget, or a contact removed, leaves its originating messages verbatim in the journal — which D21
mines for backfill and D47 reads on a revert.

### N7. Two kept background jobs read the daily diary that nothing writes for a cut-over user — reads CONFIRMED, effect PLAUSIBLE

The neglect-clock sweep and the accountability check each read the Diarist's
`journal/<day>.json` behind an `exists()` guard (`tools/crm_sweep.py:411-413`,
`tools/accountability.py:773-775`). The Diarist runs only from Mark 1's pipeline (record § 4 #19,
#25). The plan keeps both jobs (§ 14 People; 5.1) and names nothing that writes that file after
cut-over. 1.2 fixes the path these reads use, not the absence of new entries. Same class as N1:
what a retiring agent produces for kept code.

**What a user would notice.** Being told they have neglected someone they mentioned yesterday.

### N8. Mirror is told the user sets how firmly it pushes, area by area, six to eight weeks before that setting exists — CONFIRMED in the plan's text

This is the A7 fix meeting D49. Mirror loads the Mark 3 constitution from its first test answer
(2.1). That text says *"The user sets how firmly, area by area, and can change that"*
(`mark3_constitution_applied_2026-12-14.md:20`). The dial now arrives in phase 5 (3.1, 5.2) — T+42
for Mike, T+56 for the second user. It is the defect A15 named for Mark 1, moved to Mirror.

### N9. The confidentiality filter does not know Mirror's constitution — mechanism CONFIRMED, effect PLAUSIBLE

2.4a lists the filter among protections re-wired as they are. It builds its fingerprints from the
agent's file and `config/constitution.md`, by fixed path (`core/orchestrator.py:2146-2156`). Under
D49 that path holds Mark 1's text until 4.2, so a Mirror reply quoting the new sections of its own
constitution passes the filter. Separately, the loader that reads the constitution skips a missing
file without an error (`core/orchestrator.py:666-670`); 4.2 copies one file over another,
re-points Mirror and retires the copy, in an order the plan does not fix.

### N10. The switch-back drill cannot produce what it is meant to test — PLAUSIBLE

1. **It needs Mark 1 running on a copy with dry executors.** Survey fact 3: no sandbox exists.
   2.11 builds the redirect and the dry run for Mark 3.
2. **A scripted week runs in an hour.** Nothing can move the clock (cold check A1; record A1:
   265 wall-clock calls). Mark 1's state is never actually days old, and staleness was the finding.
3. **The pass condition omits open threads** — see N2.

### N11. What the ruled capture bar causes (D54) — CONFIRMED arithmetic

At most 2 wrong in a blind 50, across about 12 kinds, each blocking cut-over.
1. A kind that is truly 96% accurate fails the bar about one time in three. Twelve kinds each at
   98% all pass together about 38% of the time; at 99%, about 85%. Cut-over therefore needs every
   kind near 99%, or repeated labelling rounds, each needing a fresh blind 50.
2. A kind that is wrong one time in ten still passes about one time in nine.
3. Several kinds do not have 50 real examples. Not-in-conversation marks are new (M13), so there
   are none; standing instructions, life story and medication are sparse in two users' history
   (12-11 § 7.7: no uncategorised fact recurred three times in 30 days).

### N12. What the ruled replay bar causes (D52) — PLAUSIBLE

1. **Between 1.0× and 1.5× Mark 1's rate the plan says nothing** — not a pass, not a stop.
2. **The comparison is not like for like.** Mark 1's replies were written at the time. Mirror's
   are written now from *"today's stores"*, which already hold what the user said next.
3. **A blind judge can tell them apart** by format alone.
4. **The verdict near the thresholds is noise.** A month of two users is a few hundred messages;
   if Mark 1 makes 5 wrong statements per 100, that is about 25 events against about 37 at 1.5×.

### N13. The repair loop's cap has no figure and no ledger that can be read by month — CONFIRMED

2.14 checks *"the month's repair and Builder spend from `.claude/token_ledger.jsonl` against D28's
cap."* D28 sets a cap and no amount; nor does the plan. A ledger record holds `session_id`, `cwd`
and token counts — no date and no label saying what the session was for — and is written when a
session stops. The Vertex cost of the loop's replays is not checked at all (A6).

### N14. Reset step 1 moves the red window instead of closing it — CONFIRMED by the reviewer

The claims check fails any path CLAUDE.md names that does not exist
(`scripts/check_claude_md_claims.py:213`). Step 1 updates the names before steps 4–5 create the new
homes. The reviewer adds that the same check scans `.claude/rules/*.md`, whose `archive/` paths
are then red from step 5 until step 7 re-homes them, and that the gate releases on a worker's
second stop. Step 1 is also an unattended edit of the project CLAUDE.md, three steps before
Mike's redline (step 7; D38).

### N15. "The test suite passes" has no suite — CONFIRMED

Phase 1's new gate. There is no runner configuration (no `pytest.ini`, `conftest.py` or
`pyproject.toml`), `docs/` names no suite command, and the 219 files under `tests/` include live
runners that call models (`tests/run_a4_safety.py`, `tests/run_coord_model_probe.py`). Whether it
is green today is not recorded.

### N16. Measuring latency from the VM puts the replay on the live users' daily stop — PLAUSIBLE

§ 3 now measures time to first words from the VM. § 17: *"the VM's stop is shared by both users."*
The replay is priced at $5–15 of Vertex calls, for two models, on a machine whose stop is $15.

### N17. The wellbeing clock can run for six weeks with nothing scored — PLAUSIBLE

§ 19: until the licence is checked, *"3.2 starts with the woven single items and no instrument
score."* The push gate counts six weeks from when the check began, and 5.4 judges the push against
that baseline. The licence check needs a web lift that has no step and no date.

### N18. Phase 6 now depends on two costs the plan does not name — CONFIRMED in the plan's text

D50 puts the psychologist's consult ahead of the clinical spec. Expert fees ($3,000–9,000,
unresearched) sit under phase 7, *"not estimated"*; phase 6's row has no fee. The clinical check
runs per user per day, for up to 100 alpha users; the Run table stops at phase 5 and the design
lists the call as *"not yet estimated."*

### N19. Stale leftovers

1. 2.8 still says *"S 15 min per kind"*; W7 says 30.
2. § 16's trade cost still counts *"≈7 kinds"* of pre-labelling and totals $400–800.
3. The coverage appendix sends D41 to 2.13; the repair loop is now 2.14.
4. 1.8 is tiered Green and writes persona data.

---

### N20. A goal talk is answered by a Mark 1 agent outside Mirror, and breaks when that agent is archived — CONFIRMED (reviewer; citations re-checked)

D51 closes the goal gap by keeping `tools/goal_talk.py`: *"Mirror's heavy depth runs large-goal
talks"* on it (2.9, § 14). That module **is** the Goals Interviewer: `AGENT = "goals_interviewer"`
(`tools/goal_talk.py:60`), called at `:1068`, and `core/server.py:1738-1746` sends an active talk's
messages straight to it. So after cut-over a Mark 3 user in a talk is answered by a Mark 1 agent,
outside Mirror's turn and its protections. 4.2 then archives the Goals Interviewer and its routing
entry, and the router refuses an agent with no entry (`core/router.py:76-128`).

**What a user would notice.** A second voice during a goal talk from cut-over; an error in place
of a reply after phase 4. "Re-described, not rebuilt" hides a rewrite that is in no estimate.

### N21. The revert cannot be run on the VM with what exists, and its only rehearsal is on the Mac — CONFIRMED (reviewer; citations re-checked)

D47's revert *"deploys the tag and restores the tarball."* `deploy.sh` pushes and pulls the head
of `main` (`:108`, `:152`) and has no way to put a tag on the VM. No script copies data back to
the VM; `scripts/metatron-backup.sh` only pulls. 1.8 rehearses the restore on the Mac. With N3,
the restore also replaces every conversation since the tag.

**What Mike would notice.** The last-resort way back improvised by hand with both users down.

### N22. The replay re-run answers months-old messages against today's date and today's record — CONFIRMED (reviewer)

2.13 is a phase 2 exit gate (*"no more wrong statements than … Mark 1 on the same messages"*) and
the repair loop's way to reproduce a fault (2.14, D39). The unit code Mark 3 keeps reads the wall
clock directly (`tools/ambient.py:67-75`, `tools/obligations.py:204`, `tools/day_plan.py:93`) —
the reason D47 gives for abandoning the restore replay. The plan gives the re-run neither the
date nor the record as they stood. This is N12 item 2 carried from pre-0 into the gate.

**What Mike would notice.** A gate that blocks cut-over on artefacts or passes without meaning,
and faults that depend on state which will not reproduce.

### N23. After the database move, a direct file read the inventory missed has nothing that can detect it — CONFIRMED (reviewer)

This is what remains of B1. The readers turn a missing file into an empty default
(`tools/obligations.py` `_profile_medications` returns no medications; `tools/day_plan.py`
`_read_json` returns its default). The shared helpers take the path as an argument, so the static
sweep check cannot tell which store a call reaches. Renaming the old files makes every missed
read empty, with no fault for the Book to count.

**What a user would notice.** A protection such as the missed-dose check going quiet with every
phase 1 pass condition green.

### N24. Something real a user does while test mode is on is treated as a test — PLAUSIBLE (reviewer)

Test mode is a per-user flag that redirects the push outbox and sweep cursors, and 2.12 feeds it
taps, mail, calendar changes and phone signals as test inputs. `/location`, `/tasks/act` and the
per-user scheduler cannot tell a real event from a scripted one. A real reminder tap or location
change in that window misses the live record, and the journal flags it as test, so recovery
skips it. This sharpens A11's remainder.

**What a user would notice.** A dose marked taken that the record does not show.

### N25. The alpha opens on a budget written for two users — CONFIRMED figures (reviewer)

Phase 6 opens accounts to friends and family. The Run table and Ancillary 4 are written for two
users, and the per-user spend stop is left to phase 7 (§ 12 item 7). The soft cap leaves about
$71 a month for model calls after infrastructure (`docs/INFRASTRUCTURE.md` § Billing protection),
and the VM has one shared $15-a-day stop. At the plan's own $0.60–0.95 per user per day, the
third or fourth user reaches the soft cap every month, before any mail import.

**What a user would notice.** Every user losing service when the VM stops, and for days if the
hard cap trips.

---

## Appendix — the reviewer's report, verbatim

*Plan reviewed: `docs/mark3/mark3_plan_2026-12-14.md` at `cfce923`, scoped to § 4; § 5 step 1;
1.2, 1.4, 1.5, 1.7, 1.8; 2.1, 2.2, 2.4a, 2.6, 2.9, 2.11, 2.13–2.15; 3.2; 4.2; § 11; §§ 16–17.
Reviewer: `adversarial-reviewer`, Fable, effort `high`, 2026-12-14. Nothing below is edited.*

## STRUCTURAL

1. [§ 4 journal, consent texts, save-point doc; 1.8; D48] [/Users/md-homefolder/Desktop/multi-model-mcp/tools/intake_whatsapp.py:delete_all; /Users/md-homefolder/Desktop/multi-model-mcp/tools/tone.py:forget_tone_profiles; /Users/md-homefolder/Desktop/multi-model-mcp/scripts/metatron-backup.sh]
Wrong: A revert would put back material a user deleted after the save point, although the D48 text both users accept before step 0 says anything deleted is left out of a restore.
Fails: Deletions are recorded only as tombstones on journal entries, so nothing records a deletion of material held in the tarball or the `_pre_db_` files (everything from before the tag); the ledger that would do it was rejected in D48, and 1.8 only checks that a tombstoned journal entry stays out.
Costs: A recorded consent promise to a second person is broken at the one moment the save point is used, and no pass condition can show it beforehand — high.

2. [§ 4 save-point doc ("how to restore", the revert); 1.8; phase 1 pass conditions] [/Users/md-homefolder/Desktop/multi-model-mcp/deploy.sh; /Users/md-homefolder/Desktop/multi-model-mcp/scripts/metatron-backup.sh]
Wrong: The revert cannot be run on the VM with what exists, and its only rehearsal is on the Mac.
Fails: `deploy.sh` only pushes and pulls the head of `main`, no script puts data back on the VM, and the tarball carries the shared chat database (`data/conversations/metatron.db`), so restoring it replaces every conversation since the tag while the re-entry session has only the users' half of those conversations in the input journal.
Costs: The last-resort way back fails or runs long with both users down, and that is found out only when it is needed — medium.

3. [2.13; 2.14; phase 2 pass conditions (D52); § 13 Repair] [/Users/md-homefolder/Desktop/multi-model-mcp/tools/ambient.py:_now_local; /Users/md-homefolder/Desktop/multi-model-mcp/tools/obligations.py:_now; /Users/md-homefolder/Desktop/multi-model-mcp/tools/day_plan.py:_now]
Wrong: The replay re-run on the real runtime is a phase 2 exit gate and the repair loop's way to reproduce a fault, but the plan gives it neither the date nor the record as they stood when the messages were sent.
Fails: The unit code Mark 3 keeps reads the wall clock directly with no runtime override, which is the reason D47 gives for abandoning the restore replay, so months-old messages are answered against today's date and today's stores.
Costs: The comparison with Mark 1's replies is not like for like, so the gate either blocks cut-over on artefacts or passes without meaning, and state-dependent faults cannot be reproduced — medium.

## LOCAL

4. [1.2; 1.4; phase 1 pass conditions] [/Users/md-homefolder/Desktop/multi-model-mcp/tools/day_plan.py:_read_json; /Users/md-homefolder/Desktop/multi-model-mcp/tools/obligations.py:_profile_medications]
Wrong: After the database move, a direct file read that the inventory missed has nothing that can detect it.
Fails: The readers turn a missing file into an empty default (`_profile_medications` returns no medications, `_read_json` returns its default), the shared helpers take the path as an argument so the one-clause static sweep check cannot attribute it, and renaming the old files makes every missed read empty with no fault for the Book to count.
Costs: A protection such as the missed-dose check can go quiet for a live user with every phase 1 pass condition green — medium.

5. [§ 11 items 2, 5, 6; § 12 item 7; § 17 Run and Ancillary 4; § 19] [/Users/md-homefolder/Desktop/multi-model-mcp/docs/INFRASTRUCTURE.md § Billing protection; /Users/md-homefolder/Desktop/multi-model-mcp/config/modules/spend_guard.yaml:stop_usd_per_day]
Wrong: Phase 6 opens accounts to friends and family with the run budget still written for two users and the per-user spend stop left to phase 7.
Fails: The soft cap leaves about $71 a month for model calls and the VM has one shared $15-a-day stop, so at the plan's own $0.60–0.95 per user per day the third or fourth user stops the VM every month, before any mail import is counted.
Costs: Every user loses service at the soft cap, and for days if the hard cap trips — medium.

6. [2.9; § 14 Goals; 4.2] [/Users/md-homefolder/Desktop/multi-model-mcp/tools/goal_talk.py:AGENT, run_turn; /Users/md-homefolder/Desktop/multi-model-mcp/core/server.py:1738-1777; /Users/md-homefolder/Desktop/multi-model-mcp/core/router.py:resolve_model]
Wrong: Large-goal talks are planned as Mirror's on a kept `tools/goal_talk.py`, but that module is the Goals Interviewer.
Fails: `run_turn` calls `run_session("goals_interviewer", …)` and `core/server.py` routes an active talk's messages straight to it, so after cut-over a Mark 3 user in a talk is answered by a Mark 1 agent outside Mirror's turn, and 4.2 archives that agent and its routing entry, after which `resolve_model` raises.
Costs: The "re-described, not rebuilt" step hides a rewrite, and goal talks break at phase 4 if it is not done — high.

7. [2.14; § 2 item 3; § 17 Unseen 1 and the persistence table] [/Users/md-homefolder/Desktop/multi-model-mcp/scripts/hook_session_tokens.py:_append_ledger]
Wrong: The repair loop's spend cap cannot be computed from the file the plan names.
Fails: `_append_ledger` writes only a session id, a working directory and cumulative weighted token counts, once per stop and into whichever tree the session started in, with no date, purpose or dollar figure, so "the month's repair and Builder spend" is not in it.
Costs: Repair and Builder attempts run uncapped while § 17 records that cost as guarded — high.

8. [2.11; 2.12; phase 2 pass conditions] [/Users/md-homefolder/Desktop/multi-model-mcp/core/server.py:/location, /tasks/act; /Users/md-homefolder/Desktop/multi-model-mcp/core/scheduler.py]
Wrong: Something real a user does while test mode is on (a reminder tap, a location change, incoming mail) is treated as a test.
Fails: Test mode is a per-user flag that redirects the push outbox and sweep cursors and takes taps, mail, calendar and phone signals as test inputs (2.12), while `/location`, `/tasks/act` and the per-user scheduler have no way to tell a real event from a scripted one.
Costs: The live record misses it (a dose marked taken, for instance), the journal flags it as test so recovery skips it, and no pass condition looks for it — medium.

9. [§ 5 step 1; reset pass conditions] [/Users/md-homefolder/Desktop/multi-model-mcp/scripts/check_claude_md_claims.py:check_named_paths; /Users/md-homefolder/Desktop/multi-model-mcp/scripts/hook_subagent_gate.py:main]
Wrong: The sweep cannot be green after every reset step in the order given.
Fails: `check_named_paths` fails on any backticked path that does not exist and also scans `.claude/rules/*.md`, so naming the new paths in step 1 is red until step 4, and the rule files' `archive/` paths are red from step 5 until step 7 re-homes them.
Costs: Reset workers stop against a red gate, which releases on the second stop, so the pass condition fails or is waved through — high.
