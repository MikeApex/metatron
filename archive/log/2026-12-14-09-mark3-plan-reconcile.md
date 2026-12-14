### 2026-12-14 (Mark 3 plan — the cold check reconciled: Mike rules decisions 47–54; the plan revised; a Fable re-review is next)

**Incoming state:** `SESSION.md` 12-14 eighth — Fable 5.2's cold check returned 27 ranked
findings against the Mark 3 plan; the agent layer stays frozen until they are reconciled. This
session (Opus 5.5, high, the plan's author model) ran
`archive/handoffs/2026-12-14-mark3-plan-reconcile-prompt.md`.

**Verified all 27 against the code and the record.** 21 stand and 6 stand in part; none fails
outright. Two read-only search workers measured the two findings whose extent was unknown, and
the lead re-checked five of their rows.
- **B1, readers around a store's owner.** 51 sites in `core/`+`tools/` (47 reads, 4 writes)
  across 14 stores that move, 13 more in `scripts/`, and about 27 stores served through shared
  path helpers. Almost all are silent.
- **B2, per-turn protections inside Mark 1's pipeline.** 70 behaviours; 33 protect the user, and
  all 12 clinical, medication and crisis ones fire only when a Mark 1 agent runs.

**Corrections to what was believed:**
- **Survey fact 2 was wrong twice.** There are four bypass writers, not three:
  `tools/saved_places.py:476` writes `archive/places.json` directly. And `heard_names` and
  `crm_sweep` own their own files; their bypasses are reads.
- **The missed-dose check would go quiet after the move.** It reads the medication profile around
  its owner (`tools/obligations.py:4704`), so a missing file reads as "no medications".
- **A5 was wrong on one point.** "The missed-psychiatric-dose rule has no code" does not hold: it
  is the tier-2, non-resolvable thread in `tools/context_tracker.py:1225`. It does live in the
  Synthesizer's state, which is retired.
- **A3's main claim does not stand.** The 11-05 codebase review's #11 named exactly "her data read
  into an Anthropic-served development session", and the 11-18 ruling settled it.
- The other parts that fail: A4 (kind by kind is D35's intent), the A17 cost half, the B5 hours,
  and part of A18.

**Mike's criteria, asked first:** live users first, within reason on build effort; the save point
need only keep the users' transcripts; changeover gaps closed by moving work between phases; his
hours do not bind.

**Mike's rulings, recorded as design § 10 decisions 47–54:**
- **47.** A revert re-enters facts from the journal through Claude Code. This amends 12-11
  § 4.10's replay, which could not run at the tag.
- **48.** Option (c): the consent texts are updated so that copies may persist, offline and never
  used; both users re-accept before step 0. Rejected: (a) scrubbing every copy on each deletion,
  which was recommended, and (b) a deletion ledger applied only at restore.
- **49.** Mark 1 keeps its constitution until it retires (amends D45).
- **50.** Clinical detection comes before friends-and-family alpha (amends D32).
- **51.** The gaps are closed by moving work: the Pattern Miner report feeds the agenda, M3's
  method moves to 1.9, and each unit's question list to 2.9.
- **52.** The replay bar is set against Mark 1's own replies.
- **53.** Wellbeing items are woven into openings, plus a monthly check-in by choice.
- **54.** Mike's hours are about 37–42.

**Plan revised by targeted edits.** New steps: 2.4a (the per-turn protections) and 2.15 (the
switch-back drill). Also changed: the journal stays outside `record.db`, 1.7 comes before 1.4,
every bypass is routed in 1.2, and the reset updates its paths and sweep first. Totals: ≈ $2.0–3.7k
to operational (from $1.5–2.8k), and operational late April at the earliest, more likely May.

**Pointers added:** in the 12-11 record § 4.10, ROADMAP § 3 and the register.

**Records:** `archive/plans/mark3_plan_reconcile_2026-12-14.md` (one row per finding, and both
inventories); `archive/handoffs/2026-12-14-mark3-plan-rereview-prompt.md`.

**Next:** Mike asked for a Fable re-review at high effort. Recommended: resume the cold-check
chat (`f77c614f…`), ≈ $25–60. This session cost about $25–45. Nothing built, nothing to deploy.

