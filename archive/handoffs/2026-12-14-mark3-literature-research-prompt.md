Model: Opus 5.5, high effort, leading — the judgement is in the synthesis. Searching and reading fan out to Sonnet 5.5 subagents, which are cheaper and do not need to judge.

# Mark 3 — literature research

**Web access is lifted for this session only, for reading the literature (Mike, 12-11 and 12-14).**
It is a lift for reading the web, not for sending anything to it: **no search query or fetched page
request may carry anything personal or about the project** — never Mike's name, family, the
project's name, its code, its data, or a description of the product. Generic questions only. No
Artifact publishing. No code, config or agent-file edits.

## Read first
1. `archive/plans/metatron_flow_chart_2026-12-13.md` — the Mark 3 design from the 12-13/14
   discussion: § 10 (decisions 1–44), § 11 (the topics below, as first listed), § 12 (units of
   capability) and the terms table at the top.
2. `archive/plans/metatron_intent_architecture_discussion_2026-12-11.md` — § 2 (the intent), § 4.2
   (Mirror and Sibling), § 4.4 (measures), § 4.7 (literature and experts).

## The goal
Build the literature base Mark 3 needs, and say for each design decision marked "pending research"
whether the evidence confirms it, changes it, or leaves it open. The design is for the big picture —
users ending up more content — so read for what changes design, not for completeness.

## Topics, in priority order (decisions they bear on in brackets)
1. **Data structure precedent** — personal knowledge graphs; controlled vocabularies vs free tagging
   and how synonymous tags are reconciled (preferred and alternative labels, as in SKOS); entity
   resolution (recognising one person across sources); type systems (schema.org, Wikidata); lists
   as stored data vs views built on demand. [decisions 18–22]
2. **Life areas, in depth** — what a good life holds (flourishing — e.g. VanderWeele's domains —
   PERMA, Ryff, WHOQOL, the OECD dimensions, others) **and** everything a life needs kept running:
   admin, money, home, the whole contact network including business contacts and acquaintances,
   community. Which taxonomy, if any, covers both halves. [§ 6 of the chart file; decision 21]
3. **Sibling's toolbox** — diagnosing why a behaviour isn't happening (COM-B, the Behaviour Change
   Wheel); the behaviour-change technique taxonomy; matching technique to diagnosis; learning what
   works for one person over time. [§ 5; § 12's motivation unit]
4. **Wellbeing measures and reliable self-report** — instruments (e.g. WHO-5, life-satisfaction
   scales, experience sampling); how often, and in what form, people give dependable feedback —
   frequency, length, single items vs instruments, fatigue. [decision 31]
5. **The Google and Apple data ecosystems** — what each exposes and how (APIs, exports, consent
   flows), the two tracks most users arrive on, and sync models (one way in with a private layer,
   or writing back). [decisions 29–30]
6. **Onboarding** — activation, the novelty curve, early "aha" moments, first-month retention, and
   helping someone succeed at something they have failed at before. [decisions 29–30]
7. **How disclosure to an AI changes over time** — is openness highest early; when do people begin
   curating what they say? [decision 29]
8. **How friendships deepen and what a good friend knows** — social penetration theory, reciprocal
   self-disclosure, responding to good news, escalating questions. [§ 6, curiosity]
9. **Learning a person's preferences** — comparison-based ranking ("A over B"), preference
   elicitation, recommending for one person from a small history. [decision 22]
10. **The push toolbox and related practice** — habituation, motivational interviewing,
    implementation intentions, commitment devices, temptation bundling, friction and defaults,
    fresh starts, social accountability, timing to readiness, self-determination theory (record
    § 4.2, § 4.7).
11. **Two-speed agent designs** — the Talker–Reasoner architecture (DeepMind, 2024) and similar
    designs where a fast layer converses while a slow layer reasons. [the light/heavy Mirror]
12. **Response latency** — in conversation and with software (Miller 1968; Card et al. 1991; Nielsen
    1993; Stivers et al. 2009; Gnewuch et al. 2018 — cited from memory, verify each). [§ 2]
13. **Anchoring, and how judgement avoids it** — updating on evidence, considering the opposite.
    [§ 5 rules 3–5]
14. **Single-person experiments** (n-of-1 trials) — for the ritual A/B test and judging pushes.
    [decision 12 of § 10; § 5]
15. **Julian Jaynes's bicameral mind as a design model for Mirror** — keep its scientific standing
    (widely contested as a history of the mind) apart from its use as a model: a guiding voice the
    person experiences as outside themselves.

Not in scope here: ideal customer profiles (a separate chat), and current practice for CLAUDE.md
files (the reset session reads the Claude Code documentation under its own lift).

## How to work
1. **Prefer primary sources and systematic reviews.** For each claim, note the strength of the
   evidence (meta-analysis, randomised trial, observational, expert opinion), whether it has
   replicated, and whether it is contested.
2. **Fan out by topic** to Sonnet 5.5 subagents for searching and reading; synthesise yourself.
3. **Mark anything that would change the design "pending expert review"** (record § 4.7: experts are
   available for big-picture direction).
4. **Budget:** roughly $40–120 for the whole set. Stop and report if a single topic passes about $15.
   Report spend from what the session-tokens hook prints, not from an estimate.
5. Run `python3 ~/.claude/tools/archive_chats.py` after each batch of topics returns, and before you
   start synthesising.

## Output — a depository that survives the reset
Write under `docs/research/` (outside `archive/`, which the reset takes out of reach):
1. `docs/research/README.md` — the index: each topic, its file, one line on what it found.
2. One file per topic: `docs/research/research_<topic>_<YYYY-MM-DD>.md` — what the evidence says
   and how strong it is; what it means for Mark 3, naming the decision it confirms, changes or
   leaves open; questions to put to an expert.
3. Per topic, a sources list: citation, link, open access or not, one-line takeaway.
4. `docs/research/sources_wanted_not_accessible_<YYYY-MM-DD>.md` — each source wanted but not
   reachable, with what it would add.
5. `docs/research/summary_for_mike_<YYYY-MM-DD>.md` — one page: decision by decision, confirmed,
   changed (with the recommended change) or still open.

Close the session with `/archive`.
