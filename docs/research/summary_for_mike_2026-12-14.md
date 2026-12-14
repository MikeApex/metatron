# Mark 3 research — what it confirms, changes and leaves open (summary for Mike, 2026-12-14)

The literature review behind the Mark 3 design covered 15 topics, each in its own file (index:
[README.md](README.md)). The decisions are numbered as in § 10 of the flow-chart record. The
reading level of the evidence matters. Most sources were read from search summaries, not in full,
because the search tool capped each reader at about 20 searches. The design-critical citations
were re-checked, and none was fabricated ([citation_check](citation_check_2026-12-14.md)).
**Every recommendation that would change the design is marked pending expert review** in its
topic file.

## Changed — with the recommended change

1. **Mail can't be in the sign-up import (decision 30).**
   - **Finding:** Reading Gmail headers needs the same restricted scope as full bodies. Public use
     needs an annual third-party security assessment, roughly $500–4,500 a year plus weeks of
     review; without it there is a lifetime cap of 100 users.
   - **Change:** Contacts and calendar at sign-up; mail as a later tier. The friends-and-family
     alpha fits under the 100-user cap.
   - **Decided (Mike, 12-14, "as rec"):** the alpha runs under the 100-user cap; the annual
     assessment is decided when public use is in view. [topic 5]
2. **"Two tracks, Google and Apple" (decision 29) becomes per account, not per phone.**
   - **Finding:** Google is the server route. Apple has no documented server route to contacts or
     calendar.
   - **Change:** For Apple users, contacts and calendar come through an iOS app or an export
     upload. Microsoft is a cheap third route. A technical spike before the plan commits. [5]
3. **"Openness is highest early, so ask the big questions before users curate" (decision 29).**
   - **Finding:** No study shows that. Disclosure grows with trust and reciprocity. People
     withdraw after *seeing* what is stored, not with time.
   - **Change:** Keep big-picture questions in month one as easy-to-decline invitations. Show
     what was noted as a paraphrase, not verbatim. Log disclosure depth over time so Metatron's
     own data settles it. [7]
4. **The journal (decision 1) needs per-item erasure and journalled writes.**
   - **Finding:** A journal of every input is a personal-data store. Rebuilding by re-running a
     model won't reproduce the same rows.
   - **Change:** Journal capture's writes as well as the inputs. Add a redaction or per-entry key
     path, and version the record format from day one. [1]
5. **"Never the same move twice running" (§ 4.2, motivation unit) becomes "repeat what works
   until it fades; never repeat a move that failed or was declined."**
   - **Finding:** The one direct test found no benefit from novelty.
   - **Change:** A hard rotation would stop Mirror repeating a move that is working. [3, 10]
6. **The toolbox's literature weighting becomes a weak prior.**
   - **Finding:** Bias-corrected nudge effects are near zero on average and vary widely. Experts
     can't predict which work. A rule-based "match technique to barrier" arm did no better than
     random in a 13,000-person trial; per-person learning won.
   - **Change:** Code each move in the standard 93-technique vocabulary (BCTTv1). Rank arranged
     moves (defaults, protected time, booking — the strongest lever found) above persuasive
     messages. Drop stage-of-change "readiness" for moment-level receptivity. Add "return after a
     lapse". [3, 10]
7. **Per-user learning of small push effects needs pooling across users.**
   - **Finding:** One person's ledger is too thin for small effects; roughly 40+ people are
     needed to see a small effect.
   - **Change:** A population prior from all users' push outcomes (move, area, timing, result —
     no content), shrunk toward each user.
   - **Decided (Mike, 12-14, "as rec"):** allowed, content-free and aggregate only. It is
     statistics from every user's push outcomes, never any content. Whether it stays aggregate is
     the privacy engineer's first question. [14]
8. **The single-user ritual A/B test (decision 12) is underpowered and confounded.**
   - **Change:** Run it as a feasibility and preference check, or pool it across users.
     Randomise only short, reversible pieces, such as brief timing or wording. [14]
9. **Satisfaction pairs as evidence of avoidance (§ 5) — strong form contradicted.**
   - **Finding:** A single forecast gap is expected from bias.
   - **Change:** Use pairs only in aggregate, ranked within the user, never alone.
   - **Open:** No method in the literature separates avoidance from a real limit. Recommended
     default when evidence is thin: the real-limit reading — push less, ask. [3, 4]
10. **Settled conclusions (§ 5 rule 4): code keeps updating them; only model re-argument stops.**
    - **Finding:** People and models under-revise settled beliefs.
    - **Change:** Also weight down a user's "yes" to a leading question. [13]
11. **The first-win project (decision 30): choose a small, likely version of the past failure, and
    frame the user as its author.**
    - **Finding:** Retention falls off a cliff in days 1–15, so early wins belong in the first two
      weeks too. [6]

## Confirmed

12. **One database per user with lists as views (18)**, provenance on every fact (19), and entity
    resolution as the hard part — with code matching exact keys, a model judging fuzzy pairs, the
    user confirming uncertain ones, and merges reversible. [1]
13. **Few core kinds plus tags, reconciled the SKOS way (20).** One preferred label, alternative
    labels, hidden misspellings, one shared vocabulary. Tags stay the system's bookkeeping, never
    the user's chore. The workflow is pending expert review. [1]
14. **Measures in three tiers (31).** Cadence, pending a psychometrician:
    - wellbeing fortnightly to monthly, WHO-5 if its non-commercial licence can be cleared;
    - mood daily at most, one item, in conversation;
    - baseline built over the first 4–6 weeks, not from day one, because joining and novelty inflate early gains.
    [4]
15. **The preferences cut stores the occasion** — preferences are partly made at the moment of
    asking. Collect ratings plus occasional "A or B". [9]
16. **Two-depth Mirror (4) and the replay test (15).** There is no outside evidence to borrow.
    Stamp heavy output with its journal position so the light call never acts on stale beliefs.
    [11]
17. **Streaming (8) and the user's short wait (5).** Keep "no target", but report time to first
    words, p50 and p95, and flag over about 4 s in voice. Holding lines help perceived wait only.
    [12]
18. **Blind question sets (41), Mirror's words never evidence, monthly blind re-derivation** (track
    agreement; near 100% means not independent). [13]
19. **Reciprocity and the lost-touch question (§ 6).** Mirror gives back honestly — an
    observation, a view — never invented experience. It responds actively to good news. "Who do
    you miss?" leads to an offer to reconnect, after checking the record. [8]

## Still open

20. **Area list (§ 6, 21).** No list is empirically derived. Recommended: flourishing domains
    crossed with life-running activities, 5–7 groups for the dial. Pending expert review. [2]
21. **"The push should fade."** It is unproven; only 8% of programmes had lasting effects. Keep it
    as a measure, not a premise. [10]
22. **Removing logistics as the lever** — Metatron's thesis — is untested anywhere. Build the
    measure in. [6]
23. **Mirror and dependence.** Heavy use and trust predict dependence. Proposed rules: never use
    guilt or fear of missing out to extend a chat; time-in-app is a health signal, not a target.
    Jaynes stays a metaphor; ground Mirror in planner–doer plus self-distancing. [7, 15]

**Expert consults — after Mark 3 is operational (Mike, 12-14):** a "good enough" Mark 3 in use
comes first, to show the experts, who then help tune it. Until then, every "pending expert review"
item is built on the research recommendation and built to change cheaply. The five experts are a
privacy engineer, a wellbeing psychometrician, a behavioural engineer, a biostatistician and a
clinical psychologist. Who, when, how, and the time and cost:
[expert_consults_plan_2026-12-14.md](expert_consults_plan_2026-12-14.md). Each topic file ends with
its questions.
