# Topic 9 — Learning a person's preferences (Mark 3 literature research, 2026-12-14)

> Part of the [Mark 3 research depository](README.md). Evidence gathered by a Sonnet 5.5 reader;
> synthesis and design reading by Opus 5.5. A source marked **read** was fetched; **search only**
> rests on a search-engine summary and should be checked before it carries a decision.
> Bears on: decisions 21–22 (a place to develop and maintain preferences, with comparison, so
> Mirror can recommend; preferences collected and prompted for — item, occasion, what was liked,
> comparisons).

## What the evidence says, and how strong it is

1. **Preferences are partly built when asked.** Response mode, context and the options on offer
   shift what people express. Preference reversals are robust; the mechanism is contested. Strong
   evidence.
2. **Pairwise comparison ("A or B?") is not clearly better than ratings.**
   1. Pairwise may be easier and somewhat more stable. One 62-user study found weak test–retest
      reliability for plain pairwise.
   2. The "20% more stable" figure comes from simulated users.
   3. Pairwise judgements also show inconsistency, 58% in one LLM-feedback study.
   4. A 2026 preprint found that mixing both forms beats either alone. Overall the evidence is
      weak and mixed.
3. **Ranking N items from comparisons costs about N log N questions when pairs are chosen
   adaptively.** That is strong theory, but it assumes a stable preference, which finding 1
   undercuts.
4. **There is no fixed number of answers for a new user.** Elicitation research uses a short
   burn-in, then adaptive questions. Results from LLM-simulated conversational recommenders are
   inflated by leakage and over-agreeable simulated users. No solid effect sizes exist for LLM
   few-shot personalisation.

## What it means for Mark 3

1. **Decisions 21–22's preferences cut (item, occasion, what was liked, comparisons): confirmed.**
   Storing the occasion is not a nicety. Finding 1 says a preference without its context is
   partly an artefact of the moment it was asked.
2. **Collect both forms, not pairwise only.** Use "what did you think of it?" after the fact and
   an occasional "A or B?" when choosing (finding 2).
3. **Ask little and adaptively** (findings 3–4). A comparison is worth asking only when the answer
   would change a recommendation. Rank questions by value, as curiosity already does.
4. **Recommend from the user's own history plus general knowledge.** That is content-based
   recommendation, with the model supplying item knowledge. Don't plan cross-user collaborative
   filtering: it needs other users' data, which the privacy rulings don't contemplate, and the
   evidence gives it no advantage at one person's scale.
5. **Build timing (Builder's first job, decision 33):** nothing here argues for changing it.

## Questions to put to an expert

1. For one person's tastes across a few dozen items per category, is there a better elicitation
   than occasional ratings plus targeted comparisons?
2. How should a stored preference age — when should a "liked it" from two years ago stop counting?

## Reader's evidence notes (verbatim from the reader, 2026-12-14)

*The reader's own notes, kept whole so no detail is lost in synthesis. Where they and the sections above differ, the sections above are the considered reading; where a second-pass verification corrected a figure, the correction is noted above.*

### Key findings

1. **Pairwise judgments look somewhat easier and more reliable than ratings at modest item counts, but the evidence is thin and mixed.** One gesture-evaluation study reports higher reliability and about 6 s faster per judgement for pairwise (25 s vs 31 s); a 62-user study of criteria weighting found plain pairwise comparison suboptimal on consistency ratio and test-retest reliability; a comparison of elicitation techniques found rating, ranking and budget partitioning similar. A 2026 preprint says that under a fixed budget, mixing both beats either alone. Strength: low to moderate; small studies, different domains; contested. Sources S1, S2 (search-result-only summaries).
2. **Ratings are noisy on re-rating.** Amatriain et al. 2009 and Cosley et al. (re-rating of 40 movies by 212 people) document inconsistency; pairwise-preference recommenders (Kalloori and Ricci) are reported to beat rating-only ones. A 2025 arXiv paper claims direct preference judgements are about 20% more stable over time, but that paper uses simulated users and semi-synthetic ground truth. Pairwise data is not noise-free: an LLM-feedback study found 58% inconsistency on 500 comparisons (a different setting: model outputs). Strength: moderate that ratings are noisy; low that pairwise is better for recommending. Sources S3 (read), S4 (search only).
3. **How many comparisons to rank N items.** Non-adaptive recovery of a Bradley-Terry model needs on the order of N^2 comparisons; adaptive algorithms need about N log N for exact ordering (Braverman and Mossel), with sample complexity set by score gaps (sum over items of gap^-2, times log terms). Under stochastic BTL models adaptivity gains at most roughly a log factor (Heckel et al. 2019); sorting-based active strategies (Maystre and Grossglauser, "Just Sort It") are practical. Implication: ranking all of a person's items exactly is expensive; ranking only the top or coarse tiers is far cheaper. Strength: strong (theory), but theory assumes a fixed, stable, noise-consistent preference, which finding 6 contradicts. Source S5 (search only; the Heckel PDF fetch failed).
4. **Elo/TrueSkill-style updating.** TrueSkill keeps a mean and an uncertainty per item, moves ratings more early and less later; Microsoft's own table gives about 12-20 games per player under their conditions, "up to three times higher" depending on noise; Elo with a small learning rate needs over 100 games. All figures are from the vendor, not independent. Strength: low (vendor material). Source S6 (search only).
5. **Cold start and elicitation.** No single "number of ratings" exists. Cremonesi et al. frame it as a trade-off between profile length and effort; common pattern is a small burn-in of popular items then adaptive questions; Netflix-style seed sets are about 78 items. Recent work: attribute-aware, pairwise decision-tree elicitation (2025 preprint) and utility-based active pairwise sampling (about 50 extra queries across the user base gave a "significant" gain, simulated). Strength: moderate that adaptive elicitation beats random; weak on how few interactions suffice for one real person. Sources S7, S3 (search only / read).
6. **Conversational recommender systems.** Surveys (Gao et al. 2021; Jannach et al. 2021) cover question-based elicitation, critiquing, multi-turn strategies and explore-exploit for cold users; they note cold users with few interactions are hard. Evaluation weakness: LLM user simulators are leaky and over-accepting (they accept most suggestions regardless of stated preference, where real users reject nearly half), and CRS success depends more on conversation history than on simulator replies (Zhu et al. 2024). So published "few turns suffice" results are often inflated. Strength: surveys solid; effect sizes unreliable. Sources S8, S9 (search only).
7. **LLM personalisation from a small history.** Surveys (Zhang et al.; Liu et al.) say user-level personalisation is finest-grained but needs enough user data and has a cold-start problem; persona-level works with limited data. I found no solid few-shot effect sizes. Strength: weak. Source S10 (search only).
8. **Preference construction.** Preferences are partly built when asked: preference reversals between choice and pricing (Lichtenstein and Slovic 1971, replicated in a Las Vegas casino 1973), response-mode effects (Slovic and Lichtenstein 1968), and context effects from adding options. The reversal effect has been robust across many studies; contingent weighting (Tversky, Sattath and Slovic 1988) is the main account, challenged by Mellers, Ordonez and Birnbaum (1992), who argue the combination rule changes while utilities stay fixed. Real payment reduced time-preference reversals (to about 19% in one account). I did not find a meta-analysis testing stability of choice versus rating specifically. Strength: strong that response mode and context change expressed preference; contested on mechanism. Sources S11, S12 (search only). I could not run the Payne, Bettman and Johnson search (budget).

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


