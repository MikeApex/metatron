# Expert consults for Mark 3 — who, when, and how (2026-12-14)

Part of the [Mark 3 research depository](README.md). It answers record § 4.7 ("experts are available
for big-picture direction … questions prepared in advance so a consult is one focused session").
Phases are those of decision 32 (migration order).

**Decided (Mike, 12-14): experts come in after Mark 3 is operational.** The aim is a "good enough"
Mark 3 in use to show them, which they then help tune. Several of these experts are in Mike's
network. So the plan builds every item marked "pending expert review" on the research's
recommendation, and builds it so it can be changed afterwards (§ Build for change, below). The
timing table below is kept as the order of impact, not as gates on the build.

## The five experts

| # | Expert | What only they can settle | Research files they read first |
|---|---|---|---|
| 1 | **Privacy engineer** (plus a data-protection lawyer before public use) | erasure in an append-only journal; whether content-free pooling across users stays aggregate; duties toward imported contacts | [data structure](research_data_structure_2026-12-14.md), [Google and Apple](research_google_apple_data_2026-12-14.md) |
| 2 | **Wellbeing psychometrician** (quality-of-life measurement) | the area list and its groups; which instrument, at what cadence; each user's threshold for real change | [life areas](research_life_areas_2026-12-14.md), [wellbeing measures](research_wellbeing_measures_2026-12-14.md) |
| 3 | **Behavioural engineer** (applied behavioural science in product, with a record of field experiments) | the starting move library and its priors; arranged moves versus messages; timing to receptivity; the first month and the first-win project | [push toolbox](research_push_toolbox_2026-12-14.md), [behaviour diagnosis](research_behaviour_diagnosis_2026-12-14.md), [onboarding](research_onboarding_2026-12-14.md) |
| 4 | **Biostatistician** (n-of-1 and micro-randomised trials) | the push ledger; randomised exploration; pooling across users; the confidence caps and the "settled" threshold | [n-of-1](research_n_of_1_experiments_2026-12-14.md), [anchoring](research_anchoring_2026-12-14.md), [preferences](research_preferences_2026-12-14.md) |
| 5 | **Clinical or health psychologist** | avoidance versus a real limit; dependence on Mirror; the push's manner; grief in lost-touch questions; later, clinical detection | [behaviour diagnosis](research_behaviour_diagnosis_2026-12-14.md), [disclosure over time](research_disclosure_to_ai_over_time_2026-12-14.md), [friendship](research_friendship_2026-12-14.md), [bicameral mind](research_bicameral_mind_2026-12-14.md) |

**Why the behavioural engineer and the psychologist are separate.** The engineer designs what the
push *does*: the moves, their mechanics, their timing, the experiments. The psychologist judges what
the push must *never* do and reads the person: avoidance versus a limit, dependence, distress.
**What to look for in the engineer:** field experiments, not frameworks. The research found that
experts can't predict which nudges work, and that "aha moment" practice is industry lore. The
engineer's value is building the move library and the measurement so Metatron learns what works.
Someone who promises to pick the winners is the wrong hire.

## Build for change — what the plan must do because the experts come later

The cost of consulting after the build is reworking whatever their advice changes. Four choices
would be expensive to change later, so the plan builds each to be changed cheaply:

1. **The journal's record format is versioned from the first entry, with an erasure path built
   in.** That means a redaction tombstone or a per-entry key — the research's recommendation. The
   privacy engineer then reviews something that already works, and changing the method is a
   migration, not a rebuild.
2. **The area list lives in one versioned config, never in code.** Re-tagging after the
   psychometrician's review runs as the priced backfill job decision 21 already defines.
3. **The push ledger and Sibling's scoring rules are versioned.** The biostatistician's changes
   then apply going forward and can be replayed over the history. Randomised exploration and
   content-free pooling are in from the first push (summary, item 7).
4. **The wellbeing check starts early (phase 3), on the recommended instrument and cadence.** Mike
   and the second user then have a baseline of 6 weeks or more before the push goes live,
   whatever the psychometrician later changes.

The clinical items need no change of timing. Decision 32 already holds clinical detection until
before public use, and the existing users are not affected.

## Order of impact once Mark 3 is operational (originally: when each answer is first built in)

| When | Who | Why then | How |
|---|---|---|---|
| **Before step 0** (the input journal is the first change, and its record format is fixed from day one) | 1 Privacy engineer | erasure and format versioning must be in the journal before the first entry | **written review** of the journal spec, with a short call if needed |
| **Before phase 2** (capture starts tagging every record with areas) | 2 Psychometrician | the area list is on every row, so changing it later means re-tagging. The wellbeing check should start in phase 3, so Mike and the second user have a baseline of 6 weeks or more before the push goes live | **live session**, 60–90 min |
| **Before phase 5's design is frozen** (Sibling and the push) | 3 Behavioural engineer → 4 Biostatistician → 5 Psychologist, in that order | what moves exist, then how Metatron learns which work, then what must never happen. The push ledger's format is fixed from the first push | 3 and 5 **live**; 4 a **written review** of the ledger and scoring design. Option: 3 and 4 jointly, one session on the push experiment |
| **Before phase 6** (curiosity and onboarding, before the friends-and-family alpha) | 3 Behavioural engineer (second touch), 5 Psychologist (second touch) | the first month, the first-win project, the lost-touch questions | written review of the first-month design; a short call each |
| **After 6–8 weeks of live pushes** | 4 Biostatistician (second touch) | checks the analysis on real data before Sibling's method observations are trusted | written review |
| **Before phase 7** (public use) | 1 Privacy engineer and a lawyer; 5 Psychologist | data protection for public use (and the annual Gmail assessment, if mail goes public); clinical detection and the safety slot | live sessions |

## How each consult runs

1. **Before:** a Claude session prepares a question pack — the decision at stake, the options, what
   the research found and its strength, and the questions from the topic files. It is sent with the
   research files listed above. The expert reads; Mike doesn't need to.
2. **During:** live sessions where judgement about the person or the product's voice is at stake
   (2, 3, 5), because that is Mike's ground. Written reviews where the question is technical and
   the artefact is a document (1, 4).
3. **After:** the answers go into the plan as decisions, marked "expert-reviewed", and the
   "pending expert review" marks they clear are removed.

**Mike's time:** about 5 live sessions in the first build stretch at about 1.5 h each (call plus
reading the pack), plus 2–3 later. That is roughly 8–12 hours. It counts against decision 45's
budget of about 20–35 hours to operational, so the plan should name it.

**Cost: not yet named.** Expert fees are a new cost class (Build). Independent consultants commonly
charge in the range of a few hundred dollars an hour. That is an unresearched rough figure — web
access was closed by the time this was written. At about 3 hours per consult with preparation and
follow-up, 8–10 consults would be roughly $3,000–9,000. Mike's figure, or quotes, replace this
before the first booking.
