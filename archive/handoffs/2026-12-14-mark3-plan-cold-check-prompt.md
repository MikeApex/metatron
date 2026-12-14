Model: Fable 5.2, high effort — a cold, adversarial check by a different model from the one that wrote the plan, so it isn't anchored on the plan's reasoning. High is Anthropic's starting point for Fable 5.2; gains above it are uneven, so xhigh only if a measured gain says so.

# Mark 3 — cold check of the plan

Check the Mark 3 plan against the design it was written from and against the real code. **Find what
will break; don't improve, endorse or soften the plan.** Write nothing but the findings file. No
code, config or agent-file edits; no web access.

## Given — and only these
1. The plan: `archive/plans/mark3_plan_*.md` (or the Mark 3 records' new home, if the reset has
   moved it).
2. The design: `archive/plans/metatron_flow_chart_2026-12-13.md` — decisions 1–46 (§ 10), units of
   capability (§ 12), the charts, the step vocabulary.
3. The agreed intent: `archive/plans/metatron_intent_architecture_discussion_2026-12-11.md`.
4. The intent register: `archive/plans/mark3_intent_register_*.md`.
5. The code — read whatever the plan touches.

**Do not read the discussion transcripts** in `archive/transcripts/`. The check is cold by design.

## Look for, at least
1. Where the plan contradicts a decision, or quietly drops one.
2. Steps that depend on something not yet built at that point in the order.
3. Anything written after the save point that could not be replayed — every data-writing input must
   stay replayable (record § 4.10; decision 19's journal table).
4. Silent failures: the seven infrastructure traps in `CLAUDE.md`, the four deploy rules in
   `.claude/rules/deploy.md`, the Vertex cache floor for any prompt that shrinks.
5. The privacy ruling, the change tiers in `.claude/settings.json`, and Denied files touched without
   Mike.
6. Costs that no meter would report, and anything persistent without an owner and an expiry.
7. Code the plan assumes exists, or describes wrongly.

Use `/adversarial-review` on the plan against the codebase for the structural and local pass.

## Output
`archive/plans/mark3_plan_cold_check_<YYYY-MM-DD>_fable-5-2.md` — findings ranked most severe first,
each with what breaks, the evidence (file and line, or decision number), and what the user or Mike
would notice. Mike and the plan's author reconcile them; this session doesn't.

Close with `/archive`.
