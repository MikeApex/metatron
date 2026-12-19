# Development Backlog — Mark 3 intake

**Snapshot of the old backlog:** the file as of tag `mark1-records-2026-12-17` is
`git show mark1-records-2026-12-17:DEV_BACKLOG.md`; it changed once after the tag (`ed034c4`), so the
complete last version is `git show ae0bef0:DEV_BACKLOG.md`, the last commit before this replacement. Everything not listed here waits there for the
post-build chat (D25). What became a phase 2 test, or closed, is not an intake item: see
[plan § 5 step 3](docs/mark3/mark3_plan_2026-12-14.md). Closed items go to `docs/mark3/backlog_closed_YYYY-MM.md`; Mark 1's: `git show mark1-records-2026-12-17:archive/backlog_closed_2026-12.md` (and `-08` to `-11`).

Refresh with `python3 scripts/sync_dev_backlog.py`. Markers: `@waiting: <event>`, `@session: <question>`,
`@kind: bug|feature|chore`, `` `due: YYYY-MM-DD` ``. **No item is acted on from its own description:** open it
against current code first. Priority is Mike's call; an item that needs his hours is put to him first (D65).

## Inbox

*Machine-written from what Mike said on the VM. Triage entries out into `## Now` or `## Later`, rewritten, and delete them from here.*

## Now

*Dated, then waiting for capacity after the build.*

- **The 3.8 Flash price doubles on New Year's Day, and the promotion credit may not stop** `[DB-0901-02]` · `due: 2027-01-01` · `@kind: chore` — a 10-minute check after 01-01 that the credit has stopped in the billing export (Chorus's rates were already set 12-11). Mark 3: pre-0 / reset. Hours decision C19 pending: put it to Mike first.
- **The monthly bill once the promotion ends (the January billing read)** · `due: 2027-01-10` · `@kind: chore` — a confirmation only; estimated $102–121 on 12-14, caps raised to $150/$225 (`docs/mark3/mark3_billing_projection_2026-12-14.md`). Mark 3: 01-10. Hours decision C19 pending: put it to Mike first.
- **Clean up after the VM's Python switch: the old 3.11 environment (3.2 GB, disk 77%) and the 3.11-only guard** · `@kind: chore` · dated: ≈2026-12-25. **The switch is DONE (Mike, 12-18 09:04):** the VM runs 3.14.11 in `.venv` (relocatable, from `~/uvtool/bin/uv`); 17 min of journal clean — no errors, no restarts, both users served, scheduler jobs ran. **Left:** (1) after a week with no rollback, remove `~/multi-model-mcp/.venv-311` on the VM (Mike runs or okays it: live state); (2) retire the f-string guard in `tests/test_goal_walkthrough_fixes.py` and the 3.11-compatibility line in `CLAUDE.md` § Coding Conventions; (3) add a Mac/VM Python version check to `qa_sweep.sh`, so the two cannot drift apart again silently. Rollback until (1): stop the three units, `mv .venv .venv-next && mv .venv-311 .venv`, start. Prep record: the VM's `~/py_upgrade_prep_2026-12-17.log` and log fragment `2026-12-17-06`; the original recipe: `git show mark1-records-2026-12-17:archive/handoffs/2026-11-26-goal-walkthrough-fixes-live-tests-prompt.md` § Python upgrade.
- **WhatsApp does not run by itself on the phone, and its link screen looks frozen while it works** `[DB-1126-02]` folded in · `@waiting: capacity after the build` · `@kind: bug` — one phone-side fix session (Opus; needs a USB cable): (1) the nightly job never starts on its own (diagnose with `adb dumpsys jobscheduler`); (2) a run started from the app can stall when the screen goes off; (3) "should have come up": WhatsApp has no Share for a text message and Metatron's share target closes without a post (diagnose with `adb logcat`; likely redesign: a paste box on the WhatsApp screen); (4) the live feed cannot place a chat until the first real night after it is ticked; (5) the screen does not show the live feed's drop counts; (6) the link screen sits at "Reading your chats…" with no progress and "Dry run now" shows a 2 s toast then nothing. Workaround: open Metatron once a day. Mark 3: by phase 2's sample chats (2.12). Hours decision C17 pending: put it to Mike first.
- **Phone notifications arrive as a textless "You have a message"** `[DB-1126-01]` · `@waiting: capacity after the build` · `@kind: bug` — 181 of 228 pings since 10-29 fell back to the generic notice (`UnknownHostException` on the phone). Openings arrive as notifications, so fixed before Mike's cut-over. Mark 3: before 3.1.
- **A sender is not a category (Mike ruled this four times in one sitting): the lesson for phase 2's capture design** `[DB-0905-01]` · `@waiting: capacity after the build` · `@kind: chore` — the same sender is logistics one time and action-required the next, so rules by sender cannot be the capture design; carry the ruling into 2.x capture, not a Mark 1 fix. Mark 3: phase 2.
- **The second user's answers to her two setup questions (asked 12-15 20:45) are unread** · `@waiting: capacity after the build` · `@kind: chore` — read them on the VM (log § 12-15 third); no id exists. Mark 3: phase 1 close.

## Later

*Pointers only.*

- **Metatron's ideal customer profiles are undefined** (the ICP chat) · `@session: a fresh chat with Mike` · `@kind: chore` — pre-alpha is personal use, alpha is friends and family; the ICP sets build order, not design priorities. Not a blocker (plan § 12 item 6). Mark 3: phase 7.
- **The app has no way to sign out; a shared device keeps the previous user's sign-in** `[DB-1029-11]` · `@kind: feature` — needs a server route to clear the cookie and an APK rebuild. Mark 3: phase 6 (D55).

## Machine log

*What the runtime noticed about itself; collapsed by signature, ⚠ at ×3. Never hand-edited.*
- **[a specialist missed a signal it should have caught]** Coordinator missed routing the Sam Hubbard invoice reminder to Finance and Relationships; the user message 'Reminder to invoice Sam Hubbard in the new year for outstanding hours.' required Finance (invoicing) and Relationships (Sam Hubbard).  
  `2026-12-18T12:32:41.650657Z`

- **[user corrected a prior turn]** [from iva] User corrected a misheard voice recording regarding diabetes supplies, stating she does not have diabetes, and asked about the weather forecast for today.  
  `2026-12-18T10:01:54.585914Z`

- **[a specialist missed a signal it should have caught]** [from iva] Coordinator failed to parse user turn 'We're going to Kew Gardens... stop' cleanly in the previous message, leading to a ROUTING_MISS. User is now answering the assistant's follow-up about Anna's age ('She's turning 4').  
  `2026-12-18T07:48:44.868943Z`

- **[a specialist missed a signal it should have caught]** [from iva] Coordinator failed to parse user message containing transit monitoring, place references, and gift search; routed to wrong or insufficient specialists.  
  `2026-12-18T07:40:09.142329Z`

- **[user corrected a prior turn]** User corrected name preference from 'Mani' or similar misheard context back to 'Mike', explicitly stated passport/check-in is for Iva's mom Mariya who usually handles it, and noted FedEx package to Beca was mailed yesterday.  
  `2026-12-17T15:55:11.915668Z`

- **[already applied by the tool]** User requested to go back to being addressed as Mike instead of Mr Diamond; updated Interaction Preferences in persona file.  
  `2026-12-17T13:37:50.596832Z`

- **[user corrected a prior turn]** User corrected name from Mike to Mikkel Shiffman Borggren / clarified passport check-in is for Iva's mom Mariya  
  `2026-12-17T13:36:13.169662Z`