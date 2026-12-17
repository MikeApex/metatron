### 2026-12-17, first (the save-point window W2 run with Mike after midnight: copy, tag, deploy, v2 consent, journal live on six channels; then Phase 1 started ahead of the reset, D68, with workers overnight)

**Incoming:** the 12-16 primer's next step — the save-point window (W2, walkthrough), prompt
`archive/handoffs/2026-12-16-mark3-w2-save-point-walkthrough-prompt.md`. Opus 5.5, Mike present.

**Prep (P1–P4).** The VM was at `522d195`; the ship list matched the prompt exactly. HEAD exported
to a clean folder imported `core.server` and `core.scheduler` (the only missing input was the
password, which lives in the VM's `.env`); journal tests 46/46, qa_sweep 12/12. Mike: commit the
old Build files as rec (`0572f01`), ship everything as rec, and run the window **now** (midnight,
inside both users' quiet hours) rather than at a daytime slot — the 00:15 task sweep is skipped
for one night and catches up; the mail sweep skips quiet hours, so its entry lands after 07:00.

**The window, T0 = 2026-12-16 23:58 UTC.** Mike stopped the units; all three `inactive` by name.
The copy: 1,630 files, 202 MB, `metatron.db` present, no `.faiss` or `credentials.yaml`, both
real users' audio included; sha256 `732a738f…9bc95`, kept at `backups/savepoint/`. Tag
`savepoint-pre-mirror-2026-12-16` → `0572f01`, pushed. Mike deployed: **the server came up, but
`deploy.sh` reported FAILED because both schedulers stayed stopped** — its wildcard restart does
not match units stopped by hand, exactly as the prompt warned. Mike started them by name; all
three active, no restarts. v2 consent registered for both users, all six `ok` at 00:06. App copy
`7e512fa2` saved; the second user's build is the same, installed 11-24 at her onboarding.
**Journal counts after T0:** chat 4, voice 3, attachment 1, tap 1, card approve and result 1
each, calendar changed 1, consent registered 3; no skipped lines, no `WRITE FAILED`. **Owed:**
WhatsApp and location (Mike, 12-17), mail after 07:00, the second user's first message.

**Checks Mike asked for.** The write gate saved "Address as Mr Diamond from now on." under
Interaction Preferences — what he asked for — and recognised the enjoy complaint as handled.
A `calendar_event_deleted` control entry at 00:12 was **Metatron removing its own duplicate** of a
party already on the calendar (the user's copy stands). A `push_fetch_error` was the phone's DNS
failing at 20:03 the evening before, reported at the next app open. Read narrowly (two calendar
and phone entries only, nothing WhatsApp) at Mike's request.

**Believed earlier, wrong:** the plan says the memory index is "rebuilt on restore" — **no script
rebuilds it**, and a missing index makes `core/memory.py` start an empty one, out of step with its
metadata, silently. The save-point document says so; the script is written when a restore is
needed (D55, D58). And the suite run on its own does not prove a test file passes under one
process: `test_input_journal.py` probed every loaded module, and `transformers`' lazy module
imported a missing package. Fixed in the test.

**D68 (Mike, as rec):** phase 1's unattended items that need no schema decision run ahead of the
reset. Rejected: waiting for the reset first — its moves touch records and hooks, not the code
phase 1 changes. Mike leans to Fable's form for the schema sitting (C5), deciding 12-17.

**Overnight (Mike: "go", agents spun off directly, Fable check and reconcile at the end):**
merged 1.7 (`967c125`) and the 1.2 suite (`48e3ac3`, **2,949 passed, 0 failed**); 1.9's three
playbook drafts written to `archive/plans/` — **not `config/playbooks/`, which Mark 1's project
planner globs live**; workers running in worktrees: 1.2 owner accessors and `scripts/` sites
(Sonnet), then three call-site workers; 1.6 the Book (Opus). Red sites (`scheduler.py`) excluded
for a session with Mike. Save-point document: `docs/save_point_pre_mirror_2026-12-16.md`.

**Deployed:** `0572f01` (Mike, in the window). Nothing since. **Cost so far:** ≈$15–25 of this
session, the playbook worker ≈$5; $0 Vertex beyond Mike's handful of test turns.

