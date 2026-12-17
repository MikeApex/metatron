# Fable 5.2 review of the three Mark 3 playbook drafts (plan 1.9) — 2026-12-17

Read-only review, spawned fresh with the drafts and their sources, not the author's report.
Recorded here as the reviewer returned it (lightly reformatted); the reconcile follows in the
drafts themselves and in the overnight summary. Line numbers are the drafts' own as reviewed.
"Design" = mark3_metatron_flow_chart_2026-12-13.md; "plan" = mark3_plan_2026-12-14.md;
"register" = mark3_intent_register_2026-12-14.md. Research citations not listed were opened and
say what is claimed. Privacy is clean in all three: "Mike" is the only real name.

## A. Sibling diagnosis

1. **L20–21, L51, L123 — the clinical hand-off goes nowhere and needs the judgement the file
   forbids.** "Signs of … a clinical state leave this playbook for the clinical path" asks the
   model to recognise a clinical state, which L123 bans; L51 lists "low mood items over several
   days" and "grieving" as ordinary real-limit signs, with no boundary. The path does not exist
   when Sibling goes live (Sibling phase 5; `clinical_check` phase 6). Conflicts: D50, D66,
   register M14/R72. The cite "§ 3a rule 9" is wrong (that rule is about interruptions).
   Fix: the boundary is a code-set flag (the screen, later the wellbeing threshold); "flag
   present → write no observation, recommend no push"; state what happens before phase 6.
2. **L46–52 — the "typical signs" column is invented and unmarked.** It operationalises the
   avoidance-versus-real-limit split that topic 3 finding 6 says has no method; the topic 3
   reader note calls sleep, mood and satisfaction as discriminators the design's own hypotheses.
   Conflicts: topic 4 finding 8; R28. Fix: mark this and the § 6 table `[expert]`, head them
   "candidate signs", require two independent rows (at least one not sleep), and allow an
   avoidance reading only with the user's own statement that they expected to be worse off.
3. **L85 with L50, L108 — a "should" reading is a goal-type view filed as method or state.**
   Design § 5 rule 1 has Mirror apply a method observation without argument, so the user's yes/no
   and the M4 stage gate are skipped. L108 "ask whether it is still wanted" is a model-triggered
   re-ask; interview L99 says re-asking is code-triggered only. Fix: a Motivation or "should"
   reading produces a goal-type candidate routed through the goal-view path; remove the ask.
4. **L57, L109, L101–102 — real limit is "push less", but the unit's gate stops the push**
   (design § 12, motivation, Gates). "Arranged moves rank above messages … whatever the reading"
   is an addition to topic 10 and would book a session for a user read as ill. Fix: a scored
   real limit means no push; thin evidence means push less and ask; arranged-first excludes the
   real-limit reading.
5. **L104–110 — the framing table prescribes moves** (if–then plan, "book it", "don't persuade",
   smallest start, return-after-lapse) — the barrier-to-technique matcher L42–44 rejects, and it
   duplicates the toolbox. Conflicts: topic 3 "What it means" 1.1. Fix: stance and wording only,
   or label each a weak prior the unit's ranking overrides.
6. **L64–65 — "the user's own stated reason is the strongest single row" has no source.**
   Conflicts: R19; topic 3 finding 5. Fix: "a row to test against the counts; never sufficient
   alone".
7. **L25–38, L91 — the model is asked to count** (activity in the window, opportunity counts,
   base rates). L37–38 puts the base-rate check in `score`, after `theorise`. Conflicts: D3,
   design § 5 rule 3. Fix: these arrive as fields in Signals; the model cites row ids.
8. **L7, §§ 6–7 — readers are mixed** (`evidence` is a code step; §§ 6, 7.1 address Mirror
   heavy; real limit is a push-time read). Fix: split by reader — `theorise`, the push-time gate,
   Mirror heavy's section (design § 12 rule 7).
9. **L118–120, L124 — two over-broad nevers.** "Never the diagnosis" can forbid the plain
   observation, which E3 and R24 allow → no label, framework or source; the plain claim may be
   said. "Mirror's own earlier pushes" can exclude push-ledger outcomes → "Mirror's wording or
   account".
10. **Minor citations:** L31 (§ 5 rule 5 is about fading — say it is an extension); L113 (topic 7
    item 3 is about extending a conversation); L37 "bank holiday" is country-specific.
11. **Open questions:** Q3's reason is wrong (no push ledger at 5.1's start) — approve content at
    5.1 on the research, re-review after ~3 months of ledger with the expert consult. Q4 and Q5
    are not open (plan § 10 5.2 already carries the thin-evidence default under Mike's 12-14
    ruling) — drop. Q1 is sound (the planner's glob is non-recursive and skips files with no
    `applies_to`); plan § 14 still names `config/playbooks/social_protocols.md`. Q2 sound.

## B. Social protocols

1. **L53, L59 — three-week lead times cannot be met:** the sweep sees others' events only 2–14
   days out (plan § 14, Code). Fix: widen the window (a plan change) or cap lead times at it.
2. **L48–49, L62–64 — the must-start formula is mis-cited** (design § 3a rule 3 is
   `due − time needed × (1 + buffer)`); favour, life-event and bereavement rows pair a fade with
   a lead time. Fix: the playbook supplies lead time only, code computes; fades carry none.
3. **L30–31 vs the table — five occasions have no trigger** (rule 1.7 limits the unit to events
   the sweep finds; favours, gifts by post, life events, bereavements and hosting are not found).
   The favour row is outside the 12-14 review's scope. Fix: name the trigger (capture tagging a
   user statement) or cut the rows.
4. **L64, L67–69 — bereavement and illness:** no carve-out when the user is the one bereaved or
   ill; the "not in conversation" mark (M13) not honoured; raised with a buying lead time. Fix:
   never raise where the loss or illness is the user's own or their household's; honour the
   mark; raise once, no lead time.
5. **L94–99 — lapsed ties are outside this unit and change the source** (topic 8 item 4 and plan
   § 11.2 tie the offer to a person the user named; People owns neglect clocks; estrangement is
   often not on record). Fix: delete, or limit to contacts the user has named.
6. **L33–43, L19 — closeness bands cannot be applied** (invented; the record holds
   `relationship_type` and `relationship_quality`). Fix: a band column per row; mapping by code
   or asked.
7. **L17–19, L111–113 — norm questions have no source and no budget** (plan § 14: festivities
   once; § 3a already drops a category one grade when the user keeps letting it pass). Fix:
   defaults apply silently, "not needed" learned from the reply, § 3a's grade drop replaces the
   third-skip question.
8. **L107 — "never explain why it is raised"** conflicts with E3. Fix: don't volunteer; if asked,
   give the plain reason.
9. **L91–92 — the recipient check is misdescribed** (`tools/recipient_context.py` is context, not
   a block). Fix: cite People's A-to-B leak check (M11, plan § 14 People, Gates).
10. **L20–21, L87 — send-after-tap exists for email only.** Elsewhere the draft is handed to the
    user to send.
11. **L55 — an invitation with no reply-by date** is a cliff at the event (§ 3a rule 2), not a
    one-week fade.
12. **Open questions:** Q4 already ruled (`archive/backlog_closed_2026-12.md` L11–15, 12-14) —
    drop. Q3 understates the scope growth. Q5: the offer comes from Mirror (design § 12 rule 8).
    Q1, Q2 sound; "christening" is culture-specific.

## C. Interview method

1. **L124–125 — the crisis hand-off does not cover the playbook's own trigger.** "The runtime's
   crisis handling takes over" is untrue for "seeing no point in going on": D66 and the 2.4a map
   (G1) leave indirect disclosures with no crisis line from cut-over to phase 6. Today's
   Interviewer handles that phrase itself (`config/agents/goals_interviewer.md` L25): stop, don't
   steer back, ask whether they are safe, don't diagnose, pause. Fix: keep those behaviours here
   and say the talk does not resume in that conversation. **Put to Mike** whether this path keeps
   its own line until phase 6 — D66 accepted the general gap, not this regression by name.
2. **L81–92 — consent and exit are missing:** offered once, started only on a yes, stoppable any
   time, never argued out of stopping, lapsing when quiet (`tools/goal_talk.py`; agent file L56,
   L296); redirects honoured (L64–68); a declined question stays declined (design § 6 note 5).
3. **L39–40, L55, L65–66, L86–87 vs L117–118 — the method's key questions are the kind the file
   says to discount** (either/or and yes/no tagged leading by capture). Fix: define two-sided
   either/or as not leading, or say these replies are weak evidence.
4. **L37, L49, L69–70 — "hand", "note" and "save" instruct a save Mirror cannot make** (capture is
   the only saver, D2; "never say it is saved until it is", agent file L150, L292; R75). Fix:
   purpose and guiding star are offered as a card and saved on tap.
5. **L99–102 — re-asking collides with the diagnosis playbook.** Fix: re-ask only after
   diagnosis § 2's rule-outs pass; one raise carries both; neutral wording.
6. **L94–95 vs L57–59 — "obligation" has two meanings.** Fix: the skip applies only where the
   record marks the goal an obligation (goal network plan § 4.2).
7. **L74–81 — size must come from code** ("code-chosen, not a model's mood"). Add "never size it
   yourself".
8. **L119 — "never show the record verbatim" over-generalises.** Fix: no wholesale quoting of
   stored material; goals and purpose stay in the user's words.
9. **L36–38 — health limits** belong to Medication's questions (plan § 14); "early, directly"
   conflicts with L106–108; no look-up-before-asking (R48). Fix: ask only when the health cut has
   no answer and a goal depends on it, as a declinable invitation.
10. **L22–24 — the question limit and the weaving rule** (the curiosity budget is phase 6; this is
    live from phase 3; weaving can break R14 and one register per turn). Fix: one or two per
    conversation; values questions only in a thread already in that register.
11. **L9 — "read by Mirror light"**: the light call gets cards; a few-line card is needed.
12. **L121–123 — banned-words list lacks "verdict", the size letters and "parked".**
13. **Open questions:** Q5 misattributes — Mike's 11-24 ruling was "Focused to start. If more is
    needed then a continuation can be offered"; 8–15 turns is the build's figure. Q4's dropped
    list is incomplete (one register per turn, redirects, the domain sweep, the "I can do both"
    reframe, the save-claim rules), and its reason cites Mirror's unwritten file. Q1: "one home
    per rule" is not a design § 12 rule; curiosity finds the file through the register. Q2 sound
    if the write is an approved intent run by Goals' code. Q3 sound.

## D. Across the three

1. **Landing form:** citations, D-numbers, backlog ids, dates, the DRAFT line, open questions and
   sources sit in body text; the loader strips only HTML comments, so a runtime model would read
   them. Fix: provenance into comments or a sources file before landing.
2. **"On board" is the gate in all three and is defined nowhere.** It needs a code-set stage flag.
3. **The files cite each other as "draft"** — references will dangle after landing.

## Reconcile (2026-12-17)

Each finding was checked against its source before acting. "Applied" means the reviewer's fix or
the same fix in other words. Edits are in the three drafts; nothing else changed.

**A. Sibling diagnosis**
- **A1** applied differently: the boundary is a code-set clinical flag (`screen` from cut-over;
  wellbeing threshold and `clinical_check` from phase 6); flag present → no observation, no push;
  before phase 6 says only explicit disclosures set a flag, so thin evidence reads as a real
  limit. The wrong "§ 3a rule 9" cite removed (that rule is about interruptions — verified).
- **A2** applied: signs column headed "candidate signs" and marked [expert]; two independent rows,
  at least one not sleep; avoidance requires the user's own "expected to be worse off" statement.
- **A3** applied: a Motivation or "should" reading is written as a goal-type candidate through the
  goal-view path; the model-triggered "ask whether it is still wanted" removed.
- **A4** applied: scored real limit → no push (§ 12 motivation Gates, verified); thin evidence →
  push less and ask; arranged-first excludes the real-limit reading.
- **A5** applied: the framing table is stance and wording only; the ranking overrides it.
- **A6** applied: the stated reason is a row to test against the counts, never sufficient alone.
- **A7** applied: rule-outs arrive as Signals fields with row ids; the base-rate check stays in
  `score`. Note: the draft's placement in `score` already matched R25 and plan 5.1; the defect was
  asking `theorise` to do it first, which the fix removes.
- **A8** applied differently: readers named per section in the header comment and § 6 retitled for
  Mirror heavy, rather than splitting the file.
- **A9** applied: the plain observation may be said (E3 "new or requested", verified; R24); the
  "never" covers Mirror's wording or account, and push-ledger outcomes count.
- **A10** applied: § 5 rule 5 marked as extended; topic 7's rule marked as extended to pushes;
  "bank holiday" removed.
- **A11** applied: Q3 reason corrected (no push ledger at 5.1's start; re-review after ~3 months of
  ledger with the expert); Q4 and Q5 dropped as ruled (plan 5.2). "On board" added as Q4.

**B. Social protocols**
- **B1** Mike's (open question 4), with event lead times capped at 14 days in the draft.
  **Reviewer partly wrong:** the birthday row's lead times come from contact dates, which plan § 14
  lists separately from the 2–14-day event window; only calendar-event rows (the wedding) needed the
  cap, so the birthday row is unchanged.
- **B2** applied: the file supplies lead time only, code computes must-start by § 3a rule 3
  (verified); fades (favour, life event, bereavement) carry none.
- **B3** applied: an occasion enters by the sweep or by capture tagging a user statement; such
  rows are marked *(said)*. Minor correction: the user's own hosted event is a passed event the
  sweep does find; only who brought a gift is user-said. Scope growth is open question 3.
- **B4** applied: never for the user's own or household's loss or illness; the M13 mark honoured;
  raised once, no lead time.
- **B5** applied: limited to a person the user has named as missed (plan § 11 item 2); never from a
  neglect clock.
- **B6** applied differently: no per-row band column; code maps `relationship_type` and
  `relationship_quality` (verified fields in `tools/crm.py`) to a band, asked when unplaceable.
- **B7** applied: defaults silent; the only norm question is the plan's festivities-once; § 3a's
  grade drop replaces the third-skip question.
- **B8** applied: don't volunteer; if asked, the plain reason (E3).
- **B9** applied: People's A-to-B leak check cited; `tools/recipient_context.py` verified as
  context only ("Nothing here blocks or edits a send"). The 12-14 review's own wording overstated it.
- **B10** applied: email after a tap; other channels handed to the user to send.
- **B11** applied: no reply-by → a cliff at the event.
- **B12** applied: the fold question dropped as ruled (`archive/backlog_closed_2026-12.md`, 12-14,
  verified); Q3 rewritten to state the scope growth; Q5 says Mirror makes the offer; "christening"
  removed.

**C. Interview method**
- **C1** Mike's (open question 6). The draft keeps today's behaviours (stop, don't steer back,
  ask whether safe, don't diagnose, pause, no resuming in that conversation), verified against
  `config/agents/goals_interviewer.md` § Safety and the 2.4a map's G1. Crisis numbers are left out
  (today's file carries one country's inline); the question says so.
- **C2** applied: offered once, started on a yes, stoppable, never argued out of stopping, lapses
  when quiet, redirects honoured, a declined question stays declined (all verified).
- **C3** applied (first option): an evenly two-sided either/or is defined as not leading; a "yes"
  to a paraphrase is weak. Note: no source says capture tags either/or questions as leading; topic
  13 concerns questions that propose the answer, so the reviewer's premise is an inference.
- **C4** applied: capture keeps the user's words; purpose and guiding star are offered on a card
  and saved on tap (D2, verified; R75).
- **C5** applied: re-ask only after the diagnosis rule-outs pass; one raise carries both; neutral
  wording.
- **C6** applied: "obligation" kept only for external obligations marked on the goal's record;
  the felt sense renamed "a should" / "a sense of duty". Note: goal network plan § 4.2 states the
  skip but names no field that marks an obligation; the schema sitting (plan 1.1) needs to carry it.
- **C7** applied: "never size a goal yourself".
- **C8** applied: no wholesale quoting; goals, purpose and guiding star stay in the user's words.
- **C9** applied: health questions are Medication's; look first; ask only when the cut has no
  answer and a goal depends on it, declinably.
- **C10** applied: one or two per conversation; values only in a thread already in that register.
- **C11** applied: a five-line card for Mirror light added.
- **C12** applied: "verdict", "vetted", "parked" and size letters added to the banned list.
- **C13** applied: Q5 reattributed (Mike's 11-24 words; 8–15 turns is the build's figure in
  `tools/goal_talk.py`, verified); Q4's list completed, with the dropped domain sweep explained and
  the compass's missing home stated; Q1's cite corrected to § 12 rules 1 and 3; Q2 framed as an
  approved intent run by Goals' code.

**D. Across the three**
- **D1** applied: a landing note under each DRAFT line; no restructure now.
- **D2** applied as an open question with a code-set stage flag recommended, in the diagnosis
  (Q4) and interview (Q7) files. **Reviewer partly wrong:** "on board" is used in those two files
  only, not in social protocols, so no question was added there.
- **D3** applied: each header comment notes "draft" cross-references are renamed at landing.
