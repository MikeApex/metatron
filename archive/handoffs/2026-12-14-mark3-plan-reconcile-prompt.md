Model: Opus 5.5, high effort — the plan's author model, because the reconcile needs the plan's reasoning defended or given up by the side that wrote it. Not Fable 5.2: it wrote the findings and is the reader least able to judge them.

# Mark 3 — reconcile the cold check with the plan

Fable 5.2 checked the Mark 3 plan cold and returned 27 ranked findings. Reconcile them with the
plan, with Mike. **This session judges each finding, brings Mike the decisions that are his, and
only then revises the plan.** Nothing is built. The agent-layer freeze holds. No code, config or
agent-file edits; no web access.

## Read
1. The plan: `archive/plans/mark3_plan_2026-12-14.md`.
2. The findings: `archive/plans/mark3_plan_cold_check_2026-12-14_fable-5-2.md` — the combined
   ranking, Part A (A1–A20), Part B (B1–B7), and the reviewer's report in the appendix.
3. As each finding needs them: the design (`archive/plans/metatron_flow_chart_2026-12-13.md`), the
   12-11 record, the register, `ROADMAP.md` § Section 0, and the code.

## How the findings were written — and what that means here
1. **They say what breaks and propose no fixes, on purpose.** Where one reads as hinting at a fix,
   ignore the hint. The fixes are yours and Mike's.
2. **The checker is not neutral about its own findings, and you are not neutral about the plan.**
   So a finding is neither accepted on the checker's word nor dismissed on the plan's reasoning.
   Each is settled by the code or the record, cited as `path:line` or a decision number.
3. Findings marked PLAUSIBLE were reasoned, not run. Some CONFIRMED ones state that their extent
   is unknown (how many readers, how many call sites). Where the right response depends on the
   extent, measure it.

## Steps
1. **Verify all 27.** Give each a verdict — **stands**, **stands in part** (say which part), or
   **does not stand** — with the evidence. Read-only search workers may do the code checks; the
   verdicts are yours.
2. **Ask Mike what should govern the trade-offs** before proposing anything — his hours, the
   calendar, the cost, how much protection the save point must give, what the two live users may
   be put through. Don't assume the order.
3. **Sort what stands into three lists:**
   - **Corrections** — an error of fact, order or arithmetic the plan can fix with no decision.
   - **Mike's calls** — anything that changes a decision 1–46, a register ruling, the privacy
     ruling or a consent text, a Denied file, a billing threshold, his hours, or what a live user
     experiences. Each gets the options, the trade-off, the cost in all four classes where there
     is one, and a recommendation.
   - **Open** — what cannot be settled without a test, with the test named.
4. **Show Mike the three lists and the rejected findings, numbered, then stop.** Lead each item
   with what a user or Mike would notice. He rules on the calls; a ranking or a sorted list is
   the start of that conversation, not permission to rewrite the plan.
5. **After his rulings, revise the plan by targeted edits** — never a full rewrite. Keep its
   coverage appendix true. If a ruling changes a decision or a register item, record it where
   that decision lives as well.
6. **Write the reconcile record:** `archive/plans/mark3_plan_reconcile_<YYYY-MM-DD>.md` — one row
   per finding: verdict, evidence, disposition, Mike's ruling where there was one, and the plan
   section changed. A finding that did not stand keeps its row and its reason.
7. **Say whether the revised plan needs a second cold check**, with a recommendation and its
   cost. The first reviewer no longer exists, so a second check starts cold.

## Budget
About $25–60 of Claude Code at list price for the verification and the edits, and one sitting of
Mike's time for the rulings — an estimate, to be corrected in the session's first report.

Close with `/archive`.
