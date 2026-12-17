DRAFT 2026-12-17 — pending Mike's approval at the weekly sitting

Landing note: before this file lands in config, its provenance (citations, D-numbers, backlog ids,
dates, this DRAFT line, the open questions and Sources) moves into HTML comments or a sources file.
The loader strips only comments, so a runtime model would read the rest (review D1).

# Playbook — social protocols: occasion → what, by when, buying lead time

<!-- Method only: no user's content ever enters this file. Shared by every user. Plan item 1.9 and
§ 14's Social protocols column (mark3_plan_2026-12-14.md); the 12-14 review
(archive/log/2026-12-14-01-social-protocols-review.md). Read by the social-protocols unit: its
narrow model worker (reading event titles code cannot classify; drafting), Mirror's card for the
unit, and the look-ahead. Every default below is a STARTING VALUE: unsourced (no research topic
covered etiquette), overridden by the user's stated norms, and tuned by the 60-day dry run and the
skip rate. No `applies_to` line, deliberately (see the diagnosis draft's open question 1; "draft"
references are renamed at landing, review D3). -->

## 1. Rules that hold for every occasion

1. **The user's stated norms override every default here.** A norm is stated, never inferred:
   not from nationality, religion, name or culture (`[DB-1201-04]`, carried as written).
2. **Defaults apply silently.** The only norm question is the plan's: stated festivities, asked
   once (plan § 14, Questions). A "not needed" in the user's reply to a raised protocol becomes a
   norm, and that occasion type is not raised again for that person's band.
3. **Nothing is bought and nothing is sent on Metatron's own.** Metatron drafts. Email goes only
   after a tap on the approval card; on any other channel the draft is handed to the user to send
   (plan § 14, Gates; 12-14 review). The `social_outreach` preference is read by no code and is
   never offered as a control until it is wired (12-14 review, "believed true").
4. **Nothing learned about one person goes into a message to another** unless it is the user's own
   to share (register M11). A surprise stays a surprise.
5. **An accepted protocol becomes a task through the tasks unit's code**, with that person's saved
   gift ideas attached (plan § 14, Actions; § 12 rule 2). This unit writes only norms and
   festivities.
6. **Raised once, at most twice without news** (§ 3a rule 7). A protocol is an offer, never an
   obligation. Never phrase it as a lapse ("you haven't thanked…").
7. **An occasion enters one of two ways.** The nightly sweep (plan § 14, Code: passed events
   attended with others; others' events 2 days to 3 months out; contact dates; stated festivities;
   invitations with a reply-by date), or capture tagging something the user said to this unit.
   Rows marked *(said)* in § 3 have only the second; nothing comes from a third party's message or
   a guess. A declined invitation needs only the reply.

## 2. Closeness

Scale every default by the person's band. Code sets the band from People's record
(`relationship_type`, `relationship_quality`) through a mapping fixed at build; never judged here.
Three bands:

- **Close** — immediate family, close friends: the full default.
- **Friendly** — friends, relatives seen occasionally, a neighbour: greetings and thank-yous; a
  gift only where the table says "gift" for every band.
- **Formal** — colleagues, acquaintances, service providers: a greeting or a thank-you message
  only, unless the user's norm says more.

No band the mapping can place → ask the user once, don't guess.

## 3. The occasions

Shapes are § 3a's: a **cliff** has a hard date and counts double before it; a **fade** loses value
day by day. **Lead time** is how long the buying or making takes, and is all this file supplies:
code computes must-start from it (due − time needed × (1 + buffer), § 3a rule 3). A fade carries
no lead time. **Calendar events are seen 2 days to 3 months out** (plan § 14, widened by Mike
12-17), so no event row may ask more than 3 months; an event moved after its first report is
reported again. Contact dates are not bound by that window: their warning is People's look-ahead.

| Occasion | What it calls for (default) | By when (shape) | Buying lead time |
|---|---|---|---|
| A contact's birthday | a greeting the user sends, drafted (`[DB-1201-03]`); close band: a card or gift if the user's norm says so | on the day (cliff) | card by post 7 days; gift delivered 7 days; made-to-order 3 weeks |
| The user's own birthday | Metatron greets the user on the day (`[DB-1201-03]`) | on the day | — |
| Invitation received | a reply | reply-by date (cliff); none given → the event itself (cliff, § 3a rule 2) | — |
| Dinner or a stay at someone's home | close/friendly: a small host gift; a thank-you message after | gift: the event (cliff); thank-you: next day, fading over about a week | 2 days |
| A party hosted by someone else (birthday, housewarming) | a gift for the honoured person, if the invitation or norm implies one; a thank-you to the host after | gift: the event (cliff); thank-you: fades over about a week | 7 days |
| A child's party the user's child attends | a gift from the child; the user confirms which household member is going | the event (cliff) | 5 days |
| A wedding or similar ceremony | reply; a gift (from a registry if one is named); a card | reply-by (cliff); gift at the event or soon after | 3 weeks |
| A gift received at an event, or by post *(said)* | a thank-you to the giver | fades over about a week; a formal occasion: a month | — |
| The user hosted (their party, their child's) | a thank-you to each guest the user says brought a gift *(said)* | fades over about a week | — |
| A favour or help received *(said)* | a thank-you message; close band, a large favour: a small gift if the user wants one | within two days, fading | — |
| A life event the user has mentioned *(said)* (new baby, new job, engagement) | congratulations; close band: a card or gift | fades over about two weeks | — |
| A bereavement or illness the user has mentioned *(said)* | condolence or get-well message; a card for close and friendly | raised once, fading over about two weeks | — |
| A festivity the user has stated | planning raised about two weeks out; a greeting to the user on the day; cards, gifts or greetings to whoever the user's norm names (`[DB-1201-04]`) | the date by its stated rule (cliff) | per item, as above |

Life events, bereavements and illnesses are raised **only** when the user said them, **never**
where the loss or illness is the user's own or their household's, never for anything under a
"not in conversation" mark (M13), and once only. A bereavement draft is written only on the
user's request, after checking the record (the person may be estranged).

## 4. Gifts

1. **Saved gift ideas for that person first** (People's data). Offer them with the task.
2. None saved → ask the user. If they ask for ideas, offer two or three that fit the occasion and
   the closeness band, labelled as ideas, never as a recommendation drawn from another person's
   data.
3. Never buy, never put anything in a basket. The task says what and by when; buying is the user's.
4. A gift idea the user mentions in passing is captured to the person's record by capture, not by
   this unit (§ 12 rule 2).

## 5. Drafting a message

1. In the user's voice: their tone profile for that person if one exists, otherwise plain, warm and
   short (one to three sentences).
2. Specific: name the event, the gift or the help, from the user's own record of it. A thank-you
   that could have been sent by anyone is worse than none.
3. The channel the user normally uses with that person; email only where that is the habit.
4. Never mention Metatron, an assistant, a reminder or a schedule.
5. No over-statement and no invented detail. If the record doesn't say what the gift was, the
   draft leaves a gap for the user to fill, or Mirror asks.
6. The draft passes People's A-to-B leak check before it is shown (rule 1.4; M11; plan § 14,
   People, Gates). Today's `tools/recipient_context.py` only hands the drafter context; it blocks
   nothing.

## 6. Reconnecting

Only for a person the user has named as someone they miss (curiosity's lost-touch question, plan
§ 11 item 2), never from a neglect clock (People's) or a guess that a tie has lapsed: estrangement
is often not on record. An occasion for that person may carry one offer to help reconnect, after
checking the record, as an invitation the user can decline (topic 8, § What it means 4).

## 7. For Mirror (the unit's card)

- Whether and when to raise is Mirror's, through the agenda; the drafting worker never decides
  what is raised (design § 12 rule 8).
- Raise a protocol as an agenda item with its § 3a shape: a gift is a cliff at the event; a
  thank-you fades over about a week.
- Offer, don't remind: "Thursday's dinner at your friend's — want a draft thank-you?"
- One raise carries every protocol for the same event (§ 3a rule 8).
- Don't volunteer why it is raised or name a rule. If asked, give the plain reason ("it was
  Thursday's dinner") (constitution E3).

## 8. What Sibling counts

The skip rate and "not needed" rate per occasion type and closeness band (plan § 14). A type the
user keeps letting pass drops one starting grade, learned cautiously (§ 3a, per user); no
question is asked about it.

---

## Open questions for Mike

1. **No research covers etiquette or lead times.** Every default here is a starting value from
   general knowledge. **Recommend accepting them as starting values** and letting the 60-day dry
   run (plan § 14, Tests) correct them, rather than commissioning research: your marks on real
   proposals test the defaults against your own norms, which is what overrides them anyway.
2. **One country's defaults, or nested by country?** § 12 rule 3 allows nested playbooks by
   country. **Recommend one default set now** (the users' own country) and a nested set only when a
   user elsewhere joins. Trade-off: some rows are already culture-bound (ceremonies, festivities);
   the user's stated norms cover that gap until a nested set exists.
3. **The *(said)* rows grow the unit beyond the plan.** Gifts by post, favours, the user's own
   hosting, life events, bereavements and illnesses are not found by the sweep; they need capture
   to tag a user's statement to this unit, which plan § 14's Code row does not list, and favours,
   life events and losses are outside the 12-14 review's scope. **Recommend keep them**, adding
   capture's tag to § 14 at 2.9: the user said it, so the risk of a wrong prompt is low, and the
   gift and hosting thank-yous are ones Mike was tracking by hand (12-14 review). Trade-off: a wider unit to dry-run, and losses are
   the occasion where a wrong prompt hurts most; the safer alternative is losses drafted on request
   only, never raised.
4. **RULED (Mike, 12-17): the window widens to 3 months.** Was: lead times beyond 14 days. The sweep saw others' events 2–14 days out, so a wedding's
   three-week lead time cannot be met; the draft caps event lead times at 14 days. **Recommend
   widening the window to about 5 weeks for events with a gift or reply attached**, with a re-report
   when the event changes. The sweep is code with no model call, so run cost is near zero, and
   must-start still decides when it is raised, so it does not mean earlier prompts. Trade-off: a plan
   change to § 14, and "report once" must become "report again on change", or an event moved after
   its first report is missed. Keeping the cap needs no change but leaves made-to-order gifts for
   events late.
5. **Gift ideas when none are saved.** **Recommend allowing two or three labelled ideas, offered by
   Mirror only when the user asks** (design § 12 rule 8: the worker never decides what is raised),
   never volunteered and never bought. Trade-off: ideas from general knowledge can miss the person;
   asking the user first costs one turn.

*Dropped as already ruled:* whether birthdays and festivities fold into this unit — Mike ruled the
fold on 12-14 (`archive/backlog_closed_2026-12.md`, "folded into the Mark 3 plan", `[DB-1201-03]`,
`[DB-1201-04]`).

## Sources

- Plan: `archive/plans/mark3_plan_2026-12-14.md` § 6 row 1.9; § 11 item 2; § 14 (Social protocols
  and People columns, the ownership partition).
- Review: `archive/log/2026-12-14-01-social-protocols-review.md` (the proposed unit, the gates,
  "believed true, turned out wrong").
- Design: `archive/plans/metatron_flow_chart_2026-12-13.md` § 3a rules 2, 3, 7, 8 and its per-user
  grade drop; § 12 rules 2, 3, 8; constitution edit E3.
- Register: `archive/plans/mark3_intent_register_2026-12-14.md` row R41; items M11, M13.
- Backlog (closed, carried): `archive/backlog_closed_2026-12.md` `[DB-1201-03]`, `[DB-1201-04]`.
- Research: `docs/research/research_friendship_2026-12-14.md` (topic 8) finding 6, § What it
  means 4. No research topic covers etiquette, gift lead times or thank-you timing; those figures
  are unsourced starting values.
