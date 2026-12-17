### 2026-12-16, third (Mark 3 step 0's build: the input journal and the v2 consent files, Fable-reviewed and committed — `9a27d50`, `4a12883` — not deployed; it ships inside W2's own deploy)

**Incoming:** the 12-16 primer's next step — step 0's input-journal build, then W2 (C3 first).
Prompt: `archive/handoffs/2026-12-16-mark3-step0-input-journal-build-prompt.md`. Opus 5.5 build,
unattended; Fable 5.2 review spawned fresh with the spec and the diff only.

**What was built.** `tools/input_journal.py`: one writer per channel, format v1 (`v`, `id`, `ts`,
`channel`, `kind`, `test: false`, `origin`, `ref`, `data`), mode 600, under the user's existing
data tree only. Wired at: `/ws` send (before the turn), `/session`, `/session/stream`, `/transcribe`
(and a failed transcription), `/upload`, the task/remind/feedback/interview taps, `/confirm`
(arguments before execution, result after), `/decline`, proposal accept/decline, `/location` →
`record_transition` (changes only), `intake.ingest` (mail, pointer + filing), `day_plan.refresh_snapshot`
(calendar diff by `uid@start`, window-aware), WhatsApp facts/updates/held-back/missed/run reports,
the contacts import tool and script (blob, `.vcf`/`.csv` only), consent grant/withdraw/registration,
Google connect/disconnect, pair/revoke, sign-up at approval, and three deletions made in
conversation (calendar event, schedule, goal). Attachments' 30-day expiry removed (`RETENTION_SECONDS = None`).
v2 consent texts written; `CURRENT_VERSIONS` → v2, which re-asks nobody (`is_granted` ignores version).

**Erasure is in-place redaction plus an appended tombstone** (RS4): the entry keeps id/time/channel/kind,
loses `data`/`ref`; the tombstone lists redacted ids and the store's own envelope ids, so a revert from
a pre-tag copy can apply it. Failed redactions queue and retry. WhatsApp's 90-day rule runs on the
journal too (per fact in `_forget`, plus an hourly backstop that no longer depends on the store's files).

**Decided here (reported, not put to Mike):** "every other user deletion" read as deletions of *input
material* (WhatsApp, tone) plus **control entries** for deletions made in conversation — not redacting
the chat messages that mention a deleted goal or event. Rejected: text-redacting chat on every
conversational deletion — it over-matches ("Dentist" would erase every message naming it) and goes
beyond what the conversation store does. 1.5's per-record links are the real fix.

**Two things that would have failed W2 silently, fixed:** `consent.grant` returned the live v1 record
for any version, so `seed-consent` would print ok and record no v2 acceptance; it now appends a v2 record
beside v1, and `seed-consent` takes `--text-version`. And `scripts/vm_read.py` has no door to the input
journal (`read_journal_range` is the Diarist's), so W2 row 8 as written could not run; added
`python -m tools.input_journal --counts` — counts per channel/kind, never content (clean room).

**Fable review: 14 findings, 12 fixed** — a pasted U+2028/2029/0085 split an entry and lost it from
the reader (split on `\n` only now); approvals kept only the 400-char preview; refused taps read as
applied; a failed delete-all redaction was never retried; text matching hit JSON keys/escapes; a
redacted contacts entry left its blob; a mistaken import path could blob a credentials file; no fsync;
user-set `proactive` skipped her words; sign-up, failed recordings and push-fetch errors unjournaled.
Not changed: the journal holds the user's side only (spec), and account purge is recorded only in
`data/accounts/purge_log.jsonl` (W2's save-point doc must say a revert reads it).

**Believed earlier, wrong:** that the journal could mkdir a user's tree like other writers — it created
`data/personas/zz_alice/` during a test run, which made the isolation suite read the name as taken; it
now refuses. The folder is still on the Mac (`data/personas/**` is Denied to me).

**Tests:** `tests/test_input_journal.py` 46/46; full suite per file — the four known failures only
(the isolation file errors locally from the stray folder; 29/29 in a clean worktree); qa_sweep 12/12.
**Cost:** ≈$15 build + $7.30 Fable review (session usage, at $4/$20 and $8/$40 per MTok), $0 Vertex.

