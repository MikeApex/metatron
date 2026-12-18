### 2026-12-17, sixth (the reset: Mark 1's records leave the tree under a tag, both CLAUDE.md files and memory redlined, a fresh intake, the VM Python upgrade prepared to a three-command switch)

**Incoming:** § 12-17 fifth. Handoff: `archive/handoffs/2026-12-17-mark3-w3-reset-and-redlines-prompt.md`
(under the tag now). Part A was Claude Code alone (plan § 5 steps 1, 4, 5, 6, 9); Part B the
sitting with Mike (W16 carried list, W3 redlines, memory, the phone-route test); then step 10 and
the close.

**Part A.** Tag `mark1-records-2026-12-17` at `9c3f8c8` before any change; 29 Mark 3 records to
`docs/mark3/` (`mark3_*`), the Build test fixtures to `tests/fixtures/build/`, ROADMAP § 0 plus § 3's
gate and the second user's accepted gaps to `docs/binding_privacy_ruling.md` (her name replaced in
four places, noted in its header), the old records `git rm`'d (`ed034c4`, 450 files). Step 9 by an
Opus worker in a worktree, Fable-reviewed once before merge (Mike: no end-of-stage Fable review):
the log to `docs/mark3/log/`, the agent-tool guard archived, its ceiling report split into
`scripts/hook_ceiling_report.py` (`5121f97`, review fixes `ae0bef0`). Suite 2,993 passed.
**Wrong before today:** the INFRASTRUCTURE launchd line cited a session file that never held a
plist recipe; the handoff's sitting item 4 was misread as `[DB-1126-01]` — plan § 2 item 4 is how
Claude Code reaches Mike's phone.

**W16, the carried list — confirmed with changes** (plan § 5 step 3 paragraph): dated versus
waiting-for-capacity; the save-point window's two count checks closed (Mike saw both 12-17); the
WhatsApp link screen folds into the phone-fix session; every live Mark 1 bug becomes a phase 2
test; the Apex SEO item and the Christmas list go to the snapshot, after a dated export of Mike's
tasks and lists was written for him outside the repo (`~/Documents/metatron_exports/`, mode 600,
from the 12:39 backup; the Christmas list he asked for on 12-08 was never created). `DEV_BACKLOG.md`
is now the 9-item intake; snapshot `git show ae0bef0:DEV_BACKLOG.md`. The sync's seen-ledger
(`.dev_backlog_seen`, git-ignored) is what stops the old machine log re-importing: never replace
the file from a fresh clone or worktree.

**Phone route (W23):** the push said "Remote Control inactive". Mike: Remote Control when he steps
away; **FCM dropped** — a missed ping only means work waits.

**W3, global file.** Dropped the per-session writeup (all projects), numbered lists, the labelled
own-voice in multi-model discussions. **Co-Authored-By moved into the `attribution` setting** after
a scratch-repo probe (control: footer present; with the setting: none, two commits). **Kept, on
Mike's test:** file rewrites and file naming. He asked whether a rule's removal means the model
improved; a rerun on Sonnet 4.6, the model in use when the rules were written ($0.36), showed
numbered lists improved (1/4 without the rule then, 4/4 now) but the probes for naming and
rewrites cannot see their original failures (4.6 passes them, yet failed in real use on 06-02 and
05-19) — **a probe that passes on the old model is blind, and a blind probe cannot license a
removal.** Eight memory preferences promoted global. Ceiling 215 (210 lines), registered by
absolute path. Dated copy: `~/.claude/backups/CLAUDE_global_2026-12-17_before_mark3_redline.md`.

**W3, project file** (300 → 283): the tier table cut to the settings pointer with the "why Red"
clause; the Opus-builds / Fable-reviews line; the off-machine backup acceptance promoted, covering
both users (Mike: project level, no reminder); the product principles moved to their homes; Mark 3
terminology; the staged-files and recent-work checks from memory. New rule files `tests-and-spend`,
`python`, `whatsapp-clean-room`. `docs/WORKFLOW.md` and `docs/CONVENTIONS.md` removed after their
13 unique rules were re-homed. **Memory:** D44's sort (Mike: rules belong where they load as
instructions; memory reaches a session as one index line labelled possibly stale) — 4 notes kept,
62 archived to `memory_archive_mark1/`, every original present once (66 = 65 + the rewritten Mark 3
note). R90 and R91 added to the intent register (project level).

**C16, the VM Python upgrade — ruled as rec (split by kind of command); steps 1–3 done.** Python
3.14.11 via a standalone `uv` (no OS change), a **relocatable** `.venv-next`, all 110 packages, every
module importing as on 3.11, native libraries smoke-tested. Relocatable makes the switch a rename:
**no unit edit and no `deploy.sh` edit**. Rejected: starting a second server on the live box (its
startup launches background jobs against live data). **Mike switched 12-18 09:04**; 17 minutes of
journal clean (no errors, no restarts, both users served, the schedulers' jobs ran). Plan W24
closed; `.venv-311` and the 3.11 guard go ≈12-25.

**12-18, a second pass on both CLAUDE.md files.** Mike asked why they were still so large. **Wrong
before today:** the first pass met the global file's 215-line ceiling by joining lines while its
words grew 2,690 → 2,821 — a line count is a stand-in for tokens that fails when lines are joined.
The second pass moved rationale to its area (the ceiling's why to `docs-and-logs`, the
published-page incident to `deploy`) and cut the privacy amendments to the current basis: project
300 → 252 lines, 3,492 → 2,931 words (−16%); global 2,690 → 2,655 words. **Mike: ceilings in
words, plus a rules count** — adherence likely tracks the number of things asking for attention.
Built as bold spans outside tables (`check_claude_md_claims.py` § 4c): un-bolding to meet it
really does lower the competition, which joining lines never did. Rejected as the rules count:
list items and paragraphs (met by merging, saving nothing). Rule files keep line ceilings (steady
wrap). Mike's own efficiency analysis follows. Commit `ef337f8`.

**Found:** the Mac's Tailscale VPN was disconnected on 12-17 (the "VM unreachable" warning; users
unaffected); back by 12-18. Mike's task export corrected: the 12-17 check-in item belongs to
someone else, per what he told Metatron that day. Nothing deployed.

**12-18, after the archive (`60808b2`).** **Pre-deploy check** for 1.2 and 1.6 (VM `0572f01` →
`main`): code only — no unit, config, requirements or data change; on the new Python the deploy's
torch pin and requirements install are already satisfied (dry run); a clean fast-forward; the
removed Mark 1 Build files are loaded by no runtime code. **Wrong before today:** `SESSION.md` held
the backup fix (1.7) as undeployed — it is a Mac-side script, live since it merged (pulls 12-17
08:19, 12:39); its VM step uses the system `python3`. **C15 ruled (Mike, as rec — Fable's
second opinion, asked for by Mike):** the weekly sitting is a digest answered by line; the
interview method is approved at the first sitting and in any case before 2.9; social protocols
at its dry run (W9), Sibling's diagnosis at 5.1 — a ruling change to 1.9, recorded there — with
social protocols Q2, Q3, Q5 and the landing folder kept in the first sitting, because phase 2's
build is shaped by them first. **Rejected:** my first recommendation, which moved those questions
out with their playbooks (answered after the code) and kept a spend line nothing produces before
2.14 (the verify's "D61 spend line"; no code enforces the $100 cap yet). Plan lines still
carrying the closed count checks, and the worktree row, corrected. Prompts written:
`docs/mark3/handoffs/2026-12-18-w4-schema-sitting-prompt.md` (adds a question the proposal missed:
the shared concept table would pool each user's own words, and a word can be personal) and
`…-w13-first-weekly-sitting-prompt.md` (`8868eba`). Mike deploys next.
