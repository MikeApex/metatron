# Topic 14 — Single-person experiments (n-of-1) (Mark 3 literature research, 2026-12-14)

> Part of the [Mark 3 research depository](README.md). Evidence gathered by a Sonnet 5.5 reader;
> synthesis and design reading by Opus 5.5. A source marked **read** was fetched; **search only**
> rests on a search-engine summary and should be checked before it carries a decision.
> Bears on: decision 12 (no fixed sessions; the ritual A/B test after implementation), flow chart
> § 5 (every push an experiment; confidence capped by data; fading follows opportunity), and the
> motivation unit's per-user ranking of moves.

## What the evidence says, and how strong it is

1. **N-of-1 trials work for stable conditions with fast-acting, reversible treatments and a
   measurable outcome.** They fail where the condition changes or effects carry over slowly
   (consensus).
2. **Design parameters are unsettled.** The median trial has 6 periods, only 43% use a washout,
   and no firm number of cycles exists.
3. **Pooling across people (Bayesian multilevel models) is the standard answer to thin individual
   data.** Individual estimates shrink toward the group, priors dominate when data is thin, and
   predictive intervals are much wider than parameter intervals. Strong.
4. **Self-experiments by laypeople come out underpowered.** In TummyTrials (read: 15 people, 12
   days), most results were "no evidence", and people read "no evidence" as "safe". Thresholds
   were relaxed to p ≤ 0.20, and carryover appeared.
5. **Micro-randomised trials estimate average effects of pushes.** Detecting an effect of 0.10
   needs about 43 participants over 6 weeks (read). Pooling methods (IntelligentPooling: about 26%
   lower regret in simulation) sit between learning per person, which is slow, and fully pooled,
   which is biased. No figure exists for how much data per person beats a population default.
6. **Single-case designs need many data points.** What Works Clearinghouse, via secondary sources:
   at least 6 phases with 5 or more points each.

## What it means for Mark 3

1. **Decision 12's ritual A/B test (one user, two designs of the daily routine): the strong form
   is contradicted.**
   1. Routines carry over, take time to settle and build habit (topic 6). A single-user A/B test
      of whole rituals will be underpowered and confounded.
   2. Recommended: run it as a **feasibility and preference check** — which does the user prefer,
      and which do they keep — or as **one unit in a series pooled across users**.
   3. Reserve true randomised alternation for short, reversible components: the timing of the
      morning brief, the wording of a reminder.
2. **"Every push is an experiment" (§ 4.2 point 7): confirmed in structure, with two conditions.**
   1. **Randomise the exploration step.** An outcome record of pushes chosen by judgement is
      confounded by timing and mood. Random choice among acceptable moves is what makes it
      learnable.
   2. **Small effects can't be learned per user** (finding 5). A per-user method observation
      ("timing pushes in the morning works for this user") is reachable only for large effects.
      For the rest, **pool across users**: a population prior from all users' push outcomes,
      shrunk toward each user as their data grows (finding 3). This is the strongest design
      implication of the topic.
3. **Pooling across users touches the privacy rulings.** It would use statistics derived from
   every user's push outcomes — move, area, timing, result, with no content — to rank moves for
   each user. That is a **decision for Mike** (see the summary). Until it is made, per-user
   learning works only for large effects, and the literature prior carries the rest.
4. **§ 5 rule 3 (confidence capped by how much data): confirmed** (findings 3–4).
   1. Also guard the language: "no evidence it works" must never reach the user as "it doesn't
      work" (TummyTrials).
   2. Finding 1 also suggests caution about rule 5's fading-by-opportunity: an observation that
      weakens each time its situation comes round needs enough occurrences before the weakening
      means anything.

## Questions to put to an expert

1. How many pushes of one kind, to one person, are needed before a per-person conclusion beats a
   population default? (biostatistician, n-of-1 / micro-randomised trials)
2. What is a defensible design for comparing two daily routines for one person, given carryover
   and habit formation?

## Reader's evidence notes (verbatim from the reader, 2026-12-14)

*The reader's own notes, kept whole so no detail is lost in synthesis. Where they and the sections above differ, the sections above are the considered reading; where a second-pass verification corrected a figure, the correction is noted above.*

### Key findings

9. **CENT 2015** is the reporting guideline: extends CONSORT 2010, 25 items with 44 sub-items, covers single trials and prospectively planned series, recommends flow diagrams. A reporting guideline, not a design standard. Strength: authoritative. Source S13 (search only; the PubMed abstract fetch was blocked).
10. **Where N-of-1 works.** Stable chronic condition, fast-onset, short-acting, reversible (washout) treatment, measurable outcome, real heterogeneity of effect and no a priori best option. Rapidly changing conditions undermine sequential comparisons. Weaker requirement: the difference between treatments must be stable, not the outcome level. Strength: consensus in reviews (Selker et al. 2023, read; Kravitz-group reviews, search only).
11. **Design parameters are unsettled.** A 2024 methodological review: median 6 periods (IQR 4-8), only 43% with a washout; wide variation. No source I reached gives a firm number of cycles; sample size is measurements and periods per person, not people. Strength: descriptive. Source S14 (search only; full text paywalled).
12. **Analysis.** Bayesian multilevel models pool a series of n-of-1s ("borrowing strength"), shrink individual estimates toward the group when data are imprecise, can model trend, carryover and autocorrelation (Schmid and Yang, read). Cautions: carryover is poorly identified in a single trial with few crossovers and needs a series; analytic washout rests on untestable assumptions; priors matter when data are weak (especially on variance); estimating between-person variance needs many trials; predictive intervals are far wider than parameter intervals (a treatment can be better on average and fail for a substantial share of individuals); missing data not at random biases. Example attrition: 54 randomised, 21 completed in the PRODUCE series. Strength: strong methodological consensus. Source S15 (read).
13. **Self-experimentation feasibility (TummyTrials, Karkar et al. CHI 2017, read).** 15 IBS patients analysed from 18 enrolled (1,100 emailed, 41 eligible); 12-day randomised alternating-treatment design; 12 of 15 reported 100% compliance; most results "no evidence"; 3 got "possible", 1 got "strong". The authors admit low power (Type II errors likely, yet people read "no evidence" as "safe"), carryover and delayed effects (symptoms built up over up to 3 days), clustered random runs, reporting and confirmation bias, and deliberately relaxed thresholds (p up to 0.20), which raises false positives. Sample was small, self-selected, tech-receptive and highly educated. Strength: feasibility only, no efficacy; shows adherence under researcher guidance for 12 days, not long-run. Source S16 (read).
14. **Micro-randomised trials (Klasnja et al. 2015, read).** Each person is randomised at many decision points; estimates proximal effects, lagged effects, change over time (habituation) and moderation. Apply only to push interventions. Preliminary power: about 43 participants to detect a standardised effect 0.10 at 80% power over 6 weeks (210 decision points each); within-subject comparison makes it efficient, but this is a population-average effect estimate, not a per-person verdict. Unsuitable for rare events. Burden constrains randomisation rate. Strength: design well accepted; the power numbers are preliminary. Source S17 (read).
15. **Bandits with pooling (IntelligentPooling, Tomkins et al., read).** Hierarchical empirical-Bayes Thompson sampling: person-specific learning is slow on sparse data, fully pooled is biased under heterogeneity, adaptive pooling sat between and gave about 26% lower regret in simulation; in a 10-person live pilot (up to 450 decision points each, algorithm ran on about 23% because of availability) it was operationally stable only; no health benefit shown. Assumes Gaussian linear rewards; first cohort has no prior to learn from; results depend on a simulator built from 41-person trial data. It gives no "N per person before personalisation beats default" figure. Strength: moderate in simulation, weak live. Source S18 (read).
16. **WWC single-case standards.** Handbook v4.0 as quoted by secondary sources: multiple-baseline needs at least 6 phases with 5 or more data points per phase to meet standards; 3-4 points meets with reservations; fewer than 3 does not meet. A 2020 paper says the "three demonstrations" rule lacks empirical grounding. Strength: standard, but the figures are from secondary quotations, not the Handbook. Source S19 (search only).
17. **Confounding and false conclusions in unrandomised self-tracking.** The one source reached says randomised n-of-1 needs no causal-inference machinery while observational n-of-1 is exposed to confounding and selection bias; people without analytics experience struggle to analyse their own data. I found nothing direct on regression to the mean; that remains an unsourced but well-known statistical principle. Strength: weak on this topic in my reach. Sources S20 (search only).

### The reader's reading against the design (letters refer to the assumptions in its brief; superseded by "What it means for Mark 3")

- **A (preferences store with item, occasion, liked, comparisons; collected and prompted for): mostly supports.** Finding 8 (construction, context and response-mode effects) supports storing occasion and not treating a stored preference as a fixed fact; finding 2 supports comparisons as a complement to ratings; finding 3 warns that full ranking is expensive and assumes stability that finding 8 undermines. Contradicting: pairwise is not clearly better than ratings (finding 1), and active elicitation questions themselves construct the preference (a prompt is also a context). Mixing both forms has some support.
- **B (every push is an experiment; ledger; rank moves, mostly exploit, sometimes explore): supports the structure, cautions on the inference.** Micro-randomised trials and Thompson sampling are the direct precedents (14, 15). But they estimate average proximal effects with dozens of people and hundreds of decision points each; per-person evidence from one person's few pushes is weak. A real push log is not randomised unless the explore step is randomised; if "what has worked" is read off an unrandomised ledger, time-of-day and context confound it (17). Pushes may habituate (MRT design explicitly tracks this).
- **C (code computes confidence from counts, capped by data; counter-evidence counts equally; observations decay when not borne out): supports.** The n-of-1 literature says predictive intervals are wide, between-person variance needs many trials, priors dominate when data are thin (12), and TummyTrials shows people over-read "no evidence" (13). That backs code-capped confidence and symmetric treatment of disconfirmation. Silent on the decay mechanism; the Elo/TrueSkill uncertainty-shrinking idea (4) is an analogue, with only vendor evidence.
- **D (A/B test of rituals for a single user): contradicts in the strong form, supports in a restricted form.** N-of-1 works for stable, fast-acting, reversible interventions with a measurable outcome (10); a daily-routine design plausibly has carryover, learning and habit formation, slow onset and non-reversibility, so washout fails and the effect is not stable. Evidence on how many cycles is lacking (11). The 12-day TummyTrials design was low-powered even for a fast-acting food trigger (13). A single-user comparison is best treated as a feasibility check or as one unit in a pooled series across users (12), not as proof. A randomised-order alternating design with enough periods is the best-supported form.
- **E (literature priors weigh most for a new user, give way to own evidence): supports.** Hierarchical pooling shrinks individual estimates toward the group when data are sparse and gives way as data accumulate (12, 15); person-only learning is slow and fully pooled is biased under heterogeneity (15). Caveats: the literature priors for this domain (daily routines, taste) are not established by anything I read, so the "prior" would be population data from the product's own users, which a first cohort lacks (15); and LLM-personalisation surveys flag cold start (7).

### The reader's questions for an expert

1. How many alternating periods and what minimum number of data points per condition are defensible for a single-person comparison of two routine designs with slow or carryover-prone effects?
2. Can a per-person test ever be used as a decision rule (switch to the winner), or only as a flag for the person to review? What error rates would be acceptable?
3. For taste preferences, does a pairwise question measure a stable preference or a context-bound one, and how much does the asking itself change the answer? A test-retest study of the same person's comparisons across occasions would settle it.
4. What is the right shrinkage structure for a first cohort with no prior users (hierarchical prior from literature versus a weakly informative default)?
5. When pushes are ranked by past success, how large is the bias from non-randomised timing, and what minimum randomised-explore rate is needed to keep estimates identifiable?
6. How quickly do prompt effects habituate in daily-life settings (MRT evidence on decay)?

*Topics 9 and 14 were read together, so the reader's reading, questions and sources below cover both.*

## Sources

| Citation | Link | Open access? | Read / search only | Takeaway |
|---|---|---|---|---|
| S1 To Rate or Not To Rate: evaluating generated co-speech gestures (2021) | https://arxiv.org/pdf/2108.05709 | yes | search only (PDF fetch unreadable) | pairwise higher reliability, 6 s faster; small, different domain |
| S2 Tournament-tree and other elicitation papers; unmodified pairwise weakness (62-user study); 2026 combined ratings plus comparisons preprint | https://arxiv.org/html/2510.08197v1 and https://arxiv.org/html/2602.08033v1 | yes | search only | mixed evidence; mixing may help |
| S3 Personalized Recommendations via Active Utility-based Pairwise Sampling (2025) | https://arxiv.org/html/2508.14911v1 | yes | read | active pairwise sampling; simulated users; claims about 20% more stable |
| S4 Amatriain, Pujol, Oliver, "I like it... I like it not" (2009); Cosley et al. re-rating | https://link.springer.com/doi/10.1007/978-3-642-02247-0_24 | partly | search only | re-rating noise is real |
| S5 Heckel, Shah, Ramchandran, Wainwright, Active Ranking from Pairwise Comparisons (Ann. Stat. 2019); Maystre and Grossglauser, Just Sort It; Braverman and Mossel | https://arxiv.org/pdf/1606.08842 ; https://arxiv.org/pdf/1502.05556 | yes | search only | about N log N adaptive vs N^2 non-adaptive; gap-dependent; adaptivity gains a log factor |
| S6 Herbrich, Minka, Graepel, TrueSkill (NIPS 2006) and Microsoft project page | https://www.microsoft.com/en-us/research/project/trueskill-ranking-system/ | yes | search only | uncertainty-tracked updates; vendor numbers |
| S7 Cremonesi et al. profile-length study; Sepliarskaia et al.; Deep Rating Elicitation | https://re.public.polimi.it/bitstream/11311/692316/3/p27-cremonesi.pdf ; https://arxiv.org/pdf/2402.16327 | yes | search only | no fixed number of ratings; adaptive beats random |
| S8 Gao et al., Advances and Challenges in Conversational Recommender Systems | https://arxiv.org/pdf/2101.09459 | yes | search only | five research directions; cold users hard |
| S9 Zhu et al. 2024, How Reliable is Your Simulator? | https://arxiv.org/abs/2403.16416 | yes | search only | simulator leakage inflates CRS results |
| S10 Zhang et al., Personalization of LLMs: A Survey; Liu et al. | https://arxiv.org/pdf/2411.00027 ; https://arxiv.org/pdf/2502.11528v2 | yes | search only | user-level personalisation needs data; cold start |
| S11 Slovic 1995, The Construction of Preference; Lichtenstein and Slovic (eds.) 2006 book | https://scholarsbank.uoregon.edu/items/8bfbe1ef-a008-470a-a730-625bfc00c192 | partly | search only | preferences constructed; reversals |
| S12 Tversky, Sattath, Slovic 1988; Mellers, Ordonez, Birnbaum 1992 | https://psych.fullerton.edu/mbirnbaum/papers/Mellers_Ordonez_Birnbaum_72_1992.pdf | yes | search only | contingent weighting vs change-of-combination-rule debate |
| S13 CENT 2015 (Vohra et al., J Clin Epidemiol 76:9-17; BMJ 350:h1738, h1793) | https://www.bmj.com/content/350/bmj.h1793 | yes | search only | 25 items, 44 sub-items |
| S14 Methodological review of randomised N-of-1 trials (Trials 2024) | https://link.springer.com/article/10.1186/s13063-024-08100-1 | yes (PDF at eprints.whiterose.ac.uk/211721) | search only (fetch redirected) | median 6 periods, 43% washout |
| S15 Schmid and Yang, Bayesian Models for N-of-1 Trials | https://pmc.ncbi.nlm.nih.gov/articles/PMC10817775/ | yes | read | pooling, carryover, autocorrelation, caution on priors |
| S16 Karkar et al., TummyTrials (CHI 2017) | https://pmc.ncbi.nlm.nih.gov/articles/PMC5432136 | yes | read | 15 analysed, 12 days, low power, validity tensions |
| S17 Klasnja et al., Microrandomized trials (Health Psychol 2015) | https://pmc.ncbi.nlm.nih.gov/articles/PMC4732571 | yes | read | push-only design; about 43 participants for effect 0.10 |
| S18 Tomkins et al., IntelligentPooling (Mach Learn 2021) | https://pmc.ncbi.nlm.nih.gov/articles/PMC8494236 | yes | read | pooling beats both extremes in simulation; weak live evidence |
| S19 What Works Clearinghouse SCD standards (Handbook 4.0) and CEC position statement | https://ies.ed.gov/ncee/WWC/Docs/ReferenceResources/wwc_scd.pdf | yes | search only | 6 phases, 5 points per phase for full rating |
| S20 Daza, Person as Population (arXiv 1901.03423) | https://arxiv.org/pdf/1901.03423 | yes | search only | observational n-of-1 exposed to confounding |
| S21 Selker et al. 2023, N-of-1 trials for real-world evidence | https://pmc.ncbi.nlm.nih.gov/articles/PMC10565195/ | yes | read | suitability conditions; series aggregation |



Sources wanted but not reachable: [sources_wanted_not_accessible_2026-12-14.md](sources_wanted_not_accessible_2026-12-14.md).


