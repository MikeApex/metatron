# Closed Backlog Archive — 2026-12

**Items closed in December 2026, with the evidence that closed them.** Rolls monthly; the
previous file is [`backlog_closed_2026-11.md`](backlog_closed_2026-11.md).

**Search this before re-filing anything.** A closed item is removed from
[`../DEV_BACKLOG.md`](../DEV_BACKLOG.md) entirely — this is where its proof lives.

---

## 2026-12-11 close-out reads (Opus 5.5; Mike: "clear out what you can without my involvement")

VM at `522d195` (Mike's deploy, 12-11); every read was read-only over IAP SSH using the existing
`--report` readers and direct reads of persona files.

### ✅ `[DB-1126-05]` First interviews were meant to show the interviewer what was said and not kept

Closed on its own condition. `tools.capture --report --persona iva`: **`goals_interviewer:
extractor ran on 21 of 21 eligible turns`**, with the window open since 12-03 (21 measured turns,
holdouts drawn until 12-17). The bare-`on` fix (`2dab715`) works in production.

### ✅ `[DB-1125-01]` "Want me to start a list?" offers and the self-filed entries

- **Self-filed entries are right:** 11 rows since 12-01 (`capture/derived.jsonl`, each read
  beside its quote). 10 are things Mike said, in the right log, with no invented value — a
  dinner, two backlog notes, a vitamin, two sleep entries, a party, a stretch, and Lindt
  chocolates to both the shopping and gift-ideas lists. One is doubtful: "there's just the one
  left" (12-01) was filed as a Pepsi Max *meal*, which reads like an inventory remark rather than
  a drink. No bare number was invented; the 12-01 code fix is deployed.
- **The offer cannot be measured yet, and the detector is not dead.** Only 2 offers ever, both
  tests. The categories that crossed the bar ("wine liked" ×5, "garden bird seen" ×3) were all
  written within three minutes on 11-22, which was the build's own test seeding. Since then no
  real uncategorised category has recurred 3 times in 30 days (the most is "podcast" ×2). The
  detector is on (`noticed_logs: ask`), and it raised both test offers correctly.
- **Why closed rather than pushed:** the event is rare by design, because most facts find a kind.
  How often users would accept an offered list is now a question for the redesign's intake work
  (`archive/plans/metatron_intent_architecture_discussion_2026-12-11.md` § 7 item 7).

## 2026-12-01 backlog sweep (Opus 5.5; Mike: "leave items that are old ideas but haven't phased out. Everything else can go.")

Plan and per-item evidence: [`plans/backlog_sweep_2026-12-01_opus.md`](plans/backlog_sweep_2026-12-01_opus.md).
The VM was at `4442922` for every read below; all reads were read-only (IAP SSH, grep/count and
the existing `--report` readers).

### ✅ `[DB-0902-05]` Forwarded email lost its forwarding trail

Closed on live evidence. Since the 11-26 build was deployed:
- 88 of `mike`'s and 52 of Iva's intake records carry non-empty original recipients.
- Sampled by domain, `mike`'s recipients resolve to his personal Gmail (91), which is the real
  first recipient.

The list also names the receiving Metatron mailbox (88). That is the reviewed 11-26 design
(`tests/test_forward_recipient_trail.py`: "auto-forward chain also names the forwarding target"),
so it was left as is.

### ✅ `[DB-1126-07]` The instructions-to-code build's four follow-ups

- §1: the last open check, the Pattern Miner report, arrived (`insights/2026-11-29.json`, 09:01,
  scheduler journal 11-29 09:00 `firing weekly_pattern_miner`).
- §2: `session_shape_baseline.py --since 2026-11-24 --until 2026-12-01`: clarifications on 3.1% of
  user turns (7 of 224), under the 5% go-live bar; 0 of 200 replies lossy. **Not closed, and the
  "carried out by this sweep" first written here was wrong.** The plan's second go-live criterion
  is Mike reading a sample of the flagged questions on the VM (Stage 2 plan § 1 M7). The
  capture-fidelity precondition was built in this sweep, inert until the flip. §2 stays in
  `DEV_BACKLOG.md` as `[DB-1126-07]`, Decisions.
- §3: the ~$4 clinical safety run is owned by `ROADMAP.md` § 0's before-Alpha re-run. It was a
  duplicate here.
- §4: passed 11-28 (only `mike.md:18`, which agrees with Synth).

### ✅ `[DB-0804-02]` Security hardening remainder

Redundant with `ROADMAP.md` § Track B, which already records the following:
- B4's chain limit is enforced in code (`core/orchestrator.py:4859-4876`, Stage 2).
- The open degradation paths are Ollama-unavailable, retry and partial fan-out.
- B1b/B3 are gated on E1.

### ✅ `[DB-1029-15]` "Don't show me this until Monday" → merged into `[DB-1128-02]`

The defer stamp mechanics passed live 11-28 (`eligible_from`, `deferred` history). The failure,
a no-match request applied to a different task, is `[DB-1128-02]` item 1.

### ✅ `[DB-1029-02]` Updating a contact erased the rest of it → merged into `[DB-1128-02]`

The data-loss fix passed live 11-28: both of Iva's addresses were kept (`other_emails`). Two
things are left, and both are `[DB-1128-02]`:
- the duplicate `social.work_email` can't be removed while `write_contact` can't clear a field;
- the false "failed" reply.

### ✅ `[DB-1029-03]` Daily meal logging — the midday check-ins never happened

Closed on live evidence. The habit exists (created 11-28, `every: day, times: 3`). Unprompted
reports were recorded as completions:
- 11-30, `update_task done ob_261128_b2d6a9@2026-11-30` on "…second cup of tea for breakfast";
- 11-30, a second completion on the lunch report.

One false completion on 12-01 ("I haven't had anything yet") moved to `[DB-1128-02]` as a
wrong-write instance.

### ✅ `[DB-0827-03]` The CRM sweep owed its first voiced morning digest

Voiced: the 11-19 morning brief (seq 001, proactive) says *"There are 40 contact suggestions
queued whenever you want to review them"*. Mike worked the queue on 11-28 (07:00, "going through
40 odd contact items one by one"). The sweep still files proposals daily (12-01: 2 filed,
2 rejected).

### ✅ `[DB-1029-14]` Dictated messages sometimes cut off

- Raised by Claude Code, not Mike.
- Mitigated by the voice tray (`54222c0`), which shows each snippet before Send.
- No report since 10-22.
- Reopen on a report from Mike, with whether he had paused or was mid-word.

### ✅ Inbox, 12-01 / 11-30 — eleven entries triaged

- **Contact writes and approval-card consistency** (×4, 12-01) → `[DB-1128-02]`. The card half
  is Mike's decision 2 in the sweep.
- **Skip with a reason** (12-01) → `[DB-1201-02]`.
- **Nothing before 09:30, family time** (×2, 12-01) → `[DB-1126-03]`.
- **A blocked day still nudged** (×3, 11-30) → `[DB-1201-01]`.
- **"Finalize and send Founder's Associate job posting"** (11-30) is removed. It is Mike's own task,
  misfiled from his "App development backlog" list, and not Metatron work.

The two birthday-greeting entries stay in the Inbox pending Mike's decision 6.

### ✅ Machine log — all 23 ⚠ signatures deleted

Grouped in the sweep note at the head of `## Machine log` and in the plan § A-1.6.
`.dev_backlog_seen` keeps them from being re-added.

### ✅ `[DB-1029-10]` A calendar event put the place in the title and called the user "user"

Closed on a live pass, 2026-12-01. QA sent as `mike` (authorised): "put lunch with Alex Tester at
Dishoom King's Cross on Thursday 10 December at 1pm". The trace shows `write_calendar_event` with
`location: "Dishoom King's Cross"`, the title "Lunch with Alex Tester", and success. The event was
deleted in the next turn (trace: `delete_calendar_event` uid `85bec372…`, success). The 11-26 fix
was a missing `location` parameter (`c193243`). The leave-for row was not observed, because the
test event was removed before its day.

### ✅ `[DB-1126-08]` Calendar guests never appear on Mike's own event — closed by decision, 2026-12-01

Mike, decision 3, "as rec": stay email-only. Invitations already reach Iva by email
(`send_calendar_invite`, `METHOD:REQUEST`). Showing the guest on Mike's own Google event needs the
Google Calendar API over OAuth, and under Testing status that forces a re-sign-in every 7 days —
the wall that reversed the Contacts integration on 08-08. Not worth app verification. Reopen only
if guest status becomes something Mike needs to see.

### ✅ Inbox, 11-30: birthday greetings (×2) → `[DB-1201-03]`; festivities (Mike, 12-01) → `[DB-1201-04]`

## 2026-12-02 — closed at the post-deploy live test's close-out (Opus 5.5)

- **[DB-1126-09] Agents can still use tools they were never granted: permissions run in warn mode,
  so a denial is recorded and the call goes ahead anyway.** `TOOL_PERMISSION_MODE` defaults to
  `warn` (`core/orchestrator.py:3032`); the block is at `:3152`, after `_record_tool_denial`
  (`:3040-3060`), which emits a `TOOL_DENIED` quality event deduped per (agent, tool) — those reach
  this file's machine log and are phase 1's input. **Why it was left open (Mike):** warn mode was
  chosen so enforcement would not hold up other work, and so the denials would show which
  disallowed tools agents actually need. **Phases (Mike, 11-18):** (1) survey the denials since
  2026-08-03 — per agent/tool pair, grant it (a tool named in an agent file is a specification) or
  drop the reference; (2) correct both routing files at parity (Amber, not delegated), clean
  `python3 scripts/check_agent_tools.py`, deploy; (3) a warn-mode window Mike sets (suggest 7 days)
  with zero new denials, plus a test that `enforce` refuses a denied call and runs a granted one;
  (4) set `METATRON_TOOL_PERMISSIONS=enforce` on the VM and watch; rollback is unsetting it.
  Model: Opus 5.5.
  **12-01: phases 1–3 are met; only phase 4, Mike's switch, is left.**
  - **Phase 1:** the VM's 15 `TOOL_DENIED` pairs all date 08-03 → 08-28. 13 are granted now by
    the 08-28 rulings (`bfbdbb5`). The two `read_archive` pairs are no longer named by
    Finance/Logistics.
  - **Phase 2:** `check_agent_tools.py` is clean (0 not-granted, 0 unbuilt).
  - **Phase 3:** the dedup is per process and every deploy restarts it, so three months of
    restarts with **zero new denials** is the window, met. `tests/test_tool_permissions_enforce.py`
    4/4 proves enforce refuses an ungranted call and runs a granted one, and that warn is
    unchanged.
  - **Phase 4 (Mike):** set `METATRON_TOOL_PERMISSIONS=enforce` for the server on the VM, then
    watch a day of `[tool_permissions]` journal lines. Rollback is unsetting it.
  **Mike, 12-01: as recommended — enforce.** His VM step is in the 12-01 sweep reply.
  **Enforce ON since 2026-12-01 19:09 (Mike).** Verified on the VM: the `.env` line is present,
  the server and both schedulers restarted at 19:09:43, the scheduler processes carry it, and the
  server resolves `enforce`. Zero `[tool_permissions]` refusals in the turns since, including the
  QA turns that used the new forget tool. **Closes on:** a day of ordinary use with no refusal
  (`journalctl … | grep tool_permissions`). Rollback: remove the line and restart.
  `due: 2026-12-03`
  @kind: feature
  *raised by Mike 2026-11-18 (prompt-audit session) · triaged to Later 2026-11-26*
  **CLOSED 2026-12-02 — met.** VM journal (`metatron-server` + `metatron-scheduler@*`) since
  2026-12-01 19:09: **0** `tool_permissions` lines, across the 12-02 07:31 brief, the scheduled
  planner/judge runs, Mike's own turns 09:46–10:46 and six QA turns 11:26–11:35 (log § 12-02
  second). `METATRON_TOOL_PERMISSIONS=enforce` still in the VM `.env` after the 11:19 deploy
  restart. Rollback unchanged: remove the line and restart.
