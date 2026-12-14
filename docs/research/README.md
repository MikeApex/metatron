# Mark 3 research depository

The literature base for Mark 3 ("Twin"), built 2026-12-14. It lives outside `archive/` so it
survives the reset. Start with the [one-page summary](summary_for_mike_2026-12-14.md): decision by
decision, what the evidence confirms, changes or leaves open.

**How it was made.** Eleven Sonnet 5.5 readers searched and read one or two topics each. Three
more re-checked the facts and citations the design readings lean on. Opus 5.5 wrote the
synthesis — each file's "What it means for Mark 3". Web access was lifted for this session for
reading only; no query carried anything about the project or any person.

**How far to trust it.**
1. The search tool capped each reader at about 20 searches, so many sources were read from
   search summaries, not in full. Every source is marked **read** or **search only**.
2. The fifteen search-only citations that design changes rest on were re-checked
   ([citation_check](citation_check_2026-12-14.md)). None was fabricated, and four were corrected.
3. Anything that would change the design is marked **pending expert review**.

**File shape.** Each topic file has:
1. what the evidence says and how strong it is;
2. what it means for Mark 3, naming the decision it confirms, changes or leaves open;
3. questions to put to an expert;
4. the reader's verbatim notes;
5. a sources list (citation, link, open access, read or search only, one-line takeaway).

## Topics

| # | Topic | File | What it found, in one line |
|---|---|---|---|
| 1 | Data structure precedent | [research_data_structure](research_data_structure_2026-12-14.md) | Lists-as-views and per-fact provenance are standard. An append-only journal needs an erasure path and should journal writes, not re-run extraction. SKOS is the tag model; entity resolution is the hard part, as expected. |
| 2 | Life areas, in depth | [research_life_areas](research_life_areas_2026-12-14.md) | No area list is empirically derived. Weighting areas by stated importance adds nothing. Nothing covers both "good life" and "running a life", so recommend two axes nested in 5–7 groups. |
| 3 | Sibling's toolbox (diagnosis) | [research_behaviour_diagnosis](research_behaviour_diagnosis_2026-12-14.md) | COM-B is unvalidated as a diagnosis. No evidence that matching technique to barrier helps; per-person learning beat fixed rules in a 13k trial. No method separates avoidance from a real limit. |
| 4 | Wellbeing measures and self-report | [research_wellbeing_measures](research_wellbeing_measures_2026-12-14.md) | WHO-5 is well validated (licence non-commercial). Unpaid users quit tracking. Single forecast-vs-experience gaps are bias, not signal. Build the baseline over weeks, not day one. |
| 5 | Google and Apple ecosystems | [research_google_apple_data](research_google_apple_data_2026-12-14.md) | Even Gmail headers are a restricted scope (annual assessment or a 100-user lifetime cap). Apple has no documented server route to contacts and calendar. Think per account, not per phone. |
| 6 | Onboarding | [research_onboarding](research_onboarding_2026-12-14.md) | Retention falls off in days 1–15. Conversational intake beats forms on answer quality. "Aha moments" are industry lore. Removing logistics as the lever is untested. |
| 7 | Disclosure to an AI over time | [research_disclosure_to_ai_over_time](research_disclosure_to_ai_over_time_2026-12-14.md) | No evidence that openness peaks early; it grows with trust, and withdrawal follows visible exposure of what's stored. Heavy use goes with dependence. |
| 8 | Friendship and what a good friend knows | [research_friendship](research_friendship_2026-12-14.md) | Reciprocity and responding well to good news are supported. Reaching out to lapsed ties is appreciated more than expected. McAdams' three levels structure per-person questions. |
| 9 | Learning a person's preferences | [research_preferences](research_preferences_2026-12-14.md) | Preferences are partly made when asked, so store the occasion. Pairwise is not clearly better than ratings; mix both, and ask adaptively. |
| 10 | The push toolbox | [research_push_toolbox](research_push_toolbox_2026-12-14.md) | Bias-corrected nudge effects are near zero on average with wide variation, and experts can't pick winners. Defaults are the strongest lever. Stage-matching is unsupported. Fading is unproven. |
| 11 | Two-speed agent designs | [research_two_speed_agents](research_two_speed_agents_2026-12-14.md) | Talker–Reasoner is an unevaluated proposal. Routers predicting depth are often inaccurate and drift to the big model. Stale beliefs between layers are the named failure. |
| 12 | Response latency | [research_response_latency](research_response_latency_2026-12-14.md) | All five citations exist, and three were verified. Human gaps are about 200 ms. LLM voice experience degrades past about 4 s. Streaming is preferred; fillers help perceived wait only. |
| 13 | Anchoring and judgement | [research_anchoring](research_anchoring_2026-12-14.md) | Prompting doesn't remove LLM anchoring; blindness by construction does. Settled beliefs under-revise, so code should keep updating them. Count independent acts only. |
| 14 | Single-person experiments (n-of-1) | [research_n_of_1_experiments](research_n_of_1_experiments_2026-12-14.md) | Per-user learning works only for large effects; small ones need pooling across users. A one-user A/B test of whole routines is underpowered. Randomise exploration. |
| 15 | Jaynes's bicameral mind | [research_bicameral_mind](research_bicameral_mind_2026-12-14.md) | Contested as history — use as metaphor only. Self-distancing and planner–doer are the evidenced models. Design for internalisation, not an obeyed outside authority. |

## Also here

1. [summary_for_mike_2026-12-14.md](summary_for_mike_2026-12-14.md) — decision by decision, one
   page.
2. [sources_wanted_not_accessible_2026-12-14.md](sources_wanted_not_accessible_2026-12-14.md) —
   every source wanted but not reached, with what it would add.
3. [citation_check_2026-12-14.md](citation_check_2026-12-14.md) — the second-pass verification of
   search-only citations.
4. [expert_consults_plan_2026-12-14.md](expert_consults_plan_2026-12-14.md) — the five experts,
   when each is consulted (tied to the migration phases), how, and what it costs in time and money.

Not in scope here: ideal customer profiles (a separate chat), and current practice for CLAUDE.md
files (the reset session reads the Claude Code documentation under its own lift).
