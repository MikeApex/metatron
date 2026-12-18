Model: Opus 5.5 — the sitting's rulings become the spec the overnight build (1.3, 1.5) is written
from, so the session that hears them should be on the line that plans and builds (CLAUDE.md §
Change tiers).

# W4 — the schema sitting (plan item 1.1), with Mike

**What this is.** The walkthrough where Mike settles how the per-user database is shaped. It is the
last gate before the next large unattended build: the migration and reverse export (1.3) and a
journal id on every write (1.5), then the restore check (1.8). **Mike's time: 1.0–1.25 h**, in the
form he ruled on 12-17 (C5, hybrid): five decisions discussed live, six answered by number in one
quick pass. **The proposal is the digest — do not write a second one:**
[`docs/mark3/mark3_schema_sitting_proposal_2026-12-14.md`](../mark3_schema_sitting_proposal_2026-12-14.md).

**Nothing is built in this session.** It records rulings and writes the next prompt.

## Before Mike joins — Claude Code alone (≈15 min, none of his time)

1. The mandatory reads (`CLAUDE.md` § Mandatory Pre-Edit Context Check): `SESSION.md`, the plan
   ([`mark3_plan_2026-12-14.md`](../mark3_plan_2026-12-14.md) § 6, item 1.1, and § 15 W4), and
   `.claude/rules/mike-time.md` (it fires when you read `docs/mark3/`).
2. **Refresh the proposal's evidence against today's code.** It was written 12-14; plan 1.2
   (owner accessors for every store) merged after it, so its `file:line` cites have drifted and
   some "Today" paragraphs may describe code that has moved behind an accessor. No decision is put
   to Mike on the strength of its own description. For each decision, check the premise still
   holds; where one changed, add a one-line **"Since 12-14:"** note at the top of that decision.
   Specifically:
   - decision 6 (IDs): goals still take the lowest unused number, and removal still pops;
   - decision 9 (chat history): the 12 `WHERE persona=?` queries and the three-of-five write paths;
   - decision 11 (obligation mark): its "1.2's owner accessor" now exists — name it;
   - decision 8's appendix: **stores added since 12-14** — the input journal (step 0),
     `data/personas/{p}/consents.json`, and anything the Book (1.6) writes — each placed in the
     appendix with a proposed bin, marked as added.
3. **One question the proposal does not raise, for decision 1.** Option (a)'s concept table is
   shared across users and takes each user's own words as alternative and hidden labels. A label
   can itself be personal ("Dad's clinic"). Put that to Mike inside decision 1: shared labels only
   for vocabulary seen from more than one user, or per-user labels over a shared concept id — with
   your recommendation. The binding privacy ruling covers both users the same way, so this is a
   design question, not a consent one.

## The sitting

Speak in the frame of what the user gets; plain name first, then the code. Each step opens with the
four fields (`.claude/rules/mike-time.md`). Live first, because those are the ones that cannot be
undone after the database move window (W5).

**Part 1 — live (≈50–60 min).**

| # | Decision | Flips if | In hand | Only you |
|---|---|---|---|---|
| 1 | Shared concept table vs per-user vocabulary vs rich types; the starting core kinds | Mike rejects pooling users' own words → per-user labels over shared ids (above) | research findings 6–7, 9; the aliases precedent | whether users' vocabulary is pooled; approving core kinds (class D) |
| 3 | The user's own cuts: worldview, preferences, life story as three kinds | Mike does not want opinions or a life story kept as records → fewer kinds, or tag views | the preferences and life-story research; D21's "no link, no row" gate | what of himself the system keeps |
| 6 | Prefixed time-sortable ids for every row; goals never reused | a reason ids must stay short or spoken (none known) | today's goal-number reuse, `legacy_id` kept | irreversible once rows are written |
| 8 | The store split, and its three calls: `context.json` stays put; the old diary moves as history; the horizon ledger is operational | Mike wants any of the three queryable after cut-over | the appendix, refreshed above | which past records stay first-class |
| 9 | Split the shared chat history per user, keep the JSONL until the journal covers all five paths | Mike prefers the least code and accepts that a restore rolls back both users | the shared-rollback finding (N3); the restore check (1.8) proves a per-user revert | isolation against code cost |

**Part 2 — one message, answered by number (≈10 min).** Decisions 2 (provenance columns), 4
(standing instructions as a kind), 5 ("not in conversation" marks), 7 (the area config, 6 dial
groups), 10 (goals become rows, narratives stay files), 11 (the obligation mark as a boolean). One
line each: the recommendation and what it changes for a user. Mike answers "as rec" or by number
with a change; anything he marks "talk" goes live.

**Proposed to drop:** nothing. Every step names a decision that 1.3 cannot be written without.

## Record, then write the next prompt

1. Under each decision in the proposal, a **"Ruled (Mike, <date>):"** line — the choice, and any
   change to the recommendation. The plan's 1.1 row: **DECIDED <date>**, pointing at those lines.
2. **Write, do not run,** the overnight build prompt for 1.3 and 1.5 (and 1.8 if it fits after
   them), as `docs/mark3/handoffs/<date>-phase1-overnight-1.3-1.5-prompt.md`. Its first line is its
   model (plan § 6: Opus 5.5 builds; Fable 5.2 reviews 1.3). It carries: the rulings as the spec;
   dry-run on a Mac copy of the pull only, never the VM; idempotence and a per-store round-trip
   check; worktree, branch, merge-held-for-review; the four cost classes (global `CLAUDE.md` §
   Costs) with a dollar stop; and what Mike sees in the morning.
3. **Raise the next hours decision as its work comes up:** the database move window (W5, C6
   pending) follows 1.3. Put C6 to Mike at the end of the sitting — the verify file's verdict
   (`mark3_mike_time_review_verify_2026-12-16_fable-5-2.md` § 1 and § 2), what changed since
   12-16, and a recommendation — and record his ruling in the plan's W5 row.
4. Close with `/archive`.

## Constraints

- **The agent layer is frozen** until phase 4; nothing here edits `config/agents/**` or routing.
- Denied paths stay denied (constitution, `config/personas/mike*`, `data/personas/**`, `.env`,
  `./deploy.sh`). No deploy. Nothing leaves this machine.
- In written files, "the second user", never her name; no real details in examples.
