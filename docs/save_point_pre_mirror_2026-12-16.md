# The Mark 3 save point — 2026-12-16 (step 0, the save-point window W2)

**What this is.** The record of the copy taken of both users' Metatron just before the input
journal went live, and how to go back to it. Written for Mike to read whole (C3b, hours decision,
rejected: no summary box). Plan § 4 says what it must hold.

**What a user noticed:** about 20 minutes with Metatron off, after midnight, inside both users'
quiet hours (23:58–00:05 UTC). Nothing else changed for them except that everything they now put
in is also kept in their input journal.

---

## 1. What was captured, and where

| Thing | Where | Identity |
|---|---|---|
| **The data copy** — every unit stopped (23:58 UTC, all three checked `inactive` by name) | `backups/savepoint/savepoint-pre-mirror-2026-12-16.tgz` (Mac, git-ignored; outside the 7-pull rotation in `backups/vm/`) | sha256 `732a738f90f50fc1a00a37855c965db831cb177433a2665e694997e587c9bc95`, 202,272,453 bytes, 1,630 tar entries (176 of them folders) |
| **The code tag** | `savepoint-pre-mirror-2026-12-16` (annotated, pushed) | points at `0572f01`; its message carries the tarball's sha256 |
| **The code the VM ran before** | `522d195` (12-11) | — |
| **The code the VM runs after** | `0572f01` — equals the tag (checked on the VM after the deploy) | — |
| **The app** | `backups/savepoint/app-debug-2026-12-16-7e512fa2.apk` | sha256 `7e512fa285e94536f5d6b6d4c1f750e403346115bcdd51acd07f005c17b35989`, built 11-24 from client commit `417f4c9`. `versionCode` is always 1, so the hash is the identity |
| **Each user's build** | Mike: `7e512fa2` (installs recorded 11-25, 12-15). The second user: `7e512fa2`, installed 11-24 at her onboarding (log § 12-15 third) | — |

**The copy holds:** `data/personas/` (every persona's data, logs, journals, traces, memory
metadata, CRM, audio for both real users), `config/personas/` (persona config, including Mike's
hand-copied, git-ignored folder), `data/baselines/`, `data/accounts/` (the account store and
`purge_log.jsonl`) and `data/conversations/metatron.db` (chat history). It was taken with the
script as it stood at the tag; the snapshot hardening (plan 1.7) was merged after it.

**The tag holds** every tracked file, including the Build work committed at row 0 (`0572f01`:
the Inquiry rewrite and the four 09-24 patches). Not in any tag (survey fact 9):
`archive/transcripts/` and `archive/sessions/*.txt`, both git-ignored, both on the Mac only.

## 2. What the copy omits

1. **`*.faiss` — the memory index.** `metadata.json` beside it holds every entry's text, so the
   index can be rebuilt by re-embedding it. **No script does that today.** Worse than "out of
   step": with the index missing, `core/memory.py` never reads `metadata.json` — search returns
   nothing, and **the first memory write after a restore overwrites `metadata.json`, erasing every
   entry's text** (checked in a temp folder: 5 entries became 1). So the rebuild must run before
   any service starts (§ 3 step 5), and must produce exactly one vector per entry, in order, or
   the loader truncates the metadata to match.
2. **`credentials.yaml`** — the mail and calendar app passwords of users who connected in the
   app. They stay on the VM; if it is lost, those users re-authorise. **Mike's passwords are not
   there:** they are inline in his `caldav.yaml` and `email.yaml` (`core/connections.py`, "Mike's
   inline passwords keep working"), so **this copy carries them in plaintext** — a reason the
   tarball is kept off any shared drive, and one more thing its retirement must remove (§ 7).
3. **Raw audio for any persona outside the script's audio list.** Both real users are on the list,
   so their recordings are in the copy. Only test personas' audio is left out — so a `voice`
   journal entry for a real user always has its recording.

## 3. How to restore the copy

There is no restore script, deliberately (D55, D58: it is written when a revert is needed). The
steps it would follow, for the session that writes it. **These cover an in-place restore on a
VM that survived;** a lost VM is § 3a.

1. Mike stops `metatron-server` and every `metatron-scheduler@<persona>` on the VM, and checks
   each by name (a hand-stopped scheduler is not matched by `deploy.sh`'s wildcard — seen at this
   window).
2. On the VM, move the live folders aside, never delete them: `data/personas`,
   `config/personas`, `data/baselines`, `data/accounts`, and `data/conversations/metatron.db`
   with any `metatron.db-journal`, each renamed `*_pre_restore_<date>`. **Copy the moved-aside
   folders off the VM straight away** — the daily pull names only the live paths, so from this
   moment the only copy of everything since the tag (the input journal, post-tag audio and
   attachments) is outside every backup.
3. Copy the tarball to the VM, check its sha256 against § 1, and extract it in
   `~/multi-model-mcp` (its paths are relative to the repo root).
4. **Copy each user's `input_journal/` folder, and post-tag `audio/` and attachments, from the
   moved-aside tree into the restored one.** The copy predates the journal, so without this § 5's
   paths and the `--counts` command read nothing.
5. Copy each user's `credentials.yaml` back from the moved-aside `config/personas/<p>/`.
6. Rebuild each persona's memory index from its `metadata.json` (a small script, written then;
   § 2 item 1 says why this must precede any start).
7. **Before any service starts, apply what was taken back after the tag** (§ 4 "data lost",
   step 1): the copy restores `accounts.json` (a purged or disabled account could sign in; a
   changed password reverts), each `consents.json` (a withdrawn consent is live again, and the
   v2 registrations of 00:06 are absent), `devices.json` (a revoked phone works again) and the
   mail and calendar settings the schedulers sweep with. Re-register v2 consent as at the window.
8. Check out the code that matches the data. For the data as it was: the tag. Deploy ships only
   the head of `main`, so the restore session puts the VM on the tag by hand, with Mike.
9. Start each unit by name; check each by name; `/health`; one message from each user.

## 3a. If the VM itself is lost

The pull never held these, so a rebuilt VM needs them from elsewhere or afresh: `.env`,
`vertex-key.json`, `certs/`, the systemd unit files (all in `docs/INFRASTRUCTURE.md`'s rebuild);
`data/fcm_tokens.json`, `data/push_subscriptions.json` and `data/push_outbox.json` (**phones get
no notifications until each app re-registers**); `data/auth/`, `data/system/`,
`data/diagnostics/`, `data/build/`. There is then no moved-aside tree to keep: the input journal
is only as new as the last daily pull, and deletions after that pull are unknown.

## 4. Going back — the two cases

**If the data is intact (D58, decision) — the expected case.** Nothing is restored from the
tarball. The tagged code runs on today's data, written back into Mark 1's files by the reverse
export (plan 1.3, built in phase 1). Today's data already holds both sides of every conversation
and every deletion, so nothing is re-entered by hand. Until 1.3 exists, switching back through
`runtime.json` keeps users running. **Cost: about $0.**

**Only if the data is lost (D47, D57, decisions).** Restore the tarball (§ 3). Then:
1. Apply every deletion and withdrawal recorded after the tag (D57) — the journal's tombstones and
   control entries (§ 5), and `data/accounts/purge_log.jsonl` — **before any service starts**
   (§ 3 step 7).
2. Keep the chat history from before the restore aside (§ 3 step 2 does this).
3. A Claude Code session reads the journal after the tag, beside that chat history, and re-enters
   what matters into Mark 1's stores through their owners. **This is a judgement pass, not a
   replay.** Mike checks a sample.

**Cost: one Claude Code session, about $30–80 per month of journal.**

## 5. How a revert session reads the journal

The journal is `data/personas/<p>/input_journal/<date>.jsonl`, one entry per line, format `v: 1`
(`id`, `ts`, `channel`, `kind`, `test`, `origin`, `ref`, `data`). A count, never content, is
available on the VM with `.venv/bin/python -m tools.input_journal --counts --persona <p> --since
<UTC>`. Rules for reading it:

1. **`ts` is UTC.**
2. **A WhatsApp fact:** the latest entry for each `ref.envelope_id` stands; earlier ones for the
   same envelope are superseded. **`missed` entries carry an empty `envelope_id`** — each stands
   alone; never collapse them into one.
3. **Chat de-duplicates on `ref.exchange_id`** where one exists. `/session` entries have none.
4. **A redacted entry was taken back by the user — leave it out.** It keeps its id, time, channel
   and kind, and has lost `data` and `ref`.
5. **Each tombstone's `envelope_ids` are applied to the restored store**, since the copy was taken
   before the deletion. A tombstone matched by text or by a whole channel carries no ids of what
   it removed: apply it through its control entry (rule 6).
6. **Control entries are applied:** consent grants and withdrawals, Google connect and
   disconnect, WhatsApp share-list changes and `whatsapp_delete_all`, pair and revoke, deletions
   made in conversation (`calendar_event_deleted`, schedule, goal) and consent registrations.
7. **A tap or proposal-card answer whose status starts `refused:` never took effect.** A status
   of `error` means the outcome is unknown.
8. **`approve` records what was approved; `approve_result` records what happened.** Read both.
   **`unknown_or_failed` does not mean nothing happened:** it is also written when execution
   raised after the action ran, so an email may have been sent. An `approve` with no result is
   unknown too. Check the effect before re-doing either.
9. **Queued redactions in `input_journal/.pending_redactions.jsonl` are applied** — they are
   deletions that failed once and were waiting to retry.
10. **Account purges are recorded only in `data/accounts/purge_log.jsonl`**, not in any journal.
    A revert reads it, and a purged account is not restored.

**What the journal does not hold:** Metatron's side of a conversation (it holds the user's side
only); anything from before 2026-12-16 23:58 UTC; mail and calendar in full — they are a pointer
plus what changed; and the coordinates of a place approved after the tag (an approval's arguments
are kept without them), so such a place is re-entered by asking the user.

## 6. Proved at the window, and what is still owed

**Journal entries proved live on the VM (Mike's, counted after T0 = 2026-12-16 23:58 UTC):**
typed message, voice, photo, a tap, an approval card with its result, a calendar change, three
consent registrations. No unreadable lines; no `WRITE FAILED` in the server log. Both users' v2
consent acceptance registered at 00:06 UTC (`ok`, all six). The persona write-gate fix behaved as
intended on both of Mike's test sentences.

**The window closed 2026-12-17 13:30 UTC (Mike, as rec).** The four checks owed at the window,
by count since T0 (counts only):
1. **WhatsApp — passed.** A message in a shared chat → `whatsapp/fact` 1 (13:24 UTC), once the
   app was opened: the phone's batch does not send on its own (plan § 5 step 3).
2. **Location — carried.** A ping reached the server (13:2x UTC) but in the zone already
   current, so correctly no entry. Owed: one message sent from outside the current zone →
   `location/zone_change` 1. A one-line check at the next weekly sitting.
3. **Mail — passed.** `mail/arrived` 10 for Mike, 7 for the second user, by 12:00 UTC.
4. **The second user's first message — carried.** Her journal writes (mail, calendar, three
   consent registrations) and the chat path is shared code proven on Mike's account; her
   `chat/message` count is a one-line check at the next weekly sitting.

`skipped_lines` 0 for both users; `WRITE FAILED` 0 in the server log since T0.

**Outage inside the window, 12-17 10:14–13:15 UTC:** the VM's Tailscale node key expired, so no
client reached the server (last request 09:22). Scheduler jobs ran on. Mike re-approved the node
and disabled its key expiry; same name and address. Not a journal fault.

**Rollback of the journal itself**, if one of these fails and cannot be fixed: `git revert 4a12883
9a27d50`, then Mike deploys. **It is not purely additive:** the revert also restores attachments'
30-day expiry, so the next upload deletes every stored attachment older than 30 days, and it
removes the erasure path while journal files already written stay on disk and in backups,
unredacted by later deletions. So a rollback keeps the expiry removal (`RETENTION_SECONDS = None`)
and either keeps redaction or deletes the journal files with it. Mark 1 never reads the journal.
The tarball and the tag stand.

## 7. Cost, and when it retires

- **Storage:** 202 MB plus a 6 MB app on the Mac — **and in every daily encrypted archive**
  (`scripts/daily-backup.sh` excludes only the dated pulls), about 6 GB across the 30 kept, plus
  Restic's history (12 monthly).
- **Run cost:** none.
- **Retires four weeks after phase 5's exit (Mike, 12-14).** The tarball then goes to the
  external drive, offline and never used, as the v2 consent texts say. **Retiring it also means
  removing it from the daily archives and Restic history**, or it stays in use as a copy — and it
  carries Mike's mail and calendar passwords (§ 2 item 2).
