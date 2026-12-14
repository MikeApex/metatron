# Sources wanted but not accessible — Mark 3 literature research, 2026-12-14

Each source a reader wanted and could not reach (paywall, failed fetch, unreadable PDF, or the search limit), with what it would add. Gathered verbatim from the readers' notes; the index is [README.md](README.md). **Highest value to obtain first** is listed in the [summary](summary_for_mike_2026-12-14.md).

## Topic 1 — Data structure

| Citation | Why unreachable | What it would add |
|---|---|---|
| Voit, Andrews, Slany. Why PIM technologies are not widespread (PIM 2009) https://graz.elsevierpure.com/files/2964388/PIM09_-_Why_PIM_Tech_Are_Not_Widespread_-_Voit_Andrews_Slany.pdf | 403 on fetch | Direct answer to why PIM and semantic-desktop systems failed to be adopted |
| Guha, Brickley, Macbeth (full article) | 403 on fetch | Schema.org design principles, admitted tradeoffs |
| Santos-Neto et al. full text | PDF was binary and the extractor could not read it | Exact per-user tag reuse figures |
| Tag gardening, SKOS-in-practice and folksonomy-to-SKOS mapping studies | search budget exhausted | How synonymous tags are reconciled in operating systems |
| Lifelogging reviews (Gurrin, Smeaton, Doherty) | search budget exhausted | Why lifelogging systems were abandoned; capture-versus-retrieval lessons |
| Smart folder, saved search and smart playlist usage studies | search budget exhausted | Evidence for query-as-list from consumer systems |
| Fowler and Young on event sourcing | search budget exhausted | Practitioner pitfalls: external side effects on replay, versioning |
| Entity resolution benchmark on personal data (contacts, email, calendar) | none found in the searches I ran | The accuracy figure assumption E most needs |
| Full text of Balog and Kenter 2019 | abstract and metadata only | The original list of challenges |

## Topic 2 — Life areas

| Citation | Why unreachable | What it would add |
|---|---|---|
| Goodman et al. 2018 full text | PDF returned binary to the fetch tool | Exact method, limits (MTurk only), whether facets differ |
| Merritt et al. 2023 | Springer redirect | Confirmation and details of the replication |
| Loewe et al. 2014 (Soc Indic Res) | Springer redirect | Which domains explain most life satisfaction |
| WHOQOL Group 1998 and Skevington 2004 (full) | PubMed cookie wall, search summary only | Derivation detail, facet list |
| OECD How's Life? 2024 framework chapter | 403 | How dimensions were derived; indicator list |
| ICATUS 2016 full classification, HETUS, ATUS lexicon full | Binary PDF / not fetched | Exact division list and the codes for civic, religious, admin, shopping, finances |
| SEIQoL / individualised quality-of-life literature | Search budget exhausted | Evidence on user-nominated areas versus fixed lists (bears on D and on personalisation) |
| Granovetter 1973; Rajkumar et al. 2022 (LinkedIn weak-tie experiments) | Search budget exhausted | Weak ties and business contacts (bears on B) |
| Life-stage change in domain importance (e.g. longitudinal life-domain studies) | Only one summary found | Whether area lists must change over a life |
| Research on how many categories people can use reliably (category-count / rating reliability) | Not searched; budget | Direct answer to finding 18 |

## Topic 3 — Behaviour diagnosis

| Citation | Why unreachable | What it would add |
|---|---|---|
| Steel 2007 full text/abstract numbers | search quota exhausted; repository 403 | effect sizes for task aversiveness, self-efficacy, impulsiveness |
| Prestwich 2014; Atkins commentary; HeartSteps arXiv 2410.15049 (PDFs) | binary PDF not parsed | theory-matching effect; COM-B application critique; decay curve numbers |
| BCW critiques (Sniehotta/West exchange) | search quota exhausted | formal falsifiability argument |
| Gardner 2010 / Ivers audit-and-feedback coherence | not searched | the one indirect evidence for coherent technique combinations |
| PEARL full JMIR paper | page content empty | fixed-arm design (COM-B-based?), retention, per-week decay |
| Habituation/variation RCTs; nudge decay literature (e.g. Bidargaddi, Klasnja follow-ups) | quota exhausted | direct test of D (rotation versus repetition) |
| Bandit sample-size studies (Power Constrained Bandits arXiv 2004.06230) | not fetched | data needed for personalisation |
| Avoidance vs incapacity method literature (fatigue, self-regulation depletion, affective forecasting) | not searched | assumption A discriminator |

## Topic 4 — Wellbeing measures

| Citation | Why unreachable | What it would add |
|---|---|---|
| Mathieu & Gosling 2012 full text | paywall/search budget exhausted | exact within-person correlations for forecast vs experience |
| Lucas et al. DRM vs ESM comparison | not located | direct statement of DRM-ESM discrepancies |
| WHO-5 licence page (Psychiatric Centre Copenhagen) | redirect to security check | licensing terms; a verified free-use statement |
| WHO-5 responsiveness/MID anchor study | search found none | basis of the 10-point rule |
| Viechtbauer/Ulitzsch 2025 full text | PDF unreadable to fetcher | numeric effects of frequency and length |
| ONS evaluation papers (Dolan/Metcalfe, ONS testing) | not reached | single-item reliability and validity |
| Cantril ladder, SWLS (Pavot & Diener), PANAS/SPANE psychometrics | search budget exhausted | reliability, test-retest, sensitivity to change |
| Kahneman peak-end / experiencing vs remembering literature | not searched | how retrospective "after" ratings differ from momentary ones |
| Measurement reactivity reviews beyond one week | not found | long-term reactivity |
| Banded vs continuous mood scales in repeated use | not searched | information loss from fixed bands |

## Topic 5 — Google and Apple (first pass)

| Source | Why unreachable | What it would add |
|---|---|---|
| Apple developer docs (EventKit, Contacts, HealthKit) and Apple CalDAV/CardDAV docs | JS-rendered pages; no iCloud DAV official page found | confirmed permission-prompt behaviour and DAV auth |
| Apple support "Get a copy of your data" | URL guess wrong; search budget exhausted | export contents and formats |
| Google support "Share a copy of your data with a third party" | wrong URL (404) | Data Portability country list |
| Google Takeout help page | not fetched | formats and recurrence (scheduled exports every 2 months, from memory) |
| Gmail/Calendar/People API auth scope pages with sensitivity labels | not fetched | sensitive vs restricted for contacts, calendar, tasks, drive |
| Email provider share data (e.g., Litmus, Statcounter email client) | not reached | Gmail/iCloud/Outlook sizing |
| Evidence on OAuth scope grant rates | not found | consent-flow evidence |
| Microsoft Graph delta query and publisher verification pages | not fetched | track 4b detail |

## Topic 5 — Google and Apple (verification pass)

| Source | Why | What it would add |
|---|---|---|
| Google Cloud Console consent screen | sign-in required | authoritative sensitive/restricted labels for contacts and calendar scopes |
| Official CASA price list / authorised lab quotes | not on Google pages | firm cost; AL1 vs AL2 assignment for a small app |
| Apple CardDAV/CalDAV official doc | none found on support.apple.com | supported server addresses and whether 401 issue is fixed |
| developer.apple.com HealthKit and EventKit symbol pages | render empty | direct quotes for no server API |
| privacy.apple.com file guides | render nav only | exact folder/file layout of export |

## Topic 6 — Onboarding

| Citation | Why unreachable | What it would add |
|---|---|---|
| Kim, Lee, Gweon 2019 full text; Xiao 2020 limitations section 5.2 | PDF fetch returned binary; ar5iv truncated | sample size, dropout by condition, exact effect sizes |
| Kuang et al. CHI 2026 | PDF unreadable | precise novelty bump and recovery timeline for conversational assistants |
| Dutch 14-day chatbot vs web survey study (N=304) | not identified; search budget ended | the strongest counter-evidence on chatbot survey data quality |
| Any LLM companion/assistant longitudinal usage studies (e.g. 5-week N=89 attachment study) | search result only, no findings seen | direct evidence for novelty decay in LLM-based assistants |
| Lazowski and Hulleman 2016, Rev Educ Res (motivation interventions meta-analysis) | not fetched | primary effect sizes for attribution retraining |
| Replication studies of endowed progress and progress principle | no search budget left | replication status |
| Trials of practical-support (logistics) interventions | no search budget left | direct test of "doing the logistics for them" |
| Peer-reviewed analyses of first-session behaviour predicting retention (survival analyses) | only industry hits; budget ended | test of aha-moment claims |
| Eysenbach 2005, Yardley 2016, Lally 2010 full texts | search summaries only | primary details (attrition curve shape, definitions) |

## Topic 7 and 8 — Disclosure and friendship (first pass)

| Citation | Why unreachable | What it would add |
|---|---|---|
| Skjuve, Følstad, Brandtzaeg 2023, "A Longitudinal Study of Self-Disclosure in Human-Chatbot Relationships" (Interacting with Computers) | sintef.brage host did not resolve; search gave abstract only | The four named disclosure trajectories, directly addressing early-peak vs growth |
| Antheunis et al. 2020 full text | paywalled; only abstract fragment | Whether disclosure rose or fell over three weeks with a non-reciprocal bot |
| Lee et al. 2020 CHI full text | 403 on repository | Effect sizes, how disclosure depth was coded |
| Collins & Miller 1994 full text/effect sizes | PubMed page needs cookies; PDF not fetched | Effect sizes for each of the three links |
| Hall 2019 JSPR paper | not fetched | Sample, method, design limits of the hours estimates |
| Liu et al. 2022 paper | APA page returned empty | Effect sizes; boundary conditions |
| Any directly replicated Gable 2004 / meta-analysis of capitalization | search budget exhausted before a targeted query | Replication status; the "weaker effects" claim in the brief |
| Any large replication of Aron 1997 and Dindia reciprocity meta-analysis | search budget exhausted | Effect-size spread in adults; reciprocity effect size |
| Studies of privacy calculus / data incidents and subsequent disclosure to chatbots | search budget exhausted | Direct test of curation-after-awareness |
| Rubin 1975 and replications of "stranger on a train" | not reached | Whether early-openness novelty effect is real |

## Topic 7 — Disclosure over time (second pass)

- Croes & Antheunis 2021 results (publisher 403): the actual direction of self-disclosure across the seven interactions.
- Skjuve thesis Paper III: the four disclosure patterns and whether any is decline/curation.
- Lee 2020 design/n; John et al. experiment n and effect sizes (PDF compressed).
- Last ~17k characters of the Fang et al. HTML (possible weekly disclosure analysis).
- Any study measuring disclosure over months, or reminders-of-recording effects on chatbot disclosure; any dependence-mitigation trial.

## Topic 9 and 14 — Preferences and n-of-1

| Citation | Why unreachable | What it would add |
|---|---|---|
| Heckel et al. 2019 full text | PDF returned as binary to fetch tool | exact sample-complexity theorem and assumptions |
| Payne, Bettman and Johnson, The Adaptive Decision Maker (1993) | search budget ran out | strategy shifts with task and effort, the basis for occasion effects |
| Cosley et al. 2003 and Amatriain 2009 numbers | not fetched | actual re-rating correlation figures for ratings noise |
| Methodological review of randomised N-of-1 trials, Trials 2024 | paywalled redirect | quantitative design summary |
| Karkar dissertation (Washington, 2020) | not fetched | adherence over longer self-experiments |
| Meta-analysis of regression to the mean in self-tracked or personal data | search budget ran out | a quantitative size for assumption C and B |
| MRT or bandit evidence on prompt habituation and minimum per-person data | search budget ran out | when personalising beats a population default |
| Any LLM few-shot personalisation benchmark with effect sizes | not found | evidence for assumption E in the LLM setting |

## Topic 10 — Push toolbox

| Citation | Why unreachable | What it would add |
|---|---|---|
| Gollwitzer & Sheeran 2006 full text | Not fetched (budget; behind publisher) | Effect by outcome type, follow-up decay, and bias checks |
| Mertens et al. 2022 full text | Not fetched | Moderators (defaults, behaviour type) in the original |
| Lundahl 2010 pooled effect | Search did not return the number | MI pooled effect and moderators |
| Bryan, Karlan, Nelson 2010 | Paywalled | Hard vs soft commitment, demand patterns |
| Schultz 2007 social norms boomerang; social comparison backfire | Search limit reached | Primary evidence on backfire of social comparison |
| Ulysses-contract / precommitment ethics literature | Search limit reached | The ethical frame (item 12); nothing retrieved |
| Autonomy-supportive messaging trials; internalisation of externally prompted behaviour | Not retrieved | Direct test of assumption C |
| Fading / scaffold-withdrawal trials | Not searched | Direct test of assumption E |
| Primary meta-analysis on progress monitoring and reporting (2016, 138 studies) | Only a blog summary reached | Verified accountability effect sizes |
| Independent fresh-start replications | None found | Replication status |

## Topic 11 and 12 — Two-speed agents and latency

| Citation | Why unreachable | What it would add |
|---|---|---|
| Miller 1968 full text | ACM paywall; PDF fetch unreadable | His actual per-transaction-type response-time table; whether 0.1/1/10 or 2 s is his |
| Card, Robertson, Mackinlay 1991 full text | Scanned PDF unreadable by the fetch tool | Whether the time-constant passage is in this paper |
| Card, Moran, Newell 1983 | not searched | Likely origin of 0.1/1/10 s time constants |
| Gnewuch 2022 BISE full text | Springer redirect | Effect sizes, sample sizes, prior-experience moderation |
| Kendrick & Torreira 2015 published version | not fetched | Exact gap/format statistics |
| Studies of deferral or callback in voice agents; time-to-first-token vs total time in satisfaction | final searches blocked by the search cap | Direct evidence for assumption C's "come back to you" and partial-then-full answers |
| Router failure-mode papers (2602.03478, 2606.07587, 2601.07206, 2605.18859) | search results only | Verification of the routing-ceiling and collapse claims |

## Topic 13 and 15 — Anchoring and the bicameral mind

| Citation | Why unreachable | What it would add |
|---|---|---|
| Tversky & Kahneman 1974, Science | not searched/fetched; paywall | primary anchoring source |
| Klein et al. 2014 full text (corrected anchoring numbers) | not read; OSF erratum noted | exact effect sizes after correction |
| Shanks et al. 2020 Collabra full text | UCL fetch 403 | sample sizes, preregistration for incidental-anchor failures |
| Morewedge et al. 2015 full text | City Research Online blocked | which biases, how durable, effect-size detail |
| Lord, Lepper & Preston 1984; Mussweiler et al. 2000 full text | not accessed | original consider-the-opposite designs; later replications |
| Mellers et al. 2015 and Tetlock GJP primary papers | only secondary summaries read | effect sizes for updating and open-mindedness |
| Kross 2014, Moser 2017 full text | PubMed cookie wall; PDF binary | n, effect sizes, any other-voice conditions |
| Dennett 1986; Block review; Jaynes 1976 | PDF unreadable / not found | Dennett's actual verdict; Block's actual objections |
| Zmigrod 2016 full text | abstract lacked lateralisation result | whether right-hemisphere finding holds |
| Vaccaro et al. 2024 (Nature Hum Behav) | search only | moderators for when human-AI teams help |
| Any direct test of cross-model blind re-derivation vs same-model re-run for anchoring | none found in 21 searches | the key evidence for assumption D |
| Any study of dependence on an externalised coach/guide persona | none found | the key evidence for assumption G risks |
