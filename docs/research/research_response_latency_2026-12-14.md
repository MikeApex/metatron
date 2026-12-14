# Topic 12 — Response latency (Mark 3 literature research, 2026-12-14)

> Part of the [Mark 3 research depository](README.md). Evidence gathered by a Sonnet 5.5 reader,
> with two preprints re-checked by a second reader; synthesis and design reading by Opus 5.5. A
> source marked **read** was fetched; **search only** rests on a search-engine summary and should
> be checked before it carries a decision.
> Bears on: flow chart § 2 and decision 5 (the user waits only for transcribe → receive → journal
> → estimate → assemble → reply), decision 8 (streaming kept), decision 7 (holding lines and "let
> me come back to you"), and record § 4.1 point 9 ("function first, then minimal, no target").

## The five citations, checked

| Citation | Status | What it actually supports |
|---|---|---|
| Miller 1968, "Response time in man-computer conversational transactions", AFIPS Fall Joint Computer Conference, pp. 267–277 | real; not read | acceptable delay depends on the kind of transaction (≈2 s often cited); the 0.1 / 1 / 10 s triple is **not** shown to be Miller's |
| Card, Robertson & Mackinlay 1991, "The Information Visualizer", CHI '91, pp. 181–186 | real; time-constant passage not verified (scanned PDF) | time constants for interaction (perceptual ≈0.1 s, immediate response ≈1 s) |
| Nielsen 1993, *Usability Engineering*, ch. 5 | verified | 0.1 s feels instantaneous; 1 s keeps the flow of thought; 10 s is the limit of attention. He credits Miller and Card. Expert synthesis about GUIs |
| Stivers et al. 2009, PNAS, "Universals and cultural variation in turn-taking in conversation" | verified | mean gap +208 ms across 10 languages (median +100 ms); answers that aren't answers come ≈130 ms later |
| Gnewuch et al. 2018, ECIS, "Faster is Not Always Better: Understanding the Effect of Dynamic Response Delays in Human-Chatbot Interaction" | verified (abstract) | in a text chatbot, delays scaled to message length raised perceived humanness and satisfaction |

## What the evidence says, and how strong it is

1. **People take turns in about 200 ms.** Gaps of 600–700 ms or more are read as hesitation or a
   coming "no" (Levinson & Torreira 2015, read; Kendrick & Torreira 2015). No voice pipeline that
   includes a model call reaches human timing.
2. **With an LLM agent in VR, experience degraded past about 4 s** (Maslych et al., CUI '25,
   verified, N = 54). Only *natural* fillers — a gesture plus a spoken line — improved perceived
   waiting. Artificial fillers did nothing. Neither improved engagement or willingness to interact
   again.
3. **Streaming is preferred.** The same stored text won 57% of decisive arena votes when streamed
   against 29% when replayed (Chen, Zhu & Zheng, "Worth the Wait?", preprint, verified). Slow first
   replies reduced follow-up questions.
4. **In text chat, faster is not always better** (Gnewuch 2018). Filler on every turn is reported
   to sound unnatural (search only).
5. **No evidence was found** on "I'll come back to you" deferrals, or on a fast partial answer
   followed by a fuller one.

## What it means for Mark 3

1. **Decision 5 (the user waits for one short pipeline only) and decision 8 (streaming kept):
   confirmed.** Streaming is the best-supported latency measure in this set.
2. **"No latency target" (record § 4.1 point 9): keep it as no target, but add a guardrail
   measure.**
   1. The evidence gives a clear degradation point in voice at about 4 s to first words.
   2. Recommended: the replay test and the Book report time to first words at p50 and p95, and
      flag anything over about 4 s in voice.
   3. This is a measure, not an optimisation target — consistent with "function first".
3. **Holding lines (decision 7): supported for perceived waiting only.** They have to sound
   natural, and they don't raise satisfaction. The subject-level tic guard is the right companion,
   since repeated fillers are reported to grate. Use them only when the wait will be long.
4. **"Let me come back to you" with code holding Mirror to it (decision 7): no evidence either
   way.** Test it in the prepared sample chats (decision 35), with the user's reaction as the
   pass condition.
5. **For text chat, don't optimise below what feels natural** (Gnewuch). Voice is where latency
   bites.

## Questions to put to an expert

1. For a voice assistant whose replies need a model call, what time to first words do users
   tolerate, and does a natural acknowledgement ("mm, let me think") change that? (voice-UX
   researcher)
2. Do users prefer a quick partial answer with a promised follow-up, or one slower full answer?

## Reader's evidence notes (verbatim from the reader, 2026-12-14)

*The reader's own notes, kept whole so no detail is lost in synthesis. Where they and the sections above differ, the sections above are the considered reading; where a second-pass verification corrected a figure, the correction is noted above.*

### Key findings

8. Turn-taking gaps (Stivers et al. 2009 PNAS; read via PMC): 10 languages, 350 consecutive polar questions each coded; overall mean response offset +208 ms, median +100, mode 0; language means within about 250 ms of the cross-language mean (Danish +469, Japanese +7). Answers faster than non-answers in all 10 languages (about 132 ms slower for non-answers); confirmations faster than disconfirmations by 100-500 ms (significant in 7 of 10). Observational corpus study, cross-linguistic; large, widely cited. Concerns polar-question responses in face-to-face conversation, not human-to-machine.
9. Levinson & Torreira 2015 (Frontiers in Psychology 6:731; read via PMC; review plus new analyses): modal gaps 100-200 ms; production latency 600+ ms (single word) to about 1500 ms (sentence), so speakers must plan the reply before the other turn ends. Gaps under 120 ms not perceived as gaps; gaps of 600 ms+ generate unwelcome inferences (Roberts et al. 2011, cited); gaps over 700 ms associated with dispreferred actions (Kendrick & Torreira 2015, cited); a telephone example where about 2 s of silence after a question was heard as "no". Authors note experimental work is "in its infancy". Review, partly based on English telephone and Dutch/Swedish data.
10. Kendrick & Torreira 2015 (Discourse Processes 52(4):255-289; search only): 195 preferred/dispreferred responding actions in telephone corpora; only gaps of 700 ms+ were clearly more often dispreferred; timing is better treated as part of turn construction than as a standalone cue. So a long pause is a cue, not a rule; and a machine's silence is not obviously read as a human's would be (my inference, no direct evidence found).
11. Dynamic response delays (Gnewuch, Morana, Adam, Maedche, ECIS 2018; read abstract only): online experiment, customer-service chatbot; delay computed from response and previous-message complexity vs near-instant; delay increased perceived humanness/social presence and satisfaction. Sample size not seen. Later journal version (BISE 2022, "Opposing Effects of Response Time in Human-Chatbot Interaction") adds prior chatbot experience as moderator; a secondary source says a separate comparison found no difference between dynamic and static delay; average dynamic delay about 2.3 s. Text chatbot, not voice. So "faster is not always better" holds for humanness, in text, for a chatbot that is trying to seem human; it is contested and moderated. [BISE 2022 not read; Springer redirected]
12. Voice/embodied agent delay with fillers (arXiv 2507.22352, 2025 preprint; read): N=54, within-subjects, VR, Llama 3.1 8B, delays 1.5/4.0/6.5 s simulated, filler none / artificial (spinner and sound) / natural (thinking gesture plus spoken filler line). Delay hurt perceived response time most; above about 4 s worse; natural fillers improved perceived response time at 4.0 and 6.5 s but not engagement, impression, competence or willingness to return; artificial fillers had no effect; about 65% ranked natural fillers favourite; participants were more willing to accept a slow system with fillers but still preferred fast. Limits: unvalidated questionnaires, gesture and voice bundled, students, simulated delay, context-neutral filler. Controlled experiment, small, not replicated.
13. Crowd-powered conversation fillers (Abbas et al., HCOMP 2021, N=930; search only): conversational fillers shortened perceived time for short delays; for longer waits secondary tasks worked better.
14. Filler fatigue: a spoken-avatar paper (arXiv 2404.16053; search only) notes a filler on every turn becomes unnatural quickly and suggests a classifier to decide when a filler is needed. A 2026 robot paper (arXiv 2607.23204; search only) on context-aware prefaces reports null results with 30 questionnaires per condition, "do not establish improvement or equivalence". Evidence on the verbal-tic guard is thin and anecdotal.
15. Other numbers seen only in a search summary (unverified, check originals): FaceChat study, about 1 s acceptable, noticeable past 2 s; a socialbot study where extra 300-400 ms shifted perceived responsiveness (noisy); a 2010 Honda study that preference on timing depends on interaction pattern and some users do not mind slow replies. Mobile web search users about 4x more tolerant of latency (a review, not primary).
16. Streaming and waiting in LLM chat (arXiv 2611.33050, Chen, Zhu, Zheng, "Worth the Wait?", abstract read; very recent preprint, unreviewed): French chatbot arena replay experiment: same stored answer shown instantly won 29% of decisive blind votes vs 57% when streamed fresh (25.8 percentage point drop within prompt); instant answers rated less complete and more superficial; slower streamed answers via congestion had no detectable net effect on votes, but a slower first exchange reduced follow-up questions in the arena, and in WildChat (4.38M replies) slow replies made users less likely to continue. Mixed: gradual display earns credit (labour illusion) while waiting reduces engagement. Observational plus a randomised replay; not replicated; text, not voice.
17. Time-to-first-token vs total time, and "fast partial answer then fuller answer later" / "I'll get back to you" deferrals: I found no direct study. Closest: Talker-Reasoner (no user evaluation), filler studies above, and finding 16 (streaming helps perceived quality). This is a gap in what I could reach, not proof of absence (searches for it were blocked by the search cap).

### Citation check

1. Miller 1968, "Response time in man-computer conversational transactions", AFIPS Fall Joint Computer Conference (AFIPS '68 Fall, part I), pp. 267-277, DOI 10.1145/1476589.1476628. Reference is correct. What it says (from abstract and secondary sources; primary full text NOT read): the literature is full of controversy on limits of response time; the key point is "response time to what?", i.e. acceptable times depend on the type of transaction. Secondary sources cite a roughly 2 s upper bound for within-task human performance. The tidy "0.1 / 1 / 10 s" triple is NOT established as Miller's; it is Nielsen's 1993 summary, which credits Miller and Card. Verdict: reference verified, specific claims partly verified (secondary only), 0.1/1/10 attribution to Miller not supported by anything I read.
2. Card, Robertson & Mackinlay 1991, "The Information Visualizer, an Information Workspace", CHI '91, pp. 181-186, DOI 10.1145/108844.108874. Reference verified (search result). Abstract is about an information workspace and the cost structure of information from storage to immediate use. I could not read the full text (scanned PDF), so I could not confirm the 0.1/1/10 s passage; Nielsen's page credits it and secondary sources trace the time constants to Card et al.'s earlier human-processor work (1983, Psychology of Human-Computer Interaction), which I did not check. Verdict: reference verified; the time-constant claim NOT verified from the source.
3. Nielsen 1993, Usability Engineering, ch. 5 (also NN/g article "Response Times: The 3 Important Limits"). Verified by fetch: "0.1 second is about the limit for having the user feel that the system is reacting instantaneously"; "1.0 second is about the limit for the user's flow of thought to stay uninterrupted"; "10 seconds is about the limit for keeping the user's attention focused on the dialogue"; longer waits need feedback about when the system will finish. The NN/g excerpt credits Miller (1968) and Card et al. (1991). This is expert opinion/synthesis, not an experiment, and it is about GUI interaction, not speech. Verdict: verified as the source of the triple.
4. Stivers et al. 2009, PNAS 106(26):10587-10592, doi 10.1073/pnas.0903616106. Verified and read. The "about 200 ms" is the overall mean (+208 ms), median +100, mode 0, with cross-language variation, so "200 ms" is right as a typical figure but the spread by language is up to 250 ms around the mean. Concerns responses to polar questions.
5. Gnewuch et al. 2018. Correct title is "Faster is Not Always Better: Understanding the Effect of Dynamic Response Delays in Human-Chatbot Interaction", ECIS 2018 research papers (the user's paraphrase "dynamic response delays in chatbots" is shortened but fine). Verified abstract: dynamic delays raised perceived humanness, social presence and satisfaction versus near-instant replies. The follow-up (BISE 2022) shows the effect depends on prior chatbot experience. Abstract read only; sample size not retrieved. Note: this is text chat; and it is a rationale for human-likeness, not an argument that slower is better for task function.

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


