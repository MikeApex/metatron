Model: Opus 5.5 — assembling the digest means re-checking each item against the code and writing a
recommendation for each; landing an approved playbook is config work on the line that builds.

# W13 — the first weekly sitting, with Mike

**What this is.** The weekly sitting in the form Mike ruled on 12-18 (C15, as Fable's second
opinion recommended; plan § 15 row W13): **a numbered written digest he answers by line**, live
only on items he marks "talk", a deploy slot only when something ships. **Mike's time: 30–40 min
for this first one** (two playbook decisions are substantial); 15–40 min a week after. An empty
week gets a one-line notice instead — no spend line until 2.14's dated log exists, and no worktree
list (Mike, 12-17: let them atrophy).

## Before Mike sees anything — Claude Code alone (none of his time)

1. The mandatory reads (`CLAUDE.md` § Mandatory Pre-Edit Context Check): `SESSION.md`, the plan
   [`docs/mark3/mark3_plan_2026-12-14.md`](../mark3_plan_2026-12-14.md) (§ 6 item 1.9 — its
   approval points are the C15 ruling; § 15 W13), `.claude/rules/mike-time.md`.
2. **Find what is actually pending this week.** `git log` since the last archive, the
   `docs/mark3/log/` fragments since 12-18, `DEV_BACKLOG.md` `## Now`, and the plan's § 15 rows
   still marked *pending*. Has the routing and Book work (1.2, 1.6) been deployed — check the VM's
   commit against `main`? Has the schema sitting (W4) run, and did an overnight build land work
   awaiting review? Each answer adds or removes a digest line.
3. **Re-check every item against today's code and files** before it goes in. No item is put to
   Mike on the strength of its own description.

## The digest — one message, numbered

Each line: the plain-language question first, then the code; the options, the trade-off, your
recommendation; and the four fields (`.claude/rules/mike-time.md`): **Decision · Flips if · In
hand · Only you**. Mike answers "as rec", by number with a change, or "talk".

**Expected lines for the first sitting** (drop any that step 2 shows is already settled):

1. **Your interview method, approved as the Goals unit's playbook** (item 1.9; the gate before 2.9
   spends $60–120 rebuilding the goal talk on it). Draft:
   [`mark3_playbook_interview_method_draft_2026-12-17.md`](../mark3_playbook_interview_method_draft_2026-12-17.md)
   and Fable's review
   [`mark3_playbook_drafts_review_2026-12-17_fable-5-2.md`](../mark3_playbook_drafts_review_2026-12-17_fable-5-2.md).
   Its open questions as sub-lines; **Q1 (one playbook for goals and curiosity, or two), Q2 (who
   writes the purpose and guiding star) and Q7 (what "on board" means — a stage flag set by code)
   are the ones that change what 2.9 builds**; Q6 is already ruled (12-17). If Mike does not
   approve it today, 2.9 waits: record that.
2. **Social protocols — the three questions the phase 2 build needs before its dry run (W9)**,
   from [`mark3_playbook_social_protocols_draft_2026-12-17.md`](../mark3_playbook_social_protocols_draft_2026-12-17.md)
   § Open questions:
   - Q2: one set of etiquette defaults for the users' own country, or nested by country;
   - Q3: whether the unit also handles things the user only *says* — gifts by post, favours,
     their own hosting, life events, bereavements and illnesses. That needs capture to tag a
     statement to this unit, which plan § 14 does not list. Put the draft's safer alternative
     beside it (losses drafted on request only, never raised);
   - Q5: two or three labelled gift ideas, offered by Mirror only when asked, never volunteered.

   The playbook's own approval is **not** asked here — it moved to the dry run (W9).
3. **Where the three unit playbooks land** (Sibling's draft Q1): `config/playbooks/units/`, because
   Mark 1's project planner reads every `.md` directly in `config/playbooks/` as a subject
   playbook. Approving it changes the path the plan names at § 14 (line ≈605). Sibling's
   playbook itself is **not** asked — it moved to 5.1.
4. **The deploy slot — only if 1.2 and 1.6 are still undeployed.** Mike runs `./deploy.sh` from
   the Mac (`cd ~/Desktop/multi-model-mcp && ./deploy.sh`); the 12-18 pre-deploy check found it
   code-only with nothing to change on the VM first — re-check that nothing VM-relevant has been
   merged since. Afterwards, read the journal and the first Book traces.
5. **Removing the VM's old Python environment** (due ≈12-25, the backlog's `## Now` item): only
   if a week has passed with no rollback. Mike runs it, or okays it, as a live-state change. Give
   the command with the tunnel in both forms (tunnel in, then the command; and a one-shot
   `--command`).
6. **The 01-01 price check (W23; hours decision C19 pending).** Under D65, C19 is put to Mike
   before its work is written: the verify file's verdict
   (`mark3_mike_time_review_verify_2026-12-16_fable-5-2.md` § 1, § 2), what changed since 12-16,
   and a recommendation.

**Not in this digest:** approvals by Builder class and self-committed fixes (empty until 2.14 and
phase 4); the count checks once carried here (closed 12-17); orphan worktrees.

## After Mike answers

1. Record each ruling where it lives: a **"RULED (Mike, <date>)"** line under the question in its
   draft; the plan's 1.9 row for approvals; § 14 for the landing folder and any change to the
   social-protocols scope (Q3).
2. **If the interview method is approved, land it:** to the approved folder, with the review's
   rule D1 applied (the DRAFT line, open questions and sources move into HTML comments or a
   sources file — the loader strips only comments). Nothing under `config/agents/**` or routing
   is touched: the agent layer is frozen.
3. Anything Mike marked "talk" is discussed live, then recorded the same way.
4. Close with `/archive`.

## Constraints

- Denied paths stay denied (constitution, `config/personas/mike*`, `data/personas/**`, `.env`,
  `./deploy.sh` — Mike runs the deploy). Commands that change live state on the VM are his to run
  or okay. Nothing leaves this machine.
- In written files, "the second user", never her name; no real details in examples.
