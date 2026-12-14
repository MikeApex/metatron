Model: Fable 5.2, high effort. Resume the chat that ran the cold check (session
`f77c614f-483e-4dce-8aca-c7ed4de40373`). It wrote the 27 findings, so it is the best judge of
whether each disposition resolves one. Its `/adversarial-review` pass supplies the fresh read.

# Mark 3 plan — re-review after the reconcile

Your cold check's 27 findings were reconciled with Mike on 12-14 by the plan's author model
(Opus 5.5). Mike ruled on eight calls, which are decisions 47–54 in the design's § 10. The
plan was then revised by targeted edits. **Re-review it: did each disposition resolve its
finding, and did the revisions introduce new defects?** Nothing is built. Edit nothing except
your report. No web access.

## Read
1. The reconcile record: `archive/plans/mark3_plan_reconcile_2026-12-14.md`. It has one row per
   finding with its verdict, evidence, disposition, Mike's ruling and the plan section changed.
   Two appendices hold the measured inventories for B1 and B2.
2. What changed: `git diff e84fba5 HEAD -- archive/plans/mark3_plan_2026-12-14.md
   archive/plans/metatron_flow_chart_2026-12-13.md`. The second file holds decisions 47–54.
   Then read the revised plan in full.
3. The code and records, as each check needs them.

## What is settled, and what is not yours to reopen
- **Decisions 47–54 are Mike's rulings.** Report what a ruling *causes* (what breaks, what a user
  would notice), never a preference for another option. Two of them went against the author's
  recommendation, and that is recorded: D48 (consent texts rather than scrubbing the copies) and
  D53 (a monthly check-in by choice).
- **Six parts of your findings were judged not to stand** (record § 2c). Where you disagree,
  say so with evidence from the code or the record. Do not restate the original argument.

## Steps
1. **Each of the 27:** **resolved**, **partly resolved** (say which part remains), **not
   resolved**, or **resolved but the fix breaks something** — with evidence cited as `path:line`
   or a decision number.
2. **The new material, adversarially.** Run `/adversarial-review` on the revised plan, scoped to
   what the reconcile changed:
   - § 4: deletions reaching the journal, and the consent texts with re-consent;
   - the D47 revert;
   - 1.2's bypass routing, 1.5's journal kept outside the database, and 1.7 ahead of 1.4;
   - 2.4a, the per-turn protections;
   - D49's two constitutions, and D50's clinical detection in phase 6;
   - D51's moves between phases;
   - 2.11's test-mode isolation, and 2.14–2.15;
   - § 16–17's numbers.

   Merge its findings with yours, as the cold check did.
3. **Say what breaks, not how to fix it**, as before. Mark each CONFIRMED (read in the code or
   record) or PLAUSIBLE (reasoned).

## Output
`archive/plans/mark3_plan_rereview_<YYYY-MM-DD>_fable-5-2.md`, laid out like the cold check:
1. one combined ranking;
2. the 27-row resolution table;
3. new findings;
4. the reviewer's report, verbatim, in an appendix.

Lead every item with what a user or Mike would notice.

## Budget
About $25–60 at list price (Fable $8/$40 per M tokens). This is an estimate, to be corrected in
your first report.

Close with `/archive`.
