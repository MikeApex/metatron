Model: Opus 5.5, high effort — the build. The review is Fable 5.2, spawned fresh by this session
(plan § 4: the journal is the users' transcript, and its completeness is the whole save point).

# Mark 3 — step 0's build: the input journal and the v2 consent files

**What this is.** Mark 3 Pre-0 is closed (log § 12-16 second). Before Mike's save-point window
(W2), two things must exist: **the input journal**, an append-only record of everything each user
puts into Metatron, which becomes the save point's guarantee that nothing said after the tag is
lost (D47), and **the three v2 consent files**. This session builds both, gets the journal an
independent Fable 5.2 review, fixes what it finds, and commits. **It does not deploy.** The
journal must not go live before the tag, so it ships inside W2's own deploy (plan § 4 row 5).

**Mike's time: none until the result (global CLAUDE.md § The Developer's Time).** He was not asked
to supervise this. Run it unattended and end with **one result for him**:
- what the journal now records, per channel;
- what the review found and what was fixed;
- what W2 needs from this build.

If a real decision comes up (the plan does not resolve it, and it would change what users are
promised), stop and put it to him with options, a trade-off and a recommendation. Anything else
you decide yourself and report.

## Read first (in this order)
1. `SESSION.md`.
2. `archive/plans/mark3_plan_2026-12-14.md`:
   - **§ 4 in full.** "Build first" is your specification; read the consent paragraph and the
     window table too, because row 8 reads your output;
   - § 17's persistence table (the journal's row);
   - D19, D47, D57 and D58 in `archive/plans/metatron_flow_chart_2026-12-13.md` § 10.
3. `archive/plans/mark3_consent_v2_drafts_2026-12-14.md` — the approved v2 wording. **Mike's
   amendment applies: "for a while" is struck everywhere.**
4. The files you will change, as they are now: `core/server.py` (every input endpoint),
   `core/attachments.py`, `tools/intake*.py`, `tools/location.py`, `core/consent.py`.

## Hard limits
- **No `./deploy.sh`, and nothing on the VM.** No model calls from code. Tests use the fixture
  personas only.
- **The agent layer stays frozen:** no `config/agents/*.md`, no `routing*.yaml`. No Red file
  (`core/{router,persona,scheduler,spend_guard}.py`). If the journal seems to need one, stop and
  ask.
- **WhatsApp clean room binds.** Read the code only, never real WhatsApp content or logs. The
  journal holds WhatsApp's **code-extracted fact only**, keeping the store's 90-day expiry
  (`tools/intake_whatsapp.py:76`): an entry is tombstoned at 90 days.
- **Real data never reaches the repository (D57).** No real user's messages in tests, fixtures,
  comments or commit messages.
- **Commits:**
  - `git diff` every file before staging it, then run `git diff --cached --stat` on its own;
  - the tree already holds another session's uncommitted Inquiry rewrite
    (`.claude/agents/build-inquiry.md`, `archive/plans/inquiry_rewrite_2026-09-26.md`), the four
    09-24 patches and a literature-handoff edit. **Do not stage them.** W2's row 0 commits them;
  - no Co-Authored-By line.

## 1. Survey (unattended)
Map every way input reaches Metatron today to the place in the code where it lands:
- typed chat, voice, attachments, notification taps, card answers, phone signals and location;
- mail and calendar sweeps, WhatsApp intake, and an imported contacts file;
- every user deletion and control action: `/whatsapp/delete-all`, turning tone profiling off,
  consent withdrawal, Google disconnect, WhatsApp share-list changes, pair and revoke.

Give each a `file:line`. **One writer function per channel, called at those sites.** No channel
writes its own format.

## 2. Build (main session; Amber and Green files)
The specification is plan § 4 "Build first". The points most easily missed:
1. **Path:** `data/personas/<p>/input_journal/<date>.jsonl`, not `journal/` (that is the Diarist's).
   Append-only, mode 600, resolved under `persona_scope`, fail-closed like every per-user path.
2. **A versioned record format from the first entry** (`v: 1`), with the fields 1.5 will need to
   link records to the inputs that caused them. **Every entry carries `test: false`** today, so
   2.11's test mode needs no format change.
3. **What each channel records (D19):**
   - chat, voice, taps, cards and phone signals: verbatim;
   - mail and calendar: a pointer plus what changed;
   - WhatsApp: the extracted fact only;
   - location: changes only;
   - an imported contacts file: kept as a blob.
4. **Attachments' 30-day expiry is removed** (`core/attachments.py:66`). The carry TTL stays.
5. **Erasure:** a redaction tombstone (RS4), never a rewrite of history. Every user deletion
   tombstones the matching entries. Until 1.5, matching is by channel and by the deleted item's
   own text. **Control actions are journaled as control entries,** so a revert leaves out what the
   user took back.
6. **A failing journal write never fails the user's turn.** It is logged loudly and the turn
   continues. The proof is in tests.
7. **The v2 consent files:**
   - write `config/consent/{base_configuration,tone_profile,correspondence_read}_v2.md` from the
     approved drafts;
   - bump `CURRENT_VERSIONS` in `core/consent.py`. Check first that bumping it re-asks nobody: the
     re-ask prompt moved to phase 6, and today the version is checked only at sign-up and grant;
   - do not touch `config/constitution.md`.

**Tests (`tests/`):**
- one per channel, proving its entry is written;
- one per deletion path, proving the tombstone is written;
- the write-failure test (point 6);
- the 90-day WhatsApp tombstone.

Run the suite the way the baseline does, one process per file
(`archive/plans/mark3_test_suite_baseline_2026-12-14.md`). Pass: the 4 known failures and nothing
new. Then run `bash scripts/qa_sweep.sh`.

## 3. Review (Fable 5.2, fresh, read-only)
Spawn one Fable 5.2 agent. Give it the plan's § 4 specification and the diff, **not your
conclusions**. Its question: **can any input a user makes, or any deletion they make, fail to
reach the journal, or reach it in a form a revert could not use?** Fix what it finds that holds
up against the code. A finding you reject goes in the result with the reason.

## 4. Close
- Commit the build: code, tests and consent files, by explicit filename.
- No save-point document yet: `docs/save_point_pre_mirror_<date>.md` is written at W2.
- Report to Mike in his frame, leading with what changed:
  1. what the journal records, per channel;
  2. what the review found, fixed and rejected;
  3. what W2 now needs. Its prompt is the next to write, and **hours decision C3 (who types
     during the window) is put to Mike first** (`.claude/rules/mike-time.md`).
- **Cost budget:** the build is about $25–50 of Claude Code, the Fable review about $10–20, and
  Vertex $0. Report the actual figure from the transcript.
- Then run `/archive`.
