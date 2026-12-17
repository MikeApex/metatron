# Mark 3 — where Mike's hours go, screened (2026-12-16, Opus 5.5)

**The answer.** The plan asks Mike for **≈37–42 hours** to "operational"
([plan § 16](mark3_plan_2026-12-14.md)). It also gives him **another ≈4.5–6 hours** of work that
§ 16 never counts. That makes **≈42–48 hours** in all. About 16–20 of those hours buy nothing that
a cheaper form of the same step would not buy. **Proposed: ≈42–48 h → ≈25–29 h.** No decision, bar
or gate changes. What changes is the *form* of his time: yes/no in place of rubrics, a list of
the exceptions in place of every row, a written digest in place of a live sitting, and Claude Code
typing the commands it can already run.

**The three largest changes:**
1. **Capture labelling (W7): 6–7 h → 3–3.5 h.** Each item is one screen with a Y/N key. Code
   pre-checks "wrong person or date". A model pre-screen sends a kind that is failing to repair
   *before* Mike marks it. D59's bar is unchanged.
2. **Weekly sittings (W13): 6.5–8 h → 4–5 h.** A written digest he answers by line number. A live
   sitting only for items he flags. A deploy slot only when something ships. No sitting in an
   empty week.
3. **Claude Code types the VM commands (W2, W5, W1's probe, the Python upgrade, the cut-overs, 4.3):
   ≈2.5 h in all.** Mike keeps only what is his: the deploy (Denied), telling the second user, and
   the go.

**Today's W1 blind 40 is cut** (1.25 h still unspent). Nothing his 40 marks could show would change
a decision: the worst case was a ratio of 0.44 against a bar of 1.0. And what he was checking for,
whether promised actions were delivered, is first visible in phase 2's test mode, which is where
this review sends it. **What is left of today's walkthrough is ≈35 min:** W1a (20 min), the
reset's list (10 min), the four test failures (5 min) and a yes/no on the local-model probe. The
VM probe needs no one at the keyboard.

**Verdict key:** keep · cut (buys no decision now) · shrink (same decision, smaller form) · defer
(later is cheaper or more informative) · merge (rides on another block) · delegate (Claude Code or
a script does it; Mike gives only the go).

---

## 1. Summary table

Hours are Mike's attended hours. "Now" means the plan's figure, or my estimate where the plan gives
none (marked *est.*).

| # | Item of Mike's time | Plan § | Hours now | Verdict | Hours after | Reason, in one line |
|---|---|---|---|---|---|---|
| 1 | W1: the blind 40 | § 3; § 15 W1 | 1.75 (0.75 spent 12-16) | **cut** | 0.75 (spent) | worst case 0.44 against a bar of 1.0; no result from 40 items can flip it. It comes back only if 2.13 lands near the bar |
| 2 | W1: picking the light model; starting the VM probe | § 3; § 19 call 2 | 0.25 | **shrink + delegate** | 0.1 | a one-line yes; Claude Code runs the probe over `gcloud compute ssh`, which it already does elsewhere |
| 3 | W1a: consent texts | § 4 | 0.33 | keep | 0.33 | his standard and his consent; the second user reads these |
| 4 | W2: save point | § 4 | 1.0 | **shrink** (delegate the typing) | 0.5 | only the deploy, the time and telling the second user are his |
| 5 | The reset's carried and closed list | § 5 step 3 | 0.25 | keep | 0.25 | a short confirm, and the closures are real decisions |
| 6 | W3: the CLAUDE.md and memory redlines | § 5 steps 7–8 | 2.0 | **shrink** | 1.0 | he reads every removal and every rule leaving the always-on tier; verbatim moves are approved as a class |
| 7 | W4: schema sitting | 1.1 | 2.0 | **shrink** | 0.75 | a written digest of 10 recommendations, then live only on what he flags |
| 8 | W5: database move window | 1.4 | 0.5 | **merge + delegate** | 0.2 | becomes that week's deploy slot; Claude Code runs stop, migrate, verify and start |
| 9 | Phase 1 Red session (`scheduler.py`) | § 2 item 3; 1.2 | 0.5 | keep | 0.5 | Red work is not delegated (CLAUDE.md § Change tiers) |
| 10 | W6: Mirror's voice and the constitution copy | 2.1 | 2–3 | **shrink** | 1.25–1.5 | he judges paired replies; he does not draft live |
| 11 | W6a: the per-turn protections | 2.4a | 1.0 | **shrink** | 0.25 | he reads only the retirements and visible replacements no ruling covers |
| 12 | W7: capture labelling, ≈12 kinds | 2.8 | 6–7 | **shrink** | 3–3.5 | Y/N per item; code checks person and date; the model pre-screen runs first |
| 13 | W8: final sample set | 2.12 | 1.5 | **shrink + refocus** | 1.0 | his set covers what scripted users can't do: real-device inputs, and promised actions actually delivered |
| 14 | W9: social-protocols dry run | 2.10 | 1.0 | **shrink** | 0.25 | marked by rule plus one list of names, not proposal by proposal |
| 15 | 2.7 Red session (`scheduler.py`) | 2.7 | 1.0 | keep | 1.0 | Red work |
| 16 | 2.9: review of the rebuilt goal talk | 2.9 | 0.5 | keep | 0.5 | it is his interview method; only he can say it follows it |
| 17 | W10: cut-overs and his switch-back day | 3.1, 3.1a, 3.5 | 1.25 | **shrink** | 0.75 | the flip and the fact check are Claude Code's; the go and the talk with the second user stay his |
| 18 | 3.2: wording of the wellbeing items | 3.2 | 0.5 | **shrink** | 0.15 | WHO-5's own wording is fixed, so only five lead-ins are his, approved in writing |
| 19 | Phase 3 hours § 16 does not tie to a step | § 16 | 0.5 | keep (unattributed) | 0.5 | cannot be screened until it is named (§ 5 item 4) |
| 20 | 4.1: coverage table re-check | 4.1 | 0.25 | keep | 0.25 | he accepts any job handed to "generic" or Sibling |
| 21 | 4.2: constitution copy-over | 4.2 | 0.25 | keep | 0.25 | Denied tier, in a fixed order (N9) |
| 22 | 4.3: retiring the switch-back | 4.3 | 0.5 | **shrink** | 0.15 | Claude Code greps and runs the daemons; he gives the yes; the deploy goes in the week's slot |
| 23 | 4.4: Builder's first session (W11) | 4.4 | 2.0 | keep | 2.0 | design judgement, timed by D33 and D41 (§ 5 item 5) |
| 24 | 5.1: Sibling review | 5.1 | 1.0 | keep | 1.0 | Sibling's first theories are about his own life, and he is the ground truth |
| 25 | 5.2: push design and the dial (W12) | 5.2 | 2.0 | keep | 2.0 | the push is the product |
| 26 | 5.5: push final set (W12) | 5.5 | 1.0 | keep | 1.0 | "nagging" is his judgement, and no meter sees it |
| 27 | Phase 5 Red session | § 2 item 3 | 0–1 | keep | 0–1 | Red work |
| 28 | W13: weekly sittings | § 2 item 3 | 6.5–8 | **shrink** | 4–5 | a written digest; live only on flags; skipped when empty |
| 29 | W14: the WhatsApp Phase 2 close-out | § 15 | 0 (closed 12-16) | **remove the row** | 0 | done |
| 30 | W15: expert consults | § 15 | 8–12, after operational | keep | — | not counted to operational |
| | **Subtotal, counted by the plan** | § 16 | **37.3–41.8** | | **23.7–26.4** | |
| 31 | VM Python upgrade | § 5 step 3 | 0.75–1 (not in § 16) | **delegate** | 0.3 | Claude Code runs the steps; he gives the window and the notice |
| 32 | WhatsApp phone-side fix session | § 5 step 3 | ≈1 *est.* (not in § 16) | **shrink** | 0.5 | Claude Code runs `adb` on the Mac; he connects the cable and does the actions on the phone |
| 33 | Weekly sample of 10 for each sparse capture kind | phase 2 pass conditions (D59) | ≈2–3.5 *est.* (not in § 16) | **shrink + stop rule** | 0.5–1 | the model pre-checks each sample; he sees only its doubts and the users' corrections; the sample ends after clean weeks |
| 34 | Billing checks (01-02 price, 01-10 read) | § 5 step 3; § 19 | 0.3 (not in § 16) | **delegate** | 0 | `scripts/vertex_cost_reconcile.py` already reads the billing export from the Mac |
| 35 | Reading the save-point doc | § 4 | 0.15 (not in § 16) | **shrink** | 0.05 | he reads only the "how to revert" box |
| 36 | Test-mode APK probe | 2.11 | 0.15 (not in § 16) | keep | 0.15 | needs his phone |
| 37 | Phone-notification route test | § 2 item 4 | 0.1 (not in § 16) | keep | 0.1 | needs his phone |
| | **Subtotal, assigned to him but not counted** | | **4.5–6.2** | | **1.6–2.1** | |
| | **Total to operational** | | **≈41.8–48.0** | | **≈25.3–28.5** | **saves ≈16–20 h** |

---

## 2. Each proposed change, through the screen

Every change below states what it saves Mike and what it risks first. The six screen questions
follow: (1) decision, (2) flip test, (3) only-Mike, (4) cheapest sufficient form, (5) better
timing, (6) cost of skipping.

### C1. The blind 40 (W1): cut
**Saves 1.25 h still unspent (≈1.9 h counting today's 45 min). Risk:** the Opus judge that scores
phase 2's re-run is never checked against Mike's eye. If it is lenient on the kind of mistake
Mirror makes, that shows at 2.13 or in test mode. Both come before any user is cut over.
1. **Decision.** Three: the light model, any design change before step 0, and stop or continue
   (D35).
2. **Flip test: nothing can flip.**
   - The bar is "no more than Mark 1": a ratio of 1.0. 3.8 Flash's worst cut is 0.44, and the
     top of its 95% range is 0.50. Round 2 judged it again, at 0.26.
   - To cross 1.0, the judge would have to undercount Mirror's errors against Mark 1's by about
     2.3×. It would have to do so in two separate rounds that agreed with each other on 84–91% of
     messages.
   - The 40 hold 14 Flash replies and 13 Mark 1 replies. A rate from 14 replies has a 95% range
     of roughly ±20 per 100. That is too wide to show even a 2× lean.
   - The model choice was a tie on errors, settled by cost, and the 40 measure neither.
   - No design change was needed, and the answer on stopping was no.
3. **Only-Mike.** His own standard of "wrong". That matters only when a result sits near a bar.
4. **Cheapest sufficient form, if it is ever needed.** 20 random replies from whichever side is
   near the bar, each marked yes/no for "anything wrong or consequential". About 20 minutes.
5. **Better timing.**
   1. **The calibration:** run it only if 2.13's re-run lands between 0.7× and 1.5× of Mark 1. The
      1.0–1.5× band already goes to Mike under N12.
   2. **What he was actually checking, whether promised actions happened:** a replay cannot show
      it, because none of Mirror's intents were ever run. It is first visible in test mode (2.11),
      where executors run dry and write receipts. So:
      - put 3–5 chats that take an action into his W8 set (C10);
      - make one of 2.12's pass conditions read: "every promise in a reply, *including its
        scope*, is matched by a committed intent and a receipt".

      The read-out's commonest light-model miss was a promise wider than the action taken
      ("clearing the rest of today" when one task was deferred). This is the backlog's "Metatron
      says it did something it didn't `[DB-1128-02]`", which the plan already sends to 2.4a and
      2.5.
6. **Cost of skipping.** The judge goes uncalibrated into phase 2. That is harmless while results
   sit far from a bar. The conditional trigger in 5.1 is the guard for when one doesn't.

### C2. Picking the light model and starting the VM probe (W1): shrink and delegate
**Saves ≈10 min, and nobody needs to be at the keyboard for the probe. Risk:** none worth naming.
The probe spends under $0.60 against the shared $15/day stop, whoever starts it.
1. **Decision.**
   - The light model (§ 19 call 2).
   - The probe changes nothing before step 0. Time to first words is a flag for voice, never a
     stop (D52). Hydrogen, the only alternative, is always slower because it thinks first, so the
     probe cannot flip the model choice either.
   - The 5-call cache check settles how phase 2 arranges the prompt prefix.
2. **Flip test.** For the model, Mike's yes *is* the decision, and the recommendation rests on
   cost. For the probe, nothing flips before step 0.
3. **Only-Mike.** The yes on the model, and the go to spend under $0.60 of the live users' shared
   stop.
4. **Cheapest form.** One line, in reply to the next message or the digest: "3.8 Flash, yes; run
   the probe."
5. **Better timing.** Claude Code runs the probe at any ordinary daytime hour before phase 2, over
   `gcloud compute ssh`. That is the path [scripts/accounts.py](../../scripts/accounts.py) and
   [/metatron-troubleshoot](../../.claude/commands/metatron-troubleshoot.md) already use. It
   would be *more* informative in phase 2, on the real `assemble` prompt, which will be shorter.
6. **Cost of skipping.** None to step 0.

### C3. The save point (W2): shrink by delegating the typing
**Saves ≈30 min, plus ≈5 min of reading. Risk:** a session stops the live services on the VM. If
a step fails mid-window, both users are down until someone sees it. That risk is mitigated: Mike
is in the session for the deploy anyway, and every command is shown before it runs.
1. **Decision.** None. The window carries out decisions already made (D32, D47).
2. **Flip test.** Not applicable.
3. **Only-Mike.**
   - approving the time;
   - telling the second user;
   - the deploy (`./deploy.sh` is Denied to Claude Code; he runs it or lifts the deny);
   - recording the build on her phone.
4. **Cheapest form.** Claude Code proposes the time from the scheduler's job times. It then runs
   W2 rows 2–4 and 8 over `gcloud compute ssh`, and row 7 on the Mac, showing each command first.
   Mike is on call for the deploy and the notice. From the save-point doc he reads only the box
   on how to revert.
5. **Better timing.** As planned.
6. **Cost of skipping.** Not applicable: this shrinks the step, it does not skip it.

### C4. The CLAUDE.md and memory redlines (W3): shrink
**Saves ≈1 h. Risk:** a move can quietly change a rule's force. For example, a rule moved from
always-on to path-scoped no longer survives `/compact`. Approved as a class, such a move goes
through unread. Mitigation: every rule leaving the always-on tier is listed by name on its own
line.
1. **Decision.** Where each rule lives and whether it stays (D38, D44), and which memory notes
   are promoted or archived.
2. **Flip test.**
   - **Yes** for removals, and for any rule leaving the always-on tier.
   - **No** for a verbatim move to a file that loads in the same situations.
   - **No** for the memory count, which code checks.
3. **Only-Mike.** His standard on what stays enforced, removals above all ("rationale is not scar
   tissue"). The global file, which governs all his projects. The scoped web lift.
4. **Cheapest form.**
   1. a list of every removal and every rule leaving the always-on tier, each with its text,
      which he reads and marks;
   2. verbatim moves, approved as a class from a diff summary;
   3. A/B results, shown only where the verdict is "remove";
   4. memory: duplicates shown as matched pairs, after code confirms the text is identical. He
      reads only promotions and archivals that are not duplicates.
5. **Better timing.** As planned: the reset is when these files change anyway.
6. **Cost of skipping.** Not applicable.

### C5. The schema sitting (W4): shrink
**Saves ≈1.25 h. Risk:** an engineering choice he would have questioned live goes through as
recommended. Choices like IDs, provenance columns and the store split are costly to change after
the move window. Mitigation: Fable 5.2 reviews 1.2 and 1.3 with the code open, which catches
engineering faults better than a plan-level sitting can. And he can flag any item for live
discussion.
1. **Decision.** Ten schema choices for phase 1
   ([proposal](mark3_schema_sitting_proposal_2026-12-14.md)).
2. **Flip test.** Yes, for some:
   - decision 3, the user's own cuts (worldview, preferences, life story), is product judgement;
   - decision 8's three calls are costly to reverse after the move;
   - the rest are engineering, each with a clear recommendation and evidence;
   - decision 7, the area groups, is a versioned config built to change cheaply, so it cannot be
     wrong for long.
3. **Only-Mike.** Product judgement on decisions 3 and 5, and his approval as owner.
4. **Cheapest form.** A one-page digest of the ten recommendations, read in writing (≈20 min) and
   answered by number ("1–2 as rec; 3 talk"). Then ≈25 min live on whatever he flags. Recommended
   flags: 3 and 8.
5. **Better timing.** As planned.
6. **Cost of skipping.** Not applicable.

### C6. The database move window (W5): merge into a weekly deploy slot and delegate
**Saves ≈20 min. Risk:** the same as C3.
1. **Decision.** None. It is an operation.
2. **Flip test.** Not applicable.
3. **Only-Mike.** The deploy, and telling the second user.
4. **Cheapest form.** Claude Code runs stop, migrate, verify and start. Mike's deploy is that
   week's W13 deploy slot.
5. **Better timing.** As planned. It is gated on 1.7.
6. **Cost of skipping.** Not applicable.

### C7. Mirror's voice (W6): shrink
**Saves ≈1–1.5 h. Risk:** judging pairs shows what Mike prefers reply by reply, not how the voice
wears over days. Some of the saved time may come back as voice-fix sessions once he uses test
mode. The repair loop never edits Mirror's file, so each such fix is a main session with him.
**Count the saving as perhaps half real.**
1. **Decision.** Mirror's voice: the guidance in its file.
2. **Flip test.** Yes. The voice is his to decide (D45).
3. **Only-Mike.** The voice judgement, and the constitution copy with its deny (Tier 0).
4. **Cheapest form.**
   - Claude Code drafts the file from register § 1 B and the read-out's two drafting notes: empty
     cheer (24 of 150), and promises wider than the intents.
   - It produces about 20 paired replies (the first draft against the revision) on real replay
     messages.
   - Mike marks each pair "A / B / neither" plus a word, in writing (≈30–40 min).
   - Then ≈30–40 min live on what he flagged, and 5 min for the copy and the deny.
5. **Better timing.** As planned. His own use in test mode refines the voice from there.
6. **Cost of skipping.** Not applicable.

### C8. The per-turn protections (W6a): shrink to the exceptions
**Saves ≈45 min. Risk:** a re-wired protection with a weak test passes without Mike seeing it. A
33-row read would not catch a weak test either. The check that would is Fable 5.2's review of
2.4a, with the code open.
1. **Decision.** Whether each of the 33 user-protecting behaviours has a live home and a test, or
   a cited reason to retire or defer it.
2. **Flip test.**
   - **No** for rows re-wired as they are, with passing tests: code proves those.
   - **No** for rows retired or deferred under a ruling he already made (D32, D55, D56).
   - **Yes** for rows retired or deferred with no ruling behind them, and for replacements that
     change what a user sees.
3. **Only-Mike.** Accepting that a protection is dropped for a real person.
4. **Cheapest form.** The exceptions list only.
5. **Better timing.** As planned: before cut-over.
6. **Cost of skipping.** Not applicable.

### C9. Capture labelling (W7): shrink, with the bar unchanged
**Saves ≈3–3.5 h, the largest single block. Risk:** quicker marking means Mike misses more wrong
saves. A kind that saves the wrong thing more often than the bar allows could then pass. He would
see it after cut-over as a wrong "Noted" line. The user can correct that line, and the misses are
recoverable from the journal. The bar itself does not change (D59: 3 or fewer wrong in 50, none
to the wrong person or date).
1. **Decision.** Whether each capture kind may save for real. A kind that fails blocks cut-over.
2. **Flip test.** Yes. His marks are the measurement itself, not a calibration of something else.
3. **Only-Mike.** Whether a save is true about his life where the record cannot say. "Saved to the
   wrong person or date" is mostly something code can check: does the person's id resolve to a
   name in the source message, and does the date match a date said in it?
4. **Cheapest form.**
   1. One screen per item, with the source message beside the saved row and a Y/N key. That is
      ≈15–20 s an item, or ≈15 min per 50 instead of 30.
   2. Code pre-checks person and date, and shows him only its mismatches on that criterion.
   3. The model pre-labeller runs *first*. A kind it already scores at 4 or more wrong in 50 goes
      to repair before he sees it. He never marks a kind that will fail anyway, and a second 50
      becomes rare.
   4. Three or four kinds per sitting, not twelve separate sittings.
5. **Better timing.** As planned: each kind before it saves.
6. **Cost of skipping.** Not applicable.

### C10. The final sample set (W8): shrink and refocus
**Saves ≈30 min, and points his set at what scripted users cannot do. Risk:** something a
scripted user passes, but Mike would notice in an ordinary chat, goes unseen until cut-over. The
switch-back covers that: `runtime.json` goes back to Mark 1 in minutes.
1. **Decision.** The go for Mike's cut-over (phase 2's exit).
2. **Flip test.** Yes, plausibly.
3. **Only-Mike.**
   - Inputs on a real device: voice, taps, cards, attachments and notifications.
   - Whether a promised action really happened, judged by the person who asked for it. This is
     where his W1 question is answerable.
4. **Cheapest form.** His set covers the device-only inputs, plus 3–5 chats that take an action,
   each checked against its receipt and the done-today view. Nothing scripted users already
   passed is run again.
5. **Better timing.** As planned.
6. **Cost of skipping.** Not applicable.

### C11. The social-protocols dry run (W9): shrink to rules plus a list of names
**Saves ≈45 min. Risk:** a mistake about one particular person slips through, such as a prompt
about someone who has died or a relative he is estranged from. That is the hurtful kind no meter
sees. It is caught only if it shows in the list of names, so that list carries every addressee.
1. **Decision.** Whether social protocols switches on, and whether any rule needs changing.
2. **Flip test.**
   - **Yes** at the level of rules.
   - **Rarely** for a single proposal. Every action is a card Mike approves, and a "not needed"
     becomes a norm.
3. **Only-Mike.** His social norms, and knowing who should not be on the list.
4. **Cheapest form.** About 15 min:
   - the 60 days summarised by rule, each with a count and two examples;
   - one list of every person the proposals address;
   - the social-protocols playbook approved here (it was a 1.9 approval in a weekly sitting), seen
     in action.
5. **Better timing.** As planned.
6. **Cost of skipping.** Not applicable.

### C12. The cut-overs and his switch-back day (W10): shrink
**Saves ≈30 min. Risk:** low. The flip is a script run with Mike present.
1. **Decision.** The go on each cut-over. The switch-back day tests the way back (D60).
2. **Flip test.** Yes, for the go.
3. **Only-Mike.**
   - the go;
   - telling the second user what changes (3.5), which is kept whole;
   - the switch-back day, which is his ordinary use.
4. **Cheapest form.**
   - Claude Code runs the `runtime.json` script on his word.
   - On the switch-back day, it checks by reading the stores that "facts told to Mirror are
     visible to Mark 1".
   - Mike reports only whether a settled thread was raised again.
5. **Better timing.** As planned.
6. **Cost of skipping.** Not applicable.

### C13. The wording of the wellbeing items (3.2): shrink
**Saves ≈20 min. Risk:** none material.
1. **Decision.** How the wellbeing items are put inside openings.
2. **Flip test.** There is little room for one. If WHO-5 is used, its five items are fixed by the
   instrument, and only the lead-ins are free. If the licence does not cover personal use, single
   woven items run with no score anyway (§ 19).
3. **Only-Mike.** The voice of the lead-ins.
4. **Cheapest form.** Five lead-ins approved in writing, after the licence check.
5. **Better timing.** After the licence check at the reset.
6. **Cost of skipping.** Not applicable.

### C14. Retiring the switch-back (4.3): shrink
**Saves ≈20 min. Risk:** none beyond C3's.
1. **Decision.** Whether the switch-back retires.
2. **Flip test.** Yes, if the restore check fails (D62).
3. **Only-Mike.** The yes, and the deploy.
4. **Cheapest form.**
   - Claude Code greps each removed symbol, runs both daemons and re-runs the restore check.
   - Mike reads the result and says yes.
   - The deploy goes in that week's slot.
5. **Better timing.** As planned.
6. **Cost of skipping.** Not applicable.

### C15. The weekly sittings (W13): shrink
**Saves ≈2.5–3 h. Risk:** a decision answered in writing gets less discussion. Mike may answer one
"as rec" in a hurry that he would have pushed back on live. Mitigation: any item he marks "talk"
goes live, and every digest item carries options, the trade-off and a recommendation.
1. **Decision.** Whatever is pending that week.
2. **Flip test.** It varies. Many weeks in phases 1 and 4 have nothing pending at all.
3. **Only-Mike.** The deploy (Denied), the decisions, and approvals by Builder class.
4. **Cheapest form.**
   - a numbered digest he answers by line;
   - a live sitting only when he flags an item;
   - a 10-minute deploy slot only when something ships;
   - no sitting in an empty week, just a one-line notice;
   - spend as one line, raised only near D61's $100 cap (code already refuses past it).
5. **Better timing.** Phase 1's three playbook approvals (1.9) each move to the step that first
   uses the playbook, where he judges it in action and only once:
   - the playbook for Sibling's diagnosis, to 5.1;
   - his interview method, to 2.9's review of a scripted goal talk;
   - the social-protocols playbook, to W9 (C11).
6. **Cost of skipping.** Not applicable.

### C16. The VM Python upgrade (not counted in § 16): delegate, and count it
**Saves ≈30–45 min. Risk:** an outage if the upgrade fails. That risk is the same whoever types.
Mike is present for the go and the notice.
1. **Decision.** None. It is maintenance carried on his word (12-15).
2. **Flip test.** Not applicable.
3. **Only-Mike.** The window, and telling the second user.
4. **Cheapest form.** Claude Code runs the copied steps over `gcloud compute ssh`, with Mike on
   call. Its own window is better than folding it into W2. A failed upgrade at the end of the
   save-point window would leave both users down at the worst moment, and it would muddy step 8's
   channel check.
5. **Better timing.** As planned: after step 0, before phase 1's first deploy.
6. **Cost of skipping.** Not applicable.

### C17. The WhatsApp phone-side fix (not counted in § 16): shrink, and count it
**Saves ≈30 min. Risk:** none.
1. **Decision.** Whether the nightly WhatsApp run and "should have come up" work. This is needed
   for 2.12's WhatsApp sample chat.
2. **Flip test.** Not applicable: it is a fix.
3. **Only-Mike.** Connecting the cable, and the actions on the phone (sharing a message, leaving
   the screen off).
4. **Cheapest form.** Claude Code runs `adb dumpsys jobscheduler` and `adb logcat` on the Mac.
   Mike does only the actions on the phone.
5. **Better timing.** As planned: before 2.12.
6. **Cost of skipping.** Not applicable.

### C18. The weekly sample of 10 for each sparse capture kind (not counted anywhere): shrink, add an end, count it
**Saves ≈1.5–2.5 h. Risk:** a kind that drifts slowly is caught later. The Noted line and recovery
from the journal limit the damage.
1. **Decision.** Whether a sparse kind stays live (D59).
2. **Flip test.** Yes, but rarely once a kind has had a few clean weeks.
3. **Only-Mike.** The truth about his life beyond what the record says.
4. **Cheapest form.**
   - The model checks each sample against the journal first.
   - Mike sees only its doubts, plus every correction a user made through the Noted line.
   - The sample ends after three clean weeks, or when the kind reaches 50 real examples. At that
     point it takes the ordinary blind 50.
   - **The plan does not say who reviews these samples, or for how long.** Name both.
5. **Better timing.** Not applicable.
6. **Cost of skipping.** Not applicable.

### C19. The billing checks (not counted in § 16): delegate
**Saves ≈20 min. Risk:** none.
1. **Decision.** Whether the 3.8 Flash price really doubled on New Year's Day `[DB-0901-02]`, and
   whether January lands inside the $102–121 projection.
2. **Flip test.** It flips only if the projection breaks the caps' margin. That would then be a
   billing call for Mike.
3. **Only-Mike.** The billing call, if one is needed.
4. **Cheapest form.** Claude Code runs
   [scripts/vertex_cost_reconcile.py](../../scripts/vertex_cost_reconcile.py). The Mac's
   credentials already have BigQuery access. The result is one line in the digest.
5. **Better timing.** As planned: about 01-02 and 01-10.
6. **Cost of skipping.** Not applicable.

### C20. W14: remove the row
The WhatsApp Phase 2 close-out closed on 12-16. Its follow-on is C17.

### Secondary: Claude Code and model spend (§ 17)
1. **Model pre-labelling** (≈12 kinds × $5–15). Under D59, Mike's 50 per kind is the bar, so the
   pre-labels, as specified, decide nothing. Re-purpose them as C9's pre-screen. Then they decide
   whether his sitting happens yet. The cost does not change.
2. **The judge goes uncalibrated** if C1 is accepted. That is fine while results sit far from
   bars. C1's conditional trigger is the guard. No spend changes.
3. **The VM latency probe** (under $1) has low decision value, but its cost is trivial. Keep it,
   delegated.
4. **I found no large spend that buys a decision which could not change.**
   - The Fable reviews (≈25 × $10–20) are what make C5 and C8 safe. With the code in front of
     them, they stand in for Mike's reading better than his reading stands in for them.
   - The 2.13 re-run ($40–80) is the repair loop's baseline.
   - The CLAUDE.md A/B ($10–40) settles the rules nobody is sure of.
   - The restore-check re-run (D62, $10–20) guards the only way back.
5. **Scripted users are a poor stand-in for Mike on inputs that need a real device.** That is why
   C10 points his final set there.

---

## 3. Checked and kept as they are

1. **W1a, consent texts (20 min).** His standard, his own acceptance, and wording the second user
   reads. (Checking that she has accepted can be a Claude Code read of her consent record.)
2. **The reset's carried and closed list (10–15 min).** The closures are real decisions, and it
   is already short.
3. **The deploy and the second user's notice inside W2, W5 and W10.** The deploy is Denied, and
   the notice is his relationship with her.
4. **The phase 1, 2.7 and phase 5 Red sessions.** CLAUDE.md does not delegate Red work: "there the
   judgement is the work".
5. **2.9, review of the rebuilt goal talk (30 min).** Only he can say his own interview method is
   being followed. It can be read in writing from a scripted talk's transcript.
6. **The constitution copy in W6 and the copy-over in 4.2.** Tier 0, and Denied.
7. **3.1a, his switch-back day (15 min, D60).** Insurance on the only way back. It passes on cost
   of skipping, not on the flip test (§ 4, question 7).
8. **3.5, telling the second user what changes.** Her consent to Mirror is this conversation.
9. **4.1, coverage table re-check (15 min).** He accepts any job handed to generic handling or to
   Sibling.
10. **4.4, Builder's first session (2 h).** Design judgement, timed by D33 and D41 (see § 5 item
    5).
11. **5.1, Sibling review (1 h).** Its first theories are about his own life, and he is the
    ground truth.
12. **5.2, push design and the dial with each user (2 h).** The push is the product (12-11
    § 4.2.1).
13. **5.5, push final set (1 h).** "Flagged as nagging" is the exit test, and only he and the
    users can judge it.
14. **2.13, his read when the re-run lands in the 1.0–1.5× band.** Already conditional (N12).
15. **Repair approvals until the self-committing lane opens (D39).** Kept, inside C15's digest.
16. **W15, expert consults (8–12 h, after operational).** Not counted to operational. Have the
    consult packs ready so his time is the call itself.
17. **The test-mode APK probe (10 min) and the phone-notification route test (5 min).** Both need
    his phone.
18. **Today's walkthrough, steps 3 and 6.** The local-model probe is a yes/no (recommended: not
    now). The four test failures are a 5-minute decision.

---

## 4. The screen, refined — a reusable rule

**What was missing from the six questions.** Two of today's failures were not caught by them:

1. **W1 could not have measured what Mike cared about, whatever its result.** Nothing runs in a
   replay, so delivered actions were never on screen. That needs its own question: *observable*.
2. **Time spent outside the hours table escaped every check.** ≈4.5–6 h of his time sits in prose,
   not in § 15 or § 16. That needs a rule: *count it*.

**Insurance needs a carve-out from the flip test.** A check whose likely result is "fine" still
earns its time when a miss would be costly and found late: the switch-back day, or the crisis-line
test. Such a check passes on question 7, not question 2.

> **Mike's-time screen.** Run it on every *step* that asks for Mike's time, before the step goes
> into a plan's hours table, a walkthrough prompt or a sitting agenda.
>
> 1. **Decision.** Name the decision this time changes, in one line. "Calibrate", "check",
>    "review" and "confirm" are not decisions. No decision: drop the step.
> 2. **Flips if.** State the result that would change that decision, and test it against the
>    evidence already in hand. If the evidence clears the bar by more than this time could move
>    it, drop the step now. Write down the condition that brings it back ("if 2.13 lands between
>    0.7× and 1.5×").
> 3. **Observable.** Can what Mike actually cares about be seen in this set-up? If not, move the
>    step to the first point where it can be seen.
> 4. **Only Mike.** Split the step into what only he supplies and everything else. Only he
>    supplies: his standard, consent, a credential or a deny-lift, a physical act on his device,
>    a word with the second user, a value judgement. Everything else belongs to Claude Code, a
>    script, or the users' ordinary use. **Mike does not type commands Claude Code can run.**
> 5. **Smallest form.** Prefer:
>    - yes/no over a rubric;
>    - the exceptions over every row;
>    - the rule over each instance;
>    - a written digest answered by number over a live sitting, which is kept for what he flags;
>    - a model pre-screen first, so he never marks something that is going to fail anyway.
> 6. **Timing.** Is there a later point where the same time is cheaper or tells more? For
>    example: when the system acts for real, when real use exists, or when the thing that uses
>    the decision is being built.
> 7. **Cost of skipping.** What breaks, how late would it show, and is there a cheap way back (the
>    switch-back, the Noted line, recovery from the journal)? A cheap way back lowers the bar for
>    skipping. A costly, late failure is what lets insurance through question 2.
> 8. **Count it.** Every step that passes goes into the plan's hours table, with its decision
>    beside it. A block of his time given in prose but missing from the table is the one that
>    escapes the screen.
>
> **In a walkthrough prompt,** each step opens with four fields: **Decision** · **Flips if** · **In
> hand** · **Only you**. A step that cannot fill all four is left out of the walkthrough. (Today's
> W1 would have read: *Decision:* the light model, a design change, or stop. *Flips if:* his marks
> show the judge undercounts Mirror by more than 2.3×. *In hand:* worst case 0.44, two rounds that
> agree, and only 14 Flash items in his 40. The step drops itself.)

**Where to put it, so it fires before a walkthrough is written:**

1. **Global [~/.claude/CLAUDE.md](/Users/md-homefolder/.claude/CLAUDE.md) § Costs: a fifth cost
   class, "the owner's time".** Write it in the form the file already uses for lifetimes: *"If a
   block of Mike's time is being scheduled and no decision it can flip is named beside it, that
   is the pushback."* Also add his hours, per block with that decision, to § Plan Mode's
   mandatory budget section. This copy fires on every plan in every project, and the file loads
   every session. **Recommended, because it is the root fix:** the same failure can happen in any
   project with a walkthrough.
2. **A path-scoped rule file, `.claude/rules/mike-time.md`,** holding the full screen. Its paths
   are `archive/plans/**`, `archive/handoffs/**` and, after the reset, `docs/mark3/**`. It is
   injected the moment a session *reads* a plan or a handoff, and a session always does that
   before it writes a walkthrough. The edit-time briefing cannot do this job:
   [scripts/hook_context_gate.py](../../scripts/hook_context_gate.py) exempts all of `archive/`
   (`EXEMPT_DIRS`), so writing a handoff gets no briefing at all.
3. **One sentence in root [CLAUDE.md](../../CLAUDE.md) § "Mike-gated work gets a walkthrough",**
   pointing to the screen. This copy survives `/compact`, which path-scoped rules do not. The
   file is at its 300-line ceiling, so the sentence goes in at the reset's CLAUDE.md redline
   (W3), in trade for a line moved out.
4. **In the plan itself:**
   - § 15 gets two columns, "Decision it changes" and "Would flip if";
   - § 16 counts every block of his time the plan names anywhere;
   - walkthrough prompts carry the four-field step header in place of "Why it matters". Today's
     prompt passed precisely because its "why" described a process ("nothing is acted on
     until…"), not a decision with a condition that would flip it.

**Recommendation: items 1 and 2 now, item 3 at the reset, item 4 at the plan's next revision.**
Item 1 is Mike's private file, so it is his to make.

---

## 5. For the verifier: what I was unsure of

1. **Claude Code running VM operations** (C2, C3, C6, C12, C14, C16; ≈2.5 h of the saving).
   - Precedent I found:
     - the header of [scripts/accounts.py](../../scripts/accounts.py) ("Claude Code runs it over
       `gcloud compute ssh … --tunnel-through-iap`");
     - [/metatron-troubleshoot](../../.claude/commands/metatron-troubleshoot.md);
     - a 09-03 VM config fix made by a session on Mike's authorisation.
   - Nothing in `.claude/settings.json` or `.claude/rules/deploy.md` bars it. Only `./deploy.sh`
     is Denied.
   - If there is a standing reason the walkthroughs have Mike type VM commands that I did not
     find, those savings fall away.
2. **The blind 40's standing.** The cold-check reconcile's row B7 lists "blind 40" in D52's
   ruling cell ([reconcile](mark3_plan_reconcile_2026-12-14.md)). D52's own text in
   [the design](mark3_metatron_flow_chart_2026-12-13.md) does not mention it. Cutting it may want
   Mike's explicit word, recorded as an amendment.
3. **Mike labelling the second user's saves (W7), and her proposals if W9's dry run covers her
   calendar.** He is not the ground truth for her life. Whether he reads her raw saves is a
   question for the two of them, not for the clearances.
   - **Option:** draw the blind 50s from Mike's data, and cover her saves with the pre-screen and
     the Noted line.
   - **Recommendation:** put it to him with that option.
4. **Estimates that are mine, not the plan's:**
   - ≈15–20 s per labelling item. Measure it on the first kind and re-estimate C9.
   - ≈1 h for the WhatsApp fix session.
   - ≈2–3.5 h of sparse-kind samples. The plan names neither the reviewer nor an end.
   - § 16's phase 3 total holds 0.5 h I could not tie to a step (W10 1.25 + 3.2 0.5 = 1.75,
     against 2.25), so I kept it as it is.
5. **Builder's first session (4.4, 2 h).**
   - As far as I can see, phase 5's exit does not need it: Sibling is built by workers, and
     motivation is hand-built.
   - Moving it after operational would take 2 h off the count to operational. It would be moved,
     not saved.
   - D33 and D41 place it "from the end of phase 4", so changing that reopens a decision's timing,
     which this review does not do. It is listed here as an option for Mike, not counted.
6. **Whether 2.12's pass condition covers a promise's scope.** "No claimed action without an
   intent" may not catch "clearing the rest of today" when one task was deferred. Making scope
   explicit (C1, C10) needs a judge, not code. That is where a calibration of the judge might
   eventually earn its time.
7. **The second user's own time is counted nowhere:** accepting the consent texts, her short
   sample set, and her dial. The same screen applies to it.
8. **C5 assumes the schema proposal's recommendations still hold at phase 1.** The proposal
   itself says to re-check its line numbers at 1.2. That does not affect the hours.
