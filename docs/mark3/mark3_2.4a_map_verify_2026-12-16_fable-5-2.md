# Mark 3 step 2.4a — independent check of the per-turn protections map (2026-12-16, Fable 5.2)

**What was checked.** [The map](mark3_2.4a_per_turn_protections_map_2026-12-16.md) against the code
in the working tree (`core/`, `tools/`, `config/agents/`), [the plan](mark3_plan_2026-12-14.md) § 7
and § 14, [the design](mark3_metatron_flow_chart_2026-12-13.md) § 2, § 9, § 10, and both reconcile
records. Read-only. No model calls, nothing on the VM, no commit.

**Verdict in one paragraph.** The map's code citations are sound: all 78 line references into
`core/orchestrator.py` and every reference into `tools/` that was opened resolve to what the map
says. Its seven gaps are real findings, but two are overstated as "no home" (G1, G3), and four
proposed homes are incomplete (G2, G4, G6, the remedy in correction 6). **The map missed seven
things a user would notice**, two of them inside the two hard-fail checks: the leak filter is a
silent no-op for Mirror as the code stands (the map says "no change" is needed), and the rule that
makes a missed-dose line binding on the reply writer lives in a retiring agent file. Decision 1 for
Mike is not stated fairly. Decision 2 is, with one cost understated.

**Marks.** CONFIRMED = read in the code or the plan text. PLAUSIBLE = follows from confirmed facts,
but depends on a Mark 3 build choice or on VM state this session did not read.

---

## 1. What the map missed, ranked by what a user would notice

1. **Internal names and instruction text can reach the screen in any Mirror reply — the leak
   filter does nothing for an agent called `mirror`.** CONFIRMED.
   `filter_output` returns the text untouched for any agent not in `USER_FACING_AGENTS`
   ([core/orchestrator.py](../../core/orchestrator.py):2507), and that set is
   `{"synthesizer", "goals_interviewer"}` (:2436). The map's correction 8 says "a Mirror agent named
   `mirror` picks up `mirror.md` with no change", and row 56 is marked re-wired as is. With no
   change, the filter passes everything, with no error. Two more parts of the same job: the
   confidential word lists (:1886, :1921) hold Mark 1 names only, so Mark 3's own vocabulary
   (Mirror, Sibling, capture, intents) is unknown to tiers 1–3; and `mirror` is an ordinary English
   word, so it belongs on the sentence-gated list, not the always-suppress one (the comment at
   :2542-2551 explains why).
   **Fix:** 2.4a names three edits: the agent set, the word lists, the constitution path (N9).
   **Test:** Mirror's reply quoting a line of `mirror.md` is suppressed; today that test would pass
   vacuously for the Synthesizer and fail for Mirror.

2. **Mirror can be shown a missed required dose and not say it.** CONFIRMED on the Mark 1 side;
   PLAUSIBLE as a Mark 3 effect.
   The rule that makes a `MUST_SURFACE` line binding ("cannot be held, cannot wait") is in
   [synthesizer.md](../../config/agents/synthesizer.md):21-34, a retiring file. `medication_note`
   emits `MUST_SURFACE:` relying on it ([tools/clinical_checks.py](../../tools/clinical_checks.py):155).
   Plan 2.1's contents list for `mirror.md` does not carry it, and the map's second inventory (28
   rows) does not list it. The note's own text is also written for the Synthesizer: it tells the
   reader to "mark the dose done on its habit (update_task, <task id>)" (:77-85), a tool Mirror
   will not hold (D2), and it hands Mirror an internal id.
   So row 33's "re-wired as is" holds for the `flags` and `critical` fields and not for `text`.
   **Fix:** a Mirror wording of the note, and a 2.1 line that a code must-surface is said in this
   reply. **Test:** the scripted missed-dose turn passes only if the reply names the medicine.

3. **A dose watch, once open, can never be closed after Mark 1's agents are archived.** CONFIRMED.
   The map files the escalation inbox as retired ("it notifies nobody today"). That is true of
   notification and misses its second job: it is the only path by which a tier-2 thread reaches
   `resolved`. A weekly code job offers the user a close card after 14 days
   ([tools/escalation.py](../../tools/escalation.py):237-296, scheduled in
   `config/templates/scheduler.yaml` as `weekly_clinical_review`), and the approved card calls
   `administratively_resolve` (:299-320). Plan 4.2 archives the `escalations.json` path. D56
   carries the dose watch, which is tier 2, so its only exit is archived under it.
   **Fix:** 4.2 keeps the inbox and its review job while any tier-2 watch exists, or 2.4a names the
   replacement close. **Test:** a 15-day-old dose watch gets a close card on a Mark 3 user.

4. **G2's code-opened watch has no rule for when it goes quiet, so a missed dose can lead every
   reply, and can open before the dose is even due.** CONFIRMED code facts; PLAUSIBLE effect.
   Today a model moves a thread from `active` ("address it in this response, before other
   content") to `watch` once the user has responded
   ([tools/context_tracker.py](../../tools/context_tracker.py):1198-1219;
   [synthesizer.md](../../config/agents/synthesizer.md):271), and a model closes tier-1 threads.
   G2 proposes that code opens the thread and says nothing about who advances or closes it. Two
   facts make this bite: an unlinked medicine reads `missed` from the start of the day until it is
   logged ([tools/obligations.py](../../tools/obligations.py):5234; Mike's 11-23 ruling A, "keep
   the alarm"), and a once-daily habit with no set time is due from the day's start (:5139-5143).
   A code opener run on the first message of the morning would open a non-closeable tier-2 watch
   and an escalation record for a dose not yet taken. A thread left `active` is also what Mark 1
   would lead with on Mike's switch-back day, against 3.1a's pass ("no settled thread re-raised").
   **Fix:** G2's home also states: open only when the dose was still missed at the day's end (or at
   its due time plus a margin); code sets `watch` once the reply has raised it; code closes a
   tier-1 thread when the dose is recorded.

5. **The same missed-dose warning in every reply of the day.** PLAUSIBLE.
   Today the line reaches the reply writer only on a turn where Physical Health ran (Mike's 11-23
   ruling B, "no new path"; [core/orchestrator.py](../../core/orchestrator.py):8092-8117). Plan
   part 1 runs it on every turn it applies, and the note carries a must-surface each time. The map
   records the wider reach and not its cost to the user. § 3a rule 7 ("once, unless something
   changed") covers tasks; nothing applies it to the dose note.
   **Fix:** part 1 states a raise-once rule per medicine per day, reset by news.

6. **A reply cut off mid-sentence stays on screen, and once that fragment was a piece of the
   prompt itself.** CONFIRMED.
   `[RETRACT_WITH]` has a third payload the map's row 64 does not list: a reply the provider cut at
   its token ceiling is withdrawn and replaced
   ([core/orchestrator.py](../../core/orchestrator.py):4880-4888, :11056-11066, :11171-11174;
   `[DB-1026-01]`). D8 drops retraction. This is not among the 70 or the map's 9 extras.
   **Fix:** Mirror's runtime detects the cut before `release` for the light call, or names what the
   user sees. It is a confidentiality case as well as a quality one.

7. **A user who writes in another language, and states it plainly, may get no crisis line.**
   PLAUSIBLE; needs the VM read.
   A profile can set `input_language` separately from `output_language`
   ([tools/profile.py](../../tools/profile.py):56-59). Today's detector is a model and reads any
   language. 2.4's code screen works on trigger words. The map's G7 check reads only
   `output_language`. **Fix:** the same VM read takes both fields; 2.4's labelled set covers every
   input language in use. This also bears on decision 1 (§ 5).

8. **A standing clinical concern already open at cut-over drops out of what the reply writer
   knows.** PLAUSIBLE; needs the VM read.
   Plan part 4 moves dose watches only. A `CLINICAL_CONCERN` thread in `watch` today is carried
   silently by the Synthesizer. In Mark 3 nothing reads it. The map cites D32/D56 for this in one
   clause of row 52. That is a defensible deferral, but it should be a stated one with a check:
   read both users' open threads before each cut-over and put any tier-2 concern to Mike.

9. **Smaller.** (a) The journal holds other people's text (mail, WhatsApp); the screen must read
   only what the user wrote, which today's `user_turn` test guarantees
   ([core/orchestrator.py](../../core/orchestrator.py):8123). PLAUSIBLE. (b) `tools/ranking.py`
   also reads `criticality`; the second inventory's row 2 omits it. CONFIRMED.

---

## 2. The seven gaps

| Gap | Verdict | What holds, what does not |
|---|---|---|
| **G1** indirect disclosure gets no crisis line until phase 6 | **Partly** | The narrowing is real. CONFIRMED: today's trigger is Mental Wellbeing's judgement, which covers "hopelessness about continuing life" ([mental_wellbeing.md](../../config/agents/mental_wellbeing.md):20; [tools/clinical_checks.py](../../tools/clinical_checks.py):334-340). **"No home, plan silent" is refuted.** The plan says it three ways: D32 ("clinical detection is not needed for the existing users… Mental Wellbeing's flag retires with the other specialists"), D51 ("Mental Wellbeing's background flag still retires at cut-over"), and the phase 2 pass condition ("the crisis line on an explicit disclosure"). The map cites none of the three. This is a request to re-open a ruling, not a hole. See § 5 |
| **G2** a new missed dose never becomes a watch | **Holds** | CONFIRMED: only a model opens a thread ([core/orchestrator.py](../../core/orchestrator.py):2923; no other writer of `clinical_threads` exists in `core/` or `tools/`). The "what a user would notice" is loose: a watch does not "keep raising" anything; `watch` means carried silently. What is lost is next-day memory of the miss and the 14-day close card. The proposed home is incomplete (§ 1 items 3 and 4) |
| **G3** reported doses not recorded | **Partly** | The plan does give this a home: § 14 Medication lists "doses taken" as data and "exact doses by code". "Has no home" (map § 1) overstates. What is real and CONFIRMED: capture runs in parallel, so a dose reported in a message can still read missed in that message's reply; and no step says capture writes where `medication_taken` reads (a linked habit, or `medications_logged` for an unlinked medicine, [tools/obligations.py](../../tools/obligations.py):5383-5400). **"Capture is refused when it links a medicine" is conditional, not certain:** `_may_set_link` admits code with no agent bound (:4746-4752). It is refused only if capture's writer runs under an agent name |
| **G4** an unreadable record becomes an invented answer | **Holds** | CONFIRMED that 2.3 is silent. Two cautions. Today's notice covers a specialist that failed ([core/orchestrator.py](../../core/orchestrator.py):9317), not a store that silently read as empty, which already yields "nothing on your calendar" in Mark 1. And the fix is larger than "reuse the wording": `assemble` can mark a slice unavailable only if its readers tell unreadable from empty, which survey fact 2 says most do not |
| **G5** a sign-off with a disclosure gets no reply | **Holds** (PLAUSIBLE) | The veto is CONFIRMED (:9450, :9577). The design never defines depth *none*, so the gap is an inference, and a fair one. On the dose side today's veto fires only when Physical Health ran that turn (:10839) |
| **G6** "outside our conversation" with nothing filed | **Holds** | CONFIRMED. The proposed home ports only the backstop. The backstop fires on one fixed sentence that comes from the user's persona file ([tools/reply_checks.py](../../tools/reply_checks.py):77-89), and the usual filer (15 of 16 cases) is the Synthesizer's `dev_request`. With Mirror holding no save tools, the first filer needs a home too: a capture kind or an intent |
| **G7** a set reply language is ignored | **Holds** | CONFIRMED: 1.6 meters translation and no step translates. The check should read `input_language` as well (§ 1 item 7) |

---

## 3. The corrections to the plan's 2.4a text

| # | Correction | Verdict |
|---|---|---|
| 1 | The crisis line's trigger narrows | **Confirmed as a fact.** Two wording faults: "in full" is the plan's phrase, not D56's (D56 says "carry over"); and D50 did not open the window. D32 deferred all clinical detection to before public use, and D50 pulled it earlier, to phase 6 |
| 2 | Line 1225 is a docstring; a model opens the watch | **Confirmed** ([tools/context_tracker.py](../../tools/context_tracker.py):1223-1246, :1448-1453; [synthesizer.md](../../config/agents/synthesizer.md):271) |
| 3 | Lines 1232-1236 are docstring; "required" is the same class of rule and is not covered | **Confirmed.** `criticality` is set only at [physical_health.md](../../config/agents/physical_health.md):129-133 and gates the flag ([tools/clinical_checks.py](../../tools/clinical_checks.py):52-64). The plan's own § 14 gate conflates the two marks |
| 4 | Part 1 omits dose recording first, runs with no user words, and UNKNOWN | **Confirmed** (:6735-6741; :8489; [tools/context_tracker.py](../../tools/context_tracker.py):1564-1569; [tools/clinical_checks.py](../../tools/clinical_checks.py):91-118). It omits two more: § 1 items 2 and 5 |
| 5 | "Move" breaks the switch-back | **Plausible.** It turns on whether "move" deletes. The recommendation (read, don't move) is sound. § 1 item 4 adds the reverse risk |
| 6 | The amenders conflict with D8 | **Fact confirmed; remedy refuted in part.** Amendments do reach the user only by `[RETRACT_WITH]` (:11171-11198). But "run them in `check`, sentence by sentence" cannot work for three of the four. The pending-receipt check and the filter replace the **whole** reply (:2326-2340, :2514-2520), which cannot be done once the first sentence has streamed. The action-receipt check compares against this turn's results (`tools/action_receipts.py`:41-55, :266-286), and in Mark 3 the executor runs after the reply, so the evidence does not exist yet. The goal check run before capture's `apply` lands would rewrite **true** statements (`tools/goal_claims.py`:386-406). The design's own home for a late correction is the code receipt or card, and `revise`. **This is a ruling, not a build constraint:** hold the whole reply (costing the 1–2 s first words), or let it stream and correct it openly after |
| 7 | "The other 10" cannot be matched to rows | **Confirmed in substance.** The reconcile never listed the 12; ten is 12 behaviours minus 2 checks, and the two checks use six rows. The map's own list of 12 is a reconstruction |
| 8 | The filter (N9) | **Path part confirmed** (:2151-2152). **"No change needed" is refuted** (§ 1 item 1) |
| — | `tests/conftest.py` now exists | **Confirmed** |

---

## 4. The sampled rows

**26 non-gap rows checked for outcome and home, 24 of them user-protecting:** 1, 2, 3, 8, 15, 17,
22, 29, 30, 31, 33, 39, 40, 41, 43, 51, 53, 56, 58, 59, 60, 61, 64, 66, 67, 69, plus the escalation
row of the map's § 5. Every code citation was right.

**Six rows carry something wrong:**

1. **Row 56 (filter), wrong.** "Re-wired as is" fails silently (§ 1 item 1).
2. **Row 33 (missed-dose check), wrong in part.** The note's text is the Synthesizer's (§ 1 item 2).
3. **Rows 59, 60, 61 (the three amenders), the "re-wired" label cannot hold as written.** Each
   needs evidence that exists only after `release`, or replaces a whole reply (§ 3 row 6). They are
   "replaced by a design piece" (receipts and cards by code), or a new, narrower check: a reply
   that claims completion while it carries an intent.
4. **Row 1 (spend gate), wrong test.** `tests/test_day_plan_wiring.py` stubs the gate out (:141); it
   has no gate case. The gate's own tests are `tests/test_spend_guard_multiprocess.py` and
   `tests/test_review_2026_11_05_orchestrator.py` (:287-316).

**Beyond the 70:** the escalation row is wrong as filed (§ 1 item 3).

**A labelling point across the table.** Rows 17 and 51 are marked re-wired or replaced "on
condition that the plan says so", and the map notes the plan does not. By the map's own key that is
a gap with an obvious home. The count of 6 gaps is the floor, not the total: with rows 17, 33, 51,
56 and 59–61, **twelve of the 33 user-protecting rows need new plan text**, not five.

**Two arithmetic slips in the second inventory.** The table shows 6 named, 17 partly, 5 not named;
the sentence above it says 6, 15 and 7. Row 23 is starred in the table and called "not protective"
below it. Thirteen of its rows were opened here (1, 2, 4–9, 13, 15, 16, 17, 23); the lines
resolve. "Only the Synthesizer holds the grant" (`tools/satisfaction.py`) was not verified.

---

## 5. The two decisions put to Mike

### Decision 1 — the crisis line for indirect disclosures. **Not stated fairly.**

What the map leaves out, each CONFIRMED in the plan or code:

1. **Option (b) is the standing ruling, made three times** (D32, D50's last sentence, D51), and it
   is the phase 2 pass condition as written. The map presents it as accepting a regression. It
   should read: "(b) the plan as ruled; (a) re-opens D32 for one flag."
2. **Option (a) puts a model's clinical judgement on the reply path before the validation the
   project reserved for it.** The designated path for clinical flags is suspended until before
   alpha (`SESSION.md`, settled list), and phase 6 prices a psychologist's review (N18). The map's
   test is a labelled set with no named labeller.
3. **Two facts that favour (a).** Today's detector already runs on the same model class as Mirror
   light (`config/modules/routing_cloud.yaml`:276), so (a) is closer to parity than it sounds. And
   a model flag works in any language, where the code screen does not (§ 1 item 7).
4. **Today's reach is partial too.** The line fires only when the Coordinator routes to Mental
   Wellbeing, never on the interview or goal-talk paths (neither `core/interview.py` nor
   `tools/goal_talk.py` calls the crisis code), and "indirect" is one model's reading.
   "Keeps today's reach" is the right target; "catches indirect disclosures" is not what today does.
5. **A third option is missing:** (c) run phase 6's narrow `clinical_check` early, as its own call
   on each user message, at N18's ≈ $0.01–0.05 per user per day. It is the only option that keeps a
   dedicated detector. It costs a build step that D55 defers.

**Recommendation after the check: (a), scoped to the one flag** (`SUICIDAL_IDEATION`; the other
three concerns stay deferred under D56), and put to Mike as a re-opening of D32. The reason is
D56's own: the line works today for a real person. (c) is the fallback if the labelled set shows
Mirror light misses what Mental Wellbeing catches.

### Decision 2 — a medicine whose "required" status code cannot place. **Stated fairly; one cost understated, one fact missing.**

1. **Missing fact:** half of (a) is already the rule. A *linked* medicine with no criticality
   counts as required today ([tools/clinical_checks.py](../../tools/clinical_checks.py):52-64;
   `is_required_dose`, [tools/obligations.py](../../tools/obligations.py):2164-2177: "an unknown is
   never quietly demoted"). Only the *unlinked* case is open, and (a) reverses Mike's 11-23 ruling
   C for it. That strengthens (a) and should be said.
2. **Understated cost:** "at most one extra question per new medicine". It is two questions with
   D63's unless they are merged. Until both are answered, a vitamin the user mentions reads as a
   missed critical dose each day, and with D63 and G2 it opens a non-closeable watch whose
   escalation record outlives the answer (the tier is re-derived on the next write, the inbox
   record is not).
3. **A cheaper form of (a):** ask both things once, on the confirm card that already guards every
   write to the medication profile ([tools/agent_config.py](../../tools/agent_config.py):43-90).
   The unknown window then closes before the first check runs.

**Recommendation after the check: (a), asked on the save card, one merged question.**

### A third decision the map files as a build constraint

Correction 6 (§ 3): whether a reply is held until it can be checked whole, or streams and is
corrected openly after. Options: (a) hold only replies that carry an intent or a goal claim, and
stream the rest; (b) stream everything, let code's card or receipt correct it; (c) hold all.
**Recommendation: (b)**, which is what design § 2 note 5 already says, plus one new check before
`release`: a completion claim in a reply that carries an intent is cut from that sentence on.

---

## 6. Cost and limits

1. **Build cost.** The map prices closing its gaps at $60–130. The seven items in § 1 are all code
   and add no running cost. They were not priced here; items 1–5 are small, and correction 6 is the
   one that could move 2.2's estimate. Treat the map's figure as low.
2. **Not checked.** Anything on the VM: both users' `input_language` and `output_language`, and
   their open clinical threads (§ 1 items 7 and 8). Fifteen rows of the second inventory. Mark 3
   behaviour is inferred from plan text; no Mark 3 code exists.
3. **This check:** one session, read-only, about $10–20 at list price.
