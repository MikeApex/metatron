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
| **The data copy** — every unit stopped (23:58 UTC, all three checked `inactive` by name) | `backups/savepoint/savepoint-pre-mirror-2026-12-16.tgz` (Mac, git-ignored; outside the 7-pull rotation in `backups/vm/`) | sha256 `732a738f90f50fc1a00a37855c965db831cb177433a2665e694997e587c9bc95`, 202,272,453 bytes, 1,630 files |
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
   index can be rebuilt by re-embedding it. **No script does that today.** If an index file is
   missing, `core/memory.py` starts a new empty one, which is then out of step with its metadata,
   silently. So a restore must rebuild the index before the services start (§ 3 step 5).
2. **`credentials.yaml`** — each user's mail and calendar passwords. They stay on the VM. If the
   VM itself is lost, each user re-authorises (an app password per mail account, the calendar
   shares as they are).
3. **Raw audio for any persona outside the script's audio list.** Both real users are on the list,
   so their recordings are in the copy. Only test personas' audio is left out — so a `voice`
   journal entry for a real user always has its recording.

## 3. How to restore the copy

There is no restore script, deliberately (D55, D58: it is written when a revert is needed). The
steps it would follow, for the session that writes it:

1. Mike stops `metatron-server` and every `metatron-scheduler@<persona>` on the VM, and checks
   each by name (a hand-stopped scheduler is not matched by `deploy.sh`'s wildcard — seen at this
   window).
2. On the VM, move the live folders aside, never delete them: `data/personas`,
   `config/personas`, `data/baselines`, `data/accounts` and `data/conversations/metatron.db`
   each renamed `*_pre_restore_<date>`.
3. Copy the tarball to the VM, check its sha256 against § 1, and extract it in
   `~/multi-model-mcp` (its paths are relative to the repo root).
4. Copy each user's `credentials.yaml` back from the moved-aside `config/personas/<p>/`.
5. Rebuild each persona's memory index from its `metadata.json` (a small script, written then).
6. Check out the code that matches the data. For the data as it was: the tag. Deploy ships only
   the head of `main`, so the restore session puts the VM on the tag by hand, with Mike.
7. Start each unit by name; check each by name; `/health`; one message from each user.

## 4. Going back — the two cases

**If the data is intact (D58, decision) — the expected case.** Nothing is restored from the
tarball. The tagged code runs on today's data, written back into Mark 1's files by the reverse
export (plan 1.3, built in phase 1). Today's data already holds both sides of every conversation
and every deletion, so nothing is re-entered by hand. Until 1.3 exists, switching back through
`runtime.json` keeps users running. **Cost: about $0.**

**Only if the data is lost (D47, D57, decisions).** Restore the tarball (§ 3). Then:
1. Apply every deletion and withdrawal recorded after the tag (D57) — the journal's tombstones and
   control entries (§ 5), and `data/accounts/purge_log.jsonl`.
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
   same envelope are superseded.
3. **Chat de-duplicates on `ref.exchange_id`** where one exists. `/session` entries have none.
4. **A redacted entry was taken back by the user — leave it out.** It keeps its id, time, channel
   and kind, and has lost `data` and `ref`.
5. **Each tombstone's `envelope_ids` are applied to the restored store**, since the copy was taken
   before the deletion.
6. **Control entries are applied:** consent grants and withdrawals, Google connect and
   disconnect, WhatsApp share-list changes, pair and revoke, deletions made in conversation
   (`calendar_event_deleted`, schedule, goal) and consent registrations.
7. **A tap with `status: refused` never took effect.**
8. **`approve` records what was approved; `approve_result` records what happened.** Read both: an
   approval whose result is a failure did not change anything.
9. **Queued redactions in `input_journal/.pending_redactions.jsonl` are applied** — they are
   deletions that failed once and were waiting to retry.
10. **Account purges are recorded only in `data/accounts/purge_log.jsonl`**, not in any journal.
    A revert reads it, and a purged account is not restored.

**What the journal does not hold:** Metatron's side of a conversation (it holds the user's side
only); anything from before 2026-12-16 23:58 UTC; and mail and calendar in full — they are a
pointer plus what changed.

## 6. Proved at the window, and what is still owed

**Journal entries proved live on the VM (Mike's, counted after T0 = 2026-12-16 23:58 UTC):**
typed message, voice, photo, a tap, an approval card with its result, a calendar change, three
consent registrations. No unreadable lines; no `WRITE FAILED` in the server log. Both users' v2
consent acceptance registered at 00:06 UTC (`ok`, all six). The persona write-gate fix behaved as
intended on both of Mike's test sentences.

**Owed before this window closes** (none needs an outage):
1. a WhatsApp message in a shared chat → `whatsapp/fact` or `whatsapp/held_back`;
2. a location change → `location/zone_change`;
3. a mail at the first hourly check after 07:00 → `mail/arrived`;
4. the second user's first message → `chat/message` in her counts.

**Rollback of the journal itself**, if one of these fails and cannot be fixed: `git revert 4a12883
9a27d50`, then Mike deploys. The journal is additive and Mark 1 never reads it. The tarball and
the tag stand.

## 7. Cost, and when it retires

- **Storage:** 202 MB plus a 6 MB app on the Mac. Restic carries `backups/` to the external drives.
- **Run cost:** none.
- **Retires four weeks after phase 5's exit (Mike, 12-14).** The tarball then goes to the
  external drive, offline and never used, as the v2 consent texts say.
