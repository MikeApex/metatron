### 2026-12-14 (Mark 3 plan — Fable's re-review reconciled: operational first, decisions 55–61; no third check recommended)

**Incoming state:** `SESSION.md` 12-14 tenth. Fable 5.2's re-review, run in the reopened
cold-check chat at Mike's request (this session sent the prompt across sessions), found 25 new
findings. Of the original 27, 12 were resolved, 12 partly, and 3 were resolved by a fix that
broke something. Mike had stated a waiver in that chat that was not yet recorded. Same Opus 5.5
session as § ninth.

**Decision 55, Mike's waiver confirmed and widened:** *"let's build the operational first, then
save all the non operational for the end once we have 'proof of concept'."* With his accept,
item by item, it covers anything non-operational that blocks Mark 3's development, for the two
existing users. It does not reach a new user, so D50's alpha gate stands.

**Verification:** all 25 stand (N10 and N12 in part). The lead confirmed the key citations:
- only `config/agents/physical_health.md:135` sets `discontinuation_risk`;
- `tools/goal_talk.py:60` *is* the Goals Interviewer;
- the token ledger has no dates;
- no test-runner configuration exists;
- `deploy.sh` ships only `main`;
- the filter reads only `config/constitution.md`;
- the claims check also scans `.claude/rules/`.

**Corrections to what the first reconcile believed:**
- **D51's goal-talk bridge kept a Mark 1 agent.** `goal_talk.py` is the Goals Interviewer, so it
  needs a real rebuild.
- **The missed-dose rule's code reads a mark nothing in code sets.** A5's "the rule has code"
  was true but not enough.
- **The D47 revert had only the user's half of each conversation, and put back deleted
  material.**

**Mike's rulings, "all as rec" (design § 10):**
- **56.** The two hard-fail checks users have today carry over: the crisis line, and the missed
  dose, with its mark set by code from medication classes. Ten other clinical behaviours are
  deferred.
- **57.** Re-consent is kept; copies are named by kind; deletions are applied on restore.
- **58.** A revert comes from today's data via the reverse export. The tarball plus re-entry is
  the fallback. The VM restore script and the re-entry drill are deferred.
- **59.** The capture bar is 3 or fewer in 50, with a second 50 at 4–5 and sparse kinds under
  watch.
- **60.** Mike's own switch-back day replaces the sandbox drill.
- **61.** Repair and Builder are capped at $100 a month, from the loop's own dated log.

Rejected: deferring all 12 clinical behaviours (D56 b), and deferring the consent work (D57 b).

**Corrections made:**
- N20: the goal-talk turn is rebuilt in Mirror's heavy depth, ≈ $60–120.
- N22: a settable clock for replays.
- N23: the old files are kept read-only under a 14-day watch.
- N7: the kept jobs read the input journal.
- N8: "go easier on X" is a standing instruction until the dial exists.
- N14: the reset's moves and paths go in one step.
- N15: a defined test suite.
- N24: test mode marks only scripted inputs.
- N25: the per-user spend stop moves to phase 6.
- Smaller items.

Totals: ≈ $2.2–4.2k to operational; Mike's hours ≈ 37–42.

**Recommended: no third check.** The changes are local, and each lands in a build step that
already has a Fable review. A fresh scoped Fable pass, ≈ $20–40, is the option if Mike wants
one. Record: `archive/plans/mark3_plan_rereview_reconcile_2026-12-14.md`.

**Fable's reply:** it concurs with no third check. It corrected the reasoning: the count did not
fall (27, then 25); the findings moved onto the first round's fixes. Mike ruled its residual,
**D62** (re-run the restore check before the switch-back retires), and its build note, **D63**
(an unplaceable drug name counts as dangerous to stop until answered). 1.4's watch now tells the
daily pull's reads apart. Nothing built; nothing to deploy.

