Model: Opus 5.5, high effort — the reset's main-session steps move every record and re-point every path in one commit, and Mike's redline of both CLAUDE.md files is judgement work the plan assigns to Opus 5.5 (plan § 5 row 7). Workers: Sonnet 5.5 for steps 6 and 10, review of step 9 by Sonnet 5.5.

# The reset (stage), with the CLAUDE.md and memory redlines (W3, walkthrough)

**What this is.** Step 0 is closed (or closed with one carried check — see `SESSION.md`). The
reset rebuilds the development environment for Mark 3 (D40, D42–44): Mark 1's records leave the
working tree under a tag, Mark 3's records move to `docs/mark3/`, the hooks are re-pointed, and
both CLAUDE.md files and the memory notes are redlined by Mike. Nothing a user sees changes.

**Precondition:** the save-point window's close-out (`archive/handoffs/2026-12-17-mark3-w2-close-and-c5-prompt.md`)
has run. **This prompt and that one live in `archive/handoffs/`, which step 5 removes** — they stay
recoverable under the tag; copy anything you still need before step 5 runs.

**Speaking rule:** plain name first, then the code with its kind — "the carried-and-closed list
(W16, walkthrough)".

**Mike's time: about 1.75–2 hours**, in one sitting after Part A:
- the carried-and-closed list (W16, walkthrough): 0.25 h;
- the CLAUDE.md and memory redlines (W3, walkthrough): 1.25–1.5 h, in C4's form (ruled 12-16);
- the phone-notification route test (part of W23, walkthrough): 0.25 h at most — screened first.

## Read first
1. `SESSION.md`.
2. `archive/plans/mark3_plan_2026-12-14.md`: the key; § 5 in full (steps 1–10, the carried and
   closed list, pass conditions); § 15 rows W3, W16, W23; § 19's "unsure" list.
3. `archive/plans/mark3_reset_step7_placement_proposal_2026-12-16.md` (start with "The count" and
   § 8), `mark3_reset_step7_ab_test_2026-12-16.md`, `mark3_reset_step8_memory_proposal_2026-12-16.md`.
4. `.claude/rules/mike-time.md` (the screen), `.claude/rules/docs-and-logs.md`,
   `.claude/rules/deploy.md` (hooks; probing permission rules).
5. Both CLAUDE.md files **as they are on disk now** — the proposals were written 12-16; diff
   against them before relying on a line number.

## Hard limits
- **Do not deploy.** `main` carries Phase 1 code (D68); the VM Python upgrade (W24, walkthrough;
  hours decision C16 pending) comes before any Phase 1 deploy.
- **Denied files are Mike's** (constitution, `config/personas/mike*`, `data/personas/**`, `.env`,
  `./deploy.sh`). The web lift for step 7 is made by Mike in `.claude/settings.json`, restored
  before `/archive`, and verified restored.
- `archive/transcripts/` and `archive/sessions/*.txt` are left in place, untouched (count and
  bytes before = after).
- **The WhatsApp clean-room fence in `scripts/hook_context_gate.py` (≈ lines 250–275) must
  survive step 9's re-point.** Test it with a probe edit after.
- `scripts/qa_sweep.sh` green after every step (venv first on PATH). The full suite
  (`.venv/bin/python -m pytest -q -p no:cacheprovider`, 2,992 passed on 12-17) green at the end.
- Memory notes live outside the repo (`~/.claude/projects/-Users-md-homefolder-Desktop-multi-model-mcp/memory/`);
  count before must equal count after across `memory/` and `memory_archive_mark1/`.
- No real person's details in any file written. Commits: `git diff` each file before staging;
  `git diff --cached --stat` alone; no Co-Authored-By.

---

## Part A — Claude Code, before Mike sits (no Mike time)

**A1. Steps 1, 4 and 5 as one main-session commit (plan § 5 rows 1, 4, 5).**
Annotated tag `mark1-records-<date>` first, then: move the Mark 3 records to `docs/mark3/`
(renamed `mark3_*`, relative links fixed by script — include both 12-16 Mike-time review files,
the 12-17 playbook drafts and their review, `mark3_1.2_owner_accessors_2026-12-17.md`, and the
Builder lessons file, which already exists from 12-14 and is step 2's output); move ROADMAP § 0
verbatim to `docs/binding_privacy_ruling.md` with § 3's multi-user gate, the second user's
accepted-gaps note and D50; `git rm` the old records as row 5 lists. **Update every path** —
CLAUDE.md and `.claude/rules/*.md` path strings only (content waits for step 7), the sweep checks
that read them, and **the `paths:` of `.claude/rules/mike-time.md`**, which goes dead otherwise.
The log generator is re-pointed to `docs/mark3/log/` in step 9; until then do not run
`build_project_log.py` against a moved tree. qa_sweep green; then `git show <tag>:<path>`
recovers one sample per family.

**A2. Step 6 — the one index file** `docs/mark1_archive_index_<date>.md` (a Sonnet 5.5 worker):
the tag, a `git show <tag>:<path>` recipe per family, the transcripts path,
`memory_archive_mark1/` and the backlog snapshot.

**A3. Step 9 — hooks (an Opus 5.5 worker in a worktree, reviewed by Sonnet 5.5):** as plan § 5
row 9, including the three "found 12-16" items (split the CLAUDE.md ceiling report out of
`scripts/hook_agent_tools.py` before archiving that guard; keep the clean-room fence; fix the two
pointers that die at step 5). Merge only with qa_sweep green and a probe edit getting the new
briefing.

## Part B — with Mike

Each step opens with **Decision · Flips if · In hand · Only you**, per `.claude/rules/mike-time.md`.

**B1. The carried-and-closed list (W16, walkthrough; plan § 5 step 3).**
- **Decision:** which open items carry into Mark 3's single intake, and which close.
- **Flips if:** Mike wants an item kept that the list closes, or closed that it carries.
- **In hand:** the proposed table in plan § 5 step 3 (12-14), every id opened against
  `DEV_BACKLOG.md` then. Re-check it against today first: the VM Python upgrade's row is now
  urgent — `main` carries Phase 1 code, so W24 gates any deploy at all.
- **Only you:** a yes, by exception — name only the rows to change. Then a Sonnet 5.5 worker
  writes the intake (one line each with its reason) and the snapshot stays under the tag.

**B2. Both CLAUDE.md files (W3, walkthrough; plan § 5 step 7), in C4's form.**
- **Decision:** what each instruction becomes — kept, moved to another tier, cut to a pointer, or
  removed (D38, D44).
- **Flips if:** Mike marks a removal or a tier change "keep".
- **In hand:** 41 removals and 24 tier changes, each with its text and reason; the A/B of 122
  headless runs (3 rules default behaviour, 2 marginal, 10 stay); § 8's six points. **§ 8 items 4
  (deny the Docs connector's write tools) and 6 (the stale freeze paragraph) were done 12-16 —
  verify and say so.** Report the tier-change count first, then the time.
- **Only you:** mark every removal and every tier change; A/B results shown only where the verdict
  is "remove"; a class approval only for verbatim moves that keep their loading. Rule on § 8 items
  1, 2, 3 and 5 (recommendations are in the file). **The web lift (row 7):** screen it first —
  name what it decides (e.g. the `attribution` setting's documented behaviour for G-R2). If the
  A/B and the local docs already settle it, propose dropping the lift for Mike's yes; otherwise
  Mike removes `WebFetch` for Claude Code documentation domains only, and you restore and verify.
- Then apply the redline, keeping every rationale sentence the redline keeps
  (memory: "rationale is not scar tissue"), and set the global ceiling Mike chose.

**B3. The memory notes (W3, walkthrough; plan § 5 step 8).**
- **Decision:** which notes stay, are promoted to a rule or command, or are archived; and D42's
  scope versus D44's (4 notes left in `memory/`, or 39).
- **Flips if:** Mike marks an archival "keep", or picks D42's scope.
- **In hand:** 63 notes sorted (4 kept, 59 archived under D44's recommendation); duplicates shown
  as side-by-side pairs; two notes actively wrong today. Some notes reference this session's
  12-17 work — re-check those before Mike sees them.
- **Only you:** the scope ruling, and the exceptions. Count before = count after.

**B4. The phone-notification route test (part of W23, walkthrough; § 19 "unsure").**
- **Decision:** not stated in the plan — find it before asking for time. Likely: whether openings
  can rely on the push route Mark 3 will use (textless notifications `[DB-1126-01]` must be fixed
  before Mike's cut-over, 3.1).
- **Flips if:** name it once the decision is found; if no result now would change a reset or
  phase 1 decision, **propose moving the test to before 3.1** (the first point where openings are
  real) for Mike's yes.
- **In hand:** `[DB-1126-01]` (181 of 228 pings fell back to text-less).
- **Only you:** a physical act on the phone, if it survives the screen.

## Close
1. Step 10 — the new `SESSION.md`, the Mark 3 primer (a Sonnet 5.5 worker, then read it): points
   to the plan in `docs/mark3/`, the save-point document and the Mark 1 index.
2. The plan's pass conditions for the reset (§ 5): every one checked and reported.
3. Raise the next hours decision before its work is written (D65): **C16, the VM Python upgrade
   (W24)** — Fable's verdict and fix from the verify file, what changed since 12-16 (Phase 1 code
   is on `main`, so W24 now gates every deploy), and a recommendation.
4. `/archive` (its paths re-pointed by step 9).

## Cost
- **Build:** about $25–45 of Claude Code (step 1's moves and path updates, the workers for steps
  6, 9 and 10, the sitting itself). The A/B already ran ($2.66).
- **Run:** none. **Ancillary:** three new rule files load on reads in their areas, roughly
  150 tokens a session. **Unseen:** the per-session saving from a smaller global file — no meter
  reports it, and it is not claimed.
