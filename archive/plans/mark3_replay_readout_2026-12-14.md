# Mark 3 pre-0 replay test — the read-out (plan § 3; D15, D46, D52), 2026-12-14

**The answer.** **Mark 3's core bet holds on this replay.** One light model call, given context
built by code, made about **a third as many wrong or consequential statements as Mark 1's chain
of agents** on the same 150 real messages:

| | Wrong or consequential per 100 replies (95% range) | Ratio to Mark 1 |
|---|---|---|
| Gemini 3.8 Flash | **24.0** (17.3–31.3) | **0.36** (0.25–0.50) |
| Gemini 4 Hydrogen | **23.3** (16.0–31.3) | **0.35** (0.23–0.50) |
| Mark 1, as it actually replied | **66.7** (52.0–82.0) | — |

Both candidates pass D52's bar (no more than Mark 1) by a wide margin. That holds under every
sensitivity cut below; the worst-case ratio is 0.44. **The two candidates cannot be told apart
on errors. Recommend Gemini 3.8 Flash as the light model** (plan § 19, call 2: "whichever passes
at the lower counted cost"). It is about 13% cheaper per reply, has the faster first words when
Vertex is quick, and makes fewer errors from the stand-in context.

**Time to first words is not settled.** It drifted widely across the night (below). The VM probe
at an ordinary hour, which waits for Mike, is what settles it.

**Round 2 (Mike, 12-15: "test an even lighter model to find the sweet spot"): 3.8 Flash is the
sweet spot.** Gemini 3.5 Flash-Lite is the only lighter Gemini tier on Vertex. Judged blind
beside Flash and Mark 1 on the same 150 messages:
- it made **twice Flash's errors** (37 against 19 per 100; the paired difference is +19, 95%
  range +9 to +28);
- it made **three times Flash's consequential errors** (27 against 9);
- **28% of its replies need a correction,** against 12%.

It saves about $0.012 a reply, roughly $6 a month for Mike. It still beats Mark 1 (0.53×). See
§ Round 2 below.

**Mike's blind 40 is ready** in `backups/mark3_replay/blind40/` (git-ignored). It is the pack,
a marking sheet and a separate key. **Nothing from the replay is acted on until his 40 calibrate
the judge** (W1, about 2 h).

---

## What was run

- **The set.** 150 real messages from the 12-14 pull: all 37 of the second user's (11 chat and
  26 first-interview turns) and 113 of Mike's 271, sampled with a fixed seed. The window was
  11-14 → 12-14; proactive openings were not replayed.
- **The call.** `assemble` (code) → `reply`, on each model, through Vertex, streamed from the
  Mac.
  - Mirror light's first draft is `scripts/mark3_replay/mirror_light_draft.md`, with the Mark 3
    constitution text as the system prompt.
  - Thinking level was LOW for both models. Hydrogen refuses a thinking budget, so the level is
    the one setting both accept.
  - No explicit cache was created.
- **The judge.** Ten Opus 5.5 workers, each judging 15 messages, **blind**. Each message's three
  replies (both candidates and Mark 1's real one) were shuffled, formatting was stripped, and
  each reply's recorded actions were shown in one shared vocabulary. Instructions are in
  `scripts/mark3_replay/judge_instructions.md`.
- **The harness** was built by Opus 5.5 and reviewed by Sonnet 5.5 before any spend. The review
  found one blocker: the context was being built from the moment Mark 1's turn **ended**, so it
  included the tasks Mark 1 had just made from the same message. That was fixed by keying every
  filter to the message's arrival time. Five should-fix items were also fixed.

## The numbers

| | 3.8 Flash | 4 Hydrogen | Mark 1 |
|---|---|---|---|
| Consequential per 100 (95% range) | 12.0 (6.7–17.3) | 14.0 (8.7–20.0) | 35.3 (25.3–45.3) |
| Replies with any issue | 23% | 21% | 49% |
| …of which caused by the stand-in context (per 100) | 7.3 | 10.0 | 10.7 |
| Failed replies (empty or "couldn't finish") | 0% | 0% | 1.3% |
| Replies needing a revision | 11% | 13% | 32% |
| Needed a code-derived fact and lacked it | 9% | 11% | 15% |
| Voice flags (of 150) | empty cheer 24; more than one question 6; padding 4; repeat 4 | empty cheer 9; more than one question 4; padding 4; repeat 3 | more than one question 28; process leak 20; repeat 13; padding 9; register jump 3 |
| Time to first words, Mac, p50 / p95 | **5.1 s / 26 s** | **5.5 s / 30 s** | not streamed: whole turn p50 **56 s**, p95 124 s |
| Cost per reply at 2027 rates (counted tokens) | **$0.0153** | **$0.0177** | — |
| Median prompt / reply / thinking tokens | 9,728 / 131 / 0 | 9,724 / 108 / 381 | — |

**Sensitivity cuts.** All are paired on the same messages.

1. **Mark 1's saves forgiven.** Mark 1's saves (logs, lists) were hidden from the judge to keep
   it blind, so a true "added to your list" could be scored as unbacked. Forgiving every such
   issue on a turn where Mark 1 really made a save (18 issues) puts Mark 1 at 54.7 per 100. The
   ratio then becomes 0.44 for Flash and 0.43 for Hydrogen.
2. **Traced chat turns only** (121 messages): Flash 27.3, Hydrogen 24.8, Mark 1 77.7.
3. **The untraced interview turns** (29 messages; Mark 1's actions unknown): Flash 10.3,
   Hydrogen 17.2, Mark 1 20.7.
4. **Without the stand-in's errors:** Flash 19.0, Hydrogen 14.0, Mark 1 64.5 (traced turns).
5. **By user:** Mike's messages (113): Flash 28.3, Hydrogen 26.5, Mark 1 77.9. The second
   user's (37): Flash 10.8, Hydrogen 13.5, Mark 1 32.4.

**What the errors were.**

- **Mark 1:** a "done" it had not done (30), a wrong fact (35), and a request quietly not acted
  on (7).
- **Each light model:** about 6 unbacked "done"s, about 15 wrong facts and 2 dropped requests.
  The light models' unbacked "done"s are almost all promises wider than the intents committed
  ("clearing the rest of today" when one task was deferred). The draft's honesty rules hold for
  past-tense claims but not yet for scope.

## Where each model sits against D52's bar

**Both pass outright.** The bar is no more than Mark 1's rate; 1.0–1.5× goes to Mike; above
1.5× after one revision of the draft means stop or redesign. The upper end of each 95% range is
0.50× Mark 1. No revision of the draft is needed to pass. One is still worth making, for voice
(below), before phase 2's re-run (2.13).

## Time to first words (Mac, labelled — the VM probe waits for Mike)

| | p10 | p25 | p50 | p75 | p95 | under 2 s | under 4 s |
|---|---|---|---|---|---|---|---|
| 3.8 Flash | 1.2 s | 1.4 s | 5.1 s | 11.5 s | 26 s | 35% | 46% |
| 4 Hydrogen | 2.4 s | 3.3 s | 5.5 s | 15.1 s | 30 s | 6% | 36% |

The median moved from block to block across the run (Flash, per 30 calls: 9.6, 13.7, 4.8, 2.9
and 5.9 s), so most of the spread is Vertex's own load late at night in the UK, not the
prompt. When Vertex is quick, Flash answers in about 1.2–1.5 s and Hydrogen in about 2.5–3.5 s,
because Hydrogen always thinks first: a median of 381 thinking tokens, against 0 for Flash at
LOW. **p95 over 4 s is flagged for voice (RS17), not a stop.** The design's hold line (§ 2) is
what covers a slow first word. Mark 1 never streamed: its whole turn took a median of 56 s, so
`[DB-1029-09]` ("replies take about a minute") is confirmed and is what the light call
replaces.

## The heavy call, revisions and code-derived facts

- **Heavy share.** The judge marked **6.7%** of messages as needing more than a direct reply.
  The light call flagged itself heavy on **2.7%**, and it caught only 1–2 of the judge's 10.
  **The light call's own flag is not a safety net.** The depth estimator must err heavy (design
  § 2 note 2), and the replay gives it its starting bias: route at least the ~7% the judge
  marked. Those were re-planning a day, interview turns that open a large goal, health and
  conflicts between commitments.
- **Revisions.** 11–13% of light replies would need a follow-up correction, against Mark 1's 32%.
- **Code-derived facts.** 9–11% of light replies needed a fact code could supply exactly. See
  the next section.

## Which facts `assemble` must supply

From the judge's "context missed" lists (on 37% of messages), the light call's own "facts
wanted" (on 16–17% of replies) and the code-fact flags, in order of frequency:

1. **The state as of now, not as last saved.** A task already done, an event already deleted, a
   goal's status on that date, a schedule change the user made since. The largest class, and
   most of the stand-in's own errors. In Mark 3, the journal-keyed record (1.5) supplies it.
2. **People resolved, not just named.** Relationship (a child recorded as a friend), the
   spelling the record holds, two contacts with one first name, and whose event it is (an
   appointment belonging to the partner).
3. **The calendar with attendees and recurrence.** Who an event is for, recurring blocks, and
   shared-calendar entries. The stand-in had only the "raised once" ledger.
4. **The live environment (M8).** Location, weather, transit times, opening hours.
5. **Attachments.** Photos and screenshots the message refers to; the replay passed none.
6. **Date arithmetic and profile facts by code.** The weekday of a date, "next Wednesday", "it's
   your birthday today".
7. **Standing agreements from older conversations** ("pause X until mid-January"). These are
   M2's standing instructions, loaded always.
8. **Mail awaiting a reply.**
9. **In a goal interview, the interview's own previous turns.** Here this was partly a replay
   artefact: for untraced turns, the harness estimated arrival as two minutes before the
   exchange ended, so several of the second user's immediately preceding interview answers
   fell outside the recent-turns window.

## What the stand-in context missed

The stand-in context was today's stores, filtered by timestamp to each message's moment where
a store has one. It caused **7–10 of the light models' 23–24 issues per 100**: about a third of
their errors, and about two-thirds of the gap between them. It cannot rewind stores without
timestamps (goals, profile, contact cards) or a task closed and reopened. It has no calendar
attendees, no attachments and no live context. Every class above is something phase 2's real
`assemble` is designed to have, so **the replay understates Mirror light, not overstates it.**
Phase 2's re-run (2.13, with the settable clock) measures the real thing.

## Explicit against implicit caching (counted tokens)

- **Implicit caching did not fire.** It produced 0% hit for Flash and 0.6% for Hydrogen. That
  held even though every call for one user shares a **6,070-token** identical prefix (system
  prompt and the user's standing block, 63% of the prompt).
- **Explicit caching of that prefix** (3.8 Flash at 2027 rates; above the 4,096-token floor,
  trap 6):
  - It saves $0.0082 per call.
  - It costs $0.0061 per hour the cache lives, so it breaks even at about 0.74 calls an hour.
  - At this month's volume, Mike's ~17 light calls a day (messages and openings) held over a
    16-hour day net about **+$0.04 a day**.
  - The second user's (~1–2 a day) would **lose** money.
- **What is cacheable, by size (Mike asked, 12-15):**
  - Mirror light's own system prompt (the constitution and the draft) is **about 3,000 tokens,
    below the 4,096 floor** for explicit caching. Alone it would need `_pad_for_vertex_cache`.
  - With the user's standing block, the per-user prefix is about 6,070 tokens (Mike) and 5,150
    (the second user), so it is eligible, but it needs one cache per user.
  - **Size is not what stopped implicit caching.** On the same prefixes, Flash-Lite hit on 29 of
    167 calls (median about 4,080 tokens cached) and Hydrogen on 3 of 150; **3.8 Flash on 0 of
    150.**
  - Two possible causes. Round 1 alternated Flash and Hydrogen calls, while Flash-Lite ran back
    to back. Or 3.8 Flash does not cache implicitly on `global`. Five back-to-back Flash calls
    with the same prefix (under $0.10) tell them apart; this joins the VM probe.
- **Recommendation: no explicit cache for the light call at today's volume.** Re-price it in
  phase 2 with the heavy call, which shares the prefix. Hydrogen has no explicit caching.

## Cost

- **Per reply at 2027 rates:** Flash $0.0153, Hydrogen $0.0177. At Mike's ~17 light calls a
  day, that is **about $0.26 a day on Flash**, inside the plan's Mirror figure of $0.50–0.80 per
  user per day, which includes the heavy call.
- **The Vertex actually spent:** 302 calls (2 errors).
  - **$6.41 counted against the $15 stop.** That figure is pessimistic: Flash at list price,
    Hydrogen at spend_guard's dearest default, each error at $0.20.
  - **$4.95 at 2027 list prices.**
  - **About $3.80 on December's bill,** an estimate: Flash is still half price until 01-01. It
    appears in the billing export within about a day.
  - **Both rounds together:** 469 calls; **$7.01 counted against the $15 stop**; $5.56 at 2027
    list prices; about $4.40 on December's bill.
- **The judge** is Claude Code tokens (ten Opus workers, about 1.4M tokens): see the session's
  cost note.

## Round 2 — a lighter model (12-15, at Mike's ask)

**Candidates considered,** from the weekly availability record (`[DB-0901-01]`, 12-04 and 12-11
runs) and the 12-04 pricing (log § 12-04):

| Candidate | Verdict | Why |
|---|---|---|
| **Gemini 3.5 Flash-Lite** | **tested** | the only Gemini tier lighter than 3.8 Flash callable on Vertex `global`; 5× cheaper input, 3× cheaper output; already the fleet's bulk tier and priced in `spend_guard.yaml`. Old Build refused judgement work on this tier for its variance, and the replay is where that is measured |
| 3.8 Flash at thinking MINIMAL | not run | Flash already thinks 0 tokens at LOW, so there is nothing to save |
| Gemini 4 Neon or Carbon | not run (light) | 2–4× Hydrogen's cost, and Carbon took 25 s to say "OK". They are candidates for **Mirror heavy** (plan § 19 call 3, phase 2), not light |
| Gemini 4 Argon | unavailable | 404, "no longer available to new users" |
| Local `qwen3:14b` (Ollama) | proposed, not run | $0 per call, and it is the north star (private hardware). But a ~10k-token prompt on the Mac likely means tens of seconds to first words. It would need a small free probe (about 20 messages) with the Mac kept awake, and the handoff barred Ollama. Mike's call |
| Partner models in Model Garden (non-Gemini) | not run | outside § 0's clearances, which name Vertex Gemini |

**Results, judged blind beside Flash and Mark 1:**

| | Flash-Lite | 3.8 Flash (judged again) | Mark 1 (judged again) |
|---|---|---|---|
| Wrong or consequential per 100 (95% range) | **37.3** (28.7–46.7) | **18.7** (12.7–25.3) | 70.7 (57.3–84.7) |
| Consequential per 100 | 26.7 | 9.3 | 31.3 |
| Ratio to Mark 1 (95% range) | 0.53 (0.41–0.67) | 0.26 (0.18–0.37) | — |
| With Mark 1's saves forgiven | 0.67 | 0.33 | — |
| Needs a revision | 28% | 12% | 33% |
| Empty cheer (of 150) | 32 | 19 | — |
| Time to first words, p50 / p95 (Mac; a later hour than round 1) | 2.3 s / 5.6 s | (round 1: 5.2 s / 26 s) | — |
| Cost per reply at 2027 rates | **$0.0036** | $0.0153 | — |
| Implicit cache hit | 12% of input | 0% | — |

- **Paired, within round 2,** Flash-Lite minus Flash is **+18.7 per 100 (95% range +9.3 to
  +28.0)**. The gap is real, not judge noise.
- **The judge is repeatable.** Judged again blind in round 2, Flash scored 24.0 → 18.7 and
  Mark 1 66.7 → 70.7. The judges agreed on whether a reply had any issue on 91% (Flash) and 84%
  (Mark 1) of messages.
- **Latency.** Flash-Lite's faster first words are partly real: it streams sooner. They are
  partly the hour, since round 2 ran later at night, when Vertex was quieter. Only the VM probe
  compares like with like.

**The sweet spot: 3.8 Flash.** The saving is about $0.012 a reply, roughly $6 a month at Mike's
volume. It buys three times the consequential errors and twice the corrections. The cheaper
lever is the **prompt, not the tier**. About 63% of each 9.7k-token prompt is the standing
block, and the usual-day file alone is up to 6,000 characters. Phase 2's `assemble`, loading by
relevance (2.3), should cut cost more than a lighter model would, with no quality loss. Re-run
Flash-Lite only if a "none" depth (plain acknowledgements) is ever split out: there, its error
rate may not matter.

**Vertex for round 2:** 167 calls, $0.61 counted. 17 calls ran twice when a resume overlapped
the run's tail (about $0.06); the analysis uses one reply per message.

## Decisions this puts to Mike (each at W1, after his blind 40)

1. **The light model: Gemini 3.8 Flash** (recommended). It ties on errors with Hydrogen, is 13%
   cheaper, is faster when Vertex is quick, and has fewer stand-in errors. Flash-Lite, the only
   lighter tier, doubles the errors for a third of the price (round 2).
2. **Any design change before step 0: none needed.** Two drafting notes for Mirror's file
   (2.1, W6):
   - **empty cheer** is the commonest voice miss on Flash (24 of 150), against "no empty
     cheer" in the draft. Firm up that guidance.
   - **promises wider than the intents.** Add a line: say only what the committed intents do.
3. **The depth estimator's starting bias:** route heavy whenever the judge's heavy classes
   appear, since the light call's own flag catches only 1–2 in 10.
4. **Whether to stop (D35):** no. The bet holds, at about a third of Mark 1's error rate.
5. **The VM latency probe** (about 20 messages, under $1): run at an ordinary hour to settle
   time to first words. Mike's to trigger (plan § 3).

**Files.** Harness: `scripts/mark3_replay/` (Green, tracked; no data). Data, replies, judge
notes, the aggregate (`aggregate.json`) and the blind 40: `backups/mark3_replay/` (git-ignored,
D57).
