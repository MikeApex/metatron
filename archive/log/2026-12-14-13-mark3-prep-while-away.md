### 2026-12-14 (Mark 3 while Mike was away — the replay test passes D52 at about a third of Mark 1's error rate; January projects above the old soft cap and the caps are raised to $150/$225; four drafts; a test suite that cannot spend)

**Incoming state:** `SESSION.md` 12-14 (§ twelfth): the plan reconciled twice (D47–63). No third
check (Fable concurs). Pre-0, the replay, was next on Mike's go. This session ran
`archive/handoffs/2026-12-14-mark3-prep-while-away-prompt.md`, Opus 5.5, unattended.

**1. Billing** (`archive/plans/mark3_billing_projection_2026-12-14.md`).
- **An ordinary 2027 month projects at $102–121**, above the $100 soft cap; December at
  $82–97.
- **Both budgets count credits** (`INCLUDE_ALL_CREDITS`), so the 3.8 Flash promotion (−$21.20
  this month) hides about 40% of the Vertex line until 01-01.
- **Mike (mid-session): raise to $150/$225 as recommended.** Done hard cap first, so the gap
  never narrowed below $75, and confirmed live with both Pub/Sub triggers intact.
  `docs/INFRASTRUCTURE.md` records it with the revert condition (back to $100/$175, soft first,
  once both users are on Mark 3). The stop functions read the amount from each notification, so
  no code change was needed.
- **Rejected:** keeping $100 and accepting a late-January VM stop; cutting run cost by routing
  edits (the agent layer is frozen).
- **The handoff's $40 headroom gate failed** (about $3–18). **Mike lifted it:** run the replay
  anyway, at most $15 of Vertex.

**2. The replay** (`archive/plans/mark3_replay_readout_2026-12-14.md`; harness
`scripts/mark3_replay/`; data git-ignored under `backups/mark3_replay/`).
- **Run:** 150 real messages, all 37 of the second user's and 113 of Mike's, each through
  `assemble` → Mirror light's draft on Flash and on Hydrogen. Judged blind against Mark 1's
  actual replies by ten Opus workers.
- **Wrong or consequential per 100:** Flash 24.0, Hydrogen 23.3, Mark 1 66.7. The ratio is
  0.36 / 0.35, ≤ 0.44 under every sensitivity cut. **Passes D52 outright.**
- **Recommended light model: 3.8 Flash.** It ties Hydrogen on errors and is 13% cheaper
  ($0.0153 a reply at 2027 rates).
- **Heavy share:** the judge marked 6.7% of messages as needing more than a direct reply; the
  light call's own flag caught only 1–2 in 10. So the estimator must err heavy.
- **Implicit caching never fired** (0%), and explicit caching nets only about +$0.04 a day for
  Mike, so no explicit cache.
- **Vertex:** $6.41 counted against the $15 stop; about $3.80 billed.
- **Mike's blind 40 waits** in `backups/mark3_replay/blind40/`.

**Believed true, turned out wrong:**
- **The chat database stamps an exchange when Mark 1's turn ENDS**, about 56 s after arrival.
  So "today's stores filtered to the message's time" leaked Mark 1's own writes into the
  context. Sonnet's pre-spend review caught it; every filter now keys to the trace's start.
- **Hydrogen refuses a thinking budget** (400, "use thinking level"). Both ran at LOW.
- **Time to first words** from the pilot (1.6–2.0 s) did not hold: the night's median drifted
  2.9–13.7 s per block on Vertex load. The VM probe settles it.

**3. Drafts** (each `archive/plans/mark3_*_2026-12-14.md`): consent v2, a redline of three
texts with copies named by kind (W1a); the schema sitting, ten decisions and 121 store paths
placed (W4); the Builder lessons (the reset); and the reset's carried and closed list, written
into plan § 5 step 3 as proposed.
- **Corrected:** the day planner's live checks `[DB-1029-01]` closed in November; its open
  successor is textless notifications `[DB-1126-01]`.
- **Also found:** `core/persona.py` does not load goals, so phase 1's conditional Red edit
  does not trigger.

**4. The test suite** (`archive/plans/mark3_test_suite_baseline_2026-12-14.md`; new
`tests/conftest.py`, `pytest.ini`).
- **It cannot spend:** a network guard installed at import (collection runs the suites),
  Ollama refused, and credentials blanked so child processes inherit the blanks.
- **Making it run at all needed a collector:** 29 files' module-level `sys.exit()` ended the
  session; about 125 run at import; 36 only under `__main__`.
- **Baseline, one process per file:** 2,873 passed, 4 failed, 2 skipped.
- **One process:** 405 failures, almost all state leaking between files. Plan 1.2's suite should
  run per file.

**Not deployed.** `DEV_BACKLOG.md` is untouched (the reset carries and closes). **Cost:** about
$40–45 of Claude Code at list price (main session about $22; workers about $15–20), plus about
$3.80 of Vertex.

