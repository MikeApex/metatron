# Topic 11 — Two-speed agent designs (Mark 3 literature research, 2026-12-14)

> Part of the [Mark 3 research depository](README.md). Evidence gathered by a Sonnet 5.5 reader;
> synthesis and design reading by Opus 5.5. A source marked **read** was fetched; **search only**
> rests on a search-engine summary and should be checked before it carries a decision.
> Bears on: decision 4 (one Mirror at two depths — light while the user waits, heavy when nobody
> is or in parallel; depth set by code in milliseconds, biased heavy at first) and decision 15 (the
> replay test).

## What the evidence says, and how strong it is

1. **Talker–Reasoner (Christakos et al., DeepMind 2024; read) is a design proposal with only a
   qualitative case study.**
   1. The reasoner writes a structured belief state to memory; the talker reads the latest one,
      which may be stale.
   2. The rule for when the talker waits is informal: in the case study it waits only during
      planning.
   3. There are no metrics. The authors themselves name stale beliefs and snap judgements as
      failure modes.
2. **Other fast/slow designs report gains on benchmarks, not in conversation** (search only).
   1. SwiftSage scored 84.7 against 33.8–45.3 on a text game.
   2. Sleep-time compute (precomputing between queries) cut test-time compute about 5×, but only
      when the next query is predictable.
3. **Routing each request to a small or large model saves cost, but routers are often
   inaccurate.** FrugalGPT reports up to 98% savings (best case) and RouteLLM 35–85%. Several 2026
   preprints (search only) find learned routers often fail to beat the best single model and
   drift toward the strong model.

## What it means for Mark 3

1. **Decision 4 (one Mirror at two depths): in line with current practice, but there is no
   evidence to borrow.** The nearest precedent is unevaluated. The replay test (decision 15) is
   therefore the evidence, not a formality.
2. **Expect the depth rule to be imperfect.** Decision 4's "biased heavy at first" matches how
   routers fail (finding 3). Recommended: label a replay sample with "was depth needed?" and
   report the rule's misses both ways. A light reply that needed depth — a wrong or consequential
   statement — is the costly miss, and decision 15 already counts those.
3. **Stale beliefs between the layers are the named failure mode.** Recommended: stamp every
   heavy-Mirror output (plan, notes, assembled depth) with the journal position it was built from,
   and always give the light call the messages since that point, so it never acts on a belief
   older than the conversation in front of it.
4. **Precomputing when nobody is waiting pays off only where the next need is predictable**
   (finding 2). The plan declaring tomorrow's needs, and depth assembled by code ahead of time,
   are the right uses of it.

## Questions to put to an expert

1. What signals best predict, before replying, that a conversational turn needs deeper reasoning?
   (conversational-AI engineer)
2. How do production systems keep a fast responder from acting on a slow reasoner's stale state?

## Reader's evidence notes (verbatim from the reader, 2026-12-14)

*The reader's own notes, kept whole so no detail is lost in synthesis. Where they and the sections above differ, the sections above are the considered reading; where a second-pass verification corrected a figure, the correction is noted above.*

### Key findings

1. Talker-Reasoner (Christakopoulou, Mourad, Mataric; Google DeepMind; arXiv 2410.08328, Oct 2024; NeurIPS 2024 OWA workshop poster) is a design proposal with only a qualitative case study (a sleep-coaching agent). Talker (Gemini 1.5 Flash) converses and reads memory; Reasoner does multi-step reasoning, tool calls and belief formation, writing a structured belief state (JSON/XML: goals, habits, barriers) to memory. The Talker reads the latest stored belief, which may be stale because the Reasoner is asynchronous. The wait variable is described informally; in the case study the Talker waits only when the coaching phase is "planning", otherwise it answers at once from the last belief. No quantitative metrics, baselines or latency measurements, even though lower latency is claimed as a benefit. Stated limitations: stale/biased beliefs, "snap judgement" answers, easier-question substitution, open question of when to invoke the Reasoner. Strength: design proposal without evaluation. Not replicated. [read: arxiv html]
2. SwiftSage (Lin et al., NeurIPS 2023 spotlight, arXiv 2305.17390): small fine-tuned seq2seq model (fast) plus GPT-4 (slow), combined by heuristics. ScienceWorld, 30 task types, average score 84.7 vs 33.8 (SayCan), 36.4 (ReAct), 45.3 (Reflexion); fewer tokens per action. Benchmark evidence in a text-game environment (not conversation, no human latency measure); no independent replication seen. The "fast" module is a trained policy, not a light call of the same model. [search only]
3. Sleep-time compute (Lin, Snell et al., Letta/UC Berkeley, arXiv 2504.13171, Apr 2025): precomputing over context before the query arrives cut test-time compute about 5x at equal accuracy on Stateful GSM-Symbolic/AIME; accuracy +13%/+18% with more sleep-time compute; amortised 2.5x cheaper per query across related queries. Explicit condition: works when queries are predictable from context; otherwise standard test-time compute is preferable. Benchmark (synthetic, constructed stateful variants); preprint; I did not check for a peer-reviewed venue. [search only]
4. FrugalGPT (Chen, Zaharia, Zou, 2023, arXiv 2305.05176): cascade with a learned accept/reject scorer; matches best single LLM with up to 98% cost reduction (59% on COQA to 98% on HEADLINES) or +4% accuracy at equal cost. Benchmark on 2023-era APIs; 98% is a best case. Cascade means the cheap model is tried first and its answer is scored, so latency of failed attempts is added (my inference, not a stated finding). [search only]
5. RouteLLM (Ong et al., ICLR 2025, arXiv 2406.18665): routers trained on Chatbot Arena preference data pick strong vs weak model; over 85% cost reduction on MT-Bench, 45% on MMLU, 35% on GSM8K at maintained quality (project page figures; savings depend heavily on benchmark). Benchmark. [search only]
6. Evidence that deciding depth per request is hard (2026 preprints, all search-snippet only, not read in full, treat as leads): RouterBench (Hu et al. 2024, 405k outcomes); a "routing plateau" paper (arXiv 2606.07587) reports top routers within 0.23 points of each other, well below the per-query oracle; LLMRouterBench (2601.07206) reports several recent routers, including a commercial one, did not beat the best single model; "routing collapse" (2602.03478) reports routers drift toward always using the strong model; TwinRouterBench (2605.18859) in agentic multi-step tasks found a router too conservative to route to the cheap model. Net: routers save money mostly on easy benchmarks; accuracy at predicting "small model suffices" is modest; failure tends toward over-routing to the big model (the direction the design under review already biases toward).
7. Failure modes named in primary sources: stale beliefs and snap judgements when the fast layer runs ahead of the slow layer (Talker-Reasoner, read). Overconfident fast layer is the same issue; no quantitative study found.

### The reader's reading against the design (letters refer to the assumptions in its brief; superseded by "What it means for Mark 3")

A (one persona, two depths; code chooses depth in milliseconds; biased toward heavy at first). Supports the architecture in principle (Talker-Reasoner, SwiftSage, sleep-time compute, cascades), but all with weak or domain-specific evidence (a case study with no metrics; text-game benchmark; synthetic math). Supports the "biased toward heavy at first" choice: routers' known failure modes are weakly accurate prediction and drifting toward the strong model, and Talker-Reasoner's stated failure is the fast layer answering confidently from stale beliefs or an easier question. Contradicts any expectation that a millisecond rule-based depth choice will be accurate without data: no source shows accuracy for that, and learned routers beat a best-single-model baseline only inconsistently. Sleep-time compute says precomputation pays only where the next question is predictable.
B (user waits only for transcription, receive, log, estimate depth, assemble context, reply). Silent on the specific pipeline. Talker-Reasoner's shared-memory pattern is similar (Reasoner updates state off the critical path), but the stale-belief risk applies: whatever the slow path wrote after the last turn may not be in context for the next fast reply.
C (streaming kept; holding lines allowed with a tic guard; "let me come back to you" with code enforcing the promise). Streaming: partly supports (finding 16: streamed answers were judged better than identical instant ones; in text). Holding lines: supports for perceived wait (finding 12: natural spoken filler improved perceived response time at 4 s and 6.5 s) but shows no gain in satisfaction or willingness to return, and filler fatigue is flagged (finding 14). The tic guard is consistent with that. Deferral promises: no direct evidence found either way; the nearest relevant fact is the human norm that gaps over about 600-700 ms invite inferences of trouble or refusal (findings 9-10), and an explicit "let me come back to you" removes the ambiguity, but no study tests it. Enforcing the promise in code is design, not evidence.
D (latency: function first, then minimal; no fixed target). Mixed. Contradicts "no target" if the aim is conversation-like feel: human gaps are about 100-300 ms and 600-700 ms+ is read as meaningful, but an LLM voice pipeline cannot meet human gaps, and the empirical agent study found experience degraded past about 4 s (1.5 s was best). Supports "function first" insofar as the delay-with-humanness result (Gnewuch) shows faster is not always better and slowing down can help perceived humanness in text. A usable soft envelope from the evidence: first audible response under about 1.5-2 s preferred, about 4 s a degradation point, with a filler narrowing the penalty. These come from VR/simulated-delay and chat studies and were not tested on a personal-assistant voice product.

### The reader's questions for an expert

1. Is the 0.1 / 1 / 10 s triple traceable to Card, Moran and Newell 1983 (time constants of the human processor), and what does Miller 1968 itself tabulate per transaction type?
2. For a voice assistant (not VR, not text), is the degradation point near 4 s, and does it depend on the question type (a factual query vs a reflective one)?
3. Does a spoken "let me come back to you" followed by a real later reply improve or reduce satisfaction compared with a slow single answer? Is there any study on callbacks or deferral in spoken dialogue?
4. What routing accuracy is achievable for "light call suffices" with a hand-written rule on few signals, compared with a trained router, and what is the cost of a false "light"?
5. How should stale shared state between a fast and a slow layer be detected (version stamps, "belief age" checks)? Is there any evaluation of that failure?
6. Do users read machine silence by human norms (dispreferred-answer inference after about 700 ms)?
7. Does the labour-illusion result from finding 16 carry to speech, where streaming means audio starts early?

*Topics 11 and 12 were read together, so the reader's reading, questions and sources below cover both.*

## Sources

| Citation | Link | Open access? | Read / search | Takeaway |
|---|---|---|---|---|
| Christakopoulou, Mourad, Mataric 2024, Agents Thinking Fast and Slow: A Talker-Reasoner Architecture | https://arxiv.org/abs/2410.08328 (html: https://arxiv.org/html/2410.08328v1) | yes | read | Fast talker, slow reasoner, shared belief memory; case study only |
| Lin et al. 2023, SwiftSage, NeurIPS | https://arxiv.org/abs/2305.17390 | yes | search | Small fast model + LLM planner; ScienceWorld 84.7 average |
| Lin, Snell et al. 2025, Sleep-time Compute | https://arxiv.org/abs/2504.13171 | yes | search | About 5x less test-time compute when queries are predictable |
| Chen, Zaharia, Zou 2023, FrugalGPT | https://arxiv.org/abs/2305.05176 | yes | search | Cascades: up to 98% cost cut at equal accuracy, best case |
| Ong et al. 2025, RouteLLM, ICLR | https://arxiv.org/abs/2406.18665 | yes | search | 35-85% cost cut by benchmark |
| Hu et al. 2024, RouterBench | https://arxiv.org/abs/2403.12031 | yes | search | Benchmark of 405k outcomes for routers |
| Routing plateau / LLMRouterBench / routing collapse / TwinRouterBench (2026 preprints) | https://arxiv.org/abs/2606.07587 ; https://arxiv.org/abs/2601.07206 ; https://arxiv.org/abs/2602.03478 ; https://arxiv.org/abs/2605.18859 | yes | search | Routers near a shared ceiling; often no better than best single model; collapse to strong model |
| Miller 1968, AFIPS Fall JCC | https://doi.org/10.1145/1476589.1476628 | paywalled (ACM) | search | Acceptable response time depends on transaction type |
| Card, Robertson, Mackinlay 1991, CHI | https://doi.org/10.1145/108844.108874 | PDF copies exist, scanned | search + failed fetch | Information workspace; time-constant passage unverified |
| Nielsen 1993, Usability Engineering ch. 5 / NN/g article | https://www.nngroup.com/articles/response-times-3-important-limits/ | article free | read | 0.1 / 1 / 10 s limits |
| Stivers et al. 2009, PNAS | https://pmc.ncbi.nlm.nih.gov/articles/PMC2705608 | yes | read | Mean gap +208 ms across 10 languages; answers faster than non-answers |
| Levinson & Torreira 2015, Frontiers in Psychology | https://pmc.ncbi.nlm.nih.gov/articles/PMC4464110 | yes | read | Gaps about 200 ms vs 600+ ms production; long gaps carry meaning |
| Kendrick & Torreira 2015, Discourse Processes | https://eprints.whiterose.ac.uk/id/eprint/116177/ | yes (manuscript) | search | Only 700 ms+ gaps clearly more dispreferred |
| Gnewuch et al. 2018, ECIS | https://aisel.aisnet.org/ecis2018_rp/113/ | yes | read (abstract) | Dynamic delays raise humanness and satisfaction |
| Gnewuch et al. 2022, BISE, Opposing Effects of Response Time | https://link.springer.com/article/10.1007/s12599-022-00755-x | partly | search only | Prior experience moderates |
| Mitigating Response Delays ... LLM-powered Intelligent Virtual Agents (2025) | https://arxiv.org/abs/2507.22352 | yes | read | N=54; natural filler helps perceived time past 4 s, not satisfaction |
| Abbas et al. 2021, Making Time Fly (HCOMP) | https://ojs.aaai.org/index.php/HCOMP/article/view/18935 | yes | search | Fillers shorten perceived short waits |
| Human Latency Conversational Turns for Spoken Avatar Systems | https://arxiv.org/abs/2404.16053 | yes | search | Filler every turn gets unnatural |
| Worth the Wait? (Chen, Zhu, Zheng) | https://arxiv.org/abs/2611.33050 | yes | read (abstract) | Streamed beats instant 57% vs 29%; slow replies reduce follow-ups |
| Wait for It (latency feedback in VR) | https://arxiv.org/abs/2610.23336 | yes | fetch failed (binary) | Title only |



Sources wanted but not reachable: [sources_wanted_not_accessible_2026-12-14.md](sources_wanted_not_accessible_2026-12-14.md).


