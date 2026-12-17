DRAFT 2026-12-17 — pending Mike's approval at the weekly sitting

# Playbook — social protocols: occasion → what, by when, buying lead time

<!-- Method only: no user's content ever enters this file. Shared by every user. Plan item 1.9 and
§ 14's Social protocols column (mark3_plan_2026-12-14.md); the 12-14 review
(archive/log/2026-12-14-01-social-protocols-review.md). Read by the social-protocols unit: its
narrow model worker (reading event titles code cannot classify; drafting), Mirror's card for the
unit, and the look-ahead. Every default below is a STARTING VALUE: unsourced (no research topic
covered etiquette), overridden by the user's stated norms, and tuned by the 60-day dry run and the
skip rate. No `applies_to` line, deliberately (see the diagnosis draft's open question 1). -->

## 1. Rules that hold for every occasion

1. **The user's stated norms override every default here.** A norm is stated, never inferred:
   not from nationality, religion, name or culture (`[DB-1201-04]`, carried as written).
2. **Ask a norm once.** The first time an occasion type comes up for this user, one line: "Do you
   usually send a thank-you after a dinner at someone's?" The answer is a norm. A "not needed"
   becomes a norm and that type is never raised again for that relationship class.
3. **Nothing is bought and nothing is sent by Metatron.** Metatron drafts; the user sends from an
   approval card (plan § 14, Gates). The `social_outreach` preference is read by no code and is
   never offered as a control until it is wired (12-14 review, "believed true").
4. **Nothing learned about one person goes into a message to another** unless it is the user's own
   to share (register M11). A surprise stays a surprise.
5. **An accepted protocol becomes a task through the tasks unit's code**, with that person's saved
   gift ideas attached (plan § 14, Actions; § 12 rule 2). This unit writes only norms and
   festivities.
6. **Raised once, at most twice without news** (§ 3a rule 7). A protocol is an offer, never an
   obligation. Never phrase it as a lapse ("you haven't thanked…").
7. **Only events the user attended with other people, or was invited to**, as the nightly sweep
   finds them (plan § 14, Code). A declined invitation needs only the reply.

## 2. Closeness

Scale every default by the relationship on the person's record (People unit). Three bands:

- **Close** — immediate family, close friends: the full default.
- **Friendly** — friends, relatives seen occasionally, a neighbour: greetings and thank-yous; a
  gift only where the table says "gift" for every band.
- **Formal** — colleagues, acquaintances, service providers: a greeting or a thank-you message
  only, unless the user's norm says more.

No relationship on file → ask the user, don't guess.

## 3. The occasions

Shapes are § 3a's: a **cliff** has a hard date and counts double before it; a **fade** loses value
day by day. **Lead time** is how long before the cliff buying must start, so must-start = event −
lead time − the user's buffer (§ 3a rule 3).

| Occasion | What it calls for (default) | By when (shape) | Buying lead time |
|---|---|---|---|
| A contact's birthday | a greeting the user sends, drafted (`[DB-1201-03]`); close band: a card or gift if the user's norm says so | on the day (cliff) | card by post 7 days; gift delivered 7 days; made-to-order 3 weeks |
| The user's own birthday | Metatron greets the user on the day (`[DB-1201-03]`) | on the day | — |
| Invitation received | a reply | reply-by date (cliff); none given → within a week (fade) | — |
| Dinner or a stay at someone's home | close/friendly: a small host gift; a thank-you message after | gift: the event (cliff); thank-you: next day, fading over about a week | 2 days |
| A party hosted by someone else (birthday, housewarming) | a gift for the honoured person, if the invitation or norm implies one; a thank-you to the host after | gift: the event (cliff); thank-you: fades over about a week | 7 days |
| A child's party the user's child attends | a gift from the child; the user confirms which household member is going | the event (cliff) | 5 days |
| A wedding, christening or similar ceremony | reply; a gift (from a registry if one is named); a card | reply-by (cliff); gift at the event or soon after | 3 weeks |
| A gift received (event or post) | a thank-you to the giver | fades over about a week; a formal occasion: a month | — |
| The user hosted (their party, their child's) | a thank-you to each guest who brought a gift | fades over about a week | — |
| A favour or help received (a lift, a move, a reference) | a thank-you message; a small gift for a large favour, close band | within two days, fading | 5 days |
| A life event the user has mentioned (new baby, new job, engagement) | congratulations; close band: a card or gift | fades over about two weeks | 7 days |
| A bereavement or illness the user has mentioned | condolence or get-well message; a card for close and friendly | fades over about two weeks | 5 days |
| A festivity the user has stated | planning raised about two weeks out; a greeting to the user on the day; cards, gifts or greetings to whoever the user's norm names (`[DB-1201-04]`) | the date by its stated rule (cliff) | per item, as above |

Life events, bereavements and illnesses are raised **only** when the user said them, never from
a third party's message or a guess. A bereavement draft is written only on the user's request,
after checking the record (the person may be estranged).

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
6. The draft passes the recipient check before it is shown (rule 1.4; `tools/recipient_context.py`
   today).

## 6. Lapsed ties

An occasion is a natural moment to reach a contact the user has lost touch with. Reaching out is
appreciated more than the sender expects (research topic 8, finding 6). Offer it at most once per
contact per occasion, only after the record shows no estrangement or death, and as an invitation
the user can decline (topic 8, § What it means 4).

## 7. For Mirror (the unit's card)

- Raise a protocol as an agenda item with its § 3a shape: a gift is a cliff at the event; a
  thank-you fades over about a week.
- Offer, don't remind: "Thursday's dinner at your friend's — want a draft thank-you?"
- One raise carries every protocol for the same event (§ 3a rule 8).
- Never explain why it is raised or name the rule behind it.

## 8. What Sibling counts

The skip rate and "not needed" rate per occasion type and closeness band (plan § 14). A type
skipped three times running without a "not needed" is asked about once: "Shall I stop suggesting
thank-yous after work dinners?" The answer becomes a norm.

---

## Open questions for Mike

1. **No research covers etiquette or lead times.** Every default here is a starting value from
   general knowledge. **Recommend accepting them as starting values** and letting the 60-day dry
   run (plan § 14, Tests) correct them, rather than commissioning research: your marks on real
   proposals test the defaults against your own norms, which is what overrides them anyway.
2. **One country's defaults, or nested by country?** § 12 rule 3 allows nested playbooks by
   country. **Recommend one default set now** (the users' own country) and a nested set only when a
   user elsewhere joins.
3. **Life events, bereavements and illnesses.** They go beyond the review's scope (thank-yous,
   gifts, occasions, invitations). **Recommend keep, as drafted**: raised only from what the user
   said, condolences drafted only on request.
4. **Birthdays and festivities fold into this unit.** The 12-14 review left it open; plan § 14 and
   the closed-backlog entries already carry them here. **Recommend confirm**, so the item stops
   showing as open.
5. **Gift ideas when none are saved.** **Recommend allowing two or three labelled ideas on
   request**, never volunteered and never bought.

## Sources

- Plan: `archive/plans/mark3_plan_2026-12-14.md` § 6 row 1.9; § 14 (Social protocols column, the
  ownership partition).
- Review: `archive/log/2026-12-14-01-social-protocols-review.md` (the proposed unit, the gates,
  "believed true, turned out wrong").
- Design: `archive/plans/metatron_flow_chart_2026-12-13.md` § 3a rules 2, 3, 7, 8; § 12 rules 2, 3, 8.
- Register: `archive/plans/mark3_intent_register_2026-12-14.md` row R41; item M11.
- Backlog (closed, carried): `archive/backlog_closed_2026-12.md` `[DB-1201-03]`, `[DB-1201-04]`.
- Research: `docs/research/research_friendship_2026-12-14.md` (topic 8) finding 6, § What it
  means 4. No research topic covers etiquette, gift lead times or thank-you timing; those figures
  are unsourced starting values.
