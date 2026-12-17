### 2026-12-16, second (Mark 3 Pre-0 closes: W1's blind 40 stopped after 11 items (D64), 3.8 Flash chosen, the VM probe settles latency and caching, consent v2 approved with acceptance registered directly; Mike's time is screened before it is asked for, in every project (D65))

**Incoming:** the 12-15 primer pointed to Mike's walkthrough
(`archive/handoffs/2026-12-15-mark3-mike-actions-walkthrough-prompt.md`): W1 (the blind 40), the VM
probe, W1a's consent texts, the reset list and the four test failures. Opus 5.5, high effort, Mike
present. WhatsApp phase 2 closed in a parallel chat (§ 12-16 first).

**1. W1: the blind 40 stopped after 11 items (D64).** Mike marked items one at a time. After item 6
he asked what the exercise was for. My rubric pushback had been "largely semantic" and missed his
question: was promised work delivered? A Fable check agreed: stop. **Two things believed earlier
turned out wrong:**
- the worst-case ratio was 0.44. The forgiveness cut keyed only on Mark 1's saves; backlog
  filings had been dropped as bookkeeping (`build_set.py:34`), yet the judge scored "logged on the
  backlog" as a false done. Deleting all 30 of Mark 1's false-done flags gives **about 0.51**,
  still far under the bar of 1.0;
- I said delivery becomes observable in phase 2. In fact 2.11's test mode runs executors dry, so
  phase 3 is the first point. I had also told Mike the judge doesn't score backlog claims. It
  does, and against Mark 1.

He then checked the judge-clean Flash replies yes/no:
- four fine;
- one scope miss;
- one poor (an end-of-day reflection read back with cheer, nothing logged).

**The judge has no line for unprompted duties** (a standing habit's log, a named person, the
natural follow-up). Mike: inconsequential here; it surfaces through use. Calibration moves to 2.13,
and delivery is checked at phase 3. Rejected: finishing the 40, since 3–4 more Mark 1 items cannot
bound the judge; and re-judging the 150 now (about $5–8, outside the session's model-call limit).

**2. W1 rulings (Mike, as recommended):**
1. 3.8 Flash. "The models will continue to change", so it is re-picked at 2.13.
2. No design change; three drafting notes added from the marks.
3. The depth estimator starts biased heavy.
4. Continue.

**3. The VM probe, 25 calls, $0.34:**
- first words p50 **1.5 s**, p95 **13 s**. 4 of 20 calls stalled 7–14 s with the whole reply
  arriving at once, so it is Vertex queueing. Flagged for voice, not a stop;
- **implicit caching fires on 3.8 Flash** (79% cached, 5 of 5). The replay's 0 of 150 came from
  the run. Mirror's prompt goes stable-first, with no explicit cache (§ 19 call 4).
- The prompts were copied to the VM's `/tmp` and deleted on both machines.

**4. Mike's time (D65).** Mike asked for a screen on developer time. An Opus xhigh review
(`mark3_mike_time_review_2026-12-16_opus-5-5.md`) was verified by Fable (`…_verify_…_fable-5-2.md`):
about 40–48 h fell to about 30–36 h. **Mike: the 17 pending decisions (C3–C19) are put to him as
their work comes up, not now.** The mechanism has four layers:
1. a pointer on each plan row;
2. `.claude/rules/mike-time.md` (the screen with Fable's four fixes; ceiling 90);
3. one line in root `CLAUDE.md` plus a rules-index row, paid for by two merged lines;
4. reset steps 1 and 4 carry its paths.

**Then Mike made it global:** "anytime CC wants the developer it should first ensure that … their
attention is both needed and the outcome is valuable." It is now `~/.claude/CLAUDE.md` § The
Developer's Time, plus a Plan Mode budget line. **Tested:** a fresh Opus agent asked only to draft
W2 raised C3 first and used the four-field steps. It also found that D48 needed acceptance before
the window, while the only deploy sat inside it.

**5. W1a consent (Mike):**
- wording approved, with "for a while" struck. It was true only of the safety copies and backups;
  transcripts and replay sets have no expiry;
- the second user accepted verbally, all three scopes. Both acceptances are registered via
  `seed-consent` at the window;
- the re-ask prompt and rulings A/B move to phase 6, so step 0 needs no extra build or deploy.

**Also:** step 3 (local probe) skipped. The four test failures go to 1.2. The reset list is
confirmed at the reset.

**Cost:** about $16 Opus main, about $9 in four agents, $0.34 Vertex. **Commits:** `e3090bc`, and
this close-out. **Nothing deployed.**

