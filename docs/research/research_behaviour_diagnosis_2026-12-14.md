# Topic 3 — Sibling's toolbox: diagnosing why a behaviour isn't happening (Mark 3 literature research, 2026-12-14)

> Part of the [Mark 3 research depository](README.md). Evidence gathered by a Sonnet 5.5 reader;
> synthesis and design reading by Opus 5.5. A source marked **read** was fetched; **search only**
> rests on a search-engine summary and should be checked before it carries a decision.
> Bears on: flow chart § 5 (Sibling diagnoses and recommends, Mirror picks; rules 2 and 3) and the
> motivation unit in § 12 (toolbox, push ledger, ranking moves per user). Topic 10 covers the
> evidence for each move; topic 14 covers per-person experiments.

## What the evidence says, and how strong it is

1. **COM-B and the Behaviour Change Wheel are untested as a way to diagnose.** The original paper
   itself calls for research on whether it improves design. No study found compares interventions
   designed with the Wheel against others. This is theory and expert consensus, widely used and
   not validated.
2. **The Behaviour Change Technique Taxonomy (BCTTv1, 93 techniques) can be coded reliably.** 23 of
   the 26 frequently coded techniques reach kappa ≥ 0.60 (reliability studies, solid). It is a
   sound shared vocabulary. Its ontology successor describes interventions; it does not show what
   works.
3. **Links from technique to mechanism are hypotheses, not findings.** Carey et al. 2019 extracted
   2,636 links from 277 articles, and about 0.9% had been tested empirically. The Theory and
   Techniques Tool rates links by expert consensus.
4. **No evidence was found that matching technique to the diagnosed barrier beats an unmatched
   technique.** This is a gap, not a negative result. The one large adjacent trial points the
   other way, though: in PEARL (verified; 13,463 randomised, 7,711 analysed), a rule-based arm
   that chose prompts from survey answers about barriers did **no better than random**. The
   reinforcement-learning arm, which learned per person, beat control by about +210–296
   steps/day at one to two months.
5. **The gap between intention and behaviour is large.** A medium-to-large change in intention
   (d = 0.66) produces a small-to-medium change in behaviour (d = 0.36). Source: Webb & Sheeran
   2006, a meta-analysis of experiments, strong.
6. **No validated method separates avoidance from a genuine limit** (fatigue, constraint).
   Procrastination research (Steel 2007; temporal motivation theory) defines avoidance as delay
   despite expecting to be worse off. It offers no diagnostic test.
7. **The effect of prompts decays.** In HeartSteps (micro-randomised, n = 44, six weeks), walking
   suggestions raised steps over the next 30 minutes by 24%, strongest early on and fading.
   Varying the content is proposed as the remedy, but no study has tested it. The one test found
   (Drink Less, verified, underpowered) showed no benefit from novel over repeated messages.

## What it means for Mark 3

1. **§ 5 rule 2 (Sibling diagnoses capability, opportunity or motivation, then recommends moves
   from the playbook) is changed in weight.**
   1. The diagnosis-to-move tags in the playbook should be a **weak prior, not a filter**:
      findings 1, 3 and 4 give them no demonstrated power to pick the right move, and PEARL's
      rule-based arm is a warning.
   2. The diagnosis keeps two jobs. It tells Mirror how to frame the push, and it feeds the
      avoidance-or-limit judgement.
   3. **Use BCTTv1 as the move vocabulary** (finding 2): every move in the toolbox carries its
      BCTTv1 code, so playbooks can cite evidence in a shared language and Builder's knowledge
      jobs can extend it.
2. **The motivation unit's ranking (literature first, then the user's own ledger): confirmed in
   direction, with a correction on where the evidence comes from.**
   1. PEARL is the strongest evidence in this set that learning per person beats a fixed design.
   2. Topic 14 shows that one user's ledger is too thin to learn small effects alone. The
      workable form is **pooling across users** — a population prior learned from all users'
      push outcomes, shrunk toward each user as their own data grows.
   3. That pooling uses other users' data, so it needs a decision from Mike (see the summary).
3. **Mirror's central judgement — avoidance or a real limit? — has no method in the
   literature.** It is **pending expert review** (a clinical or health psychologist).
   1. Until then, treat each reading as a scored observation with its falsifier, as § 5 already
      does.
   2. Recommended: **when the evidence is thin, default to the real-limit reading** — push less
      and ask. Wrongly pushing someone who is at a real limit costs more than waiting a day, and
      it fits push-never-block.
4. **"Never the same move twice running" (§ 4.2 point 4; the motivation unit's code): change it.**
   1. The evidence supports changing the move when the response fades or the user declines. It
      does not support forced alternation.
   2. A hard rule would stop Mirror repeating a move that is working.
   3. Recommended rule: *repeat what works until its effect fades; never repeat a move that just
      failed or was declined.* Nagging is repeating a failed move, and that stays forbidden.
5. **"Every push is an experiment" (§ 4.2 point 7): confirmed, with a condition.** The outcome
   record supports learning only if the exploration step is randomised (topic 14). The push
   fading (§ 4.2 point 8) has no evidence behind it. Keep it as a measure, not a premise (topic
   10).

## Questions to put to an expert

1. How would you tell avoidance from a genuine limit (fatigue, constraint, low capacity) from
   everyday records — sleep, mood, anticipated vs experienced satisfaction, past pattern? What
   would you never infer from those?
2. Is there evidence, or clinical experience, that matching technique to the diagnosed barrier
   matters? If not, what should a technique's "fits this diagnosis" tag be used for?
3. For a system learning which prompts work per person, what pooling across people is defensible
   when effects are small and individual data is thin?

## Reader's evidence notes (verbatim from the reader, 2026-12-14)

*The reader's own notes, kept whole so no detail is lost in synthesis. Where they and the sections above differ, the sections above are the considered reading; where a second-pass verification corrected a figure, the correction is noted above.*

### Key findings

1. **COM-B/BCW is a design framework, not a tested diagnostic. No direct evidence that BCW-designed interventions beat others.** The original paper reviewed 19 frameworks, found none adequate, proposed the BCW, and itself said research was needed on whether it leads to more efficient design of effective interventions. My search found no systematic review or trial comparing BCW-designed with non-BCW-designed interventions. · Evidence: theory/expert opinion; effectiveness untested · Open, not replicated because not tested · [S1, S2]
2. **Reported practical critiques of COM-B/BCW.** Applying COM-B, researchers report difficulty categorising determinants (Atkins commentary; the PDF was unreadable so this is from a search snippet). A non-peer-reviewed Substack argues it is too broad and lacks predictive power. · Expert opinion / weak · Contested · [S3, S4]. Formal falsifiability critiques (e.g. Sniehotta, West) are background, not fetched.
3. **BCT Taxonomy v1 is reasonably reliable to code.** 93 BCTs in 16 groups. Of the 26 BCTs coded at least 5 times, 23 had adjusted kappa of 0.60 or above (6 coders, 85 intervention descriptions). A later multi-study report gave good intercoder reliability for 80 of 93. Training improved validity but not reliability. · Reliability studies · Largely accepted · [S5, S6]. Successor: the Human Behaviour-Change Project's Behaviour Change Intervention Ontology (upper level 42 entities; entities include intervention content, mechanism of action, context). Descriptive infrastructure, not evidence of effect. · [S7]
4. **Technique to mechanism links are hypotheses, not tested causal links.** Carey 2019 extracted 2,636 BCT-MoA links from 277 articles (70 of 77 BCTs linked to at least one MoA). Only about 0.9% of links were empirically tested in the source studies; about a third needed coder inference; the sample was purposive; absence of a link is ambiguous. Connell expert consensus (100 experts) plus Carey, reconciled by Johnston 2020 into the Theory and Techniques Tool: 92 hypothesised links, 465 non-links, 899 links with insufficient evidence; agreement between the sources was "moderate". The authors state it has not been shown that a technique works through the mechanism. · Evidence: literature synthesis plus expert consensus (theory-grade) · Not replicated; the two sources are not independent · [S8, S9]
5. **No evidence found that matching technique to the diagnosed barrier beats unmatched techniques.** Neither Carey nor Johnston tests it. Indirect: Johnston cites Gardner and Ivers (audit-and-feedback) finding theoretically coherent technique combinations more effective (not read, secondhand). Prestwich 2014 (background, not read: PDF unreadable) reportedly found theory use alone unrelated to effectiveness, and 90% of theory-based interventions did not link all techniques to constructs (from a search snippet). · Evidence: absent or indirect · Contested/unknown · [S9, S10]. The nearest direct test I found is PEARL (finding 9), and its fixed rule-based arm lost to RL.
6. **Best-supported technique groups: self-monitoring combined with other control-theory techniques, plus goal setting; but the evidence is mixed.** Michie 2009: 122 evaluations, N=44,747, pooled effect 0.31; self-monitoring explained the most heterogeneity; self-monitoring plus at least one other control-theory technique 0.42 versus 0.26 without. Meta-review of reviews (Spring 2020): no self-regulatory BCT consistently linked to better outcomes; self-monitoring consistent for weight but mostly null for physical activity; feedback on performance showed some evidence of harm in inactive or older people; reviews low quality (AMSTAR-2 mean 37%). Authors warn that meta-regression on multicomponent trials is poorly suited to isolating single BCTs. · Meta-regression (observational by design); meta-review · Partly replicated (2017 review in overweight adults found goal setting and self-monitoring predictive, from snippet), but contested · [S11, S12]
7. **Intention-behaviour gap is large.** Webb & Sheeran 2006: 47 randomised experiments; a medium-to-large intention change (d=0.66) produced only a small-to-medium behaviour change (d=0.36). Moderators exist (not named in what I read). So diagnosing "motivation" and boosting it is a weak lever on its own. · Meta-analysis · Widely cited; there is a recent exchange (Dablander et al. versus a reply, seen in a search result, not read) · [S13]
8. **Procrastination definition and theory.** Steel 2007 (Psych Bull, meta-analysis over 691 sources) defines procrastination as voluntarily delaying an intended action despite expecting to be worse off; findings consistent with Temporal Motivation Theory (expectancy times value over delay times impulsiveness). Effect sizes not retrieved (background, not fetched: strongest correlates were task aversiveness, low self-efficacy, impulsiveness, low conscientiousness; I cannot confirm numbers). Note the definition's built-in criterion: "expecting to be worse off", which is the avoidance versus real-limit distinction, but the paper gives no field method to separate them. I found no validated method to distinguish avoidance from genuine incapacity (fatigue, constraint) in everyday life. · Meta-analysis (correlational) · Mostly accepted; TMT contested · [S14]
9. **Personalisation via reinforcement learning can beat fixed and random content, modestly.** PEARL (Fitbit users, 13,463 randomised, 7,711 analysed, 4 arms: no nudge, random from a bank of 155 nudges, fixed survey-based logic on activity barriers, RL). At 1 month RL beat control by +296 steps/day, random by +218, fixed by +238; at 2 months +210 versus control (p=0.012); gains modest, mostly female self-selected users, retention a challenge. Whether the fixed arm used COM-B could not be confirmed from the abstract page (an earlier snippet said "baseline COM-B survey"). · Large RCT, preprint then JMIR 2026 · Single trial, not replicated · [S15]
10. **Smaller personalisation evidence.** MyBehavior pilot: n=9 versus n=8, 3 weeks, too small to conclude. Personalised mobile lifestyle meta-analysis (2021): moderate positive effect; system-captured data for personalisation outperformed self-report. Computer-tailored communication (2023 meta-analysis): g=0.16 versus general information, g=0.29 versus no information; risk of bias concerns. · Meta-analyses of tailoring (heterogeneous) · Contested · [S16, S17, S18]
11. **Prompt effects decay.** HeartSteps micro-randomised trial (44 adults, 6 weeks, up to 5 decisions/day): any suggestion +14% in 30-minute steps (p=.06); walking suggestions +24% (59 steps, p=.02), strongest at start (+107%, 271 steps) then declining over time; antisedentary suggestions no detectable effect. Randomisation was set to about 2 suggestions/day to limit habituation. · Micro-randomised trial, small n · Decay seen within one trial; not replicated here · [S19, S20]
12. **JITAI framework names habituation and burden as unsolved.** Defines habituation (decline in response with repeated exposure) and lists mitigations: bank of varied content, vary media and signal type, novelty; includes a "provide nothing" option for non-receptivity. Says JITAI evaluation is early-stage, dynamic theories are missing, and engagement/fatigue dynamics are poorly understood. Mitigations are proposals, not tested effects. · Theory/framework · n/a · [S21]
13. **Bandit practicalities.** In a low-sodium app trial design, sparse data (2-4 decision points/week) forced a proxy reward (app open within 30 minutes); hierarchical Bayesian model started from a population policy and personalised as data accrued; Thompson sampling chosen; randomisation probability capped at 0.95 to preserve causal inference; habituation and burden are delayed effects a myopic bandit ignores (a per-message cost proposed). In simulation the simple model won when moderators were weak. No number of days to useful personalisation was found. · Design paper (arXiv) · n/a · [S22]

### The reader's reading against the design (letters refer to the assumptions in its brief; superseded by "What it means for Mark 3")

**A. Diagnosis by capability/opportunity/motivation plus "avoidance or real limit", decided on evidence.**
- COM-B: *silent-to-weak*. Widely used for design; no evidence it improves outcomes; categorisation is reported to be hard (F1, F2). Using it as a diagnostic checklist is reasonable but unvalidated.
- Avoidance versus limit: *silent*. Steel's definition (delay despite expecting to be worse off) supports the concept; the intention-behaviour gap (F7) shows that "wanting" is a poor guide. I found no validated discriminating method. Anticipated versus experienced satisfaction, sleep and mood as discriminators are the design's own hypotheses (the affective-forecasting literature is background, not searched).
- Risk: the diagnosis categories are hypotheses with no outcome evidence (F4, F5).

**B. Playbook tagged by diagnosis; few ranked moves.**
- *Contradicts the strong form / supports the weak form.* The BCT taxonomy gives a reliable vocabulary (F3). The tags would rest on the Theory and Techniques Tool, which is hypothesis-grade (F4). No evidence that matching beats unmatched (F5). The one head-to-head (PEARL) had a rule-based matched arm do no better than random (F9), though its rule quality is unknown.
- Also: feedback on performance may harm inactive people (F6), so "ranked moves" should include harm-avoidance.

**C. Literature-weighted ranking first, then the user's own record; mostly exploit, sometimes explore.**
- *Supports.* PEARL's RL arm beat random and fixed (F9); hierarchical Bayesian shrinkage from a population prior to individual is the described practice (F13). Caveat: effects are small (about 200-300 steps/day) and the population prior from the literature is weak (F6), so the "literature prior" is a weak start. Sparse, one-user data is the binding limit (F13); no per-user data-requirement figure found.

**D. Never the same move twice running; change the move.**
- *Partly supports.* Varied content is the JITAI-proposed habituation mitigation (F12) and PEARL's random arm used a varied bank. But I found no experiment showing variation beats repetition of the best option, and a hard rule would forbid repeating a move that works. Evidence for decay (F11) supports less frequent prompting more than rotation as such.

**E. Every push an experiment; outcomes feed back; push fades as the behaviour becomes self-sustaining.**
- *Supports the experiment/feedback part* (micro-randomised trials, F11; bandits, F13). *Fade-out:* silent here; HeartSteps shows decay of effect (F11) but I found no evidence on whether a faded push leaves a self-sustaining behaviour. Note that outcomes must be measured (proxy rewards like app opens may stop tracking the behaviour, F13).

### The reader's questions for an expert

1. Is there any trial in which interventions chosen by COM-B/BCW diagnosis were compared with interventions chosen without it?
2. Have Theory and Techniques Tool links been tested for predicting outcomes since 2020 (mediation studies)?
3. Any validated, field-usable way to separate avoidance from capacity limits (fatigue, constraint)? Are the Steel effect sizes for task aversiveness and self-efficacy as I remember?
4. How many decision points per person does a contextual bandit need before beating a fixed rule? What do N-of-1 or single-user adaptive studies show?
5. Does repeating the best-performing prompt decay faster than rotating among adequate prompts? Any trial (not just proposal)?
6. What does the literature say about the Webb and Sheeran critique (Dablander exchange) for how much to invest in motivation work?
7. Is there harm from nagging (reactance) measured in digital prompts?

## Sources

| # | Citation | Link | Open access? | Read? | Takeaway |
|---|---|---|---|---|---|
| S1 | Michie, van Stralen, West 2011, Behaviour Change Wheel, Implementation Science | https://pubmed.ncbi.nlm.nih.gov/21513547/ (PMC3096582) | yes | search result only | framework; effectiveness research called for |
| S2 | Systematic review citing BCW use (Mather 2022, Syst Rev) | https://link.springer.com/content/pdf/10.1186/s13643-022-02030-2.pdf | yes | search result only | used to map barriers, not outcomes |
| S3 | Atkins et al. commentary on COM-B application, Transl Behav Med | https://discovery.ucl.ac.uk/id/eprint/10118334/3/Atkins_Commentary-Position%20Paper_Main%20text_TBM_revised_12.10.20.pdf | yes | fetch failed (binary) | difficulty categorising determinants |
| S4 | "The limits of COM-B and the Behaviour Change Wheel" (Substack) | https://thinkingaboutbehavior.substack.com/p/the-limits-of-com-b-and-the-behaviour | yes | search result only | too broad, weak prediction (non-peer-reviewed) |
| S5 | Michie et al. 2013, BCT Taxonomy v1, Ann Behav Med | https://pubmed.ncbi.nlm.nih.gov/23512568/ | abstract | search result only | 93 BCTs; 23 of 26 frequent BCTs kappa at least .60 |
| S6 | BCT Taxonomy v1 development paper (UCL) | https://discovery-pp.ucl.ac.uk/1400691/1/Michie_et%20al.%20%28in%20press%29%20-%20BCT%20Taxonomy%20v1%20development%20paper.pdf | yes | search result only | 80 of 93 good reliability |
| S7 | Upper level of Behaviour Change Intervention Ontology | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7868854/ | yes | search result only | 42 entities; HBCP successor |
| S8 | Carey et al. 2019, BCT-MoA links, Ann Behav Med | https://pmc.ncbi.nlm.nih.gov/articles/PMC6636886 | yes | read | 2,636 hypothesised links; 0.9% tested; no matching-outcome data |
| S9 | Johnston et al. 2020/21, Theory and Techniques Tool (Connell 2019 consensus combined), Transl Behav Med | https://pmc.ncbi.nlm.nih.gov/articles/PMC8158171 | yes | read | 92 links, 465 non-links, 899 unresolved; untested |
| S10 | Prestwich et al. 2014, Does theory influence effectiveness? Health Psychol | https://eprints.whiterose.ac.uk/92240/3/APrestwich_Health%20Psychology_2014.pdf | yes | fetch failed (binary) | search snippet only |
| S11 | Michie et al. 2009, meta-regression, Health Psychol | https://pubmed.ncbi.nlm.nih.gov/19916637/ | abstract | read (via Europe PMC) | pooled 0.31; self-monitoring plus control theory 0.42 vs 0.26 |
| S12 | Spring et al. meta-review of BCTs | https://pmc.ncbi.nlm.nih.gov/articles/PMC7429262 | yes | read (first 100k chars) | no consistent BCT; low review quality |
| S13 | Webb & Sheeran 2006, Psychol Bull | https://pubmed.ncbi.nlm.nih.gov/16536643/ | abstract | read (via White Rose) | d=0.66 intention vs d=0.36 behaviour |
| S14 | Steel 2007, Nature of procrastination | https://prism.ucalgary.ca/handle/1880/47914 | yes | search result only | definition; TMT; effect sizes not retrieved |
| S15 | PEARL trial, arXiv 2508.10060 / JMIR 2026 e91156 | https://arxiv.org/abs/2508.10060 | yes | read abstract page only | RL beat random and fixed by ~200-300 steps |
| S16 | MyBehavior pilot, JMIR mHealth 2015 | https://mhealth.jmir.org/2015/2/e42/ | yes | search result only | n=17, personalised vs not; too small |
| S17 | Personalized mobile technologies meta-analysis 2021 | https://pubmed.ncbi.nlm.nih.gov/33774008/ | abstract | search result only | moderate effect; system data better |
| S18 | Computer-tailored communication meta-analysis 2023 | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10585448/ | yes | search result only | g=0.16 / 0.29 |
| S19 | Klasnja et al. 2019, HeartSteps MRT, Ann Behav Med | https://pubmed.ncbi.nlm.nih.gov/30192907/ | abstract | read (via Europe PMC) | effect strongest early, faded |
| S20 | HeartSteps time-varying analysis, arXiv 2410.15049 | https://arxiv.org/pdf/2410.15049 | yes | fetch failed (binary) | decay estimates not read |
| S21 | Nahum-Shani et al. 2018, JITAI framework | https://pmc.ncbi.nlm.nih.gov/articles/PMC5364076 | yes | read (first 100k chars) | habituation and burden unsolved; "provide nothing" option |
| S22 | Practical considerations designing an online learning algorithm for mHealth, arXiv 2511.08719 | https://arxiv.org/html/2511.08719v1 | yes | read | sparse data, proxy reward, cold start, habituation flagged |



Sources wanted but not reachable: [sources_wanted_not_accessible_2026-12-14.md](sources_wanted_not_accessible_2026-12-14.md).


