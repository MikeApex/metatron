Model: Opus 5.5, high effort — reconciling old intent against the new design is judgement. Extraction fans out to Sonnet 5.5 subagents.

# Mark 3 — intent review of the old design discussions

Runs **before the Mark 3 plan is written** (decision 27). No code, config or agent-file edits; the
only file written is the register below. No web access.

## Why
Mark 3 replaces Mark 1's agent layer. Mark 1 carried deliberate intent — about the goals interview,
the gap between stated belief and measured reality, how users are spoken to — that can be lost in a
redesign without anyone deciding to lose it. This review finds that intent and checks where Mark 3
carries it.

## Read first
1. `archive/plans/metatron_flow_chart_2026-12-13.md` — the Mark 3 design: § 10 (decisions 1–44),
   § 12 (units of capability), the terms table.
2. `archive/plans/metatron_intent_architecture_discussion_2026-12-11.md` — the agreed intent (§ 2)
   and the directions (§ 4).
3. `config/constitution.md`, and `archive/plans/constitution_edits_mark3_2026-12-14.md` for the
   approved edits (Mike may already have applied them).

## Rules (Mike, 12-14)
1. **Mike's own words are the strongest evidence of intent.** Extract quotes, each with its date
   and source.
2. **His rulings were sometimes pragmatic design decisions, not intent.** Label every entry
   *intent* or *pragmatic ruling*. A pragmatic ruling that Mark 3's design makes unnecessary is
   not a loss.
3. **Judge every finding against what Mark 3 can do**, not against how Mark 1 did it. Extract
   intent, never mechanism.
4. **Keep it bounded** (record § 4.8.3): this is not an audit of the 16k-line project log.

## Sources, in this order
1. Mike's turns (lines starting `**You:**`) in the design-discussion transcripts under
   `archive/transcripts/` — find them by grepping for design, architecture, intent, interview and
   plan discussions; the 12-11 and 12-13/14 discussions are already Mark 3 and need not be mined.
2. The "Mike's rulings" sections of plans under `archive/plans/` — ranking, data objects, goal
   network, WhatsApp, capture fidelity, multi-user accounts, the Build vertical, and others found by
   grep.
3. The product-intent notes in Claude Code's project memory
   (`~/.claude/projects/-Users-md-homefolder-Desktop-multi-model-mcp/memory/`):
   `feedback_goals_interview_design.md`, `feedback_dynamic_baselines.md`,
   `feedback_reactive_not_preemptive_automation.md`, `feedback_mike_input_is_design_by_default.md`,
   and the project notes on the observer agent, Family mode, future revisions and the deferred
   design review.
4. The constitution.
5. The founding plans, opening sections only:
   `archive/plans/phase5_to_future_roadmap_2026-06-10.md`,
   `archive/plans/code_vs_agent_architecture_2026-08-22_discussion.md`,
   `archive/plans/mark2_endeavour_plan_2026-09-02.md` (its intent sections).
6. `archive/PROJECT_LOG.md` — **searched for Mike's quotes only**, never read end to end.

Fan extraction out by source to Sonnet 5.5 subagents; each returns quotes with date, source and a
one-line gloss. Reconcile yourself.

## Output
`archive/plans/mark3_intent_register_<YYYY-MM-DD>.md`:
1. **The register** — one row per intent: number · the quote (date, source) · intent or pragmatic
   ruling · where Mark 3 carries it (decision number or section of the chart file) · **kept**,
   **changed on purpose** or **missing**.
2. **For Mike** — only the *changed* and *missing* rows, each with a recommendation: carry it into
   the plan (and where), or let it go (and why). Then walk Mike through them in the session.

No real names other than "Mike" in the register; keep incidents generic.

**Budget:** about $5–15. Run `python3 ~/.claude/tools/archive_chats.py` after the extraction
returns and before reconciling. Close with `/archive`.
