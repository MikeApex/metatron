# Mark 3 — intent register: Mark 1's design intent checked against the Mark 3 design, 2026-12-14

**What this is.** The intent review decision 27 requires before the Mark 3 plan is written
([mark3_metatron_flow_chart_2026-12-13.md](mark3_metatron_flow_chart_2026-12-13.md) § 10). It finds what Mike
intended across Mark 1's design discussions and checks where Mark 3 carries each intent. Handoff:
[2026-12-14-mark3-intent-review-prompt.md](../handoffs/2026-12-14-mark3-intent-review-prompt.md).
No code, config or agent file was touched.

**Method.** Mike's own turns were pulled from the 456 pre-12-11 transcripts by code (3,525
turns, pasted prompts dropped, de-duplicated). Nine Sonnet 5.5 extractors read them in six date
slices, plus two sets of plans' rulings sections and the project log (searched for Mike's quotes
only). That produced ≈370 quote rows, and Opus 5.5 reconciled them into the 89 intents below. The
product-intent memory notes and the constitution were read directly. Extracts:
session scratchpad (not kept). Bounded per record § 4.8.3: no plan or log was read end to end.

**How to read a row.** *Intent* is a lasting statement of what the product is for or how it
treats users. *Pragmatic ruling* is a practical decision. Quotes are Mike's words with dates, and
"(as recorded)" means a plan's paraphrase of his ruling. "D" numbers are § 10 decisions of the
chart file; "§" without a file name means the chart file; "12-11 §" is
[the 12-11 record](mark3_metatron_intent_architecture_discussion_2026-12-11.md); E-numbers are the
[approved constitution edits](mark3_constitution_edits_2026-12-14.md). **The constitution edits are
approved but not yet applied** (`config/constitution.md` was unchanged when this was written).

**Verdicts.** **Kept**: Mark 3 carries it. **Changed on purpose**: Mark 3 does it differently by a
decision Mike made. **Missing**: no Mark 3 record carries it. Each changed or missing row points to
an item in § 2.

**Totals:** 89 intents — **64 kept** (one, R11, only partly), **8 changed on purpose** (all recommended to let go), **16 missing**, and **1 changed in a way that may not have been intended** (R43). The missing rows and R43 group into 15 items in § 2.1: 14 recommended to carry into the plan, 1 to park.

---

## 1. The register

### A. Purpose and stance

| # | Intent — Mike's words (date, source) | Label | Where Mark 3 carries it | Verdict |
|---|---|---|---|---|
| R1 | "Metatron's mission is to emphasize what will lead to long term happiness, not managing a to do list." (11-21 ranking live test; goal network § 16 r5) | intent | 12-11 § 2.1; D17; D31 outcome tier | kept |
| R2 | "Metatron's primary mission … is telling the user what to do at any given moment … towards personal fulfillment" (10-24, day planner § 1); "REMOVE the need to be aware of the schedule" (10-30, now/next plan § 1) | intent | 12-11 § 4.1.5–6 one decider, one agenda; E2 runs the day; § 4 openings | kept |
| R3 | "Build a compass, not a filter … broader life goals, opportunity cost" (08-22 discussion; 09-26 Inquiry rewrite) | intent | D10 agenda ranked against five layers; the heavy call decides | kept |
| R4 | "Managed or nagged is a cardinal sin for users. Same for lists running life. Using Metatron should feel effortful, but with payoff … making the non-user essential tasks effortless." (11-22 ranking interview) | intent | 12-11 § 2.4, § 4.2.4; D13 standing policies; § 3a rule 7 | kept |
| R5 | "responsible for enforcing balance a user can't obtain or won't obtain on their own (or take over the judgment so they don't worry about it)" (11-22) | intent | 12-11 § 4.2 Mirror as trainer, planner–doer; E1 | kept |
| R6 | A clash reaches the user as one question carrying a recommendation, never an open choice (ranking B28–29, 11-23, as recorded) | intent | 12-11 § 4.1.6 | kept |
| R7 | "'exit interviews' … to understand time dilation of contentment. In the moment the late night drinking might be great, not so much the next morning" (05-19) | intent | § 5 satisfaction pairs (anticipated vs experienced); 12-11 § 4.2.6 | kept for the counting; the questions that find fulfilled periods → **M3** |
| R8 | "Trajectory stagnation not necessarily a bad thing … Homeostasis"; "hard non-flow work can be just as important" (06-02) | intent | the dial (off = no push); D10 only what the user has taken on is pushed | kept |
| R9 | "Our users will more than not be people who have not yet achieved." (05-18) | intent | the ICP chat (§ 12, end) | kept, as input to that chat |

### B. How users are spoken to

| # | Intent | Label | Where Mark 3 carries it | Verdict |
|---|---|---|---|---|
| R10 | "Metatron is designed to be conversational, not a data dump … Guidelines are probably stronger than hard and fast rules." (08-09) | intent | 12-11 § 4.1.7 Mirror's instructions hold voice | principle kept; its lessons → **M1** |
| R11 | Say less when nothing is new: "Most of these should be touched upon ONCE if at all. Runs with little information should be short and sweet" (08-22); "what is salient, as opposed to raising everything" (10-27); brief "now + next + anything important, often nothing" (10-30); a daily view unless asked (10-24) | intent | agenda; gate "talked recently"; § 3a rule 7 | partly; → **M1** |
| R12 | "reasoning first time, not every time" (08-02) | intent | E3 | kept |
| R13 | "Stop telling me to enjoy things … wasted language and time, and too sycophantic." (08-02, made universal) | intent | — | **missing** → **M1** |
| R14 | "mixing a grand purpose with mundane follow up questions is off putting" (10-29) | intent | § 6 note 3 (stage) covers questions only | **missing** → **M1** |
| R15 | Failures reach users as "'I can't do that now because xyz'", never raw errors (08-18) | intent | § 7 "the user is told it did not happen"; fault record | kept |
| R16 | "They don't need to see how the sausage is made … This will be a core value of the program itself." (05-13); the hypothesis frame stays internal; rewards "never framed as a reward" (11-23) | intent | constitution "On discretion"; E12; motivation unit | kept |
| R17 | "How might Metatron edit itself to suit user preferences for how it communicates? Can user instruct it directly?" (06-26); a stated preference stored once and reconciled (08-02); "give me an estimate to approve, don't ask", said three times (11-23 D12); language chosen per user, each direction (08-15) | intent | no home for the user's standing instructions | **missing** → **M2** |

### C. The gap, and the user's values

| # | Intent | Label | Where Mark 3 carries it | Verdict |
|---|---|---|---|---|
| R18 | "Platonic questioning to reveal values from desires. 'You say you want to get into shape, but also want to eat cake every night. Is that right?'" (05-13) | intent | 12-11 § 2.2; § 5; E4 | kept |
| R19 | "'I'm always tired on rainy days' when in actuality they're tired 60% of the time … how aligned their perspective is with reality" (05-19) | intent | § 5 count, theorise | kept |
| R20 | "Asking someone about their prime directive won't generate a meaningful answer … Practical goals leads to reflection and prioritization of goals relative to values." (05-13); the goals-interview method (project memory) | intent | D9 retires the interview; § 6 question sets are written blind and have no *goal* kind | **missing** → **M3** |
| R21 | "Flagging things should be soft at this point … Initially hard pushback is fatal to user adoption." (05-13) | intent | D29 "on board before deeper things"; § 6 note 3 governs questions only | **missing** for Sibling's goal views → **M4** |
| R22 | "Behaviour raises a question, never settles one"; "history does not show desire but habit" (ranking B9, B16, 11-23, as recorded) | intent | § 5 rule 1; D10 | kept |
| R23 | Goals vetted to a depth that fits their size, re-vetted on non-compliance and on an anticipated-vs-experienced mismatch (10-30); "The goal itself should be developed and researched by Metatron so that the rendering of the goal is realistic." (11-24) | intent | goals cut kept with its processes (12-11 § 4.1.1; D18) | kept |
| R24 | The mismatch is "both metric for Metatron and occasionally lesson for the user" (11-24); a pattern of substance abuse is raised with the user, not kept in the background (06-02); a "devil's bargain they know they're taking" is shown against their deepest goals (06-02) | intent | § 5 goal-type views raised and argued; E4 | kept |
| R25 | "Is this observation based upon inaction? If so, it might suggest user is not using the tool rather than evidence or avoidance"; single-sample and "everyone is like this" observations invalid; "push unclear harder" early (09-03) | intent | § 5 rules 3 and 5 | kept. A plan detail: the "everyone is like this" base-rate check belongs in `score` |
| R26 | A rejected observation is "written as observed no matter what, along with the user's acceptance/denial and user pushback" (09-03) | intent | § 5 "kept with the reason, returns only with new evidence" | kept |
| R27 | "Noted correlations … still need to be actioned … in a practical and user accepted way." (05-19) | intent | § 5 → agenda → Mirror | kept |
| R28 | Sleep should not be "the sole driver of everything … ask for other numbers to balance it" (08-02, 08-09) | intent | § 5 evidence pack; D31 wellbeing measures | kept |

### D. The push

| # | Intent | Label | Where Mark 3 carries it | Verdict |
|---|---|---|---|---|
| R29 | "Anchor goal to ability … Users can (and perhaps should) always outperform the targets"; "First rep successful, not optimal"; "Very few users will NEVER have tried to go to the gym" (06-13) | intent | § 5 rule 2 diagnosis; D30 "What have you tried before that didn't stick?" and the first-win project; research § 11.4, 11.7 | kept |
| R30 | "Balance getting things done with overwhelming the user. If they're already behind raising more things harms. In that case, focus on small/easy wins to build momentum" (11-22) | intent | not in § 3a or the motivation unit's gates | **missing** → **M5** |
| R31 | Rewards placed to build habits (the protein shake after the workout), never framed as rewards (11-22; ranking B14) | intent | motivation unit toolbox | kept |
| R32 | "an opt-in or opt-out for each proactive category. Financial stuff would generally be opt-in, as would any expenditure over $x. Reversibility, domain, and cost all relevant." (06-01); "nothing activates by default" (roadmap A5c, as recorded) | intent | consent given once by hiring Mirror, plus the per-area dial (12-11 § 4.2.1, 4.2.5; E1) | **changed on purpose** for the push → § 2.2; spend and autonomy grants **missing** → **M6** |
| R33 | Messages sent as the user are "subject to user approval. Then overrides can be incorporated as users become comfortable" (08-07); merges "toggle able … once trust is built" (08-22); WhatsApp replies "first with an approval gate, and then by trust" (10-26) | intent | § 7 card for anything irreversible; D13 standing policies, with no one named as granting them | **missing** → **M6** |
| R34 | A slipped task is raised daily "with recognition that they've been missed" until done or dismissed (10-30); essential tasks never lapse silently (day planner § 18.2); low stakes sink, never dropped (11-28) | intent | tasks cut kept with its ledger code; agenda builder | kept |
| R35 | Free time "should be filled with something, or intentionally with nothing" (11-22); rest scheduled and protected (10-30) | intent | day-plan unit; § 3a protected windows | kept |

### E. Proactivity

| # | Intent | Label | Where Mark 3 carries it | Verdict |
|---|---|---|---|---|
| R36 | "The tool can SURPRISE the user with decisions the user would have otherwise made, freeing up … their attentional time. Like Radar" (06-01); "The muffin arrives in hand … 10 minutes before the hunger kicks into consciousness." (11-22) | intent | 12-11 § 2.5; D24; D26 look-ahead; E8 | kept |
| R37 | "this tool is a real time companion": default "What's going on?" check-ins (05-19); they scale to the user's engagement (08-04); unanswered ones shrink to "hello, how are you" (08-02); they open with something real (07-27) | intent | D12 no fixed sessions; openings in Mirror's plan; gate "talked recently"; A/B test | **changed on purpose** (cadence); two rules **missing** → **M7** |
| R38 | "Daily wrap up should run through all of tomorrow's events … It's a review." (09-05); a weekly priorities conversation (ranking B28) | intent | D12 openings Mirror schedules; the ritual A/B test | **changed on purpose** → § 2.2 |
| R39 | "Unprompted raising is not just fine, it's essential … 'Not again' should also definitely be raised" (11-22); "opportunistic in finding geospatial synergies" (11-21); an unplanned dinner is noticed and options prepared (08-22) | intent | agenda builder; places cut; look-ahead; background location held (§ 3) | kept |
| R40 | Things the user looks forward to are reported, with the coordination offered: "parking, food before/after, transit, other friends coming" (08-22) | intent | done-today view; look-ahead; agenda | kept |
| R41 | "wish the user happy birthday and be aware of general festivities … both on the day and in anticipation" (12-01); thank-yous and gifts (12-14) | intent | 12-14 ruling: one unit, built early (`archive/log/2026-12-14-01-social-protocols-review.md`) | kept. A plan detail: § 12's first-units list doesn't name it yet |
| R42 | "regular calls … Weather, breaking news, current date … base biographical information … home location, age" (06-26) | intent | `assemble` lists the plan, agenda, turns and record pulls, but not the day's world context | **missing** (small) → **M8** |
| R43 | "No absolutes. A text message about an emergency medical condition on a family member, for example, would interrupt sleep." (11-22) | intent | § 3a rule 6: a severe item during quiet hours waits unless "wake me for severe" is on, **off by default**; rule 9 covers the user's own clinical state only | **changed, possibly not on purpose** → **M9** |
| R44 | Waking the user only when they asked; ask first before taking the user's own time (log 08-15, 11-23) | intent | § 3a rules 4 and 6 | kept |

### F. Knowing the user

| # | Intent | Label | Where Mark 3 carries it | Verdict |
|---|---|---|---|---|
| R45 | "EVERY SINGLE EVENT of any consequence … every coffee, every candy bar … The diary should be overflowing at first" (05-26); "data should never be needlessly deleted" (11-21) | pragmatic ruling | D1 journal verbatim; D21 "no link, no row"; D34 | **changed on purpose** → § 2.2 |
| R46 | Wisdom "tends to utilize internal vocabulary that has greater salience and connotation to the user than to the model" (05-19) | intent | journal verbatim; D22 worldview cut | kept |
| R47 | "The lists should populate without users constantly giving permission." (11-22) | intent | D2 capture as sole saver, plus the Noted line; E11 | kept |
| R48 | Look up before asking (ranking B19–22); "metatron should get to 'know' as a user uses the tool more" (11-22) | intent | § 6 `watch`; D29 tapering question budget | kept |
| R49 | A task's "shape and edges … should be probed at task mention" (11-21) | intent | capture + `follow_up` | kept |
| R50 | A baseline built area by area, "on the sly one question at a time" if the user is avoidant; intensity per user ("health nut versus finance bro versus artist") (05-26) | intent | § 6 area depth; unit rule 6 | kept |
| R51 | A new goal gets a targeted interview (09-03); "2 questions isn't nearly enough for an L goal" (11-24) | intent | § 6 question-set kinds omit *goal* | **missing** → **M3** |
| R52 | "download everything about the interaction as soon as possible (kid's names, hobbies …) before they forget it" (06-02); "Notes need to survive, and be rich" (08-18) | intent | § 6 notes 1 and 4 | kept |
| R53 | "User instruction should generally be the winner" but verified data should "stick to its guns"; sense-check "4am vs 4pm" (08-18); only code sets `verified` (09-03) | intent | D19 provenance and last-confirmed; § 12 Gates | kept. A plan detail: write it as capture's write rule |
| R54 | Learned-preference writes "gated via approval mechanism for the time being … toggle-able" (08-27) | pragmatic ruling | D2 the Noted line, correctable | **changed on purpose** → § 2.2 |
| R55 | Users make their own data objects; "frequently created ones will become general user fields" (11-18) | intent | D20 user tags; specialty lists; D21 cut review | kept |
| R56 | "Wishes … Emergency Contact, Medical Power of Attorney and Advanced Directive/Do Not Resuscitate … custody of children and pets … highly sensitive tier" (06-01) | intent | not named; research § 11.5 may reach it | **missing** → **M10** |

### G. People

| # | Intent | Label | Where Mark 3 carries it | Verdict |
|---|---|---|---|---|
| R57 | "sharing one contact's private information with another … it would be easy for someone to 'accidently find out about their own surprise party'"; use what is known without disclosing it ("office intrigue") (08-07) | intent | no gate on anything drafted to third parties | **missing** → **M11** |
| R58 | Tone per relationship learned from real history; "normal pleasantries, but not overboard" (08-07) | intent | tone profiler kept (12-11 § 4.9) | kept |
| R59 | "the costs DEFINITELY accrue for each day [a parent] isn't called … There's the convexity." (11-22) | intent | agenda builder from existing ranking; D17 | kept |
| R60 | Other people's events imply the user's duties (10-25); linked users' agents coordinate and surface only mutual matches (06-01, 11-21); code-inferred duties are "a future feature in Family mode", not rejected (10-26) | intent | Family mode not in Mark 3; D18 one database per user | **missing** → **M12** |
| R61 | Enriching contacts from public profiles is opt-in and verified ("'Is this the guy'") (08-18) | intent | D30 import tiers, each with consent | kept |

### H. Privacy and consent

| # | Intent | Label | Where Mark 3 carries it | Verdict |
|---|---|---|---|---|
| R62 | "If sensitive data goes public we'd prefer to fail or have the system go down than to release that data." (06-02); private hardware the north star, the VM temporary (06-16) | intent | binding ruling carried (D40); E5 withdrawn to keep the north star | kept |
| R63 | Outbound queries strip "motivation as well", not only personal facts (06-04) | intent | constitution "On privacy" unchanged; research scrub code kept | kept |
| R64 | Location off by default; "Google shouldn't get the precise coordinates" (08-27, 08-28, 11-21) | intent | D19 never a coordinate in a prompt; background location held | kept |
| R65 | "Metatron keeps facts, not words"; groups opt in as a whole; nobody shared by default (10-26) | intent | D19 WhatsApp keeps the extracted fact only | kept |
| R66 | "Not hidden from pattern miner, just day to day mention so user doesnt see it." (11-21) | intent | D30 covers stale or sensitive *imported* facts only | **missing** → **M13** |
| R67 | "nothing that reaches out to future users contains Mike's personal or family details" (11-22); onboarding seeds are mutual facts only, "Nothing … unilateral" (11-21) | intent | D18 one database per user; CLAUDE.md rule | kept |
| R68 | "she should be notified through the app and provide permission herself" (10-26) | intent | consent records; D30 consent per tier | kept |
| R69 | Privacy must not stop the tool learning what it needs (08-02); whether later users want privacy may split the product in two (12-04) | intent | E5 withdrawn; ICP chat | kept (an open question, parked) |

### I. Wellbeing and safety

| # | Intent | Label | Where Mark 3 carries it | Verdict |
|---|---|---|---|---|
| R70 | "Mental Wellbeing: Possibly the most important functional subagent with respect to driving user contentment." (06-02) | intent | contentment is the whole goal (D17, D31); Sibling's state observations; clinical rebuilt (D32) | kept, as the goal rather than an agent |
| R71 | Watch for "depression, mania, suicidal ideation" (06-02); escalation never waits on cost tiers (06-22) | intent | § 2 screen on every message, crisis line on explicit disclosure; D32 built before public use (Mike's own deferral, 08-15, 10-29) | kept |
| R72 | A flag must reach someone; a queue that looks monitored and is not "is worse than an empty one" (09-03 capstone, as recorded) | intent | D32 retires Mental Wellbeing's flag; no destination named | **missing** → **M14** |
| R73 | Medication tracked universally, "then when reviewed we can put a safety flag up before this goes to production" (10-23); a missed psychiatric dose is not closed on a reassuring reply (08-27 spec) | intent | medication unit, hand-built; hard-fail validation path (§ 2 note 3) | kept |
| R74 | "Strong focus on proactive health … temporary, chronic, or terminal conditions" (06-01); health limits asked early (interview design) | intent | health area; § 6 | kept; health limits → **M3** |

### J. Honesty of the tool

| # | Intent | Label | Where Mark 3 carries it | Verdict |
|---|---|---|---|---|
| R75 | "False action claim is unacceptable" (08-22); anything Metatron says it did is checked on the backend (11-28) | intent | D3 intents with code receipts | kept |
| R76 | "Coord and the subagents are liable to try to solve any query rather than admit they can't." (09-25) | intent | unit rule 5: degrade, defer, Builder candidate | kept |
| R77 | Sources "should always be available … to check against any hallucinations"; "note where a professional is necessary" (06-04); time-sensitive claims allowed when cited (08-10) | intent | the lookup tool is unspecified | **missing** (small) → **M8** |
| R78 | "the truthful admission should be somewhere, at least to Synth so it can be logged clearly" (08-10) | intent | fault record; the Book keyed by journal id | kept |

### K. Product and the tool's own growth

| # | Intent | Label | Where Mark 3 carries it | Verdict |
|---|---|---|---|---|
| R79 | Many users from the start, the first user real (06-10, 07-27); "most things coming from Mike will be design, not preference" (08-14) | intent | 12-11 § 2.1 | kept |
| R80 | "measure and quantify usage FROM THE START … per user" (08-15); success is "forward momentum on goals and … relationships"; "Fewer intrusions indicate compliance"; overrides are not a success signal (11-22); feedback "woven naturally (never a survey)" (11-23) | intent | D31 three tiers | kept. A plan detail: "never a survey" constrains research § 11.17 |
| R81 | "Absorbed work" as the success measure (08-18) | pragmatic ruling | rejected as primary (12-11 § 6.6) | **changed on purpose** → § 2.2 |
| R82 | "aggregate oft requested goals and their research, depersonalize them, and create a playbook as a matter of course" (11-25) | intent | D41 knowledge comes from the research pipeline; no cross-user source | **missing** → **M15** |
| R83 | "a tax planner or language teacher module to have deeply researched best practices to assist all users" (10-30) | intent | § 12 units and playbooks | kept |
| R84 | "all mistakes … need to be logged, centralized, and diagnosed … implicit adds deeper value to making the tool a teammate" (06-03); a failure is "a gap in the question set" (09-18) | intent | D41 Builder's three parts; deferrals; faults | kept |
| R85 | "future models might make the gate unnecessary. That's what we're building towards" (08-18) | intent | 12-11 § 4.8.4; D44 | kept |
| R86 | "Most important is maintaining efficacy of the tool" (06-19); cost "a consideration, but not a barrier" (10-24) | intent | D24; D29 | kept |
| R87 | A company edition: the mission and goals "are those of the company … removes agency from the individual" (06-19) | intent (product idea) | not in Mark 3 | **changed** → § 2.2 |
| R88 | An observer that reviews behaviour and proposes instruction changes, propose-only first (project memory) | intent | Builder repair; D39 self-commits only after a track record | kept |
| R89 | Self-vs-environment balance and the AI/analog partnership, deferred to a constitution revision (project memory) | intent | E6b approved | **changed on purpose** → § 2.2 |
| R90 | Timing baselines are per-user variables over universal defaults, scoped to any set of days, with strong or preferred windows per activity; never a weekday/weekend split or one "working hours" (Mike, 10-26; from project memory, added at the reset 12-17, W3) | intent | to be carried by the agenda builder's timing rules (2.6) | added |
| R91 | Design for the user's contentment overall, not a constitution litmus test per piece; rules and weights are per-user starting points tuned by magnitude and measured outcome; the fiduciary test is the boundary (Mike, 12-13; from project memory, added at the reset 12-17, W3) | intent | a design rule for every unit; the fiduciary test stays the boundary | added |

---

## 2. For Mike — the changed and missing rows

### 2.1 To decide: carry into the plan, or let go

Each item names the user-visible risk, the recommendation, and where it would go in the plan.

1. **M1 — Mirror would relearn the voice lessons one incident at a time** (R10, R11, R13, R14).
   Mark 3 says Mirror's instructions hold "judgement and voice", but none of Mike's voice
   rulings are carried: say it once, say less when nothing is new, no empty cheer ("stop telling
   me to enjoy things"), a daily view by default, no jump from purpose to logistics. They were
   bought with live incidents and sat in the Synthesizer file that is being retired.
   **Carry:** the plan writes Mirror's voice section from § 1 B of this register, as guidance
   rather than rules (R10), and the replay test checks them. Where: the plan's Mirror-instruction
   step, inside D24's instruction ceiling.
2. **M2 — A user would have to repeat how they want to be treated** (R17). Language, tone and
   "give me an estimate, don't ask" are *stated* instructions. Mark 3 has nowhere to keep them.
   They are not preferences in D22's sense (things liked), and they are not Sibling's method
   observations (those are inferred). **Carry:** add a core kind, *the user's standing
   instructions*. Capture writes it, reconciled to one entry per instruction, and `assemble`
   always loads it. A stated instruction outranks an inferred method (R22). Where: D20 core kinds;
   § 2 `assemble`.
3. **M3 — How Metatron finds a user's values would be lost with the interview** (R7, R20,
   R51, R74). D9 retires the goals interview. Curiosity's question sets are "written blind" and
   have no *goal* or *value* kind. Mike's method for reaching values was the core of that
   interview: start from concrete goals; values emerge through prioritising and contradiction; ask
   which past completions satisfied then and in hindsight; ask about the most fulfilled periods;
   ask about failed attempts and health limits; use the future-self frame; give a large goal a
   full pass. **Carry:** add *goal* and *value* to § 6's question-set kinds, with that method as
   the curiosity unit's playbook. "Blind" stays blind to user data, not to method. Where: § 6; the
   curiosity unit (hand-built, D33).
4. **M4 — Sibling could argue with a new user before trust exists** (R21). "Initially hard
   pushback is fatal to user adoption." § 6 lets the stage of the relationship shape *questions*,
   but goal-type views are "raised and argued" with no stage. **Carry:** the same stage gates
   goal-type views. Early on, Mirror raises one as a question; it argues only once the user is on
   board (D29). Where: § 5 rule 1; Mirror's card.
5. **M5 — A user who is already behind would get more piled on** (R30). Neither § 3a nor the
   motivation unit reads the user's load. **Carry:** a gate in the agenda builder and the
   motivation unit. When the user is behind on today's plan, it raises fewer items and puts easy
   wins first; when the user is on track, hard items come first. This is a starting value tuned
   per user (D17).
6. **M6 — Nothing says how Metatron earns the right to act alone** (R32, R33). The push's
   consent changed on purpose (§ 2.2). But Mike's rule that autonomy is *granted by the user, by
   category, as trust builds* has no home. D13's standing policies name no one who grants them, and
   § 7 has no path from "always a card" to "trusted". **Carry:** a standing policy or an
   auto-approval exists only by the user's grant, per category, with a spend threshold, and
   nothing is granted by default. When the user approves the same kind of card repeatedly, Mirror
   may offer the grant. Where: D13; § 7; the executor units.
7. **M7 — Openings could go quiet, or keep talking to someone who isn't answering** (R37). The
   90-minute cadence is rightly gone (D12). Two of Mike's rules are not in the gate: unanswered
   openings shrink, and volume scales with how engaged the user is. When nothing is due, an
   opening should invite the user to share, because knowledge is the binding constraint (12-11
   § 4.3). **Carry:** these three as starting values for `gate` and the plan's openings. The A/B
   test measures them.
8. **M8 — Mirror wouldn't know the day around the user, and couldn't show sources** (R42,
   R77). Small. **Carry:** `assemble` adds the date, local weather and the user's place by code.
   The lookup tool keeps a source with every claim, shows it on request, and says when a
   professional is needed.
9. **M9 — A family medical emergency at night would wait until morning** (R43). On 11-22 Mike
   said "No absolutes … would interrupt sleep". On 12-13 § 3a rule 6 was agreed with "wake me for
   severe" **off by default**, and rule 9's clinical exception covers only the user's own state.
   This looks like an unintended collision. **Recommend:** a severe item *from someone close*
   (family medical emergency, a child's school calling) breaks through quiet hours by default;
   other severe items keep rule 6. Where: § 3a rules 6 and 9.
10. **M10 — Metatron wouldn't hold the user's wishes if they were incapacitated** (R56):
    emergency contact, medical power of attorney, advance directive, guardianship of children and
    pets. **Carry:** one line, a named question set in the admin and legal area. It is sensitive,
    asked only once the user is on board, never in the first month. Research § 11.5 checks it.
11. **M11 — A message drafted for the user could leak one contact's private details to
    another** (R57). This fails silently: the surprise party. Nothing in § 7 or the executors
    gates what goes into a message to a third party. **Carry:** a gate in the mail and messaging
    executors and in Mirror's card for drafting. Nothing learned about person A goes into a message
    to person B unless it is the user's own to share. Code checks named-person mentions; judgement
    covers the rest.
12. **M12 — One database per user could rule out Family mode** (R60). On 10-26 Mike said not to
    hard-wire "one persona = one isolated world". D18 puts each user in their own database.
    Coordinating duties, linked users' mutual matches and shared events all need a layer above it.
    **Carry, as a constraint, not a build:** the plan states how a household or group layer sits
    over per-user databases, so nothing in phase 1 precludes it. Family mode itself stays later.
13. **M13 — A user can't keep something out of conversation without hiding it from analysis**
    (R66). "Not hidden from pattern miner, just day to day mention". D30 covers this only for
    imported facts. **Carry:** the user can mark any record, place or topic "not in conversation".
    `assemble` and the agenda builder honour the mark; Sibling still counts it.
14. **M14 — Until clinical detection is built, nothing should imply Metatron is watching**
    (R72). D32 retires Mental Wellbeing's flag, and § 2 names no destination for a flag. Low urgency
    while the users are Mike and the second user (D32). **Carry** into the clinical unit's spec
    before public use: where a flag goes (the user, a named contact, a professional), and that until
    then Mirror never implies monitoring.
15. **M15 — The tool could learn from many users' common goals** (R82). This is new under § 0:
    cross-user aggregation needs its own privacy ruling, and with two users nothing can be
    depersonalised. **Park:** list it in the plan's "later" with the ruling it needs, and revisit
    at friends-and-family alpha.

### 2.2 Changed on purpose — recommend letting go

These differ from Mark 1 by Mike's own later decision, or the reason behind them no longer holds.
None needs action unless Mike disagrees.

| Row | Mark 1 intent | Mark 3 | Why letting go loses nothing |
|---|---|---|---|
| R32 (push) | opt-in per proactive category | consent by hiring Mirror; the dial per area, off = no push | Mike's 12-11 ruling; the dial keeps the user's control. The spend and autonomy part is M6 |
| R37 (cadence) | 90-minute "What's going on?" check-ins | openings in Mirror's plan | D12; the two rules worth keeping are M7 |
| R38 | the evening review covers every event; a weekly priorities chat | openings, ritual A/B test | D12. Name these two rituals as the A/B's candidates |
| R45 | record every coffee; the diary overflowing | journal verbatim; the database keeps what links (D21) | The journal keeps everything, and backfill recovers it (D21) |
| R54 | approve each learned preference | capture plus a correctable Noted line | D2. Mike's own path ran from approval to inference "once the engine is strong enough" |
| R81 | absorbed work as the measure | rejected as primary | 12-11 § 6.6; it survives as a product-health number |
| R87 | a company edition | not in Mark 3 | Out of scope; take it to the ICP chat if it returns |
| R89 | self-vs-environment and the AI partnership, for a revision | E6b | Already Mike's approved edit |

### 2.3 Plan details, not for Mike

From kept rows: the base-rate check in `score` (R25); capture's write rule for verified facts
(R53); social protocols added to § 12's first-units list (R41); "never a survey" as a constraint on
research § 11.17 (R80).

---

## 3. Notes on the sources

1. **Yield was uneven.** Most of Mike's turns are operational. Intent clusters on 05-13 (the
   interview workshop), 06-01 to 06-04 (the agent reviews), 08-02/08-07/08-22, 10-24 to 10-30 (day
   planner, ledger) and 11-21 to 11-23 (ranking, places, data objects).
2. **The two strongest sources** were the 05-13 interview workshop and the 11-22 ranking
   interview. The goals-interview memory note is the richest single document of intent. M3 exists
   because nothing in Mark 3 replaces it.
3. **Excluded as not product intent:** `feedback_reactive_not_preemptive_automation.md` is about
   the billing override, a development safety net, not the product.

---

## 4. Mike's rulings on § 2.1 (2026-12-14)

"Otherwise as rec": items 1–4, 10, 11, 13 and 14 carry into the plan as recommended.

| Item | Ruling |
|---|---|
| 5 | As rec, **plus a second gate** — one that notices when the user has too much on their plate overall and works with them to focus (what to drop, defer or hand off, with Mirror's recommendation), not only the "behind today" case |
| 6 | **Make it easier.** Users may hand things off wholesale at the outset — a grant can be given in the first conversation, at whatever breadth the user wants; the trust ladder is an offer, never a precondition. The constitution's limit stands (E1: nothing irreversible against the user's wishes in the moment) |
| 7 | As rec, after elaboration: unanswered openings shrink (after 2 unanswered the next is one line; after 4 the gap doubles; any reply resets); volume follows the user's own reply rate, never zero unless dial or pause; Mirror sometimes opens only to invite sharing, ideally on an open question. Mike: **"The cadence needs to always engage and not put off the user."** Starting values, measured by the ritual A/B test |
| 8 | As rec, **and other environmental information as needed** (not only date, weather and place) |
| 9 | As rec — a severe item from someone close (a family medical emergency) breaks through quiet hours by default |
| 12 | As rec, **generalised to groups** (Mike: "Consider the case with multiple family members, or other family type 'groups' of friends, roommates, coworkers, etc. This needs to suit all of them equally well. Family is just the first."). Constraint on the plan, not a build: a *group* is a general kind with members — a household is only the first type; shared people, events and duties have one home per group, never copies in each member's database; a user can belong to several groups; one member reads another's data only through a cut that member consented to; phase 1 builds only IDs for people, places and events unique across users. Group scheduling and Family mode stay later |
| 15 | **Carry, not park.** Mike: "You can proceed currently with just the two users. Privacy isn't yet an issue." Both users carry the same clearances (Section 0 amendment, 11-18), so depersonalised learning across users' common goals into playbooks goes into the plan now; "yet" marks the point to revisit — when a user without that consent joins |

**Later rulings that touch register rows (the plan's cold-check reconcile, Mike, 12-14 —
design § 10, decisions 47–54; `mark3_plan_reconcile_2026-12-14.md`):**
- R80, "never a survey": reconciled with research item 14 by decision 53. The wellbeing items
  are woven into openings, and a user may choose a monthly check-in instead.
- Item 3, M3: Mike's interview method moves to phase 1 as the Goals unit's playbook (decision
  51), so large-goal talks continue from cut-over.
- Item 14, M14: where a clinical flag goes is settled when clinical detection is built, now in
  phase 6, before alpha (decision 50).
- R73: the missed-critical-dose rule exists in code (`tools/context_tracker.py:1225`), and the
  plan carries it into the medication unit before cut-over (plan 2.4a). Decision 56: its
  "dangerous to stop" mark is set by code from medication classes, because today only Physical
  Health's instructions set it.
