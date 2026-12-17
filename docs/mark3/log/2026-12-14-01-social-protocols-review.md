### 2026-12-14 (Social protocols — thank-yous, gifts, occasions: reviewed, unmet; designed as a unit of capability for Mirror, built later)

**Incoming state:** `SESSION.md` as of 12-11 — agent layer frozen, the architecture discussion in
progress (the 12-13 flow chart, `docs/mark3/mark3_metatron_flow_chart_2026-12-13.md`, uncommitted from
its own session). Mike asked: after a social interaction, should there be a thank-you; before an
engagement, a gift; and, more generally, a mechanism that checks social protocols ahead of time,
gated for approval and handled by Metatron as far as possible. Review only, no code.

**Finding: the need is unmet.** The parts exist, but no step asks of any event what etiquette
calls for. By protocol: a thank-you after an event or gift is never raised (Mike tracked his own —
birthday thank-yous done 12-06, the gifts from his son's party owed, a note planned 12-11 — each
landing in the machine log as "user corrected a prior turn"); a gift for an upcoming engagement is
never linked to the gift-ideas list; birthdays go unmarked `[DB-1201-03]`; festivities pass
unnoticed `[DB-1201-04]`; invitations become a task that does not name the event (Inbox). Sending
works for email — a draft on request, sent only after a tap on the approval card, with
`tools/recipient_context.py` stopping a draft from giving away a surprise. Tone profiles are built,
but no contact has one yet.

**Believed true, turned out wrong:**
- **The "reach out for me" setting is not a control.** `social_outreach` in
  `config/preferences.yaml` is read by no code — only the Synthesizer's prose mentions it. Harmless
  while every send needs a tap; it must be wired before it is ever offered.
- **Contact birthdays look handled and are not.** `tools/contact_resolution.py` `upcoming_lines`
  computes them, but they reach a model only in the `people` prefetch, i.e. when a turn about a
  person dispatches an agent holding `read_contact`.
- **The passed-events job is not a post-event hook.** `tools/calendar_reconcile.py` keeps only the
  events nobody mentioned (did it happen?); a thank-you follows exactly the events that were
  mentioned. The shape that fits "buy a gift by Thursday" is the horizon ledger's precursor
  (`tools/horizon.py` `prep_items`), but only Logistics fills it, and etiquette is not part of what
  it judges.

**Proposed: social protocols as one unit of capability** (12-11 § 4.1.8 — record + playbook + code
+ gates + how Mirror uses it). (1) A nightly code sweep, no model, report-once: an attended event
with other people that has passed; an event hosted by someone else 2–14 days out; contact dates;
festivities the user has stated; invitations with a reply-by date. (2) A method-only playbook in
`config/playbooks/` — what each occasion calls for, by when, how long to allow for buying — with a
model only to read titles code cannot classify, and to draft. (3) The user's norms as stated data,
never inferred; a "not needed" becomes a norm, so it is not asked again. (4) No new store: an
accepted protocol is a task in the existing ledger (`open_task` with `moot_after`), with that
person's saved gift ideas attached. (5) The existing gates, unchanged — no buying, no autonomous
sending. (6) For Mirror, agenda items with the 12-13 § 3a shapes (a gift has a cliff at the event;
a thank-you fades over about a week). Measure: the rate at which protocol tasks are skipped or
marked "not needed" — no meter sees the social cost of a wrong prompt. Test once built: a dry run
over 60 days of the real calendar and contacts, writing nothing, with Mike marking each proposal.

**Decided (Mike): A — design first, build on the new foundation**, after the save point and the
database move, as an early unit of capability. **Further (Mike): archive now; no spec or playbook
this session** — the capability is built in "once we're further along".
**Rejected: B, the code half now** as an exception to close-outs-only. It would have covered this
season, but the delivery half (day-plan tasks) gets rewritten when Mirror's agenda replaces it, and
it is a new build of the kind held on 12-11.
**Left open:** whether `[DB-1201-03]` and `[DB-1201-04]` fold into this unit — explained to Mike,
not decided, nothing filed.

**Commits:** this close-out only. Nothing to deploy.

