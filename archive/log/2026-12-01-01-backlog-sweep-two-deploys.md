### 2026-12-01 (backlog sweep with spare compute: 9 items closed, 20+ fixes in two deploys, Funnel made ready, two Fable passes) — `798f53c` … `102dea9` — **both batches deployed by Mike (VM at `55e6c42`)**

**Incoming state:** the 11-28 walkthrough had left `ranking_v2` live and the false-receipts bug as Now 4 `[DB-1128-02]`. Mike asked for a research sweep of every item into four groups: removable, Claude can do alone, needs Mike (ranked by improvement per minute), and the rest. He then said "proceed as planned", gave his ten decisions, and pushed and deployed twice. Plan, results and both rounds: `archive/plans/backlog_sweep_2026-12-01_opus.md`.

**How it ran.**
- Started from the 11-26 `/backlog deep` and the 11-28 walkthrough, both still current (no code change since), instead of the 5–6 verify workers first proposed; this saved about 1M tokens.
- Read-only VM passes (IAP SSH) supplied the evidence.
- Four worktree workers (Opus): contacts/tasks, sign-out, wisdom retrieval, Funnel readiness.
- One Fable review (9 findings) and one Fable verify (A–F), all fixed and each pinned as a test.
- Live QA over the app's WebSocket frame: 8 turns on `danny_park`, 7 on `mike`, every test reversed. About $0.6 against Mike's $5 cap.

**Closed (evidence in `archive/backlog_closed_2026-12.md`):** forwarding trail, meal logging, CRM digest voiced, calendar place in `location` (live QA), security remainder (redundant with ROADMAP), defer and contact merge (folded into `[DB-1128-02]`), dictation cut-off, calendar guests (Mike: email-only). The 13 Inbox entries and all 23 machine ⚠ signatures were cleared. Filed: `[DB-1201-01..04]`. Open items went from 52 to 47 (ceiling 45); about 10 now close on first ordinary use.

**Built (user-visible):**
- **False "done" replies** are corrected from tool results (`tools/action_receipts.py`). The date rule is log-only.
- **Contacts:** a field can really be cleared, and a defer that names another task is refused.
- **Schedule changes:** a stated change to a standing schedule reaches Logistics by code (2 of 203 real turns detected, both genuine).
- **Blocked days:** a blocked day stays quiet.
- **"Which Marcus?"** answers are remembered.
- **Crowded knowledge:** subjects return relevant facts plus the 5 newest.
- **App and reminders:** sign-out, and the quiet-hours card.
- **Self-filed entries:** a number the user never said is dropped.
- **New contacts:** every new contact gets a card (Mike's decision 2), and an ambiguous person in a task title asks which one (decision 8).
- **Sunday summary:** it now waits for the evening close.
- **Saved replies:** a reply corrected after it streamed is now saved.
- **"Forget that"** works (`retire_wisdom_entries` granted).
- **Tool permissions:** phases 1–3 met.
- **Funnel:** hardening (`core/login_guard.py`, headers, limits) and an assessment in `archive/plans/funnel_readiness_2026-12-01.md`. Verdict: yes once deployed and the admin password is a generated secret.

**Believed true earlier that turned out wrong:**
- **The clarification hold's 3.1% go-live rate was 100% parser noise.** An empty field read the next line (a `SCHEDULE_IMPACT` line or a code fence). It is fixed, and it must be re-measured (12-09) before any go-live.
- **"Two scheduled routing-miss leaks"** were full texts naming a missed specialist, which is the guard working.
- **The meal habit "never ticks"** was wrong; it did tick (and once falsely).
- **My first narrowing of the schedule detector** missed real changes ("swim class has moved to Thursday"), and the verify pass caught it.
- **A blocked day written without `holds`** silently did nothing after the first fix.
- **Corrected replies were believed saved;** on the WebSocket path they never were.

**Rejected:**
- Overriding the reviewed 11-26 design that names the forwarding target.
- Letting the date-receipt rule rewrite replies.
- Switching the clarification hold on.
- Building the complex-chore step plan, suggestion timing and the schedule-change second half without a design.
- Exposing the VM: Funnel is Mike's walkthrough, on the plan for later.

**Mike's VM step owed:** `METATRON_TOOL_PERMISSIONS=enforce`. The command is in the reply.

**Mike's 13 task decisions (Q9)** were recorded as him and verified in `tasks.yaml`: 3 dropped, 2 done, Stretching twice daily, the IRA note added.

