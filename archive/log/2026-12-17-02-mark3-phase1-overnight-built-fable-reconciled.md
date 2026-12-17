### 2026-12-17, second (the same chat overnight: Phase 1's unattended work built by workers, four Fable reviews, every finding reconciled; the save-point window's mail check passes)

**Incoming:** § 12-17 first — the save-point window run, D68 (Phase 1's schema-free items ahead
of the reset), Mike's "go", agents spun off directly, "a Fable check on this new code, and
anything else in the Mark 3 project that needs it, and reconcile any issues".

**Built (workers in worktrees; integration branch `mark3-phase1-overnight`, pushed, NOT merged
to `main`, nothing deployed):**
1. **1.2 bypass routing.** Stage A (Sonnet): owner accessors for every Tier A store on a shared
   `tools/store_files.py`, six `scripts/` sites, the contract
   `archive/plans/mark3_1.2_owner_accessors_2026-12-17.md`. Stage B, three Sonnet workers on
   disjoint files: `core/` (9 sites), the `tools/` log readers, the rest of `tools/`. Left, with
   reason: accountability's three reads (the module resolves everything from a `root=` seam; route
   it whole in 1.2's second half, and 2.9 replaces its journal read anyway) and the Red
   `scheduler.py` sites. The sweep check that blocks new bypasses is still to build.
2. **1.6 the Book** (Opus): failed and abandoned turns traced; traces keyed by journal id and job;
   step timings under design § 9's names; translation metered (it was not); cost per user per day
   and disk use in `tools/book.py`; a partial monitor view. Red change proposed, not made:
   `spend_guard.estimate_usd` takes the day (past days are priced at today's rates — matters
   from 01-01).
3. **1.9 playbook drafts** (Opus) — `archive/plans/mark3_playbook_*_draft_2026-12-17.md`, not in
   `config/playbooks/`, which Mark 1's project planner reads live.

**Four Fable 5.2 reviews, read-only, given the code not the workers' reports. All reconciled:**
- **Routing:** a store file holding JSON `null` read as "no file", turning three fail-closed checks
  into passes — the contacts privacy guard, finance's day logs, the dose check (latent: nothing
  writes `null`). Fixed per accessor (`null_is_error`), keeping the medication profile's own
  `null` result. Two missed obligations sites routed; a malformed schedules file no longer offers
  a second weekly review; two error paths restored.
- **The Book:** failed turns would have become "the exchange before this one" in the next turn's
  context, corrections could be blamed on the translator, and analytics would count translations
  and failures as sessions — all restored to the pre-Book reading. Accepted, latent: a stream
  closed from another thread could fail that thread's trace (no production path).
- **Data safety:** the merged backup would pass with the chat history missing and added stray
  `snap/` folders — fixed, test 6/6, **proven by a real pull at 08:19**. The save-point document
  started services before re-applying deletions and withdrawals, understated the memory index
  (**a missing index erases every memory's text on the first write**), and moved the input
  journal out of the restored tree and out of every backup — corrected, with a lost-VM section.
  **29 test functions in six files could not fail under pytest, one the clinical-flag domain** —
  a collector hook now fails a test that records a failure (all 30 pass genuinely; a probe proves
  the hook). The suite wrote the Mac's real spend file, `mike`'s memory and pending cards — fixed.
- **Playbooks:** 34 findings applied, 3 differently, 2 drafted both ways for Mike; the reviser
  found the reviewer wrong on four points. Most serious: the interview draft had dropped the
  Goals Interviewer's own crisis behaviour, which D66's gap would have made a regression.

**Believed earlier, wrong:** that the save-point copy omits users' mail passwords — Mike's are
inline in his `caldav.yaml`/`email.yaml`, so the tarball carries them. That the journal rollback is
additive — reverting also restores the 30-day attachment expiry. That the suite's per-file passes
meant its checks could fail.

**Owed before W2 closes:** WhatsApp and location (Mike), the second user's first message. Mail
passed (3 entries at 07:00; hers at 09:00). **Tests:** branch 2,991 passed, 0 failed; `main`
2,949 passed (one known flaky capture test seen once). **Commits on `main`:** `f986b49`,
`f1eee82`, `e0ac396`, `8172dfb`. **Cost:** workers and reviews ≈$60–90 of Claude Code (four
Fable reviews ≈$25–35 of it), $0 Vertex.

