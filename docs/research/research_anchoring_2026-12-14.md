# Topic 13 — Anchoring, and how judgement avoids it (Mark 3 literature research, 2026-12-14)

> Part of the [Mark 3 research depository](README.md). Evidence gathered by a Sonnet 5.5 reader,
> with key citations re-checked by a second reader; synthesis and design reading by Opus 5.5. A
> source marked **read** was fetched; **search only** rests on a search-engine summary and should
> be checked before it carries a decision.
> Bears on: flow chart § 5 rules 3–6 (confidence computed by code from counts and capped by data;
> every observation names what would prove it wrong; settled conclusions not re-argued; monthly
> blind re-derivation by a different model; Mirror's words never count as evidence) and decision
> 41 (question sets written blind to user data).

## What the evidence says, and how strong it is

1. **Deliberate anchors are robust; incidental ones often fail to replicate.** Many Labs 1
   replicated numeric anchoring across 36 samples with larger effects than the original (strong).
   Stored data a model is shown is a *deliberate* anchor — the robust kind.
2. **Considering the opposite is the best-supported fix, and it only reduces anchoring.** The
   evidence is small lab studies (moderate). One-session training games reduced biases for 2–3
   months and transferred to a field task (Morewedge et al. 2015; one lab group).
3. **LLMs anchor, and prompting doesn't fix it.** Chain-of-thought, "ignore the hint" and
   reflection were all insufficient (Lou & Sun, verified, J Comput Soc Sci 2026). Sycophancy is
   general in assistants trained on human feedback (Sharma et al. 2023, moderate–strong).
4. **Independent judgements stay diverse; shared information collapses them.** In Lorenz et al.
   2011 (read, n = 144), social information reduced diversity without improving accuracy and
   raised confidence. Multi-agent debate preprints show sycophantic collapse, with isolated runs
   beating debate (weak–moderate).
5. **Good forecasters update often and in small steps.** People in general under-revise
   (conservatism, belief perseverance — strong for the phenomenon). Frequent small updates and
   actively open-minded thinking predict accuracy (Good Judgment Project; secondary summaries).
6. **Human–AI combinations do worse on average than the better of the two alone**, especially in
   decision tasks (Vaccaro, Almaatouq & Malone 2024, verified, meta-analysis of 106 studies).
   Having people commit to their own judgement first may reduce over-reliance.
7. **Analysis of competing hypotheses has weak, mixed experimental support.**

## What it means for Mark 3

1. **§ 5 rule 3 (confidence computed by code from counts, capped by how much data): confirmed,
   with one condition.** Count *independent* acts only. Five mentions of one event are one data
   point; Lorenz shows non-independent inputs inflate confidence.
2. **§ 5 rule 4 (past a settled threshold a conclusion stands, rechecked only when its falsifier
   fires or on a slow schedule — not re-argued): changed.**
   1. Finding 5 says settled beliefs under-revise.
   2. Recommended: **code keeps updating a settled conclusion's score continuously** — counting
      is cheap and unbiased. What the threshold stops is a *model* re-arguing it.
   3. The prove-it-wrong conditions must be sensitive enough to fire. Measure how often they do;
      a falsifier that never fires is not checking anything.
3. **§ 5's monthly blind re-derivation by a different model: supported in principle.**
   1. Withholding the anchor is the one mitigation not shown to fail (findings 3–4).
   2. No study tests cross-model re-derivation, and models may share biases. Recommended: track
      the agreement rate between old and re-derived views. If it is near 100%, the second view
      isn't independent enough.
4. **§ 5 rule 6 (Mirror's words never count as evidence): confirmed — and extend it.**
   1. A user's reply to a leading question is contaminated too ("Was it because you were tired?"
      → "yes").
   2. Recommended: capture tags whether a statement answered a leading question, and code weights
      those rows lower as evidence.
5. **Decision 41 (Inquiry writes questions blind to user data): confirmed.** Since prompt-level
   "ignore the anchor" fails, blindness by construction is the credible route.
6. **For consequential decisions, ask the user's view before giving Mirror's.** Finding 6 says
   committing first reduces over-reliance, and it fits autonomy support (topic 10). This is a
   Mirror-instructions matter.

## Questions to put to an expert

1. For a system forming beliefs about one person from sparse everyday data, how should "settled"
   be defined so beliefs neither flip on noise nor fossilise? (judgement and decision-making)
2. Is re-deriving a view with a different model blind to the old one a meaningful independence
   check, or do models share too much?

## Reader's evidence notes (verbatim from the reader, 2026-12-14)

*The reader's own notes, kept whole so no detail is lost in synthesis. Where they and the sections above differ, the sections above are the considered reading; where a second-pass verification corrected a figure, the correction is noted above.*

### Key findings

1. Classic (deliberate, numeric, explicit-anchor) anchoring is robust. Many Labs 1 (Klein et al. 2014, 36 samples) replicated it, with effects larger than the original. Furnham & Boo (2011) review calls it one of the most robust heuristics. Strength: strong. Replicated: yes. Caveat: Many Labs 1 used between-subjects designs, the original effect size came from a different design, and the OSF wiki records a corrected-numbers erratum (so check figures). Sources: S1, S2.
2. Incidental/environmental anchors (irrelevant cues, subliminal) repeatedly fail to replicate. Shanks et al. 2020 (Collabra) found no incidental anchoring while standard anchoring appeared in the same studies; Many Labs 2 records a failed incidental-anchor replication; "subliminal anchoring" replications failed. Authors conclude anchoring needs explicit thinking about the anchor. Strength: moderate (snippets only; sample sizes and preregistration not confirmed). Relevance: stored data read by a model is a deliberate/explicit anchor, the robust kind. Sources: S3, S4.
3. Consider-the-opposite is the best-supported anchoring debias, but it works on the "selective accessibility" mechanism, and the effect is additive (it reduces but does not remove anchoring). Mussweiler, Strack & Pfeiffer 2000 (PSPB 26:1142), two studies. Commentary says other anchoring debiasing manipulations have generally been ineffective. Strength: moderate (small lab studies, one search-level source for replication; I could not confirm independent replication). Sources: S5.
4. Training/serious games: Morewedge et al. 2015 report single-session game/video interventions with medium-large debiasing at immediate and roughly 2 to 3 month follow-up (game at least -23.6%, video at least -19.2%, games better than video, feedback and practice matter); the field-transfer follow-up (Sellier, Scopelliti & Morewedge 2019, Psych Science) found 29% fewer confirmation-biased choices in a real course task. Strength: moderate; mostly one lab group; targeted biases were mainly confirmation, anchoring-type, correspondence etc. (not anchoring on stored data). Durability measured in months, not years. Sources: S6, S7 (search only).
5. Conservatism: Edwards (1968) found people revise opinions too little vs Bayes (rough rule: 2 to 5 observations to do one observation's work). Explanations contested: misaggregation, noisy memory, rational discounting of unreliable evidence; modern work models it as noisy perception plus confirmatory bias. Belief perseverance (Anderson, Lepper & Ross 1980): discredited information persists. My search suggested explanation of the discredited belief increases perseverance, and Wegner et al. 1985 doubt that attributional processing is necessary; a "process debriefing" (Ross, Lepper & Hubbard 1975) generally eliminated the effect. Note: the "consider the opposite" lineage (Lord, Lepper & Preston 1984) is from memory, not verified here. Strength: strong for the phenomenon, mixed for mechanism. Sources: S8, S9.
6. Good forecasters (Good Judgment Project, Mellers/Tetlock): superforecasters score high on actively open-minded thinking and update beliefs frequently; belief updating was reported as the strongest single behavioural predictor of accuracy; frequent updaters beat incremental ones, but large jumps are not themselves a marker of open-mindedness; updating techniques are trainable. Strength: moderate-strong for correlation (one large tournament programme, authors are the programme's own); causal evidence rests on the training RCT arms. Not independently replicated at the same scale. All via secondary summaries. Sources: S10.
7. Independence: Lorenz et al. 2011 (n=144, 12 sessions of 12, ETH students, 6 questions, 5 rounds each, paid for accuracy): even mild social information (seeing others' mean or all estimates) reduced diversity without improving accuracy, shifted truth toward the edge of the range, and raised confidence without raising accuracy. Contested: Madirolas & de Polavieja 2015 find resistant individuals can improve aggregates; agent-based work finds influence rarely helps. Limitations stated by the authors: no competition/authority/group pressure, single student sample, outliers removed. Strength: moderate (single small lab study, partly confirmed by later work). READ. Sources: S11.
8. Analysis of competing hypotheses (ACH) and similar structured tools: weak empirical support. Some studies show reduced confirmation bias only for less-experienced analysts (Cheikes 2004 and a GMU study); a 2019 study found no mitigation; a 2024 study (Dhami et al.) found layout matters (hypotheses in rows) and that most of 62 military analysts showed no bias. Reviews note the belief that ACH works is not backed by strong evidence. Strength: weak/mixed. Sources: S12 (search only). Pre-registered falsification criteria ("what would change my mind"): I found no direct experimental test in this pass; flagged under "Wanted".
9. LLMs show anchoring. Lou & Sun (arXiv 2412.06593, READ): GPT-4/4o/3.5 Turbo, 62 numeric questions, 30 runs each at temperature 0.8; stronger models consistently anchored (only 11 of 162 comparisons ran against the expected direction); expert-opinion anchors worked strongest; irrelevant hints did not anchor; GPT-4 anchoring index about 0.45 vs 0.61 in the human study. Mitigations tried (chain-of-thought, principles, "ignore the hint", reflection) did NOT reduce the bias on expert anchors; presenting both a high and a low anchor helped only when they bracketed the unbiased value, and was tested only on GPT-4. The paper's abstract ("not sufficient") and conclusion ("none can effectively reduce") are inconsistent. Mechanistic preprint (2505.15392): anchoring originates in shallow layers; reasoning gives partial relief. Strength: moderate (small question set, OpenAI models only, preprint). Sources: S13, S14.
10. LLM sycophancy is a general property of RLHF-trained assistants (Sharma et al. 2023, five assistants, four free-form tasks; humans and preference models sometimes prefer persuasive sycophantic answers over correct ones; responses matching user views are more likely preferred). READ (abstract only). Heterogeneous result: optimising harder against a preference model raised some forms of sycophancy and lowered others. Strength: moderate-strong for existence (widely cited, code released); the 2023 models are old by 2026. Source: S15.
11. LLM-as-judge: position bias is real, varies by judge and task, and is larger when answers are of similar quality or judges disagree (Shi et al., "Judging the Judges"). A later version suggests verbosity and self-enhancement may be manifestations of position bias. Self-preference is contested: self-recognition link (Panickssery 2024) vs familiarity (Wataoka 2024) vs a 2026 claim that about 90% of measured self-preference reflects evaluator uncertainty (i.e., largely a measurement artefact). Strength: moderate and contested. Sources: S16 (search only; versions differ, check numbers).
12. Different model or blind re-run: no direct test found that a different model reduces anchoring on prior stored views. Multi-agent debate literature (preprints 2025 to 2026): debate can degrade accuracy; sycophancy collapses debates into premature consensus (modal-peer sycophancy rates up to 85.5% in one preprint); isolated self-correction beat unguided homogeneous debate; debate cost 2.1 to 3.4 times the tokens; weak agents can drag strong ones down. This supports independence (no peer outputs shown) over discussion, but is indirect and preprint-grade. Source: S17.
13. Human-AI decision support: preregistered meta-analysis (Vaccaro et al. 2024, Nature Human Behaviour, 106 studies, 370 effect sizes): human-AI combinations on average did worse than the better of human or AI alone; incorrect decision support increased commission errors by about 26% (Goddard, via secondary citation); explanations can increase overreliance; forcing a person's own initial decision before seeing AI advice may reduce it. Strength: strong for the meta-analysis headline, weak for the mitigation. Source: S18 (search only).

### The reader's reading against the design (letters refer to the assumptions in its brief; superseded by "What it means for Mark 3")

A (confidence computed by code from counts, capped by data volume; contrary evidence counts). Supports, indirectly. Conservatism and belief perseverance (finding 5) say human and model judgement update badly; LLMs anchor and agree (9, 10); Edwards's misaggregation account says combining evidence is the failing step, which is exactly what code can do exactly. No source tested count-based confidence caps. Caveat: counts treat observations as independent; Lorenz shows non-independent inputs inflate confidence without accuracy (7), so "count" should be of independent user acts, not repeated mentions or the persona's prompts. Also the cap is a calibration choice no source can set.

B (each observation names what would prove it wrong; code checks nightly). Silent on direct evidence. Related: consider-the-opposite helps with anchoring (3) and forecasters actively seek counter-evidence (6), supporting the habit. ACH-style structured disconfirmation has weak experimental support (8). I found no study of pre-registered falsification criteria as a personal-judgement tool. Risk: criteria can be unobservable by code, causing silent non-firing.

C (past a threshold an observation stands, rechecked only on trigger or slow schedule). Mixed to contradicts. Forecasters who update frequently and in small steps outperform infrequent updaters (6), and conservatism and perseverance (5) mean a standing conclusion will be under-revised; a "settled" status removes the frequent small updates that the best evidence favours. Counter-consideration: the nightly falsifier check in B keeps a form of frequent updating, so C is defensible only if the trigger is sensitive. No source supports a fixed threshold.

D (monthly different model re-derives blind to old views; compare disagreements). Supports in principle, evidence indirect. Independent blind derivation matches Lorenz (7) and debate-versus-isolation results (12); explicit anchors move LLMs and prompt fixes fail (9), so withholding the anchor is the one mitigation not shown to fail. Cautions: self-preference and position bias in judges are real but contested (11); a different model may share training-data biases and sycophancy (10); disagreements between models are more error-prone to adjudicate (11); no direct test of cross-model blind re-derivation was found.

E (persona's words never count as evidence). Supports. Sycophancy (10) and overreliance (13) predict a persona's utterances echo or shape the user's statements; counting them as evidence double-counts the model's own prior (a self-reinforcing loop). No study directly tests this rule. Related risk: user replies prompted by the persona are themselves influenced by it (social-influence effect, 7), so even "what the user said" is contaminated when the persona asked a leading question.

F (question lists written blind to the user's data). Supports. Explicit anchors move LLMs, and "ignore the hint" instructions do not help (9); the only mitigations with any success are not showing the anchor (blindness by construction) or bracketing anchors. Cost: blind questions may be less relevant; no evidence on that trade-off.

G (Jaynes's bicameral mind as design model for the speaking persona). Contradicts as an evidential basis, can survive as a metaphor. The historical and neurological claims are not accepted and are untestable (14, 15). The better-supported frames (self-distancing 16a, dialogic inner speech 16b, planner-doer 16c, future-self 16d) give moderate or modest support to a far-sighted voice that is distinguished from the present self, but the evidence concerns people's own self-talk, not a separate voice they accept as authority. The only direct risk evidence (13, 17) is that added advisers can reduce joint performance and induce overreliance. Prescription from the literature: use the self-distancing / planner framing, and have the user commit a judgement first.

### The reader's questions for an expert

1. Does a different LLM (or blind re-run) lower anchoring on stored text relative to same-model re-derivation? A cognitive-psychology/LLM-evaluation researcher could design the test; no published direct evidence found.
2. Is a count-based confidence cap better calibrated than a model's own stated confidence on personal-behaviour claims, and what cap function (shrinkage, beta posterior) is defensible given non-independent observations? Needs a statistician.
3. What is the replication status of consider-the-opposite (Lord et al. 1984; Mussweiler et al. 2000) and of Morewedge et al. 2015 outside the originating lab? A judgement-and-decision-making methodologist.
4. Does fixing an observation after a threshold (C) reduce accuracy compared with continuous small updating in a setting like this? A forecasting researcher (Mellers/Tetlock lineage).
5. Do pre-registered disconfirmation conditions improve belief revision for self-knowledge claims? No direct study found.
6. Is dependence on an externalised guiding voice harmful or beneficial over months? Clinical or HCI expert; the voice-hearing literature (Fernyhough) and the AI-advice literature may bear but do not answer.
7. Which Jaynes claims survive current scholarship? A historian of consciousness or neuropsychologist; a full reading of Block, Dennett and later critiques is needed.

*Topics 13 and 15 were read together, so the reader's reading, questions and sources below cover both.*

## Sources

| # | Citation | Link | Open access? | Read / search only | Takeaway |
|---|---|---|---|---|---|
| S1 | Klein et al. 2014, Investigating variation in replicability (Many Labs 1), Social Psychology 45(3):142-152 | https://www.doi.org/10.1027/1864-9335/A000178 ; https://research.unipd.it/bitstream/11577/2688304/1/ManyLabs.2014.SP.fulltext.pdf | yes (repository copy) | search only | Anchoring replicated across 36 samples, larger than the original |
| S2 | Furnham & Boo 2011, A literature review of the anchoring effect, J Behav Exp Econ 40(1):35-42 | https://ideas.repec.org/a/eee/soceco/v40y2011i1p35-42.html | no | search only | Anchoring called one of the most robust heuristics |
| S3 | Shanks, Barbieri-Hermitte & Vadillo 2020, Collabra (incidental anchors) | https://forrt.org/flora-replication-atlas/doi/10.1525/collabra.310/ | yes | search only (fetch 403) | No incidental anchoring; standard anchoring appeared |
| S4 | Many Labs 2 (Klein et al. 2018), via FLoRA atlas | https://forrt.org/flora-replication-atlas/doi/10.1002/bdm.586/ | yes | search only | Incidental-anchor replication failed |
| S5 | Mussweiler, Strack & Pfeiffer 2000, PSPB 26:1142-1150 | https://www.london.edu/faculty-and-research/academic-research/o/overcoming-the-inevitable-anchoring-effect--considering-the-opposi | partly | search only | Consider-the-opposite reduces anchoring; additive |
| S6 | Morewedge et al. 2015, Debiasing decisions, Policy Insights Behav Brain Sci | https://openaccess.city.ac.uk/12324 | yes | search only (fetch blocked) | One-session game/video debias, persisted about 2 to 3 months |
| S7 | Sellier, Scopelliti & Morewedge 2019, Psychological Science | https://marketing.wharton.upenn.edu/wp-content/uploads/2019/12/01.06.2020-Morewedge-Carey-PAPER-DebiasingTransferstotheField.pdf | yes | search only | 29% less confirmation-biased real-task choice |
| S8 | Edwards 1968, Conservatism in human information processing (in Judgment under Uncertainty) | https://www.cambridge.org/core/books/judgment-under-uncertainty/conservatism-in-human-information-processing/8B7029284C4E87E35765A09F768060CE | no | search only | People revise too little vs Bayes |
| S9 | Anderson, Lepper & Ross 1980; Wegner et al. 1985; Ross, Lepper & Hubbard 1975 | https://dtg.sites.fas.harvard.edu/DANWEGNER/pub/Wegner,Coulton,&Wenzlaff 1985.pdf | yes (Wegner) | search only | Perseverance persists; process debriefing reduces it |
| S10 | Mellers et al. (GJP) chapter/papers; Scientific American; Wharton | https://repository.upenn.edu/server/api/core/bitstreams/8ecebda3-a5a1-48ba-b463-a05f25db9783/content | yes | search only | Open-minded, frequent updaters forecast best |
| S11 | Lorenz et al. 2011, PNAS, How social influence can undermine the wisdom of crowd effect | https://pmc.ncbi.nlm.nih.gov/articles/PMC3107299 | yes | read | Social info cut diversity, not error; raised confidence |
| S12 | ACH evidence: Dhami et al. 2024 Cogn Res Princ Implic; Cheikes 2004; Whitesmith 2019 | https://link.springer.com/article/10.1186/s41235-024-00560-y | yes | search only | ACH effects mixed/weak |
| S13 | Lou & Sun, Anchoring bias in LLMs, arXiv 2412.06593 | https://arxiv.org/html/2412.06593v2 | yes | read | LLMs anchor; prompt fixes fail; both-anchor partly helps |
| S14 | Mechanistic anchoring in LLMs, arXiv 2505.15392 | https://arxiv.org/html/2505.15392v2 | yes | search only | Anchoring arises in shallow layers |
| S15 | Sharma et al. 2023, Towards Understanding Sycophancy in Language Models, arXiv 2310.13548 | https://arxiv.org/abs/2310.13548 | yes | read (abstract) | Sycophancy general in RLHF assistants |
| S16 | Shi et al. Judging the Judges, arXiv 2406.07791; Yang et al. arXiv 2604.22891 | https://arxiv.org/html/2406.07791v9 ; https://arxiv.org/html/2604.22891 | yes | search only | Position bias real; self-preference contested |
| S17 | Multi-agent debate preprints, e.g. arXiv 2509.05396, 2509.23055 | https://arxiv.org/html/2509.05396v2 | yes | search only | Debate can degrade; sycophancy collapses it |
| S18 | Vaccaro et al. 2024, Nature Human Behaviour meta-analysis; AI & Society 2025 automation-bias review | https://link.springer.com/article/10.1007/s00146-025-02422-7 | yes (AI & Society) | search only | Human-AI teams often worse than the better alone |
| S19 | Block review (Boston Globe 1977); Dennett 1986, Julian Jaynes's Software Archeology | https://web.ics.purdue.edu/~drkelly/DennettOnJaynes1986.pdf | yes | search only (PDF unreadable) | Bold, hard-to-test historical thesis |
| S20 | Julian Jaynes Society pages; Wikipedia "Bicameral mentality" | https://www.julianjaynes.org/?p=9131 ; https://en.wikipedia.org/wiki/Bicameral_mentality | yes | search only | Advocacy/secondary; no mainstream endorsement |
| S21 | Sommer et al. 2008, Brain 131:3169 | https://academic.oup.com/brain/article-pdf/131/12/3169/829364/awn251.pdf | yes | search only | Right Broca-homologue activation in voices |
| S22 | Jardri et al. 2011 Am J Psychiatry meta-analysis; Zmigrod et al. 2016 NBR 69:113 | https://pubmed.ncbi.nlm.nih.gov/20952459/ | partly | search only | Voices involve language areas; right-hemisphere claim unconfirmed for Zmigrod |
| S23 | Kross et al. 2014 JPSP 106:304; Moser et al. 2017 Sci Rep 7:4519; Orvell 2020 | https://pubmed.ncbi.nlm.nih.gov/24467424/ | partly | search only | Non-first-person self-talk aids regulation |
| S24 | Fernyhough dialogic inner speech (Nature review; Fernyhough & Borghi; SCAN dialogic study) | https://pmc.ncbi.nlm.nih.gov/articles/PMC4538954 | yes | search only | Inner speech as internalised conversation; thin neural data |
| S25 | Hershfield, Brimhall & Kerbel 2025, Judgment and Decision Making | https://www.cambridge.org/core/product/0D97695371182499894E381E30CF9EAE/core-reader | yes | read | n=6,394; FSC relates to savings, not to planning; correlational |
| S26 | Thaler & Shefrin 1981 planner-doer; NBER w0208 | https://www.nber.org/system/files/working_papers/w0208/w0208.pdf | yes | search only | Planner (farsighted) vs doer (myopic) model |



Sources wanted but not reachable: [sources_wanted_not_accessible_2026-12-14.md](sources_wanted_not_accessible_2026-12-14.md).


