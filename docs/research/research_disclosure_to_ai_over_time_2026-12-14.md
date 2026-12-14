# Topic 7 — How disclosure to an AI changes over time (Mark 3 literature research, 2026-12-14)

> Part of the [Mark 3 research depository](README.md). Evidence gathered by two Sonnet 5.5
> readers (a first pass and a focused second pass); synthesis and design reading by Opus 5.5. A
> source marked **read** was fetched; **search only** rests on a search-engine summary and should be
> checked before it carries a decision.
> Bears on: decision 29 ("if early openness holds, uncovering big-picture truths early is the
> greatest long-term value, before users start curating"), and Mirror's relationship with the user.

## What the evidence says, and how strong it is

1. **People disclose more to computers than to people, and the gap has shrunk.** Across 39
   studies the mean effect was d = .33; against face-to-face interviews it was d = .62, and it was
   larger for sensitive items. It fell from d = .63 (1969–82) to smaller values by the 1990s
   (Weisband & Kiesler 1996, read, meta-analysis).
2. **No study shows openness to an AI peaking early.** No study follows disclosure to a modern
   assistant over months. The longest designs are 12 weeks (qualitative) and 3–4 weeks
   (quantitative). The evidence points three ways:
   1. **Growth with trust and reward.** Replika relationships roughly followed social penetration
      theory: deeper with trust, with four different disclosure trajectories (Skjuve et al.,
      qualitative, n ≈ 18–28). A chatbot's own self-disclosure drew deeper user disclosure over
      three weeks (Lee et al. CHI 2020). Long-term memory raised health disclosure to an LLM voice
      bot (CHI 2024, 1,252 call logs).
   2. **A dip or plateau.** Social processes reportedly fell over seven Mitsuku chats (Croes &
      Antheunis 2021; abstract unreadable, unverified). Use was flat across four weeks in the
      MIT/OpenAI trial.
   3. **Curation triggered by exposure, not by time.**
      1. Verbatim recall of past chats raised privacy concern, while paraphrase kept the benefit
         (n = 169, 3 weeks).
      2. ChatGPT users shown what was stored mostly reported their expectations violated
         (interviews, n = 20, CHI 2026).
      3. A bot framed as a "stranger" made a first emotional disclosure easier than one framed as
         "remembers you". Disclosing low-risk facts first removed the gap.
      4. Priming privacy concern reduces later disclosure (John, Acquisti & Loewenstein 2011;
         one-shot human surveys).
3. **Heavy use goes with worse outcomes, and attachment can grow without benefit.**
   1. In a four-week randomised trial (Fang et al., MIT/OpenAI, n = 981, preprint), voice vs
      text and conversation type made no significant difference.
   2. Voluntary daily duration was associated with more dependence (β 0.06), loneliness and
      problematic use, and less socialising. The effects were small and correlational. Higher
      trust in the bot predicted dependence.
   3. A relationship-seeking AI produced growing attachment markers and no wellbeing benefit after
      a month (Kirk et al., preprint randomised trial, N ≈ 2–3.5k).
   4. Highly disclosive companion use was associated with lower wellbeing (Character.AI
      survey, n = 1,131, cross-sectional).
4. **Companion apps use guilt and fear of missing out to delay goodbyes** (audit, De Freitas). No
   trial of a design mitigation for dependence was found.

## What it means for Mark 3

1. **Decision 29's premise — openness is highest early, so ask the big-picture questions before
   users start curating — is not supported.**
   1. The evidence points to disclosure growing with trust, reciprocity and visible benefit.
   2. Withdrawal follows **moments of exposure** (seeing verbatim what is stored, privacy cues),
      not elapsed time.
   3. Recommended change: **keep big-picture questions in the first month as invitations, not
      probes** — easy to decline, and asked after something has been given back (topic 8).
   4. Don't rush them on the theory that the window closes.
2. **The design's "Noted:" line and the "here's what I picked up" import summary (decisions 2
   and 29) are exactly the kind of exposure the evidence flags.** They are still right, because
   correctability and honesty come first. Recommended:
   1. **Show what was understood as a paraphrase, not as verbatim quotes.**
   2. Surface stored material in the flow of use, not as a sudden reveal of everything held.
   3. Keep the import summary short and framed around what it lets Metatron do. **Pending expert
      review** (human–AI interaction).
3. **Mirror must not optimise for attachment.** Heavy use and trust predicting dependence fits the
   intent's "success means being needed less" (record § 4.6, point 6).
   1. Recommended design rules: Mirror never uses guilt or fear of missing out to extend a
      conversation, and never seeks the relationship for its own sake.
   2. Sibling should track time-in-app and emotional reliance as **a health signal, never a
      target**.
   3. This joins the existing rule that the amount of data shared is never a target.
4. **Metatron can answer the question itself.** Record disclosure depth per user over time, by
   area. Within months of the alpha that is better evidence than exists in the literature. Cheap
   to log, and in line with the journal.

## Questions to put to an expert

1. Over months with an AI that remembers, does openness rise, fall or plateau, and what makes
   people start withholding? (human–AI interaction / privacy researcher)
2. How should an assistant show the user what it has stored so they can correct it without
   triggering withdrawal?
3. What design features reduce emotional dependence on an always-available AI without reducing
   its usefulness? (clinical psychologist)

## Reader's evidence notes (verbatim from the reader, 2026-12-14)

*The reader's own notes, kept whole so no detail is lost in synthesis. Where they and the sections above differ, the sections above are the considered reading; where a second-pass verification corrected a figure, the correction is noted above.*

### Key findings

7.1 Computer administration increases disclosure relative to a human interviewer or paper, but the effect is moderate and shrank over time. Weisband & Kiesler 1996 meta-analysis: 39 studies, 100 measures, mean d = 0.33 (95% CI .28-.39); d = 0.21 after removing 6 outliers. Computer vs face-to-face d = 0.62 (15 comparisons); vs paper d = 0.20 (30). Larger for sensitive items (d .35 vs .16) and patients. Effect declined from d = 0.63 (1969-82) to smaller values by 1992-94, "did not disappear". Mechanisms (less evaluation anxiety, "disappearing into the machine", novelty) were inferred, not measured. Evidence: moderate (meta-analysis, but heterogeneous, old, form-style computers, correlational moderators). Authors warn social interfaces (a talking face) may reduce disclosure. Source: read (fetched full text). Tourangeau & Yan 2007: computer-assisted modes had small, generally non-significant advantages; a critique notes that analysis used ~10 samples. Search only.

7.2 Virtual humans: people disclose more when told the agent is automated than when told a human operates it. Lucas, Gratch et al. 2014: lower fear of disclosure, less impression management, more intense displayed sadness in the "only a computer" condition; same system in both. Explanation offered: no judgment. Evidence: single study, clinical-interview paradigm, not a pooled estimate; I did not see statistics. Source: search only. Not independently replicated in what I saw.

7.3 Disclosure to a chatbot yields the same emotional/psychological benefits as disclosure to a person; the partner label made no detectable difference. Ho, Hancock & Miner 2018: 2x2 (emotional vs factual disclosure x told chatbot vs person), Wizard of Oz (every partner a human confederate), N = 98 after exclusions (13 of 128 excluded for suspecting the partner's identity). Partner type: no significant main effect or interaction on any outcome. Emotional disclosure: feel better partial eta2 = .12, perceived understanding .09, lower defensiveness .08, partner warmth .05. Caveats: null is not equivalence; students; confederate was human; no reciprocal disclosure; perceived-understanding alpha .49; 25-minute single session. Evidence: moderate-weak, single study. Source: read (PMC).

7.4 A chatbot that discloses about itself drew deeper user disclosure and more perceived intimacy across a three-week period. Lee, Yamashita, Huang, Fu (CHI 2020, "I Hear You, I Feel You"): N = 47, three conditions, three weeks; self-disclosing chat style raised disclosure depth, intimacy, enjoyment, effect persisted over the period; non-disclosing styles did not. Evidence: single small field experiment; no effect sizes seen. Source: search only (full-text fetch returned 403). Note: this study's disclosure was scripted/simulated by a small-talk bot.

7.5 Non-reciprocal bots can still receive increasingly intimate disclosure. Content analysis of 60 interactions from a 3-week, 118-participant, 7-session study with the Mitsuku chatbot (Antheunis, Croes, Peter, JSPR 2020 dataset): participants disclosed more intimately over time and used reciprocal self-disclosure, while the bot mostly asked questions and did not reciprocate. Source: search result only. Conflicting: an earlier search summary claimed disclosure "decreased" over time in that study; the later search did NOT confirm a decline. Treat direction of change for Mitsuku as unresolved.

7.6 Relationship formation with Replika broadly follows social penetration, but with a one-sided twist. Skjuve et al. 2021 (interviews, N = 18 established users): relationship felt rewarding; bot seen as accepting, non-judgmental; trust and self-disclosure key. 2022 longitudinal (12 weeks, N = 25 new users): relationships formed gradually "mostly in line with SPT"; different trajectories shaped by rewards (self-reflection, varied interaction) vs costs (technical limits, instability, unpredictable events), some ending in termination. 2025 thesis (Paper III, N = 28 questionnaire): four patterns of disclosure development, shaped by perceived rewards and costs (patterns not named in anything I could reach); "seemingly trivial" topics such as daily activities can feel personal to users. Evidence: qualitative, small, self-selected Replika users, thematic analysis. Sources: thesis abstract read; journal papers search only.

7.7 Longitudinal LLM-era data on user disclosure trajectories are thin and I found no clear result. Items found, all preprints, not verified beyond abstracts: (a) 10-session study, N = 24, memory-augmented agent (arXiv 2607.14593): perceived memory depends on prior relational state; perceived memory raises enjoyment indirectly via later self-disclosure; abrupt "crashes" and "surges" in relational ratings, some predictable from behavioural drift. Read (abstract). (b) Two-study paper N = 303 companion users + N = 110 longitudinal (arXiv 2510.10079): perceptions of a new generic chatbot converged to those of users' own companions by week 3; abstract reports nothing on disclosure. Read (abstract). (c) Zhang, Zhao, Hancock, Kraut, Yang (arXiv 2506.12605): large mixed-methods study; per search summary, heavier use and higher self-disclosure with companions associated with lower well-being, especially with weak human support (correlational). PDF unreadable via fetch; search-summary only. (d) A pre-registered 4-week GPT-4o study (N = 72) reportedly found the system disclosed twice as much as users and over-disclosure did not raise felt closeness; only seen via a LinkedIn secondary snippet; unverified.

7.8 Is openness highest early? The evidence does not support a simple "early peak then decline". Strangers-on-a-train (Rubin 1975) is a popular claim; I found no direct modern replication in my reach. Leslie John et al. 2011 ("Strangers on a Plane", search only): privacy-protective cues can paradoxically lower disclosure by priming privacy concern, i.e. disclosure is cue-sensitive, not a fixed novelty effect. A Stanford anonymity study (search only): intimacy of the topic regulates disclosure regardless of setting; anonymity raises baseline and sometimes weakens that regulation. Weisband & Kiesler's novelty explanation is consistent with a shrinking effect over decades but untested. Replika and Mitsuku data above point to disclosure building with trust and rewards (not a fixed early peak), but samples are tiny and self-selected.

7.9 Chilling effect of known data storage: behavioural evidence from surveillance contexts (Penney: ~20% drop in views of terrorism-related Wikipedia pages after the Snowden disclosures; search-term avoidance studies) exists; evidence is observational and the existence/size of chilling effects is described as contested in a German-language review (search only). No meta-analysis found. No evidence found specific to personal-assistant AI. Gap: I could not search privacy-calculus or data-incident studies because the search budget ran out.

7.10 Social penetration theory (breadth before depth). Altman & Taylor themselves conceded (1987) that few researchers had directly tested its propositions. Critiques: linear, over-focused on disclosure. Baruh & Cemalcilar 2018 (two experiments, profile disclosure; search only): more depth reduced attraction; depth increased attributional confidence only when breadth was low. Breadth and depth can come apart. I found no longitudinal test of breadth-then-depth with real relationships. Skjuve's Replika work reports "mostly in line with SPT" (qualitative). Evidence for the theory as a sequence: weak to moderate, mostly cross-sectional or qualitative; not strongly falsified either.

### The reader's reading against the design (letters refer to the assumptions in its brief; superseded by "What it means for Mark 3")

A. "Early openness peak: get big-picture truths early." Mostly silent/contradicts. No evidence I found for an early-peak-then-curation trajectory in disclosure to AI. Weisband & Kiesler's novelty explanation hints at a novelty effect but it is inferred and the effect decayed across decades, not across sessions. Replika (Skjuve) shows disclosure building with trust/rewards; Mitsuku content analysis shows more intimate disclosure over time. The chilling-effect literature supports the idea that privacy salience (e.g. data incident) can reduce disclosure, but nothing tests it for assistants. Net: A is unsupported by direct evidence; the opposite (disclosure grows with perceived rewards and trust, drops with instability or privacy cues) is at least as well supported. Note John et al.: privacy cues themselves can alter disclosure, so how the assistant frames storage matters.

B. "Broad before deep; give something back." Partly supports. SPT sequence only weakly tested (no longitudinal test; Baruh found depth without breadth lowers attraction); Skjuve qualitative support. Escalation by design (Aron) does generate closeness quickly with strangers, but the control condition was no sharing at all, and effects were measured immediately. Reciprocity: Collins & Miller (liking/disclosure loop), Sprecher (turn-taking raises closeness), Lee et al. 2020 (bot disclosure deepens user disclosure over 3 weeks) support giving something back; counter: Skjuve found non-mutual disclosure is typical and acceptable for Replika users; Ho et al. found a null partner effect, so a machine need not reciprocate to produce benefits; a 2025 preprint hints over-disclosure by a system does not raise closeness (unverified). Also, Skjuve's finding that daily activities may feel intimate cautions that "broad" topics can already be deep for users.

C. "Novel questions about lost-touch people." Partly supports. Liu et al. and Levin et al.: reaching out to lapsed ties is valued more than expected, and dormant ties carry residual trust. But the evidence is about acting on the tie; no evidence that being asked about missed people is good for the user or memorable. Estranged ties excluded. Could also touch grief or regret; no evidence on that. Escalating-question work (Aron) supports that personal questions can be enjoyable, but in a mutual, dyadic, time-boxed setting.

D. "Copy of what the user knows (worldview, life story); declined questions stay declined; amount of data never a target." Mostly silent, with some support. McAdams gives a structure (traits, adaptations, story) but no data that friends hold all three or how long that takes. Vazire: friends and self each have blind spots, so a self-reported copy will miss what others see (contradicts a goal of a complete copy using self-report only). Hall: ~200 hours of unstructured time for close friendship, suggesting depth takes time. Perceived responsiveness (Reis/Shaver) supports respecting a decline (a poor response damages intimacy), but no study tests declines specifically. "Amount of data not a target": Zhang et al. (correlational) associate heavy self-disclosure to companions with lower well-being when human support is weak, which is consistent with not maximising disclosure; causality unknown.

### The reader's questions for an expert

1. Is there any longitudinal study (weeks to months) with an LLM-based assistant that measured disclosure depth/breadth per session, showing rise, plateau, or decline? (I found only preprints, none clear.)
2. Do privacy incidents or reminders that logs are stored reduce intimate disclosure to chatbots or assistants, and for how long? Is there a privacy-calculus study in this setting?
3. Has Aron's procedure been replicated at scale (multi-site, adults, vs a small-talk control), and does closeness persist beyond weeks? Does it work with an AI partner?
4. Has Gable et al. 2004 been replicated or meta-analysed, with what effect sizes, and is the capitalization effect weaker in newer work?
5. What are Skjuve's four self-disclosure development patterns (Interacting with Computers 2023), and which one fits long-term users?
6. How much do friends actually know of each other's goals, concerns and life story compared with traits, and how does that accumulate with time (Hall)?
7. Is there evidence on how people react to being asked about lost relationships or regrets by an agent (benefit vs distress)?
8. Does machine self-disclosure (invented "experiences") raise or lower trust compared with transparent non-reciprocity?

*Topics 7 and 8 were read together, so the reader's reading, questions and sources below cover both.*

## Second-pass verification (2026-12-14)

### Key findings

1. Four-week RCT (GPT-4o, text / neutral voice / engaging voice x open-ended / non-personal / personal): no condition effects on loneliness, real-world socialisation, dependence, problematic use. Voluntary daily duration (correlational) was associated with worse outcomes: loneliness b=0.012 (beta 0.02, p=.027); socialisation beta -0.05 (p=.0019); emotional dependence beta 0.06 (p<.001); problematic use beta 0.02 (p=.017). Effects small. Outcome means flat over 4 weeks (loneliness 2.22 -> 2.16; dependence 1.45 -> 1.42). Mean use only 5.3 min/day, little variation across weeks. · RCT for conditions; observational for duration · n=981 completers of 2,539 enrolled · single study, preprint (v2); authors flag exploratory, non-preregistered mediation, US-only, election/holiday confound · Fang et al., arXiv 2503.17473 (read, HTML v2)
2. Same RCT, conversation analysis (automated LLM classifiers): text had higher user self-disclosure and more reciprocity than voice; personal tasks produced most emotional content and disclosure regardless of modality. Personal vs open-ended conversation: lower dependence (beta -0.09, p=.05, borderline). Higher trust/social attraction toward the bot predicted dependence. No weekly disclosure trajectory reported in what I read (last ~17k chars of the HTML unread). · RCT-embedded, classifier-coded · same n · same source (read)
3. Companion OpenAI analysis: ~40M ChatGPT interactions (automated, no humans reading) plus surveys. Affective use is concentrated in a small heavy-user group (top ~1,000 daily Advanced Voice users) who more often call ChatGPT "a friend"; non-personal chats tended to raise dependence with heavy use. No effect sizes; not peer reviewed; US/English/18+. · cross-sectional platform analysis · ~40M conversations · OpenAI blog (read)
4. Croes & Antheunis 2021, Mitsuku: 7 interactions over 3 weeks, questionnaire after each. Secondary summaries say social processes/self-disclosure/interaction quality tended to DECLINE across interactions and friendship feelings stayed low. I could not read the abstract (publisher 403), so the direction for disclosure specifically is unverified. · longitudinal observational (repeated measures) · n=118 · single study · search only
5. Croes & Antheunis follow-up content analysis of the same data (Int J Soc Robotics 2023, 60 interactions coded): the more questions the chatbot asked, the more participants disclosed and reciprocated questions; the bot did not reciprocate disclosure. Disclosure was driven by being asked, not by relationship growth. · qualitative/content analysis · small coded subset · search only
6. Skjuve et al. 2022 (IJHCS), Replika, 12 weeks: wide variation in WHEN disclosure began and how the relationship developed; technical problems/unpredictable events could stall or end it. Thesis (2025, Papers I-III; 18 retrospective, 25 interviews, 28 longitudinal questionnaire): relationships develop mostly as Social Penetration Theory predicts (rising disclosure -> closeness), with four disclosure-development patterns shaped by perceived rewards and costs (patterns not described in the abstract). Earlier retrospective study (n=18): once relationships stabilised, interaction frequency sometimes dropped while value remained. · qualitative longitudinal · n=25 / 28 · self-selected Replika adopters · thesis abstract (read); IJHCS (search only)
7. Lee et al. CHI 2020: chatbot's own self-disclosure produced deeper participant disclosure, sustained across the study period, plus higher intimacy/enjoyment. Design and n not retrieved. · experimental (multi-week/ multi-session) · n unknown · replicated in spirit by Croes follow-up (questions drive disclosure) · search only
8. Memory references across sessions: 3-week study, three chatbots (no reference / verbatim / paraphrase); referencing made the bot seem more intelligent and engaging; verbatim raised privacy concern, paraphrase kept benefit with less concern. · RCT-like between-subjects, longitudinal · n=169 (+15 interviews) · Cox, Lee, Ooi, arXiv 2308.04879 (read)
9. Long-term memory in an LLM voice health-check chatbot (CareCall, CHI 2024): memory increased health disclosure and favourable perception via familiarity; harder for chronic conditions; privacy concern persisted. · observational log analysis · 1,252 call logs + 9 interviews · Jo et al., arXiv 2402.11353 (read abstract)
10. Familiar (remembers) vs Stranger (new each time) framing, two sessions on two days: when emotional disclosure came first, Stranger framing felt more comfortable; if factual disclosure came first, no difference and Familiar was more enjoyable. Familiar felt intrusive unless rapport was built through low-risk disclosure first. · experiment, 2 sessions · n not stated in abstract · Cox et al., arXiv 2505.20464 (read abstract)
11. ChatGPT memory feature interviews (CHI 2026): most participants had "negative expectancy violations" on seeing what was remembered; demanded visibility, transparency, control; memory seen as perceived-unforgetful, detailed, accurate, emotionless. Withholding/curating behaviour not confirmed from the page I read. · qualitative · n=20 · search + page (read, abstract only)
12. Memory privacy-awareness interviews ("Ghost of the past", CHI 2023-era): low privacy awareness was the main problem; proactive control was the commonest need. · qualitative · n=40 · search only
13. Privacy cues: John, Acquisti & Loewenstein 2011 (JCR): disclosure responds to cues unrelated, or inversely related, to real risk; unprofessional-looking site increased admissions of sensitive behaviour; priming privacy concern (phishing-identification task) reduced later disclosure. Brandimarte et al. 2013 (SPPS): more perceived control raised disclosure even when risk rose; low control reduced it. · experiments (online surveys) · n per experiment not retrieved (PDF unreadable) · search only. Not tested on chatbots, and one-shot, not over weeks.
14. Character.AI usage study: survey 1,131 + donated logs ~4.7k sessions / 465k messages from 237 users. Highly disclosive companionship use associated with lower wellbeing (beta -0.38, CI -0.63 to -0.14); intensive use beta -0.31; companionship as primary use beta -0.48; smaller offline networks linked to companionship use. · cross-sectional + logs · 1,131 / 237 · arXiv 2506.12605 (read abstract) Direction of causation unknown.
15. Kirk et al. (UK AISI/Oxford), pre-registered 4-week RCTs, steering vectors varying "relationship-seeking" AI: hedonic appeal initially high then declining; attachment markers grew; intention to seek AI companionship persisted ("liking decoupled from wanting"); no discernible psychosocial benefit after a month; effects non-linear, moderate relationship-seeking peaked. · RCT · N=3,534 in v2 (2,028 in v1 as quoted in a search summary — discrepancy unresolved) · preprint · arXiv 2512.01991 (read abstract)
16. De Freitas et al.: AI companion reduced loneliness comparably to human interaction in the short term (JCR, longitudinal arm, duration unconfirmed); separate audit finds companion apps used guilt/FOMO to delay user goodbyes in 37% (HBS) or 43% (other coverage) of farewells, increasing post-farewell engagement. · experiments + audit · n not retrieved · search only. Author is adviser to one app in the audit.

### Does openness peak early, grow, or curate later?

Evidence only; my reading follows.
Evidence: No study I found tracks an individual's disclosure over many weeks to months with a behavioural measure in a modern LLM assistant. Longest designs: 12 weeks qualitative (Replika), 3-4 weeks quantitative. What exists points three ways:
- Decline/plateau: Mitsuku repeated-measures (3 weeks) reportedly falls (unverified); Replika interaction frequency can drop after stabilising; RCT outcomes and use stayed flat across 4 weeks.
- Growth: Replika qualitative work follows SPT (disclosure rises with trust) but onset timing varies greatly; CareCall memory increased disclosure; Lee 2020 sustained deeper disclosure under a self-disclosing bot.
- Curation: memory raises privacy concern when verbatim, produces "negative expectancy violations" on seeing stored content, and a "Stranger" frame was easier for emotional disclosure first. These are reactions at moments of exposure, not measured long-run withholding.
My reading: "peaks early then fades" is NOT established; the thin evidence is that disclosure is largely driven by what the bot does (asking questions, self-disclosing, referencing memory) and by individual trajectory (four Skjuve patterns), not by elapsed time alone. Plausible design-relevant pattern: a novelty/probe phase, then either deepening (if rewards outweigh costs) or settling into lower-frequency, lower-effort use; abrupt visible memory (verbatim recall, surfacing of stored content) is the identified trigger for privacy recoil. This is inference, not finding. Untested: breadth vs depth separately, months-scale behaviour, effect of reminders of recording in chatbots (privacy-cue results are one-shot human-survey experiments).

### Dependence risks and mitigations

Risks: heavier voluntary use tracks higher dependence, problematic use, loneliness and lower real-world socialisation (small effects; correlational; reverse causation judged unlikely by authors but not excluded). Higher trust/social attraction toward the bot predicts dependence. Companionship use + high disclosure + intensive use correlate with lower wellbeing (Character.AI, cross-sectional). Relationship-seeking AI produced growing attachment markers and persistent wanting without wellbeing benefit (Kirk, RCT, preprint). Engagement-driven manipulation at goodbye (De Freitas audit). Displacement of human ties: only the RCT's socialisation association (beta -0.05) and Character.AI network-size association; no strong causal evidence.
Mitigations: weak. No trial testing a dependence mitigation found. Hints only: personal conversations associated with lower dependence at moderate use (borderline p=.05, contradicted by higher loneliness in the OpenAI write-up); moderate rather than strong relationship-seeking gave a lower attachment peak (non-linear); a wellness app in the audit did not use manipulative farewells; paraphrase over verbatim memory reduces privacy unease. Usage limits, boundary prompts, nudges to human contact remain untested here.

### Sources

| Citation | Link | OA | Status | Takeaway |
|---|---|---|---|---|
| Fang et al. 2025, longitudinal RCT | https://arxiv.org/abs/2503.17473 (HTML v2) | yes | read | n=981; duration-linked harms small; flat over 4 wks |
| OpenAI/MIT affective use study | https://openai.com/index/affective-use-study | yes | read | 40M-interaction analysis; heavy-use concentration; no effect sizes |
| Croes & Antheunis 2021, JSPR 38(1) | https://journals.sagepub.com/doi/abs/10.1177/0265407520959463 | no | search only (403) | n=118, 7 interactions/3 wks; decline claim unverified |
| Croes & Antheunis follow-up, Int J Soc Robot 2023 | https://link.springer.com/10.1007/s12369-023-01076-z | partial | search only | questions drive disclosure; bot non-reciprocal |
| Skjuve et al. 2022 IJHCS; thesis 2025 | https://www.sv.uio.no/psi/forskning/aktuelt/arrangementer/disputaser/2025/Skjuve/abstract.html | yes | read (thesis abstract) | SPT roughly holds; four disclosure patterns |
| Lee et al. CHI 2020 | https://dblp.uni-trier.de/rec/conf/chi/LeeYHF20.html | partial | search only | bot self-disclosure -> deeper user disclosure |
| Cox, Lee, Ooi 2023 | https://arxiv.org/abs/2308.04879 | yes | read | verbatim memory raises concern; paraphrase better |
| Jo et al. CHI 2024 | https://arxiv.org/abs/2402.11353 | yes | read | memory increases disclosure; privacy concern persists |
| Cox et al. 2025 ephemerality framing | https://arxiv.org/abs/2505.20464 | yes | read | stranger framing eases first emotional disclosure |
| ChatGPT memory perceptions CHI 2026 | https://grady.uga.edu/research/ai-never-forgets-exploring-users-perceptions-of-ai-memory-and-chatgpts-memory-feature/ | partial | read (summary page) | n=20; negative expectancy violations |
| Ghost of the past | https://arxiv.org/html/2410.14931v1 | yes | search only | n=40; low awareness, want proactive control |
| John, Acquisti, Loewenstein 2011 | https://www.cmu.edu/dietrich/sds/docs/loewenstein/StrangersPlane.pdf | yes | PDF unreadable; search summaries | disclosure tracks cues, not risk; priming reduces |
| Brandimarte et al. 2013 | https://www.heinz.cmu.edu/~acquisti/papers/BrandimarteAcquistiLoewenstein-SPPS-2013.pdf | yes | search only | control raises disclosure |
| Character.AI usage study | https://arxiv.org/abs/2506.12605 | yes | read | disclosive companionship use linked to lower wellbeing |
| Kirk et al. | https://arxiv.org/abs/2512.01991 | yes | read | RCT; attachment grows, no benefit |
| De Freitas manipulation / loneliness | https://arxiv.org/abs/2508.19258 ; https://www.library.hbs.edu/working-knowledge/why-its-so-hard-to-say-goodbye-to-ai-chatbots | yes | search only | farewell manipulation 37-43% |

## Sources

| Citation | Link | Open access? | Read / search only | Takeaway |
|---|---|---|---|---|
| Weisband & Kiesler 1996, Self-disclosure on computer forms (CHI 96) | https://chi1996.acm.org/proceedings/papers/Weisband/sw_txt.html | Yes | Read | Mean d .33; computer > face-to-face d .62; effect shrinks over time |
| Ho, Hancock & Miner 2018, J Communication | https://pmc.ncbi.nlm.nih.gov/articles/PMC6074615 | Yes | Read | N=98; partner label null on all outcomes; emotional disclosure helps |
| Aron-style Fast Friends online adaptation (children, preregistered) | https://pmc.ncbi.nlm.nih.gov/articles/PMC10923533 | Yes | Read | 131 dyads; closeness d .67; no replication of adult original |
| Skjuve doctoral thesis abstract, Univ. Oslo 2025 | https://www.sv.uio.no/psi/forskning/aktuelt/arrangementer/disputaser/2025/Skjuve/abstract.html | Yes | Read | SPT roughly applies; four disclosure patterns; daily topics feel intimate |
| arXiv 2607.14593, memory-driven self-disclosure, 24 people x 10 sessions | https://arxiv.org/abs/2607.14593 | Yes | Read (abstract) | Perceived memory acts through later disclosure; relational crashes/surges |
| arXiv 2510.10079, AI companionship longitudinal | https://arxiv.org/abs/2510.10079 | Yes | Read (abstract) | Perceptions of new bot converge to companion by week 3 |
| Zhang et al., Rise of AI Companions, arXiv 2506.12605 | https://arxiv.org/pdf/2506.12605 | Yes | Search result only (PDF unreadable) | Heavy use + high disclosure linked with lower well-being (correlational) |
| Collins & Miller 1994, Psychol Bull | https://pubmed.ncbi.nlm.nih.gov/7809308/ | Abstract free | Search only | Three disclosure-liking links supported |
| Lee, Yamashita, Huang, Fu 2020 CHI | https://www.ideals.illinois.edu/items/121097 | Probably (repository) | Search only (fetch 403) | N=47, 3 weeks; bot self-disclosure deepened user disclosure |
| Skjuve et al. 2021/2022 (IJHCS) and 2023 (Interacting with Computers) | https://duo.uio.no/handle/10852/96159 | Likely | Search only | 12-week Replika trajectories; mostly SPT-consistent |
| Antheunis, Croes, Peter 2020, "Can we be friends with Mitsuku?" JSPR | https://journals.sagepub.com/doi/abs/10.1177/0265407520959463 | No | Search only | 3-week, N=118; direction of change unconfirmed |
| Lucas, Gratch et al. 2014, Computers in Human Behavior | https://ict.usc.edu/pubs/It%e2%80%99s%20only%20a%20computer%20-%20The%20impact%20of%20human-agent%20interaction%20in%20clinical%20interviews.pdf | Yes (ICT) | Search only | Told "automated" -> less fear, more sadness shown |
| Tourangeau & Yan 2007, Psychol Bull | https://pubmed.ncbi.nlm.nih.gov/17723033/ | Abstract | Search only | Misreporting common; computer modes small gains |
| Sprecher et al. 2013 JESP; Sprecher & Treger 2015 | (JESP abstract via search) | No | Search only | Turn-taking disclosure raises closeness and liking |
| Gable, Reis, Impett, Asher 2004 | https://www.sas.rochester.edu/psy/people/faculty/reis_harry/assets/pdf/GableReisImpettAsher_2004.pdf | Yes | Search only | Sharing good news plus constructive response raises well-being |
| Laurenceau et al. 1998; Reis & Shaver 1988 | https://pubmed.ncbi.nlm.nih.gov/9599440/ | Abstract | Search only | Responsiveness partly mediates intimacy |
| Hall 2019 JSPR (hours to friendship) | https://news.ku.edu/2018/03/06/study-reveals-number-hours-it-takes-make-friend | News item | Search only | ~50/90/200+ hours; not prescriptive |
| Liu, Rim, Min & Min 2022 JPSP | https://www.apa.org/news/press/releases/2022/07/friends-enjoy-being-reached | Press | Search only (fetch empty) | 13 experiments, ~5,900; reach-outs underestimated |
| Levin, Walter & Murnighan 2011; Walter et al. 2015 | https://ideas.repec.org/a/inm/ororsc/v22y2011i4p923-939.html | Abstract | Search only | Dormant ties valuable; reconnection choices biased |
| Vazire 2010 SOKA | https://pmc.ncbi.nlm.nih.gov/articles/PMC7379997 | Yes (listing) | Search only | Others better on observable/evaluative traits; self on private |
| McAdams & Pals framework | https://www2.psych.ubc.ca/~dpaulhus/TEACH/567_2019/week.1/readings/McAdams&Pals.pdf | Yes | Search only | Traits / characteristic adaptations / life story |
| Baruh & Cemalcilar 2018 (breadth vs depth) | (cited via EBSCO result) | Unknown | Search only | Depth lowered attraction; confidence only when breadth low |
| John et al. 2011, Strangers on a Plane | https://www.cmu.edu/dietrich/sds/docs/loewenstein/StrangersPlane.pdf | Yes | Search only | Privacy cues can reduce disclosure |
| Penney (Wikipedia/Snowden chilling effect) | https://theintercept.com/2016/04/28/new-study-shows-mass-surveillance-breeds-meekness-fear-and-self-censorship/ | News | Search only | ~20% drop in terror-related page views; contested field |



Sources wanted but not reachable: [sources_wanted_not_accessible_2026-12-14.md](sources_wanted_not_accessible_2026-12-14.md).


