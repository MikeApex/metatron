### 2026-12-14 (Mark 3 intent review — 89 of Mark 1's intents checked against the Mark 3 design; 15 changed or missing items ruled by Mike, all carried into the plan)

**Incoming state:** Mark 3 designed (log § 12-14 second). Decision 27 requires an intent review
before the plan, so that Mark 1's core intent isn't thrown out by the redesign. This session ran
`archive/handoffs/2026-12-14-mark3-intent-review-prompt.md` (Opus 5.5 leading, Sonnet 5.5
extractors). The literature research ran in another window at the same time. No code, config or
agent-file changes; nothing deployed.

**What was built:** `archive/plans/mark3_intent_register_2026-12-14.md`. It has 89 intents, each
with Mike's quote, date and source, labelled intent or pragmatic ruling, and pointing to where
Mark 3 carries it. It also holds the 15 items put to Mike (§ 2) and his rulings on them (§ 4).

**How:**
1. Code pulled Mike's own turns from the 456 pre-12-11 transcripts: 3,525 turns, with pasted
   prompts and skill bodies dropped and repeats de-duplicated. That came to ≈1.25 MB.
2. Nine Sonnet extractors worked in parallel: six on date slices of those turns, two on plans'
   rulings sections, one on the project log (searched for quotes only). They returned ≈370 rows.
3. Opus reconciled the rows against the chart file (§§ 2–12, decisions 1–46), the 12-11 record and
   the approved constitution edits.
4. Rejected: reading the transcripts whole (737 MB, mostly tool output), and a single extractor
   (≈310k tokens of turns).
5. Cost ≈ $6–8, estimated from subagent tokens, not metered.

**Result:** 64 kept, 8 changed on purpose (let go), 16 missing, and 1 changed apparently by
accident (R43, below).

**Mike's rulings (§ 4):** "as rec" on items 1–4, 10, 11, 13 and 14:
1. Mirror's voice section is written from Mike's voice rulings, as guidance rather than rules.
2. A core kind holds the user's standing instructions.
3. *Goal* and *value* question-set kinds, with the goals-interview method as curiosity's playbook.
4. Goal-type views are gated by the stage of the relationship.
5. A question set for the user's wishes if incapacitated.
6. Contact-to-contact discretion is gated on anything drafted.
7. A "not in conversation" mark the user can put on any record.
8. A destination for clinical flags.

Changed from the recommendation:
1. **Item 5:** a second gate for too much on the plate, which works with the user to focus.
2. **Item 6:** "easier" — users may hand things off wholesale from the first conversation.
3. **Item 7:** after elaboration — "the cadence needs to always engage and not put off the user".
4. **Item 8:** plus other environmental information as needed.
5. **Item 12, generalised:** "groups" of any kind — family, friends, roommates, coworkers ("Family
   is just the first"). The plan states a group layer over per-user databases; phase 1 builds only
   IDs unique across users.
6. **Item 15, carried rather than parked:** "proceed currently with just the two users. Privacy
   isn't yet an issue."

**Believed true, turned out wrong:**
1. **§ 3a (agreed 12-13) contradicted Mike's 11-22 ruling.** That ruling: "No absolutes … a family
   medical emergency would interrupt sleep". Rule 6 held severe items through quiet hours with
   "wake me for severe" **off by default**, and rule 9's clinical exception covered only the user's
   own state. Ruled: a severe item from someone close breaks through by default.
2. **Retiring the goals interview (D9) would also have retired Mike's method for finding values.**
   § 6's question sets are "written blind" and had no *goal* kind. "Blind" now means blind to user
   data, not to method.

**Outside the review:** two extractors found an API key and an OAuth secret pasted verbatim in
Mike's turns in archived transcripts (in git). They were reported to Mike in the session; nothing
was changed. Rotation, and scrubbing them from history as part of the pre-share clean-up, are his
call.

**Next:** the plan (`archive/handoffs/2026-12-14-mark3-plan-prompt.md`, Opus 5.5), which reads the
register with § 4, then Fable 5.2's cold check.

