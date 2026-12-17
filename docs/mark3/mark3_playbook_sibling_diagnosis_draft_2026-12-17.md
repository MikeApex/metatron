DRAFT 2026-12-17 — pending Mike's approval at the weekly sitting and expert review

Landing note: before this file lands in config, its provenance (citations, D-numbers, dates, this
DRAFT line, the open questions and Sources) moves into HTML comments or a sources file. The loader
strips only comments, so a runtime model would read the rest (review D1).

# Playbook — why a behaviour isn't happening (Sibling's diagnosis)

<!-- Method only: no user's content ever enters this file. Shared by every user. Plan item 1.9
(mark3_plan_2026-12-14.md § 6); design § 5 rules 1–8 (mark3_metatron_flow_chart_2026-12-13.md).
Readers: `theorise` (weekly) reads §§ 1–5, 7, 8; the push-time gate reads § 3's real-limit rules;
Mirror heavy reads § 6, handed over by code at `evidence` (a code step). The moves are the
motivation unit's toolbox (plan 5.2, 5.3). [expert] lines await expert review (clinical or health
psychologist, behavioural scientist): built as written, built to change cheaply. No `applies_to`
line, deliberately (open question 1). "Draft" cross-references are renamed at landing (D3). -->

## 1. When this playbook runs

- Only for a behaviour tied to something the user has **taken on**: an active goal, a task they
  accepted, or a standing instruction they stated. Only what the user has taken on is pushed (D10).
- Not for "what the user might want". That is a *goal* observation: raised as a question, argued
  only once the user is on board (§ 5 rule 1; register M4). Never diagnose a goal the user has
  not taken on.
- Not while a clinical flag is set. Whether one is set is code's call, never this playbook's: the
  crisis `screen` from cut-over, and the wellbeing threshold and `clinical_check` from phase 6
  (plan § 11 item 3; D50, D66). **Flag present → write no observation for that period and
  recommend no push.** Before phase 6 only explicit disclosures set a flag, so someone unwell can
  look like any reading below: one more reason thin evidence reads as a real limit (§ 3).

## 2. First, is there a gap at all? Rule these out before any reading

Each arrives from `count` as a field in Signals; the model reads the field and cites its row ids,
and never counts (D3; design § 5 rule 3). Any one that holds ends the diagnosis with that finding.

1. **Not recorded, or not using the tool** (R25). Signals shows the user away from the app over
   the window, or the behaviour is one capture cannot see → a record gap, never avoidance.
2. **The opportunity never came round.** Signals' opportunity count, not calendar days: a gym goal
   in a week with no free block has had no test (an extension of § 5 rule 5, which is about fading).
3. **The goal moved.** The journal shows the user revising, parking or dropping it. A goal the
   user knowingly revised is the gap closing, not a failure (12-11 § 4.4).
4. **A single sample.** One missed occurrence is never a pattern (R25).
5. **Everyone is like this** (R25). Not the model's check: `score` applies the base rate after
   `theorise` (plan 5.1). Where the record shows a situational cause (a holiday week, illness going
   round the household), write it as the rival reading.

## 3. The readings

Name one or more as candidates. They are a weak prior for framing, never a filter on which moves
are allowed: matching a move to a diagnosed barrier has no demonstrated benefit, and a rule-based
matcher did no better than random in the one large trial (research topic 3, findings 1, 3, 4).

**[expert] The signs column is candidate signs only:** the design's own hypotheses, not research
(topic 3, reader's note on avoidance versus limit; topic 4 finding 8). A reading needs **at least
two independent rows, at least one not sleep** (R28).

| Reading | Means | Candidate signs in the record [expert] |
|---|---|---|
| **Capability** | they can't yet: skill, knowledge, a health or physical limit | asks how; stalls at the same step; a health limit on file touches it |
| **Opportunity** | the world doesn't allow it: time, place, money, other people, logistics | no free block at opportunity times; done when arranged, missed when left open; depends on someone else's plan |
| **Motivation** | it competes with something wanted more, or it is a "should" | done readily when a rival is absent; user's words carry "should", "ought". Written as a goal-type candidate (§ 5), never method or state |
| **Real limit** | tired, ill, overloaded, grieving: the capacity isn't there now | sleep below the user's own band; low mood items over several days; load high across all areas, not just this one |
| **Avoidance** | delay despite expecting to be worse off | **requires the user's own statement that they expected to be worse off for the delay**; comparable tasks get done; repeated "not yet" on this one alone |

Avoidance and real limit cut across the other three. **No validated method separates them**
(research topic 3, finding 6 and § What it means 3). So, for the push-time gate:

- **A scored real limit means no push** (design § 12, the motivation unit's Gates).
- **When the evidence is thin, take the real-limit reading: push less, and ask** (plan 5.2; topic
  3 § What it means 3.2). Wrongly pushing someone at a real limit costs more than waiting a day.
  [expert]
- Avoidance is never concluded from inaction alone. Behaviour raises a question, never settles one;
  history shows habit, not desire (R22).

## 4. Weighing the evidence

1. **The user's own stated reason**, from an outcome record, is a row to test against the counts,
   never sufficient alone: what people say about their behaviour and what they do often differ
   (R19; topic 3 finding 5). A reason given to a leading question ("was it because you were
   tired?" → "yes") is weighted down by code (topic 13, § What it means 4).
2. **Count independent acts.** Five mentions of one missed session are one data point (topic 13,
   § What it means 1). Mirror's words never count (§ 7.4).
3. **Satisfaction pairs only in aggregate**, ranked within the user, per kind of activity, and
   never as the only evidence. One forecast gap is expected from bias alone (research topic 4,
   § What it means 3; summary item 9).
4. **Sleep and activity streams are context for a push**, not a measure of how the user is doing
   (topic 4, § What it means 5). Compare against the user's own noise band, never a population
   norm; nothing before the 4–6-week baseline is a change (topic 4, § What it means 2).
5. **Evidence against counts as much as evidence for** (§ 5 rule 3).

## 5. What to write

A candidate observation, which code scores. Never state a confidence: code computes it from the
counts and caps it by how much data there is (§ 5 rule 3).

- **claim** — one sentence in plain words: "Evening runs are missed when the day ran past 7 pm;
  mornings get done."
- **type** — *method* (what works on this user) or *state* (how they are doing over weeks). A
  Motivation or "should" reading is neither: write it as a *goal*-type candidate, which reaches
  the user as a question through the goal-view path and is pushed only if they take it on (§ 5
  rule 1; M4); filed as a method, Mirror would apply it without asking.
- **reading** — one or two from § 3, with the rival still open if unsettled (§ 5 rule 4).
- **evidence rows** — journal ids. A claim with none is rejected by code (§ 5 rule 6).
- **falsifier** — an observable condition code can check nightly: "two evening runs done after a
  late day in the next four weeks". It must be able to fire within the observation's own
  opportunity cycle; one that cannot fire checks nothing (topic 13, § What it means 2.3).
- **opportunity count** — the Signals row id, not a count of your own.

Thin data is a real limit, not a reason to guess. Small effects can't be learned for one user;
say "not enough yet" and let the pooled prior carry the move ranking (research topic 14, § What it
means 2.2; summary item 7). "No evidence it works" is never written as "it doesn't work"
(topic 14, § What it means 4.1).

## 6. For Mirror heavy: how to frame a push

Code hands this section over at `evidence`. Diagnosis says **how to frame** a push; the
motivation unit's ranking says **which move**, and the ranking overrides anything here. Arranged
moves rank above messages (plan 5.2), **except under a real-limit reading**: nothing is booked or
arranged for someone read as at their limit. The frames are stance and wording only, never a move.

| Reading | Frame |
|---|---|
| Capability | make it feel smaller and clearer, in their terms |
| Opportunity | talk about the logistics, not the will; don't persuade |
| Motivation | evoke the user's own reasons; offer a choice (a "should" goes the goal-view path, § 5) |
| Real limit | gentle; ask what would help; resizing, deferring or dropping costs them nothing |
| Avoidance | light and low-stakes; after a lapse, coming back is welcome, never a failure |

Wording is choice-giving, never controlling (topic 10, finding 10). Never guilt, never fear of
missing out (topic 7 § What it means 3.1's rule for conversations, extended here to pushes).
Never promise a big effect from any move (topic 10, § What it means 2).

## 7. Never

1. Name a reading ("this looks like avoidance"), a label, a framework or a research source to the
   user. The plain observation may be said when it is new or asked for ("evening runs slip after
   late days"; constitution E3, R24); the diagnosis vocabulary never is. Sibling itself never
   speaks to the user (§ 5 rule 6).
2. Label the user ("procrastinator", "unmotivated", "lazy") in a claim. Claims describe
   behaviour in situations.
3. Infer a clinical state, a medication effect or a diagnosis of any condition.
4. Count Mirror's wording or its account of a conversation as evidence. What the user did and
   said after a push, in the push ledger, does count.
5. Re-argue a settled conclusion. Code keeps re-scoring it from the counts; only a fired falsifier
   or the slow recheck reopens it for a model (§ 5 rule 4, as amended by summary item 10).

## 8. Updating and independence

- Today's observations carry forward re-scored, not at full confidence (§ 5 rule 7).
- An observation fades when its situation comes round and doesn't bear it out, not with the
  calendar. A once-a-year situation holds between occurrences (§ 5 rule 5). Weakening needs
  enough occurrences to mean anything (topic 14, § What it means 4.2).
- The monthly `rederive` runs blind to this month's observations, on a different model; agreement
  near 100% means it is not independent (summary item 18).

---

## Open questions for Mike

1. **Where it lands.** `tools/project_plan.py` globs `config/playbooks/*.md` as *subject*
   playbooks for goals (taxes, languages); a file with no `applies_to` / `applies_when` line is
   skipped, so this one would be inert there, but it is a different kind of file. **Recommend
   `config/playbooks/units/`** (the glob is not recursive), one folder for the three unit
   playbooks of item 1.9. Trade-off: plan § 14 still names `config/playbooks/social_protocols.md`,
   so that path changes in the plan too.
2. **Diagnosis and moves in separate files.** Design § 5 draws one "research playbook: diagnosis
   and techniques"; § 12 puts the techniques in the motivation unit's toolbox, built at plan 5.3.
   **Recommend the split as drafted:** diagnosis and framing here, moves in the toolbox, so each
   has one home. Trade-off: two files to keep in step on the reading names.
3. **Approve now or at phase 5?** Nothing reads this file until Sibling is built (plan 5.1). No
   push ledger exists at 5.1's start (it is 5.2's), so real use cannot test § 3's signs then.
   **Recommend: approve the shape now in one line; approve the content at 5.1 on the research; re-
   review § 3 and § 6 after about three months of push ledger, with the expert consult.** Trade-off:
   approving whole now saves one sitting item but fixes [expert] lines before any evidence exists.
4. **What "on board" means** (§ 1; used here and in the interview method, defined nowhere). **Recommend a
   stage flag set by code** (e.g. weeks of use plus replies, a per-user starting value), which
   this file reads and never judges. Trade-off: a model's judgement adapts to the person, but
   it drifts call to call, and the gate on arguing a goal (M4) would be a model's mood.

*Dropped as already ruled:* the thin-evidence default (plan § 10 5.2, "thin evidence reads as a
real limit — push less, ask", ruled with the plan 12-14) and the COM-B readings as a framing
vocabulary (design § 5 rule 2; plan 5.2's literature as a weak prior).

## Sources

- Plan: `docs/mark3/mark3_plan_2026-12-14.md` § 6 row 1.9, § 10 (5.1, 5.2), § 11 item 3.
- Design: `docs/mark3/mark3_metatron_flow_chart_2026-12-13.md` § 5 (rules 1–8), § 12 (rules 7, the
  motivation unit's Gates); decisions 10, 50 (§ 10); constitution edit E3.
- Intent: `docs/mark3/mark3_metatron_intent_architecture_discussion_2026-12-11.md` § 4.2 items 3, 6;
  § 4.4. Register `docs/mark3/mark3_intent_register_2026-12-14.md` rows R19, R22, R24, R25,
  R28; item M4. D66: plan § 7 row 2.4a and `mark3_2.4a_per_turn_protections_map_2026-12-16.md` G1.
- Research (`docs/research/`): `summary_for_mike_2026-12-14.md` items 5–10, 18;
  `research_behaviour_diagnosis_2026-12-14.md` (topic 3) findings 1–7, § What it means 1–3 and the
  reader's note on avoidance versus limit;
  `research_push_toolbox_2026-12-14.md` (topic 10) findings 1, 3, 10, § What it means 2–5;
  `research_n_of_1_experiments_2026-12-14.md` (topic 14) § What it means 2, 4;
  `research_anchoring_2026-12-14.md` (topic 13) § What it means 1, 2, 4;
  `research_wellbeing_measures_2026-12-14.md` (topic 4) finding 8, § What it means 2, 3, 5;
  `research_disclosure_to_ai_over_time_2026-12-14.md` (topic 7) § What it means 3.
