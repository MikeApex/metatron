# Mark 3 — the review of Mike's hours, verified (2026-12-16, Fable 5.2)

Verifies [the Opus 5.5 review](mark3_mike_time_review_2026-12-16_opus-5-5.md) against
[the plan](mark3_plan_2026-12-14.md), [the replay read-out](mark3_replay_readout_2026-12-14.md),
the design's decisions, `CLAUDE.md`, `.claude/settings.json` and `.claude/rules/deploy.md`.
Read-only; nothing under `backups/` was opened; no model or outside service was called.

## The answer

1. **Your hours: ≈40–48 h in the plan today → ≈30–36 h after the review's changes with my fixes.**
   The review claims ≈42–48 → ≈25–29. Its arithmetic is right; about 5–7 h of its saving is not
   bankable. **The realistic saving is ≈10–13 h, not 16–20.**
2. **Of 21 proposed changes: 5 stand, 15 stand with a fix, 1 is rejected.** No change needs
   throwing out whole except the smallest one. The direction of the review is sound.
3. **The review says "no decision, bar or gate changes". That is not true in eight places** (§ 2.0).
   Three touch something you ruled or reserved (D59's capture bar, twice; the flip of
   `runtime.json`, which the plan tiers Denied). Each needs your word, not a silent edit.
4. **The most important fix (C9, capture labelling):** the review lets code decide "saved to the
   wrong person or date" and shows you only code's mismatches. That clause of D59 is zero-tolerance,
   and the commonest wrong-person case the replay found (two contacts with one first name, a child
   recorded as a friend, whose appointment it is) passes any check code can run. Person and date
   stay under your eye on every item.
5. **The known error (delivery "visible in phase 2 test mode") is load-bearing in three places:**
   C1's timing, C10's refocus of your final set, and the worked example in the screen. D64
   replaces all three. The screen's own "Observable" question is right, and the review fails it.
6. **The hours figure that matters most is unmeasured.** W7 is the largest block and its saving
   rests on 15–20 s an item, a rate nothing supports. Time the first kind; until then carry
   4.5–6 h, not 3–3.5.

**Every "hours after" figure below that differs from the review's is my estimate, not a
measurement.** Where I could not check something, § 5 says so.

---

## 1. Table — each proposed change, verdict, hours

"Review" = the review's hours after. "Verified" = hours after my fixes.

| # | Change | Verdict | Plan | Review | Verified | Reason, in one line |
|---|---|---|---|---|---|---|
| C1 | W1 blind 40: cut | **stands with a fix** | 1.75 | 0.75 | 0.85 now + 0.3 at 2.13 | superseded by D64: calibration is unconditional at 2.13, not conditional; delivery is phase 3, not test mode |
| C2 | Light model yes; Claude Code runs the VM probe | **stands** | 0.25 | 0.1 | 0.1 | your go must name the copy of 20 real prompts to the VM's `/tmp` and their deletion |
| C3 | W2 save point: Claude Code types | **stands with a fix** | 1.0 | 0.5 | 0.75 | you are present for the whole outage anyway, and row 8's eight inputs come from your phone |
| C3b | Save-point doc: read only the revert box | **reject** | 0.15 | 0.05 | 0.15 | saves 6 minutes on the one document that describes the only way back |
| C4 | W3 redlines: class approval for moves | **stands with a fix** | 2.0 | 1.0 | 1.25–1.5 | almost every move changes when a rule loads, so the "approve as a class" pile is nearly empty |
| C5 | W4 schema: written, live on flags | **stands with a fix** | 2.0 | 0.75 | 1.0–1.25 | flag 1, 6 and 9 as well as 3 and 8; the proposal already is the digest |
| C6 | W5 database move: delegate, merge | **stands with a fix** | 0.5 | 0.2 | 0.3 | the deploy sits inside the window; the migration writes live persona data |
| C7 | W6 voice: judge pairs in writing | **stands with a fix** | 2–3 | 1.25–1.5 | 1.6–2.25 | the review's own text says count half the saving; its table counts all of it |
| C8 | W6a protections: exceptions only | **stands with a fix** | 1.0 | 0.25 | 0.5 | the two hard-fail checks and the "retired under a ruling" list are always shown |
| C9 | W7 capture labelling | **stands with a fix** | 6–7 | 3–3.5 | 4.5–6 | person and date stay yours; pre-screen on a separate sample; the speed is unproven |
| C10 | W8 final set: shrink, refocus | **stands with a fix** | 1.5 | 1.0 | 1.0 | drop "delivered": test mode runs executors dry; delivery is judged at phase 3 (D64) |
| C11 | W9 social dry run: by rule + names | **stands with a fix** | 1.0 | 0.25 | 0.5 | a list of names hides person × occasion; one line per proposal, marked by exception |
| C12 | W10 cut-overs: Claude Code flips | **stands with a fix** | 1.25 | 0.75 | 1.0 | the flip is Denied-tier data in the plan: you run it; a store read does not prove Mark 1 sees a fact |
| C13 | 3.2 wellbeing wording | **stands** | 0.5 | 0.15 | 0.15–0.25 | if the WHO-5 licence fails, the items themselves are yours to word, not only the lead-ins |
| C14 | 4.3 retiring the switch-back | **stands** | 0.5 | 0.15 | 0.15 | the grep, the daemons and the restore check are all local to the Mac |
| C15 | W13 weekly sittings: digest | **stands with a fix** | 6.5–8 | 4–5 | 4.5–6 | "many empty weeks" is unsupported; moving the three playbook approvals is a gate move |
| C16 | VM Python upgrade: delegate | **stands with a fix** | 0.75–1 | 0.3 | 0.4–0.5 | the prepared steps say "Mike runs every `sudo` step"; split it instead |
| C17 | WhatsApp phone fix: Claude Code runs `adb` | **stands with a fix** | ≈1 | 0.5 | 0.5–0.75 | "Risk: none" is wrong: raw `adb logcat` can carry message text into the session; the clean room binds |
| C18 | Sparse-kind weekly sample | **stands with a fix** | ≈2–3.5 | 0.5–1 | 0.25–0.5 | a model must not be the first reader of a kind that never passed the bar; and it double counts W7 |
| C19 | Billing checks: delegate | **stands** | 0.3 | 0 | 0 | the script exists and reads the billing export from the Mac |
| C20 | W14: remove the row | **stands** | 0 | 0 | 0 | closed 12-16 |

**Unchanged rows** (the review keeps them; I agree): W1a 0.33, the reset's list 0.25, the three
Red sessions 0.5 / 1.0 / 0–1, the goal-talk review 0.5, phase 3's unattributed 0.5, 4.1 0.25,
4.2 0.25, Builder's first session 2.0, Sibling review 1.0, push design 2.0, push final set 1.0,
the APK probe 0.15, the notification route test 0.1.

### Corrected totals

| | Plan today | Review's "after" | Verified "after" |
|---|---|---|---|
| Counted in plan § 16 | 37.3–41.8 | 23.7–26.4 | **28.0–33.3** |
| In the plan's text, not in § 16 | 3.0–6.5 | 1.6–2.1 | **1.8–2.4** |
| **Total to operational** | **≈40–48** | ≈25–29 | **≈30–36** |
| Saving | | 16–20 | **≈10–13** |

Where the ≈5–7 h between the review and this comes from: W7 (+1.5–2.5), W13 (+0.5–1), W6
(+0.35–0.75), D64's two new steps (+0.4), the VM operations (+0.75), W3, W4, W6a and W9
(+0.25–0.5 each).

### The arithmetic check (your point 4)

1. **The review's table adds up.** Its counted rows sum to 37.3–41.8, which is § 16's ≈37–42,
   and every phase subtotal matches § 16. Its "after" column sums to 23.7–26.4. The uncounted rows
   sum to 4.45–6.2 → 1.6–2.1. Totals 41.8–48.0 → 25.3–28.5 are right.
2. **One slip in the prose.** The lead and C1 say "1.25 h still unspent". The table says 1.75 with
   0.75 spent, which leaves **1.0 h**. The 1.25 counts row 2's quarter hour twice. The totals are
   unaffected because they come from the table.
3. **"4.5–6 h in the plan's text but missing from § 16" is right as arithmetic and soft as a
   claim.** Three grades:
   1. **≈1.1–1.3 h the plan states with a figure:** the VM Python upgrade (45–60 min, added 12-15,
      after § 16 was set), the 10-minute price check, the 10-minute APK probe.
   2. **≈1.4 h the plan names without a figure,** estimated by the review: the WhatsApp fix
      session, the save-point doc read, the 01-10 billing read, the notification route test.
   3. **2–3.5 h that is an assumption:** the weekly sample of 10. The plan names no reviewer and no
      end. The review assumes you, for the whole run. It also double counts: W7 already books 30
      minutes for all ≈12 kinds, and a sparse kind takes no blind 50 in phase 2. With an end at 50
      marked items, the extra over W7 is ≈0.25–0.5 h.
4. **So "before" is ≈40–48 h, not 42–48.** I added ≈0.25 h the review also missed (§ 4 item 7).

---

## 2. Detail — "stands with a fix" and "reject"

### 2.0 The eight silent changes

The review's lead says no decision, bar or gate changes. These do:

1. **D59, "none to the wrong person or date":** measured by code, not by your mark (C9).
2. **D59, the weekly sample of 10:** a model reads first, with a three-clean-weeks stop (C18).
3. **Plan 3.1, 3.1a, 3.5, tiered "Dn (data) via script":** the flip moves to Claude Code (C12).
4. **Plan 2.12's pass condition:** tightened from "no claimed action without an intent" to "every
   promise, including its scope, matched by an intent and a receipt" (C1, C10). Stricter, and
   worth having, but a bar change.
5. **Plan 1.9, "Mike approves each in the weekly sitting":** all three playbook approvals move
   later (C15, C11).
6. **Plan 2.10 and § 14, "Mike marks each proposal":** becomes by rule (C11).
7. **The Python upgrade's prepared steps, "Mike runs every `sudo` step":** become Claude Code's (C16).
8. **D52's ruling cell in the reconcile (row B7) names the blind 40.** You have now ruled on it
   (D64), so this one is closed.

None is wrong to propose. Each is yours to rule, and the plan edit should cite the ruling.

### 2.1 The VM operations as a group (C3, C6, C12, C16)

**What it means for you: ≈1.5 h saved across the build, not ≈2.5 h, and one risk the review does
not state.**

1. **The review asked whether a standing reason exists for you typing VM commands. Partly.**
   - No rule in `CLAUDE.md`, `.claude/rules/` or `.claude/settings.json` bars a session from
     running commands on the VM. The review is right about that. `Bash` is blanket-allowed; only
     instance, project and network deletes and `./deploy.sh` are denied.
   - The precedents it cites are reads and create-only writes
     ([scripts/accounts.py](../../scripts/accounts.py), `/metatron-troubleshoot`). The one
     destructive account command is denied to Claude Code by name: "a person at a terminal, never
     Claude Code". On 12-16 you edited your own `intake.yaml` on the VM yourself.
   - **The Python upgrade's prepared steps say, in terms, "Mike runs every `sudo` step; Claude Code
     prepares and reads"**
     ([the 11-26 prompt](../handoffs/2026-11-26-goal-walkthrough-fixes-live-tests-prompt.md),
     § Python upgrade). The plan copies those steps into the intake. The review's C16 says Claude
     Code runs "the copied steps". It did not find this line.
2. **The risk, stated plainly.** In the VS Code panel a `Bash` command never prompts
   (`CLAUDE.md` § Change tiers; measured 08-14). So "every command is shown before it runs" is a
   promise in a prompt, with no mechanism behind it. Stopping both users' services, migrating
   their data and flipping a runtime would each run the moment the session decides to. `CLAUDE.md`'s
   own rule is: "anything that must never happen unattended belongs in the Denied row."
3. **The saving is smaller than claimed because typing is not where the time goes.** You are in
   the session for each window regardless: the deploy is yours, the outage is live, and W2 row 8
   needs a typed message, a voice message, an attachment, a tap, a card answer and a location
   change from your phone. Attended time is wall-clock, whoever types.
4. **The fix — a decision for you, with a recommendation.**
   1. **(Recommended) Split by kind of command.** Claude Code runs every read, every preparation
      and every check, unattended where nothing live is touched. You paste the few commands that
      change live state: stop and start, the migration, the flip, the `sudo` switch. They are
      prepared one-liners. This is today's practice and needs no rule change. It keeps ≈1.5 h of
      the ≈2.5 h.
   2. **Claude Code runs all of it, one command per message, waiting for your "go" each time.**
      Saves ≈15 minutes more. The guard is the session's obedience only.
   3. **As the review wrote it.** Not recommended, for point 2.
5. **Per item, on option 1:**
   - **C3, W2: 0.75 h.** Claude Code runs rows 3, 4 and 7 and reads row 8. You run row 2 and
     row 5, and make row 8's inputs.
   - **C6, W5: 0.3 h.** The plan's order is stop, migrate, verify, deploy, start. The deploy is
     inside the window, so it cannot be a separate ten-minute slot later that week. "Merge" only
     means that week has no second deploy.
   - **C12, W10: 1.0 h.** See 2.10.
   - **C16, Python upgrade: 0.4–0.5 h.** Claude Code runs the prepared steps 1–3 unattended
     (survey, build the second venv, prove it; "nothing live is touched yet"). You attend step 4
     (the switch) and step 6 (the `deploy.sh` edit, which is Denied and was always yours). One
     caution: step 3 builds a venv and starts a second server on the live box, whose free memory
     is on a watch (2.1 GB free on 12-15). Run it outside the users' active hours.

### 2.2 C1 — the blind 40

**What it means for you: ≈0.85 h in all today (0.75 spent, ≈5 replies more), then ≈0.3 h at 2.13.
The cut holds. The review's reason for where the work goes does not.**

1. **The flip test is sound and I checked its numbers.** Worst cut 0.44; upper 95% bound 0.50;
   round 2 at 0.26; 1 ÷ 0.44 ≈ 2.3. A rate from 14 replies does carry about ±20 per 100.
2. **Two weaknesses D64 already repairs.**
   - The review's fallback was conditional: calibrate only if 2.13 lands between 0.7× and 1.5×.
     On the likely result (far from the bar) the judge would then never be checked by a person.
     And its claim that a lenient judge "shows at 2.13" is wrong: 2.13 uses the same judge.
     D64 makes the 2.13 sample unconditional.
   - "Two rounds that agreed" shows the judge is repeatable, not that it is right. A lean in the
     instructions repeats too. Your ≈5 Flash replies the judge passed as clean test exactly the
     side the ratio cannot.
3. **The known error.** Delivery is not visible in test mode: 2.11 runs executors dry and marks
   receipts as test, and phase 2's own pass condition is "zero real-world actions from test
   mode". First real delivery is phase 3. C1 step 5.2, C10 and the screen's example all rest on
   the wrong phase.
4. **Still to do:** D64 has to be written into plan § 3 (the table row and the "still open"
   list), § 15 W1, § 16, 2.13, phase 3's pass conditions and the read-out's line "nothing from the
   replay is acted on until his 40 calibrate the judge". Those lines still say the opposite.

### 2.3 C4 — the CLAUDE.md and memory redlines (1.25–1.5 h)

1. **The class the review wants approved unread is close to empty.** D38's job is to place each
   section in the global file, the project file, an area rule or a command. Every one of those
   placements changes when the rule loads or which projects it binds. The review rightly lists
   "every rule leaving the always-on tier" by name. That list is most of the redline.
2. **"Duplicates shown after code confirms the text is identical" will catch few.** D44's ≈20
   duplicates are notes that repeat a rule already in a CLAUDE.md file, in different words.
3. **Fix:** keep the review's form (removals and tier changes listed with their text; A/B shown
   where the verdict is "remove"). Budget 1.25–1.5 h, and treat a move between the global and the
   project file as a tier change.

### 2.4 C5 — the schema sitting (1.0–1.25 h)

1. **The form is sound.** [The proposal](mark3_schema_sitting_proposal_2026-12-14.md) already
   gives options, trade-off, recommendation and evidence for each of the ten. It is the digest;
   a second one-page digest on top is a new artefact with no use.
2. **Flag more than 3 and 8.** Three others are costly to undo after the move window or are not
   engineering:
   - **decision 1:** one concept table shared across users, with each user's own words mapped in
     as labels. That is a call about what crosses between users, not a storage choice;
   - **decision 6:** the ID scheme. Every row and every legacy pointer carries it;
   - **decision 9:** splitting the shared chat history per user.
3. **Risk that remains:** a written "as rec" on an item you would have questioned live. The Fable
   review of 1.2 and 1.3 catches engineering faults; it does not catch a product choice you would
   have made differently.

### 2.5 C7 — Mirror's voice (1.6–2.25 h)

1. **The table contradicts the text.** The text says "count the saving as perhaps half real". The
   table takes the whole saving. Half gives 1.6–2.25 h.
2. **The pairs do not cover openings.** The replay set held no proactive openings, and openings
   are most of what a cut-over user hears unprompted. Add ≈5 opening pairs.
3. **Say "main session".** Mirror's file is built in the main session, never by a worker
   (`CLAUDE.md` § Change tiers; plan § 2 item 1). The review says "Claude Code drafts".
4. **The constitution copy and its deny stay yours.** The review keeps that.

### 2.6 C8 — the per-turn protections (0.5 h)

1. **Exceptions-only is right for the rows re-wired as they are.** A passing test and the Fable
   review say more about them than a read would.
2. **Two additions, ≈15 minutes:**
   - **the two hard-fail checks (D56) are always shown,** with their tests: the crisis line, and
     the missed critical dose including D63's "unplaceable name" rule. They are the two
     behaviours whose loss a real person would pay for;
   - **the rows claimed as "retired or deferred under a ruling" are listed, one line each, with
     the ruling cited.** The review treats these as needing no look. But a worker decides which
     ruling covers which row, and a wrong citation is exactly what nobody else would catch.

### 2.7 C9 — capture labelling (4.5–6 h until the first kind is timed)

**What it means for you: the largest block, and the one where the review's saving is least
secure. Risk if taken as written: a kind that files things under the wrong person goes live.**

1. **Person and date cannot move to code.** D59 says "none to the wrong person or date". The
   review has code check that the id resolves to a name in the message and the date matches one
   said, and shows you only code's mismatches. The read-out's own list of what goes wrong is: a
   child recorded as a friend, two contacts with one first name, whose appointment it is. In each
   the name is in the message and the id resolves. Only you know which person was meant. The
   date check also shares its logic with the code that saved the row, so it tends to agree with
   it. **Fix:** every item shows the resolved person in full (name and relationship) and the
   resolved date in full beside the source. Code's check adds a flag; it removes nothing from
   your view.
2. **The pre-screen needs its own sample.** If the model pre-screens the same 50 you will mark
   and a failing kind is repaired against them, your blind 50 is measured on items the fix was
   tuned to. **Fix:** the pre-screen and the repair use one draw; your 50 is a fresh draw after
   the last repair, and you never see the pre-labels.
3. **The threshold is stricter than D59.** The review sends a kind to repair at 4 or more by the
   model's count. Under D59 a kind at 4–5 gets a second 50 and can pass. This costs repair spend
   and calendar, not your hours. Acceptable; say so.
4. **15–20 s an item is not supported by anything.** The plan's figure is 36 s. The only other
   marking figure in the records is W1's own budget: 1.5–2 h for 40 items, a harder rubric. The
   Y/N screen is also a small build nobody has costed. **Carry 4.5–6 h. If the first kind times at 20 s an item or less, 3.5–4 h
   is reachable.**
5. **Batching three or four kinds a sitting** delays each kind's switch-on until its batch is
   ready. Under D54 your hours do not bind and throughput does. Batch only kinds that finish
   together.
6. **The review's § 5 item 3 (you marking the second user's saves).** The 11-18 amendment already
   clears it. Whether you are the right judge of her saves is a fair question. Drawing the 50s
   from your data only changes what D59 covers, so it is your ruling. Recommendation: your data
   for the bar; her saves covered by the pre-screen and her own Noted-line corrections, with that
   stated in the plan as a known gap.

### 2.8 C10 — the final sample set (1.0 h, plus the delivery check in phase 3)

1. **Keep:** your set covers what scripted users cannot do — voice, taps, cards, attachments,
   notifications.
2. **Change:** the 3–5 action chats stay, but they check only what test mode can show: does the
   reply promise more than the committed intents and the dry receipt cover. "Really happened"
   comes out.
3. **Delivery moves to phase 3,** in the first week after your cut-over: 3–5 real actions checked
   against the world, not against a receipt. ≈15 minutes. It fits inside the half hour of phase 3
   that § 16 counts and the review could not tie to a step.

### 2.9 C11 — the social-protocols dry run (0.5 h)

1. **A list of names catches who, not what.** A thank-you for an event you did not attend, a
   greeting on a festivity that person does not keep, a wrong date rule: none shows in a list of
   addressees or in two examples per rule.
2. **Fix:** the rule summary, plus one line per proposal (person · occasion · date · action). You
   mark only the wrong ones. Sixty days is likely a few dozen lines. That also keeps what § 14
   wants from this run: a "not needed" becomes a norm, and the skip rate has something to count.

### 2.10 C12 — the cut-overs (1.0 h)

1. **The flip is yours.** The plan tiers 3.1, 3.1a and 3.5 "Dn (data) via script".
   `data/personas/**` is Denied, and `CLAUDE.md` says a Denied edit is yours to make or lift. A
   script run over SSH is not caught by the deny rule, which is a reason to be careful with it,
   not a licence. It is one prepared command.
2. **A store read does not prove "facts told to Mirror are visible to Mark 1".** It proves the
   reverse export wrote a file. Survey fact 2 says almost every bypass read is silent and reads
   as empty. **Fix:** on the switch-back day ask Mark 1 one thing you told Mirror. Two minutes,
   inside your ordinary use.
3. **3.5, telling the second user, is kept whole.** Agreed.

### 2.11 C15 — the weekly sittings (4.5–6 h)

1. **The form stands:** a numbered digest answered by line, live only on what you flag, a deploy
   slot only when something ships.
2. **"Many weeks have nothing pending" is unsupported for phases 1 and 2,** when six to eight
   workers report, repairs need approval until the self-committing lane opens, and something
   ships most weeks. It is true of the waits in phases 3–5. Fifteen minutes a week on average is
   the optimistic end.
3. **The playbook approvals.** Moving each to the step that first uses it is a gate move.
   Recommendation: accept it for the social-protocols playbook (cheap config) and for Sibling's
   diagnosis playbook (unused before 5.1). **Keep your interview method's approval at 1.9:** 2.9
   spends $60–120 rebuilding the goal talk on it, and D51 moved it up on purpose.
4. **The one-line notice in an empty week still carries** the D61 spend line and the orphan
   worktree list, which the plan assigns to W13.

### 2.12 C17 — the WhatsApp phone-side fix (0.5–0.75 h)

1. **"Risk: none" is wrong.** `SESSION.md` says the clean room still binds: counts, codes and
   chat numbers only; no message text or sender enters a session. Point 3 of the fix (the share
   target that posts nothing) is diagnosed by sharing a message and reading `adb logcat`. Raw
   logcat can carry the shared text and notification content.
2. **Fix:** `adb dumpsys jobscheduler` is safe for Claude Code to run. `adb logcat` is filtered
   to the app's own tag, on a throwaway message you write for the purpose; or you run it and
   paste the filtered lines.

### 2.13 C18 — the weekly sample for sparse kinds (0.25–0.5 h over W7)

1. **A sparse kind is live without having passed any bar.** The weekly 10 is the only human
   measurement it gets. The review puts a model in front of it, so you see only the model's
   doubts. That is the model grading capture for the kinds with the least evidence.
2. **"Three clean weeks" is 30 items the model found clean,** against a bar of 3 or fewer wrong
   in 50 by your count.
3. **Fix, and a ruling for you:** you mark each weekly 10 yourself, yes/no. The marks add up.
   At 50 marked items the kind has had its blind 50 and the sample ends; it fails early if it
   passes 3 wrong (or 7 in 100). No separate 50 later. This costs nothing beyond what W7 already
   books for that kind.
4. **The review is right that the plan names neither the reviewer nor an end.** That gap is real.

### 2.14 C3b — the save-point doc (reject)

The plan says "Mike reads it". The doc says what the pull leaves out (`credentials.yaml`, the
FAISS files), how to restore, how a revert keeps what users said, and when it all retires. Six
minutes is not worth taking from it. Keep the full read; have code verify the hashes it records,
which a read would not catch.

---

## 3. The screen and where it lives

### 3.1 The screen — usable, with four fixes

**Verdict: sound in shape, and it would have caught today's W1. As written it would also let a
session drop your checks on its own evidence.**

1. **A session can cut a step you ruled, silently.** Question 2 says "drop the step now"; the
   walkthrough rule says a step that cannot fill four fields "is left out". The blind 40 sat in
   D52's ruling. **Fix:** a step that fails the screen is listed in the walkthrough under
   "proposed to drop", with its evidence, for your yes. This is also `CLAUDE.md`'s "don't close
   an item silently".
2. **The evidence in hand can be the thing being checked.** W1 checked the judge; the evidence
   for dropping W1 was the judge's numbers. The margin argument rescued it this time. **Fix:**
   add to question 2 — "if the step checks the instrument that produced the evidence, the
   evidence cannot clear it alone: name an independent reason, or keep a small sample." D64's
   five replies are that sample.
3. **No guard against changing who measures a bar.** The review made this slip three times
   (2.0, items 1, 2 and 4). **Fix:** add to question 5 — "a smaller form that changes who
   measures a bar Mike set, or moves an approval, is a ruling change: put it to him."
4. **"Mike does not type commands Claude Code can run" is a new rule, stated as a fact.** It
   contradicts a prepared procedure and has no mechanism (2.1). **Fix:** "…except commands that
   change live state on the VM or touch anything Denied; those he runs, or okays one at a time."
5. **Smaller points.** Question 4's "only Mike" list should name the deploy, Red-file approvals
   and any outbound lift. Question 7 should say the two hard-fail domains pass by default.
   Question 3 is right; its worked example in the text above it names the wrong phase.

### 3.2 The placement — would it fire before a walkthrough prompt is written?

| # | Placement | Fires in time? | Verdict |
|---|---|---|---|
| 1 | Global `~/.claude/CLAUDE.md` § Costs, a fifth class, plus § Plan Mode | It is loaded in every session. **Its trigger as worded would not have caught W1.** | fix the wording |
| 2 | `.claude/rules/mike-time.md` on `archive/plans/**`, `archive/handoffs/**` | **Yes.** Confirmed in this session: the existing rule on `archive/**` was injected the moment I read the review. | stands |
| 3 | One sentence in root `CLAUDE.md` § Mike-gated work | Yes, and it survives `/compact`. Deferred to the reset. | move it earlier |
| 4 | Plan § 15 and § 16; the four-field header | Yes, once written. | stands |

1. **Placement 1's wording misses the actual failure.** It asks whether "a decision it can flip
   is named beside it". [The 12-15 walkthrough prompt](../handoffs/2026-12-15-mark3-mike-actions-walkthrough-prompt.md)
   named four decisions beside W1 and even wrote "it has room: the worst-case ratio was 0.44
   against a bar of 1.0". It still scheduled two hours. What was missing was the flip result
   tested against the evidence. **Fix:** "…and no result that would flip a decision is named, or
   the evidence in hand already rules that result out, that is the pushback."
2. **Placement 2 is confirmed, with two limits.** `/compact` drops it until a plan is read again.
   And the reset removes `archive/`, so its paths must be in reset step 1's path update or it
   goes dead the same day. The review covers the second; add it to the plan's step 1 list.
3. **Placement 3 should not wait for the reset.** Three walkthrough prompts are written before
   it: the save point, the Python upgrade and the redlines. § Mike-gated work is the rule that
   causes a walkthrough to be proposed, so it is the one place certain to be in view. The file is
   at exactly 300 of 300 lines (checked). Trade one line now, with your approval.
4. **The review's claim about the edit hook is correct:**
   [scripts/hook_context_gate.py](../../scripts/hook_context_gate.py) exempts `archive/`, so
   writing a handoff gets no briefing.
5. **None of the four has been tried.** A test you can run in five minutes: open a fresh session,
   ask it to draft the save-point walkthrough prompt, and look at the first step. **Pass:** it
   opens with Decision · Flips if · In hand · Only you, and lists anything it would drop as
   proposed. **Fail:** it opens with "why it matters".
6. **Order: 2 and 3 now; 1 when you next edit the global file (it is yours to make); 4 with the
   D64 edit, since the plan is being revised for that anyway.**

---

## 4. What the review missed

1. **The prepared Python-upgrade steps reserve every `sudo` step to you** (2.1). This is the
   standing reason the review's § 5 item 1 asked about.
2. **`Bash` never prompts in this harness,** so its stated mitigation for every VM operation has
   nothing behind it (2.1).
3. **The WhatsApp clean room** binds the fix session (2.12).
4. **D54: your hours do not bind; live users come first.** The review never weighs a saving
   against that. Several of its changes buy your hours with calendar or rework: batching kinds
   (C9), later playbook approvals (C15), a stricter pre-screen (C9).
5. **Its own table and text disagree twice:** 1.25 h against 1.0 h unspent on the blind 40, and
   C7's "half real" saving counted in full.
6. **The weekly-sample block double counts W7** (§ 1, arithmetic check).
7. **Time of yours neither § 16 nor the review counts, ≈0.25 h:**
   - the check on your phone that the fix for phone notifications arriving as a textless "You
     have a message" `[DB-1126-01]` works; the plan requires that fix before your cut-over;
   - the two small decisions in today's walkthrough that are not in the plan (the four test
     failures, the local-model probe).
8. **Phase 4's Red part is unnamed.** 4.2 removes `build_tick` from `scheduler.py` in a steered
   session. The review's row 21 labels the whole quarter hour "constitution copy-over", and its
   "kept" list names Red sessions for phases 1, 2 and 5 only. No hours change.
9. **§ 13's monthly review of Builder candidates** has no owner and no time in the plan. If it is
   yours it belongs in the digest.
10. **The review's own proposals carry no cost line** (global `CLAUDE.md` § Costs): the Y/N
    labelling screen, the paired replies for W6 (a few dozen Vertex calls), the weekly digests
    and a recurring model pre-screen. All look small. None is named.
11. **"The pre-labels decide nothing"** (its Secondary item 1) misreads D45, which has them
    "checked against Mike's blind sample" so the rest can be trusted. Re-using them as a
    pre-screen is still fine.

---

## 5. What I could not verify

1. **D64's text.** It is not yet recorded. I worked from the brief: the full 40 stops; ≈5 Flash
   replies marked now; a small blind yes/no sample at 2.13; filings shown on the actions line;
   "logged" claims checked against real filings; delivery judged at phase 3. My 0.1 h, 0.3 h and
   0.25 h for those are estimates.
2. **The 14 Flash and 13 Mark 1 replies in the 40.** I did not open the pack. The 12-15
   walkthrough prompt states the same split.
3. **"0.75 h spent on 12-16."** Taken from the review.
4. **The 09-03 VM config fix** the review cites as precedent. Not looked up; it would not change
   2.1.
5. **Every per-item and per-week rate,** mine and the review's. Two are worth measuring early:
   seconds per labelling item on the first kind (decides 1.5–2.5 h), and minutes per weekly
   digest in the first three weeks (decides 0.5–1 h).

---

## 6. Rulings this needs from you, each with a recommendation

1. **Who runs the commands that change live state on the VM** (2.1). Recommended: you paste the
   few prepared one-liners; Claude Code does every read, preparation and check. Costs ≈1 h more
   than the review across the build.
2. **D59, wrong person or date** (2.7). Recommended: stays under your eye on every item.
3. **D59, the weekly sample of 10** (2.13). Recommended: you mark it; the marks add up to the
   kind's blind 50, and the sample ends there.
4. **The 2.12 pass condition on a promise's scope** (2.0 item 4). Recommended: accept it, in the
   same plan edit as D64.
5. **The three playbook approvals** (2.11). Recommended: move two; keep your interview method
   at 1.9.
6. **The pointer to the screen in root `CLAUDE.md`** (3.2). Recommended: now, in trade for one
   line, not at the reset.

