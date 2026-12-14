### 2026-12-14 (Mark 3 plan — Fable 5.2's cold check: 27 findings; the save point cannot be replayed as described, and "delete" stops deleting)

**Incoming state:** `SESSION.md` 12-14 — the Mark 3 plan was written (§ 12-14 sixth) and Mike had
ruled its calls 1, 5, 6 and 8 (§ seventh). **Next was Fable 5.2's cold check, at high effort;**
the agent layer stays frozen until that check is reconciled, and the constitution edits are
applied at the save point, not before. This session ran
`archive/handoffs/2026-12-14-mark3-plan-cold-check-prompt.md`.

**Written:** `archive/plans/mark3_plan_cold_check_2026-12-14_fable-5-2.md` — 27 findings in one
combined ranking, each with what breaks, the evidence and what a user or Mike would notice. Two
passes: this session read the plan against the design (decisions 1–46), the 12-11 record, the
register, § 0, the deploy rules, the traps and the costs, with code spot-checks (20 findings, A1–
A20); `/adversarial-review` ran a separate read-only Fable reviewer at `high` against the code
(10 findings, 3 matching Part A, 7 new as B1–B7). The reviewer's report is in the file's appendix,
verbatim, rather than in its own file — the handoff said to write nothing but the findings file.
The transcripts were not read.

**The findings that change the plan's shape:**
1. **A restore from the save point cannot be replayed as described** (A1; both passes). Approval
   tokens are random per run (`tools/confirm.py:239`), no clock override exists (200+ wall-clock
   call sites), Mark 1 has no dry mode at the tag, mail, calendar and WhatsApp facts have no
   endpoint to replay into, and scheduler-started writes are not journal inputs. The first replay
   is step 1.8, weeks after the journal starts; W2 only checks that entries are written.
2. **"Delete" and "turn off" stop deleting** (A2). The never-expiring journal, the renamed
   `_pre_db_` files and the never-deleted save-point tarball keep what WhatsApp delete-all, the
   ruled 90-day WhatsApp expiry and the tone-profile switch say is removed. Withdrawals are not
   journal inputs either, so a restore would re-open them.
3. **Direct readers of store files return empty after the database move, with no error** (B1) —
   the survey listed bypass writers only. **The units' protections fire from inside Mark 1's
   pipeline** (B2), so "re-described, not rebuilt" loses them for a cut-over user, the
   missed-medication check included.
4. **Both users' real messages go to models the recorded clearances do not name** (A3): Opus
   judges and Sonnet pre-labels; the consent text names Google and Microsoft. Mike's ruling; the
   plan does not ask for it.
5. **The save-point replay ($120–200 by the plan's figure, ≈ $250–580 by the time the save point
   retires) does not fit the monthly billing caps** (A6), and the plan names only the $15/day stop.

**Believed true in the plan, and wrong:** only `archive/transcripts/` is gitignored
(`archive/sessions/` holds 16 ignored files in no tag); a $15/day trip is "an outage (trap 3)" (it
is a pause until tomorrow — trap 3 is the billing cap); operational is April 2027 (the plan's own
gates give T+70 days for Mike and T+84 for both users from his cut-over); the coverage table can
gate retirement (it runs a phase after cut-over). **Checked and fine:** every file the plan names
exists except the unbuilt `core/mirror_runtime.py`; the applied constitution grows 552 → 830
words, so the cache floor is not at risk.

**Not decided here, by design:** Mike and the plan's author reconcile the findings. Nothing was
filed to the backlog; no code, config or agent file was touched.

**Commits:** this close-out only. Nothing to deploy. **Next:** the reconcile, in the plan author's
session (Opus 5.5), with the findings file beside the plan.
