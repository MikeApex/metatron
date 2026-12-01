# Backlog sweep — 2026-12-01 (Opus 5.5)

Research only: no code or backlog item changed. Every item below is sorted into one of four
categories: **A remove**, **B Claude can address alone** (Mike only deploys), **C needs Mike,
ranked by user improvement per minute of his time**, and **D everything else**.

## Where this started from

- **The 11-26 `/backlog deep` sweep** checked every Now and Inbox item, and Later items overtaken
  by builds, against the VM and the tree. It used three Sonnet verify workers, and Fable reviewed
  the eleven fixes it shipped.
- **The 11-28 walkthrough run**, sent as Mike, live-tested eight items.
- **No code has changed since then.** The VM is at `4442922`; the only later commits are
  archive-only. So item descriptions dated 11-26 or later were taken as current and not re-checked.
- **Today's new evidence** comes from two read-only VM passes (greps, counts and the existing
  `--report` readers) and a code read of three paths. That replaced the planned 5–6 worker
  fan-out and saved roughly 1M tokens.

## Scope

- 7 Now items, 45 Later items and 12 Inbox entries.
- The 23 machine-log signatures at ×3 or more. Below ×3 they are out of scope (Mike, 12-01).

---

## A. Remove

### A-1. Confirmed fixed, or closed because what is left now lives in another item

1. **Forwarded mail keeps who it was first sent to `[DB-0902-05]`.** Since deploy, 88 of
   `mike`'s and 52 of Iva's intake records carry original recipients. Before closing: one free
   sample read, to confirm the values are the real first recipients and not just the forwarding
   mailbox.
2. **The instructions-to-code build's four follow-ups `[DB-1126-07]`.**
   - §1 is now fully passed: the missing Pattern Miner report arrived, `insights/2026-11-29.json`
     at 09:01.
   - §4 passed 11-28.
   - §2 becomes **B-5**.
   - §3, the ~$4 clinical safety run, is already owned by `ROADMAP.md` § 0's before-Alpha re-run.
     It is redundant here.
3. **Security hardening remainder `[DB-0804-02]`.** Redundant with `ROADMAP.md` § Track B.
   - The B4 note there already records the chain limit as enforced in code and lists the open
     paths (Ollama-unavailable, retry, partial fan-out).
   - B1b/B3 are gated on E1 there.
   - Also: the stale "not built" docstring at `tests/test_degradation_paths.py:18-21` is a
     one-line fix to make on the spot.
4. **"Don't show me this until Monday" `[DB-1029-15]`.** The defer mechanics passed live on 11-28
   (`eligible_from` and the history are written). The failure, a request that matched no task
   being applied to a different task, is already `[DB-1128-02]` item 1.
5. **Updating a contact erases the rest of it `[DB-1029-02]`.** The data-loss fix passed live on
   11-28: both of Iva's addresses were kept. Two things remain, and both belong in B-1:
   - a leftover duplicate field (`social.work_email`), which can't be removed because the contact
     tool cannot clear a field;
   - the false "failed" reply.
6. **Machine-log ⚠ signatures — prune about 20 of the 23, leaving a pointer.**
   - **Fixed:**
     - Every "scheduled session / quiet check / anticipatory pass / inbox prompt treated as user
       input" variant (×3–×10, last 11-22) is the class the 11-26 guard fixed. Its two leaks
       since deploy are B-3.
     - "Morning brief missed Mental Wellbeing/Physical Health" (×7, ×3) passed on 11-28.
     - "[CONTEXT] block dropped" (×3, 10-09): 0 of 200 replies lossy this week.
   - **Single events or tests:**
     - the grey-feather date correction;
     - the "high-T" mishearing;
     - the time-estimate preference;
     - the Google Play taught rule;
     - the simulated-injection test;
     - "Coordinator must produce a context package" (×5, last 11-19).
   - **Owned elsewhere:**
     - the plant-watering capability gap belongs to Build, which is paused;
     - the "Manny school check-in has no child specialist" signature (×4) belongs to the future
       Family mode.
   - **Kept:** "reply ran out of tool rounds" ×3 (11-28). It is the 40-contact review session,
     folded into B-1.

### A-2. Old enough to be out of date — need Mike's one-word yes (asked in C-1)

7. **Manage the mailbox as tickets `[DB-0814-03]`.** Parked at the capstone, which has ended.
   The obligations ledger and the intake digest have since absorbed most of it. No movement
   since 09-02.
8. **Agents subscribing to lists/RSS `[DB-0819-01]`.** A design idea from the August intake
   plan with no work since. Move it to `archive/plans/future_phases.md`.
9. **Measuring missed opportunities `[DB-0809-08]`.** A 7-line idea from 08-09, partly covered
   since by the Accountability Index and capture fidelity. Move it to `future_phases.md`.
10. **Dictated messages cut off `[DB-1029-14]`.** Raised by Claude Code, not Mike. Mitigated by
    the voice tray (`54222c0`), and no report since 10-22. Reopen if Mike reports one.
11. **Promote recurring contact-note patterns into CRM fields `[DB-0827-04]`.** An August idea
    gated on "notes are rich", with no work since. Move it to `future_phases.md`.
12. **Writing tone learned from a real mailbox `[DB-0810-05]`.** Blocked since 08-10 on
    correspondence nobody is producing: it needs Mike to BCC himself. Either drop it, or keep it
    as C-8.

### A-3. Inbox entries that leave entirely

13. **"Finalize and send Founder's Associate job posting".** This is Mike's own task, misfiled
    from his "App development backlog" list. It is not Metatron work.

---

## B. Claude can address alone — Mike's only step is a deploy (or an APK rebuild)

### How this runs

- **QA personas:**
  - Calendar tests run on `mike`, and every test event is deleted afterwards.
  - Contact, task and interview tests run on `danny_park`, which exists on the VM with fixture
    contacts.
- **Test only against records confirmed to exist first.** The 11-28 lesson: a stale test task
  made a real task get deferred.
- **Spend:**
  - Ceiling is $1 per item and $5 for the run.
  - I measure the first ~5 turns from `spend_<date>.json` before going further.
  - Estimate: ~20–25 QA turns in all. Not a quoted price.
- **Model:**
  - Build in Opus.
  - Fable reviews B-1 and B-2, the two that change what the user is told.
  - Agent-file and routing edits (B-2, B-5, B-17) are mine, never delegated.
  - Green code may go to worktree workers.

### Free VM reads that close or re-date items (no QA spend)

1. **Is the CRM sweep's morning digest ever said to Mike? `[DB-0827-03]`** The sweep runs daily
   (2 proposals filed 12-01; 50 in all since 08-29). Whether any morning brief has ever voiced
   one is unconfirmed after 3 months. A read of the briefs either closes it or turns it into a
   bug.
2. **Are the entries that file themselves correct? `[DB-1125-01]`, due 12-02.**
   - Sample the 35 derived entries against what was said: right log, no invented values.
   - The "yes rate" half has only test cards so far (2 raised, both tests), so re-date that half.
3. **Ranking checks I can read myself `[DB-1126-06]` #6 and #7.**
   - #6 (re-scoped by Mike's 11-28 ruling): confirm the new order sinks the three would-park
     items (TfL refund, basement plants, model backup) below the cut.
   - #7: read the weekly look-back state by 12-08.

### Small fixes with a known cause

4. **The routing-miss guard still leaks `[DB-0902-01]`.**
   - Two scheduled-session self-reports got through after deploy (11-28 07:00, 11-29 10:00).
   - Several rows still only describe routing that worked ("over and out — no routing needed";
     "routed correctly to Logistics").
   - Fix: tune `describes_scheduled_session()` / `asserts_routing_success()` in
     `tools/logger.py`, using these rows as test cases.
   - The real misses in the same window go to the B-1/B-2 evidence: "what do I know about
     Marcus" not sent to Relationships, "the electrician appointment" not looked up.
5. **Go-live for the clarification hold `[DB-1126-07]` §2.** The go-live condition is met:
   - clarifications appeared on **3.1% of user turns** (7 of 224, 11-24 → 12-01), under the 5%
     bar;
   - the turns are also clean, with 0 of 200 lossy.
   - Steps: flip `_CLARIFY_HOLD_LIVE` (`core/orchestrator.py:3099`), apply the two drafted
     Coordinator edits (Stage 2 plan D1–D2), then delete `session_shape_baseline.py`.
6. **A reminder asked for inside quiet hours never offers the approval card `[DB-1029-18]`.**
   - Cause, read today: `write_schedule` raises the card only when `created_by="user"`. On 11-28
     the model omitted the argument, so it defaulted to `"agent"` (trace args).
   - Fix: decide in code that a one-off, user-facing reminder written on a user-initiated turn is
     the user's (`tools/schedule.py`, Green).
   - QA: one turn after 22:00, with the card declined and the reminder deleted.
7. **Skipping a task or habit with a reason (Inbox 12-01).** "No longer relevant" should not
   count as missed. `tools/obligations.py`, Green. QA on `danny_park`.

### The two Now bugs, and what folds into them

8. **Metatron says it did what was asked when it did something else, or nothing `[DB-1128-02]`
   (Now 4).**
   - **Merged in:**
     - the 11-28 failure of `[DB-1029-15]` (a request naming no task was applied to the nearest
       one);
     - `[DB-1029-02]`'s leftover duplicate field;
     - today's Inbox reports of birthday and address writes that "failed" (the 12-01 trace shows
       each `write_contact` repeated twice for Errol);
     - the 11-28 tool-round-limit ⚠.
   - **Build:**
     - reply claims checked against the turn's tool results;
     - success after a retry reported as success;
     - `write_contact` able to clear a field;
     - a defer that matches no task is refused.
   - QA: ~6 turns on `danny_park`.
9. **Telling Metatron a schedule changed doesn't change it `[DB-1128-01]` (Now 3).**
   - Build: code detection of a schedule-change statement, routing that turn to Logistics with
     the matching event, and the Coordinator/Logistics agent-file lines.
   - Stored-copy refresh and the plan-time contradiction check come second.
   - QA on `mike`: create a test weekly event, then say it "is no longer Tuesday morning, it's
     Wednesday 6pm", check the series moved, and delete it. ~4 turns.

### Built and deployed, never exercised — one QA each

10. **Calendar events carry the place in the location field `[DB-1029-10]`.** Five events since
    deploy, and none named a place. QA on `mike`: one event at a named venue, check `LOCATION:`
    and the leave-for row, then delete. ~2 turns.
11. **The interviewer is shown what was said and not kept `[DB-1126-05]`.** No interview turn has
    run since deploy, for anyone. QA: one Goals Interviewer turn on `danny_park`, then
    `tools.capture --report`. ~2 turns.
12. **The meal habit is never ticked off `[DB-1029-03]`.**
    - The habit exists (created 11-28) but has zero completions in 3 days.
    - First a free read of 11-28 → 12-01 for any meal Mike mentioned.
    - If he did mention one, it's a detection bug. Fix it, then QA on `danny_park`.
13. **A complex one-off chore is swallowed instead of broken down `[DB-0902-04]`.** Large goals
    are met. QA one turn on `danny_park` ("I have to file the mover's damage claim"). If it
    plans steps, remove the item.
14. **Asked about the same "Bill" twice `[DB-0818-05]`.**
    - Failed both halves on 11-28: no question on first mention ("call Marcus" with two Marcuses
      on file), and the answer is never stored (`crm/name_resolutions.json` has never existed).
    - Build: code fix, then QA on `danny_park` with two contacts sharing a name.

### Bigger builds — no human verification needed

15. **A day the user blocks still gets nudges (Inbox 11-30, ×3, the birthday).**
    - A "blocked day" override silences task nudges and check-ins for that day. Extends the
      existing day override.
    - Check first that this does not need `core/scheduler.py`, which is Red.
    - QA on `danny_park`.
16. **Older facts silently drop out of what agents read `[DB-0815-13]`.**
    - Its waiting condition has arrived: `relationships` holds 23 wisdom entries and `work` holds
      19, against `READ_CAP = 15` (`tools/wisdom.py:346`). The oldest are no longer read.
    - Build the retrieval the item already specifies: its own FAISS namespace and the cached
      model singleton.
17. **Agents use tools they were never granted `[DB-1126-09]`, phases 1–2.**
    - Survey the denials, grant or drop each one, keep both routing files at parity, and make
      `check_agent_tools.py` pass clean.
    - Phases 3–4 (the warn window and setting `enforce` on the VM) are Mike's.
18. **No way to sign out `[DB-1029-11]` (Now 7).**
    - A server route that clears the cookie, plus a control in the app.
    - QA in the browser against the local server. The APK rebuild is Mike's.
19. **Suggestions made when they can't be acted on `[DB-0902-03]` (Now 5).** The remaining
    halves, deferral and time of day, for suggestions that aren't saved places. Unit tests now;
    a VM read over the following days to confirm.
20. **Replies take about a minute `[DB-1029-09]` (Now 6).**
    - The largest build here. The handoff is ready
      (`archive/handoffs/2026-10-28-reply-latency-defer-thinking-cache-prompt.md`).
    - The thinking-budget A/B costs live calls. Keep it within the $1 item cap, or bring it back
      to Mike.
21. **The weekly retrospective never says its counts `[DB-0827-09]`.**
    - Three Sundays parked and never voiced, including 11-29 ("12 stated, 2 done").
    - Investigate whether to make it code-guaranteed.
    - Low value. The last thing to pick up here.
22. **On their dates:**
    - the weekly model check `[DB-0901-01]` (12-03);
    - Chorus's hand-edited pricing plus the 01-01 flip check `[DB-0901-02]` (12-15).

**Recommended order:**
1. Free reads first: B-1 to B-3, the A-1.1 sample, and B-12's read.
2. Then B-4 to B-7.
3. Then the two Now bugs, B-8 and B-9.
4. Then QA items B-10 to B-14.
5. Then builds B-15 to B-21, latency last.
6. One deploy request to Mike at the end, not one per item.

---

## C. Needs Mike — ranked by improvement per minute

1. **Seven quick decisions, about 10 minutes, answers only.**
   1. **Removing VPN install from the user's path `[DB-0905-02]`: Tailscale Funnel, Cloudflare
      Tunnel or public 443?**
      - Recommend Funnel: no new vendor, no § Section 0 question, and the existing cert works.
        Its relay rate limits don't matter at two users.
      - **This is also the likely real fix for textless notifications `[DB-1126-01]`**
        (181 of 228 pings). The phone fails to resolve the Tailscale-only name in the
        background, and a public name removes that failure.
      - Once ruled, the build is mine; the APK rebuild is Mike's.
   2. **New contacts: an approval card for every one, or only when a similar name exists?**
      (Inbox 12-01, ×4.)
      - Today it's the second, by design (`tools/crm.py`: a card only when `_dedup_candidates`
        finds a near match). That is why Aaron and Jess got cards and Errol didn't.
      - Recommend keeping near-match-only, and having the reply say "saved" plainly. A card per
        contact would make a 40-contact review a 40-tap review.
   3. **Calendar guests `[DB-1126-08]`.** Recommend staying email-only and closing the item: the
      OAuth route needs app verification, and its 7-day token wall already reversed one
      integration.
   4. **Regional rail `[DB-0818-04]`.** Mark 2 has ended. Either drop it, or schedule a ~20-min
      Darwin registration walkthrough. Recommend the walkthrough, since Southeastern serves
      Greenwich.
   5. **Confirm the A-2 removals** (items 7–12).
   6. **Birthday greetings for special occasions (Inbox 11-30, ×2).** File it as one Later
      feature, or drop it? It overlaps `important_dates` already in the CRM.
   7. **Before I start: B-5 makes a model-visible behaviour change (the clarification hold).**
      Its criterion was pre-set, so recommend go.
2. **The day plan schedules more into the gaps than fits `[DB-1126-03]` (Now 2) + "nothing
   before 09:30, family time" (Inbox 12-01, ×2).** A ~25-minute session on real free-block sizes
   and which windows can take a high-effort session. Missed plans are daily, so this is the
   biggest everyday improvement on the list. The 09:30 rule could be built now, but it belongs
   to the same timing-variables model, so it is decided there.
3. **Security steps on the Mac `[DB-1029-20]`, ~15 minutes.**
   - A passphrase on the SSH key.
   - Confirm the Time Machine disk is encrypted.
   - Confirm 2-step verification on the Owner account.
   - Write down the lost-device drill.
   - The service-account swap needs a VM-stop window. I can prepare that window's steps.
   - Weightier now that Iva's data is on the VM.
4. **The ranking live check `[DB-1126-06]` #4–#5, ~10 minutes spread over ordinary use, by
   ~12-07 (traces roll off).**
   - Five real new tasks, one depending on a public fact, and one thing he loves.
   - Then his word that nothing nagged, and his yes to the passion tie.
   - Gates whether `behind_v2` and protected time ever go on.
5. **WhatsApp: the link screen looks frozen `[DB-1126-02]` (Now 1), plus the walkthrough's 4b
   and M4.**
   - Clean-room work can't be built in a transcript-archived session like this one, so it needs
     its own chat and Mike's phone.
   - It gates Iva's M7 and data-objects phase 4.
6. **Wearables `[DB-1029-05]`.** The research is done
   (`archive/plans/wearable_integration_spec_2026-11-16.md`). A ~20-minute device decision
   unblocks automatic steps, sleep and meals logging.
7. **Headset button on the laptop `[DB-0919-01]`.** ~15 minutes with the buds. The Mac's HTTPS
   cert expires **12-18**, so do it before then or re-mint the cert. Low value; Android works.
8. **Writing tone `[DB-0810-05]`.** Only if not dropped in A-12: Mike BCCs himself on a few real
   emails.

---

## D. Everything else

1. Textless notifications `[DB-1126-01]` (most likely solved by C-1.1).
2. Model temperature `[DB-1126-10]`.
3. Repo scrub `[DB-1126-11]`.
4. Errands batched by place `[DB-1029-06]` (phase 4).
5. Habit-building advice `[DB-1029-07]`.
6. Long audio upload `[DB-1029-08]`.
7. Learning who a sender is `[DB-0905-01]`.
8. Profile-photo contact enrichment `[DB-0826-02]`.
9. Synthesizer wording pass `[DB-0827-06]`.
10. Saving files out of the APK `[DB-0820-02]`.
11. Implausible-instruction check `[DB-0818-09]`.
12. Bulgarian speech in `[DB-0815-02]`.
13. Calendar-failure path `[DB-0910-02]` (waits on a real failure; none since 11-01. It could
    close on its unit tests if Mike prefers).
14. The first monthly signals review `[DB-1126-06]` (12-31).

---

## Counts after, if everything in A is accepted

- **Now:** 7, unchanged until the B builds land.
- **Later:** 45 → about 35.
- **Inbox:** 12 → 0. Four become B items, one becomes a C-2 merge, one is a C-1 question, and
  one is removed.
- **Machine ⚠:** 23 → about 3.

The ceiling is 45.

---

## Results — 2026-12-01, same session

Built locally, tested, not pushed or deployed. One Fable review found nine defects, all fixed in
`aeaef6c`. A Fable verify pass then found a blocked-day regression, an over-eager date rule and
missed standing changes; all were fixed in `c15a56f`, and every scenario is pinned as a test.

### What changed for a user (after Mike's deploy)
1. **A reply can no longer report a write its own tool results contradict.** These three
   shapes, all seen live, are replaced with the true sentence and logged
   (`tools/action_receipts.py`):
   - "the note has been cleared" when nothing was cleared;
   - "deferred X" when the defer named a different task;
   - "it failed" when the retry of that same item succeeded.
   A fourth, "I've set December 8 as the target" with no write carrying that date, is **logged
   only**: the verify pass showed it would rewrite too many true sentences. `[DB-1128-02]`.
2. **A contact field can really be cleared** (`clear_fields`), and **a defer that names a
   different task is refused** while a defer with only a reason goes through. `[DB-1128-02]`.
3. **A stated change to a standing schedule reaches Logistics, by code**, with the instruction to
   update the series or habit or ask, never only a note. One-off and past events are excluded. On
   186 real turns: 2 detected, both genuine. `[DB-1128-01]`, first half.
4. **A blocked day stays quiet** — no task nudges or check-ins. Medicines, a deadline due that
   day, "leave now" alerts and reminders the user asked for still come. The block can be undone.
   `[DB-1201-01]`.
5. **"Which Marcus?" answers are remembered**, from the user's own words only; hedged answers and
   background writes never settle one. `[DB-0818-05]`.
6. **Crowded knowledge subjects return the most relevant facts plus the 5 newest**, and the
   pre-fetch passes the user's turn. `[DB-0815-13]`.
7. **Sign-out** (server route + app control). `[DB-1029-11]`.
8. **A reminder asked for inside quiet hours offers the wake-me card.** `[DB-1029-18]`.
9. **Self-filed log entries drop numbers the user never said.** `[DB-1125-01]`.
10. **The routing-miss log refuses three more "it worked" phrasings** and keeps misses that
    contradict a success claim. `[DB-0902-01]`.
11. **Clarification-hold precondition** (capture carries a held turn), inert until Mike's read.

### Closed today
- `[DB-0902-05]`, `[DB-1126-07]` (bar §2), `[DB-0804-02]`, `[DB-1029-15]`, `[DB-1029-02]`,
  `[DB-1029-03]`, `[DB-0827-03]`, `[DB-1029-14]`, `[DB-1029-10]` (live QA, test event deleted).
- 11 Inbox entries triaged; all 23 machine ⚠ deleted.
- Evidence: `archive/backlog_closed_2026-12.md`.

### Live QA spend
- Five turns: three on `danny_park`, two on `mike` (one event created and deleted).
- About $0.05–0.06 a turn; roughly $0.30 in all against the $5 cap.

### Mike's steps
1. **Push and deploy** (`git push`, then `./deploy.sh`). It covers `core/`, `tools/`,
   `config/agents/coordinator.md` and `static/index.html`. Then **rebuild and sideload the APK**
   for sign-out.
2. **Decisions** (the C-1 list above), plus three new ones:
   - **8.** Should "remind me to call Marcus" ask which Marcus before creating the task, or create
     it and flag the ambiguity? (Recommend: create, then ask.)
   - **9.** Should "no longer relevant" skip this period only, or close the recurring task for
     good? `[DB-1201-02]`
   - **10.** Should the server enforce tool permissions? Phases 1–3 are met; set
     `METATRON_TOOL_PERMISSIONS=enforce` on the VM (2 min). `[DB-1126-09]`
3. **The clarification-hold read:** ~5 min on the VM. `[DB-1126-07]`

### Still open, found today
- A complex one-off obligation is not broken into steps, even on the user's yes. `[DB-0902-04]`
- Reply latency (`[DB-1029-09]`) was not started. It is the largest build and needs its own chat
  from the 10-28 handoff.

---

## Round 2 — after Mike's deploy of `d7e57d1` and his ten answers (same day)

### Mike's answers
1. Funnel, only if secure → a security build and an assessment (a worktree worker); the switch is
   his.
2. A card for every new contact → built (`4ab56ed`).
3. Calendar guests stay email-only → closed.
4. Regional rail → left for another time.
5. ok.
6. Birthdays and festivities → filed as `[DB-1201-03]` and `[DB-1201-04]`.
7. "Show me" → **none of the 7 flagged questions was a question.** The parser read the next line
   when the field was empty, so it is fixed (`fda8998`). Re-measure after deploy before any
   go-live.
8. Create the task, then ask which person → built (`e5b8be4`).
9. Shown as 13 candidate tasks; Mike to decide each one.
10. Enforce → his VM step.

### Built in round 2 (not deployed)
- Every new contact gets a card. An ambiguous person in a task title asks which one.
- The clarification parser is fixed.
- The weekly follow-through waits for the evening close, so it is no longer used up by the morning
  brief (`1094190`).
- **A corrected reply is now saved** (`9298837`). Before this, every reply corrected after it
  streamed vanished from history and reload.
- **"Forget that" works** (`a11e474`). No agent could remove a remembered fact, so the reply
  claimed it had.
- The latency handoff is brought up to date.

### Live QA on the deployed build (8 turns on `danny_park`, 5 on `mike`; spend ≈ $0.6)
- **Pass:**
  - a note cleared for real (`clear_fields`, "Cleared: notes.");
  - a defer that named no task was answered honestly;
  - a blocked day was recorded (`what: blocked`);
  - a stated weekly change moved the series (same uid, now Wednesday). Test series deleted.
- **Found, and fixed this round:** the corrected reply that was never saved; "forget" claimed but
  impossible.
- **Found, left for Mike** (observations, not filed):
  - the cleared contact note survived as a separate remembered fact;
  - on the blocked day, the Marcus call was moved to Thursday unasked (it was said in the reply);
  - the Coordinator filed a "defer capability" build request although defer exists;
  - the moved series kept a Thursday start date, so some calendars may show one stray occurrence;
  - one test fact ("test pottery class moved…") remains on `mike` until the new forget tool is
    deployed. Ask Metatron to forget it then.
