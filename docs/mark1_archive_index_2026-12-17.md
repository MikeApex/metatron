# Mark 1 archive index (2026-12-17)

Mark 1's development records were removed from the working tree in the Mark 3 reset on 2026-12-17 and kept under the annotated git tag `mark1-records-2026-12-17`, which points at the commit before the removal. Mark 3's records moved to `docs/mark3/`. Nothing was deleted; this file is how a session finds a Mark 1 record again. Intent: `docs/mark3/mark3_plan_2026-12-14.md` § 5 (rows 5 and 6).

| Want | Command |
|---|---|
| Read one file | `git show mark1-records-2026-12-17:<path>` |
| Restore one file into the tree | `git checkout mark1-records-2026-12-17 -- <path>` |
| List a family | `git ls-tree -r --name-only mark1-records-2026-12-17 -- <dir>` |

## Families under the tag

Counts are files at the tag, from `git ls-tree -r`.

| Family | Holds | Files | Worked example |
|---|---|---|---|
| `archive/plans/` | Mark 1 plans, prompts, reviews, decision docs, 2026-04 to 2026-12 (see moves below) | 177 at the tag; 144 remain under the tag after the moves | `git show mark1-records-2026-12-17:archive/plans/PLAN_revisions_1_2.md` |
| `archive/handoffs/` | Paste-ready prompts written for later sessions | 103 | `git show mark1-records-2026-12-17:archive/handoffs/2026-08-19-clearing-sweep-prompt.md` |
| `archive/security/` | Threat model, security backlog, ZDR evidence and opt-out answers | 6 | `git show mark1-records-2026-12-17:archive/security/threat_model_2026-06-04.md` |
| `archive/testing/` | Testing framework document | 1 | `git show mark1-records-2026-12-17:archive/testing/testing-framework.md` |
| `archive/agent_variants/` | A/B variants of the intake extractor agent file (not production) | 3 | `git show mark1-records-2026-12-17:archive/agent_variants/intake_extractor_both.md` |
| `archive/sessions/` (tracked `.md` only) | Per-session work logs | 121 | `git show mark1-records-2026-12-17:archive/sessions/2026-05-14.md` |
| `archive/backlog_closed_2026-{08..12}.md` | Closed backlog items with the evidence that closed them | 5 | `git show mark1-records-2026-12-17:archive/backlog_closed_2026-12.md` |
| `ROADMAP.md` | Abridged live roadmap: phase gates, freezes, hard-fail criteria. Its § Section 0 and § 3's multi-user gate moved to `docs/binding_privacy_ruling.md` | 1 | `git show mark1-records-2026-12-17:ROADMAP.md` |
| `AGENT_ENHANCEMENTS.md` | Every agent's enhancement backlog, moved out of the agent files 2026-08-27 | 1 | `git show mark1-records-2026-12-17:AGENT_ENHANCEMENTS.md` |
| `.claude/commands/build.md` | The `/build` command (Build's code in `core/build/` stays until Mark 3 phase 4) | 1 | `git show mark1-records-2026-12-17:.claude/commands/build.md` |
| `.claude/agents/build-*.md` | The five Build agents: coherence, implementer, inquiry, librarian, planner | 5 | `git show mark1-records-2026-12-17:.claude/agents/build-planner.md` |

### What moved out of `archive/plans/` (still live, not under the tag only)

1. 29 Mark 3 records moved to `docs/mark3/`. Mapping:
   - `archive/plans/mark3_*` to `docs/mark3/mark3_*` (same name).
   - `constitution_edits_mark3_2026-12-14.md`, `constitution_redline_mark3_2026-12-14.md`, `constitution_mark3_applied_2026-12-14.md` to `docs/mark3/mark3_constitution_{edits,redline,applied}_2026-12-14.md`.
   - `metatron_flow_chart_2026-12-13.md` and `metatron_intent_architecture_discussion_2026-12-11.md` to `docs/mark3/mark3_` + the same name.
2. 4 Build test fixtures moved to `tests/fixtures/build/`: `adversarial_review_build_command_2026-09-24_r{1,2,3}.md` and `inquiry_reference_rsvp_2026-09-17.md`.

The old copies still exist under the tag at their old paths, so the 177 count includes them.

## Not under the tag

| What | Where | Note |
|---|---|---|
| `archive/transcripts/` | In place, gitignored, untouched | Verbatim chat transcripts written by `~/.claude/tools/archive_chats.py`; 507 files at the time of writing |
| `archive/sessions/*.txt` | In place, gitignored, untouched | 16 files |
| Memory archive | `~/.claude/projects/-Users-md-homefolder-Desktop-multi-model-mcp/memory_archive_mark1/` | Created by reset step 8 later on 2026-12-17; it may not exist yet |

## Still in the tree until reset step 9 (2026-12-17)

`archive/log/` (232 files at the tag) and `archive/PROJECT_LOG.md`. At step 9, fragments from 2026-12-11 onward go to `docs/mark3/log/`; the rest stay under the tag only. Check the tag if a path is missing from the tree.

## Backlog snapshot

`DEV_BACKLOG.md` as of the tag: `git show mark1-records-2026-12-17:DEV_BACKLOG.md`. A fresh single intake replaces it later in the reset (step 3). Closed items are in the `backlog_closed_*` row above.

## How to search the tag

```
git grep <term> mark1-records-2026-12-17 -- archive/
git grep -l <term> mark1-records-2026-12-17 -- archive/handoffs archive/plans
```

Results are prefixed `mark1-records-2026-12-17:<path>`; feed the path to `git show` as above.
