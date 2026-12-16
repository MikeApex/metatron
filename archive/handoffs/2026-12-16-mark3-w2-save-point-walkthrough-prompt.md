Model: Opus 5.5, high effort — a steered session on the live VM with Mike present; nothing in it is Red, and the judgement is in sequencing a live outage, not in code.

# Mark 3 step 0 — the save-point window (W2, walkthrough)

**What this is.** The last act of step 0 (stage). Both users' Metatron is stopped for about half an
hour while a clean copy of all their data is taken and tagged. Then the deploy switches on the
input journal (built and Fable-reviewed 12-16, `9a27d50`, `4a12883`, log § 12-16 third), both
users' acceptance of the v2 consent texts is registered, and every live channel is shown to write
a journal entry. After this window, step 0 is closed and the reset (stage) begins.

**Who does what (C3, hours decision — ruled 12-16, as rec):** Mike stops the services, runs the
deploy, okays each live-state command and makes the live inputs from his phone, present for the
whole transition. Claude Code prepares everything, runs the backup copy, the tag and the app copy,
and does every check. **Mike's time: about 45 minutes in the window, 10 minutes the day before,
and 10 minutes reading the save-point document afterwards.**

**Speaking rule (plan key, 12-16):** plain name first, then the code with its kind — "the
save-point window (W2, walkthrough)".

## Read first
1. `SESSION.md`.
2. `archive/plans/mark3_plan_2026-12-14.md`: the key ("How to read it"); § 4 in full (the
   journal, the consent paragraph, the W2 table and the save-point document); § 15, row W2.
3. `archive/log/2026-12-16-03-mark3-step0-input-journal-built.md` — what the journal records,
   and what the review left open.
4. `docs/INFRASTRUCTURE.md` § the VM, § deploy — for the SSH form and the units.

## Hard limits
- **WhatsApp clean room binds.** Never read journal entries, WhatsApp files, server logs or
  traces for content. Every journal check is `python -m tools.input_journal --counts`, which prints
  counts only. A log check is `grep -c`, a number.
- **Nothing that changes live state on the VM runs without Mike's "go" for that command.** Shell
  commands never prompt in this harness, so the guard is this rule: show the one-liner, say what
  it does, wait. Reads and Mac-side steps run without asking.
- **`./deploy.sh` is Denied.** Mike runs it in his own terminal or lifts the deny himself.
- **Never `sudo` for `scripts/accounts.py`.** It must create files as the services' own user.
- **No real person's details** in any file this session writes: the second user is "the second
  user" and her persona id is looked up, never written into the repo.
- Commits: `git diff` each file before staging, then `git diff --cached --stat` on its own. No
  Co-Authored-By line.

SSH form, used below as `VM "…"`:
`gcloud compute ssh metatron-vm --zone=us-central1-a --project=metatron-ai-499810 --tunnel-through-iap --command "cd ~/multi-model-mcp && …"`

---

## Before the window (Claude Code; Mike answers three questions, about 10 minutes)

Each step opens with four fields: **Decision** · **Flips if** · **In hand** · **Only you**.

**P1. The tree is clean (row 0).**
- **Decision:** whether the other session's uncommitted files go into both tags.
- **Flips if:** a file is still being worked on, or Mike wants it left out.
- **In hand:** at 12-16 close the tree held `.claude/agents/build-inquiry.md`,
  `archive/plans/inquiry_rewrite_2026-09-26.md`,
  `archive/handoffs/2026-12-14-mark3-literature-research-prompt.md` and the four
  `archive/handoffs/2026-09-24-build-phase-*.patch` files. The plan says row 0 commits them.
- **Only you:** a yes to commit them as they are. If yes, diff each file, then commit them by
  name in one commit. `git status --porcelain` must then show no tracked change.

**P2. What the deploy ships.**
- **Decision:** does everything since the VM's commit go live in this window?
- **Flips if:** any of it is not meant for live yet. Then it is reverted before the window, or
  the window waits.
- **In hand:** the VM is at `522d195` (12-11). Since then, these runtime files change:
  - the journal build: `core/server.py`, `core/attachments.py`, `core/consent.py`, `tools/`
    (`input_journal`, `intake`, `intake_whatsapp`, `location`, `day_plan`, `contacts_import`,
    `caldav`, `schedule`, `goals`), `scripts/accounts.py`, the three v2 consent texts;
  - the parallel session's 12-16 persona write-gate fixes: `core/rule_classes.py`,
    `tools/persona.py` (`b8c5aa2`, `7767693`, `7e304ec`), after their final review round;
  - the replay harness under `scripts/mark3_replay/`, which nothing at runtime runs.

  Re-list them at the window with `git diff --stat <VM commit>..HEAD -- core tools static config
  scripts requirements.txt`, reading the VM commit with `VM "git rev-parse HEAD"`. Anything new
  since 12-16 is shown to Mike by name.
- **Only you:** "ship all of it". **Recommendation:** yes. The write-gate fixes passed their own
  review rounds, and holding them back means reverting them by hand.

**P3. The deploy will load.**
- **Decision:** none. This is insurance against an outage that fails to come back up.
- **In hand:** every changed `.py` file parses as Python 3.11 (checked 12-16). `deploy.sh`
  refuses to restart into code that does not import.
- **Only you:** nothing. Claude Code exports `HEAD` to a clean directory and imports
  `core.server` and `core.scheduler` there (deploy rule 4). It runs
  `.venv/bin/python -m pytest -q tests/test_input_journal.py` (46 pass) and
  `bash scripts/qa_sweep.sh` (12/12).

**P4. The time, and the second user.**
- **Decision:** when the window runs.
- **Flips if:** a scheduled job or quiet hours fall inside it.
- **In hand:** Claude Code reads each user's job times (`python3 scripts/vm_read.py --persona
  <p> read list_schedules '{}'` and the default jobs in `core/scheduler.py`) and quiet hours, and
  proposes two 45-minute slots that touch neither. Get the second user's persona id with
  `VM ".venv/bin/python scripts/accounts.py list"`.
- **Only you:** pick a slot, and tell the second user that Metatron is off for about half an
  hour then.

---

## The window

Note the window's start as `T0` in UTC (`date -u +%Y-%m-%dT%H:%M`). Every check below counts
from it.

**Row 2. Stop both users' services.** *(Mike)*
- **Decision:** none. This is what makes the copy clean.
- **In hand:** `metatron-backup.sh` does not stop anything on its own (plan survey fact 9).
- **Only you:** run `VM "sudo systemctl stop metatron-server 'metatron-scheduler@*'"`. Claude
  Code then checks `VM "systemctl is-active metatron-server metatron-scheduler@mike
  metatron-scheduler@<second user>"`. All three must say `inactive`.

**Row 3. The clean copy.** *(Claude Code)*
- **Decision:** none.
- **In hand:** the pull keeps the persona data, the persona config, the baselines, the account
  store and the chat-history database. It omits `*.faiss` (rebuilt on restore),
  `credentials.yaml`, and raw audio for anyone not in its audio list.
- **Only you:** nothing. Run `./scripts/metatron-backup.sh` on the Mac. Copy its output
  (`backups/vm/metatron-vm-latest.tgz`) to
  `backups/savepoint/savepoint-pre-mirror-<date>.tgz`, outside the 7-pull rotation, and record
  `shasum -a 256`. The tarball must list more than 10 files (the script refuses otherwise) and
  must include `data/conversations/metatron.db`.

**Row 4. The tag.** *(Claude Code)*
- **Decision:** none.
- **In hand:** `HEAD` must equal `origin/main`, with no tracked change.
- **Only you:** nothing. Run `git tag -a savepoint-pre-mirror-<date> -m "Mark 3 save point:
  <tarball sha256>"`, then `git push origin savepoint-pre-mirror-<date>`.

**Row 5. The deploy.** *(Mike)*
- **Decision:** none. P2 settled what ships.
- **Only you:** run `./deploy.sh` in your terminal. It pushes, pulls, checks imports, restarts and
  gives a verdict.
- Then Claude Code checks:
  1. `VM "git rev-parse HEAD"` equals the tag's commit.
  2. **Each unit by name:** `VM "systemctl is-active metatron-server metatron-scheduler@mike
     metatron-scheduler@<second user>"`. `deploy.sh` restarts the schedulers by a wildcard,
     which may not match a unit stopped by hand, and its verdict lists only the units it
     matched. A scheduler still `inactive` is started by Mike with
     `VM "sudo systemctl start metatron-scheduler@<p>"`, then checked again.
  3. `/health` answers.

**Row 5a. Register both users' v2 acceptance.** *(Claude Code runs; Mike okays each)*
- **Decision:** none. W1a ruled it 12-16. The code that records v2 arrived with this deploy, so
  registration comes after row 5, never before.
- **In hand:** `seed-consent --text-version v2` adds a v2 record beside each live v1 record.
  Before 12-16 it would have printed "ok" and recorded nothing.
- **Only you:** a "go" for each command:
  - `VM ".venv/bin/python scripts/accounts.py seed-consent mike --scopes base_configuration,correspondence_read,tone_profile --text-version v2 --evidence 'D48, W1a 12-16 (Mike)'"`
  - `VM ".venv/bin/python scripts/accounts.py seed-consent <second user> --scopes base_configuration,correspondence_read,tone_profile --text-version v2 --evidence 'verbal, to Mike, 12-16'"`

  Each scope's line must show `v2` and the status `ok`, not `already`. If the second user's scopes differ from these
  three, stop and ask: register only what she has.

**Row 7. The app copy.** *(Claude Code)*
- **Decision:** none.
- **In hand:** the built debug app, `android/app/build/outputs/apk/debug/app-debug.apk` (built
  11-24, last `android/` commit `417f4c9`), has a sha256 beginning `7e512fa285e94536`. That
  matches Mike's install recorded on 11-25 and 12-15. The version code is always 1, so the hash
  identifies the build.
- **Only you:** one line saying when the second user last installed the app, which is recorded
  as hers.
- Claude Code then copies the app to `backups/savepoint/app-debug-<date>-7e512fa2.apk` and
  records its sha256 and commit.

**Row 8. Every live channel writes a journal entry.** *(Mike makes the inputs; Claude Code counts)*
- **Decision:** whether the save point holds. A channel with no entry is fixed before leaving
  the window, or the journal is rolled back (see below).
- **Flips if:** any channel counts zero.
- **In hand:** 46 offline tests, one per channel and one per deletion path. Nothing has yet run
  on the VM.
- **Only you, from your phone, after T0:**
  1. a typed message;
  2. a voice message;
  3. a photo sent with a message;
  4. a tap on the Today panel, or Done on a notification;
  5. a card answer: ask Metatron to add a calendar event, then approve the card (this also makes
     the next item);
  6. a calendar change, from that event or from moving any event;
  7. an email sent to the connected address;
  8. a location change: tap share-location from somewhere other than your last recorded zone;
  9. one WhatsApp message in a shared chat.
- **The check:** `VM ".venv/bin/python -m tools.input_journal --counts --persona mike --since <T0>"`.
  - Pass: `chat/message`, `voice/transcript`, `attachment/upload`, `tap/*`, `card/approve` and
    `card/approve_result`, `location/zone_change`, and `whatsapp/fact` or `whatsapp/held_back`
    each count at least 1.
  - Mail (`mail/arrived`) arrives at the next hourly sweep, and the calendar (`calendar/changed`)
    at the next calendar read. Both may land after the window. No outage waits for them, but
    this session confirms them before it closes.
  - Also check `skipped_lines: 0`, and
    `VM "sudo journalctl -u metatron-server --since '<T0 local>' | grep -c 'input_journal] WRITE FAILED'"`,
    which must be 0.
- **The second user:** her channels are not exercised live. Once she has used Metatron, her
  counts must show `chat/message`. That is a check before close, not a window step.

**Rollback** (if a user's turn fails, or the journal will not write and cannot be fixed in the
window): `git revert 4a12883 9a27d50`, then Mike deploys. The journal is additive and Mark 1 never
reads it. The tarball and the tag stand: the tag marks the code that was deployed, and the
tarball the data before it.

---

## After the window (Claude Code; Mike reads one document)

1. **Write `docs/save_point_pre_mirror_<date>.md`**, per plan § 4, for Mike to read whole. C3b
   (hours decision) was rejected, so he reads the full document, not one box. It records:
   - the tag, the VM's commit, and the tarball and app paths and hashes;
   - what the copy omits: `.faiss`, `credentials.yaml`, and raw audio outside the audio list
     (so some `voice` entries point at recordings the copy does not hold);
   - how to restore;
   - the revert from intact data (D58, decision) and from lost data (D47 and D57, decisions);
   - **how a revert session reads the journal:**
     - `ts` is UTC;
     - a WhatsApp fact's latest entry per `ref.envelope_id` stands;
     - chat de-duplicates on `ref.exchange_id` where one exists (`/session` entries have none);
     - a redacted entry was taken back, so it is left out;
     - each tombstone's `envelope_ids` are applied to the restored store;
     - control entries (consent, withdrawals, deletions in conversation, share-list changes) are
       applied;
     - a tap with `status: refused` never took effect;
     - `approve` records what was approved, and `approve_result` what happened;
     - queued redactions in `input_journal/.pending_redactions.jsonl` are applied;
   - **account purges** are recorded only in `data/accounts/purge_log.jsonl`, and a revert reads
     it;
   - its cost, and when it retires: four weeks after phase 5's exit, then to the external drive.
2. **Update the plan:** mark W2 and step 0 done in § 1 and § 15. Update `SESSION.md`: step 0
   closed, the VM's new commit, next the reset.
3. **Run `/archive`.**

## Cost
- **Build:** about $8–15 of Claude Code (preparation, checks, the document).
- **Run:** Vertex about $0.05, for Mike's handful of test turns.
- **Ancillary:** the journal's disk, about 1–3 GB per user per year with photos. Checked at
  phase 1's exit.
- **Unseen:** none new.
