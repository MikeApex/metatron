# Session Primer — Personal AI Life Manager (Mark 3)

*Updated: 2026-12-18. Volatile: the handoff paragraph and `## Current state`. Everything below
`## Reference` stays closed unless a session made it wrong. History is in
[docs/mark3/PROJECT_LOG.md](docs/mark3/PROJECT_LOG.md) (generated from `docs/mark3/log/`); Mark 1's
records are under the tag `mark1-records-2026-12-17`.*

## Handoff

**The reset is done** (12-17/18). Mark 1's records are under the tag `mark1-records-2026-12-17`,
Mark 3's in `docs/mark3/`; both CLAUDE.md files are redlined and now bounded by words and bold
spans, not lines (`check_claude_md_claims.py` § 4c); Mike is running his own efficiency pass on
them. **The VM runs Python 3.14 since 12-18 (W24 done), so deploys are unblocked.** **Phase 1:**
bypass routing (1.2) and the Book (1.6) are merged to `main` and **not deployed** — the deploy
is Mike's next step (pre-deploy check 12-18: code only, nothing to change on the VM first). The
backup fix (1.7) is a Mac-side script, live since it merged. **Next sessions, both prompts
written:** the schema sitting (W4,
[prompt](docs/mark3/handoffs/2026-12-18-w4-schema-sitting-prompt.md)) gates 1.3, 1.5 and then 1.8,
the next large unattended overnight build; the first weekly sitting (W13,
[prompt](docs/mark3/handoffs/2026-12-18-w13-first-weekly-sitting-prompt.md); form C15, ruled 12-18)
approves the interview method, which must precede 2.9. **The agent layer stays FROZEN until
phase 4**, except the edits the plan names.

---

## Current state — Mark 3, phase 1 (foundations; invisible to users)

Plan: [mark3_plan_2026-12-14.md](docs/mark3/mark3_plan_2026-12-14.md) (§ 1 the sequence, § 6 phase
1, § 15 the walkthroughs, § 19 what stays open). Step 0 (the save point, W2) and the reset are
closed. Spend caps $150/$225 until both cut-overs.

| Item | State |
|---|---|
| 1.1 schema sitting (W4, walkthrough) | **Next, gates 1.3, 1.5, 1.8.** Hybrid form (C5): live on five hard-to-undo decisions, the other six by number, 1.0–1.25 h. Proposal: [mark3_schema_sitting_proposal](docs/mark3/mark3_schema_sitting_proposal_2026-12-14.md) |
| 1.2 bypass routing | Merged, not deployed. Sweep check that blocks new bypasses still to build; Red `scheduler.py` sites await a session with Mike (W17) |
| 1.3 migration + reverse export | Waits on 1.1 |
| 1.4 database move window (W5) | Waits on 1.3; hours decision C6 pending (raised at the end of W4) |
| 1.5 write ids (journal id on every write) | Waits on 1.1 |
| 1.6 the Book (trace keys, cost per user per day) | Merged, not deployed. Gaps listed in plan § 6 |
| 1.7 backups (online snapshot of each database) | **Live** (a Mac-side script, `scripts/metatron-backup.sh`; its VM step uses the system `python3`, untouched by the Python switch). Proven by real pulls 12-17 08:19 and 12:39 |
| 1.8 restore check | Waits on 1.3, 1.5 |
| 1.9 three playbooks | Drafted and reviewed (`docs/mark3/mark3_playbook_*_draft_2026-12-17.md`). Approval points (C15, 12-18): interview method at the first W13 (before 2.9); social protocols at W9; Sibling's diagnosis at 5.1 |

**VM Python 3.14.11 since 12-18 09:04 (W24 done).** The rollback environment `.venv-311` (3.2 GB;
disk 77%) and the 3.11-compatibility guard go ≈12-25: [DEV_BACKLOG.md](DEV_BACKLOG.md) Now.

**Other live state.**
- **Phone notifications for workers:** Claude Code's own push with Remote Control on when Mike
  steps away. FCM dropped.
- **WhatsApp input:** ON for the first user since 12-15, back-burnered. One phone-side fix session
  (W25, hours decision C17 pending) is in the intake. Clean-room rules:
  [whatsapp-clean-room.md](.claude/rules/whatsapp-clean-room.md).
- **Pending hours decisions (C-codes in plan § 15)** are raised as their work comes up, before its
  walkthrough is written: [mike-time.md](.claude/rules/mike-time.md).
- **Gemini 4 caching change (from 2027-01-12; nothing live affected):** a prompt hook flags any
  Gemini 4 mention until the heavy-model and 2.13 picks are made. Mike's call on the prefix
  hashes is raised before any adoption. The facts:
  [tests-and-spend.md](.claude/rules/tests-and-spend.md) § Adopting or checking a model.
- **Backlog:** [DEV_BACKLOG.md](DEV_BACKLOG.md) is the fresh Mark 3 intake (9 items); the old
  backlog is at `git show ae0bef0:DEV_BACKLOG.md`.

---

## Reference

### Read these first

1. **[Mark 3 plan](docs/mark3/mark3_plan_2026-12-14.md)** — stages, freezes, hard-fail criteria, the walkthrough table.
2. **[Save-point document](docs/save_point_pre_mirror_2026-12-16.md)** — what was frozen at step 0 and how to get back to it.
3. **[Mark 1 archive index](docs/mark1_archive_index_2026-12-17.md)** — how to recover any Mark 1 record from the tag.

Rules and architecture: [CLAUDE.md](CLAUDE.md) (auto-loaded; its index lists the area rules).
Where is X: [CODEBASE_INDEX.md](CODEBASE_INDEX.md). Deploy, recovery, VM, billing:
[docs/INFRASTRUCTURE.md](docs/INFRASTRUCTURE.md). Why something was decided:
[docs/mark3/PROJECT_LOG.md](docs/mark3/PROJECT_LOG.md). Privacy ruling:
[docs/binding_privacy_ruling.md](docs/binding_privacy_ruling.md). Design intent:
[flow chart](docs/mark3/mark3_metatron_flow_chart_2026-12-13.md),
[intent discussion](docs/mark3/mark3_metatron_intent_architecture_discussion_2026-12-11.md),
literature in [docs/research/](docs/research/README.md). Builder's lessons from Mark 1's Build:
[lessons file](docs/mark3/mark3_builder_lessons_from_build_2026-12-14.md).

### What this is

A voice-first personal AI life manager: a director and companion for a human life, not a
scheduler or task manager. Mark 3 replaces the Coordinator, subject specialists, Synthesizer and
Build with Mirror, Sibling, units of capability and Builder, migrated in place; the code and data
layer stays and moves into one database per user. Config owns judgement and policy; code owns
procedure and evidence (D3).

### Quick start

```bash
cd ~/Desktop/multi-model-mcp && source .venv/bin/activate
python core/server.py --persona mike --port 8001
PATH="$PWD/.venv/bin:$PATH" bash scripts/qa_sweep.sh   # the sweep; passing output only under --verbose
python3 scripts/check_claude_md_claims.py   # ceilings (the authority; do not copy the numbers)
python3 scripts/sync_dev_backlog.py         # refresh the backlog (needs the Mac's Tailscale to the VM)
```

Runs on `DEPLOYMENT_MODE=cloud` (Vertex; no Ollama). Local dev, the port-8001 kill, scheduler and
Ollama switchover: [docs/INFRASTRUCTURE.md](docs/INFRASTRUCTURE.md) § Local dev mode. Models:
`config/modules/routing*.yaml` is the only copy.

### Key design decisions

The only list is [CLAUDE.md](CLAUDE.md) → Key Design Decisions.
