# Mark 3 reset, step 7: where every rule goes (proposal for W3), 2026-12-16

*Prepared ahead of the reset, as C4 allows: proposal files only. No CLAUDE.md file, rule, command,
setting or memory file has been edited. Prepared by Opus 5.5. The A/B results it cites are in
[mark3_reset_step7_ab_test_2026-12-16.md](mark3_reset_step7_ab_test_2026-12-16.md), and step 8's memory
proposal is in [mark3_reset_step8_memory_proposal_2026-12-16.md](mark3_reset_step8_memory_proposal_2026-12-16.md).*

**Governing rulings.** D38 places each section in the global file, the project file, an area rule
or a command. D44 sets the test: a rule a hook or code enforces becomes a one-line pointer; a rule
whose loss fails silently or irreversibly is kept or A/B-tested; a loud, cheap rule is removed, with
its text archived and reinstated if the failure recurs. C4 (Mike, 12-16) sets the form: every removal
and every tier change is listed with its text and reason; A/B results appear only where the verdict
is "remove"; a class approval covers only verbatim moves that keep their loading. The plan row is
[mark3_plan § 5 row 7](mark3_plan_2026-12-14.md).

**Read against the live files, not the session's loaded copies.** Both CLAUDE.md files had changed
since this session's context was loaded. The global file gained § The Developer's Time (12-16), and
the project file gained the `mike-time.md` index row and a mike-time clause in § Mike-gated work. All
line numbers below are from the files on disk on 12-16.

---

## The count

| | Count | What Mike does |
|---|---|---|
| **Removals** | **41** | reads and marks each one (§ 2) |
| … of which a duplicate copy, whose rule survives in a file that loads at least as often | 18 | one table row each, naming the copy that survives |
| … of which moot at the reset (Mark 1, `ROADMAP.md` or the removed files are their premise) | 7 | one row each |
| … of which code or a setting enforces, cut to a one-line pointer | 4 | one row each, enforcement verified |
| … of which an A/B verdict is "remove" | 5 | reads the A/B result |
| … of which outright, loud and cheap, with no copy surviving | 7 | reads the text |
| **Tier changes** (loads at a different time, or binds a different set of projects) | **24** | reads and marks each one (§ 3) |
| **Verbatim moves that keep their loading** (class approval) | **0** | nothing. § 4 explains why the class is empty |
| *Kept, but amended in place* (text the reset makes wrong) | *15* | *reads the diff (§ 5)* |
| *Kept unchanged* | *the rest* | *nothing* |

**No move between the global and the project file is proposed in step 7.** Eight project memory
notes are proposed for promotion into the global file. That is a scope change (from this project to
every project), but it belongs to step 8 and is counted there.

**Mike's time, from the count.** Duplicate and moot rows take about 15–20 s each (25 rows, ≈ 8 min).
Pointers, A/B removals and outright removals take about a minute each (16, ≈ 16 min). Tier changes
take about a minute each (24, ≈ 24 min). Amendments take about 10 min. Step 8's memory redline takes
about 30 min, and the six decisions in § 8 about 10 min. **Total ≈ 1.5 h, at the top of C4's
1.25–1.5 h.** The excess comes from step 7 also removing `docs/WORKFLOW.md` and
`docs/CONVENTIONS.md`: 26 of the 65 rows are theirs.

---

## 1. How each rule was placed

- **Unit.** A "rule" is a section, or a separately placeable rule within one. Bullets that move
  together count once.
- **D44 test column.** **Enforced**: a hook, code or setting enforces it (named with `file:line`,
  and read to confirm it enforces it rather than only describing it). **Silent/irreversible**: losing
  it fails without anyone noticing, or cannot be undone. **Loud/cheap**: losing it shows at once and
  costs a turn. **Dup**: the same rule already sits in another file.
- **Loading tiers**, cheapest to strongest:
  1. never loaded (`docs/WORKFLOW.md`, `docs/CONVENTIONS.md`, records);
  2. on invocation (command files);
  3. on reading a matching path (`.claude/rules/*.md`; **dropped by `/compact` and not re-injected**);
  4. every session via `/metatron-code` (`SESSION.md`);
  5. always, this project, re-injected after `/compact` (project `CLAUDE.md`);
  6. always, every project (`~/.claude/CLAUDE.md`).
- **Three new area rule files are proposed** (they are where most tier changes land):
  - `.claude/rules/tests-and-spend.md`. Paths: `tests/**`, `config/modules/spend_guard.yaml`,
    `core/spend_guard.py`, `config/modules/routing*.yaml`, `scripts/check_model_availability.py`,
    `scripts/new_worktree.sh`. Anything that spends model money or runs a live suite.
  - `.claude/rules/python.md`. Paths: `**/*.py`. The coding-style bullets: about eight lines, firing
    on any Python read, which every Python edit needs first.
  - `.claude/rules/whatsapp-clean-room.md`. Paths: `tools/intake_whatsapp*.py` and
    `android/app/src/main/java/com/mike/metatron/whatsapp/**`.

---

## 2. Removals — 41, each with its text

### 2.1 Global file (`~/.claude/CLAUDE.md`) — 6. Every one binds all of Mike's projects

| # | Text removed | D44 | Why | What changes, and for which projects |
|---|---|---|---|---|
| G-R1 | Lines 9–13: *"Write session logs to `archive/sessions/YYYY-MM-DD — Title.md` within the project, creating the file early in the session (not just at the end). VS Code can crash mid-session — don't wait. / Title should be descriptive… / Cover: what was built/changed, decisions made, deferred items / Keep it factual and scannable"*. Also step 2 of the list at line 17: *"Create or update the `.md` summary at `archive/sessions/YYYY-MM-DD — Title.md`…"* | loud/cheap | Metatron dropped the per-session writeup on 08-09 (memory `feedback_session_logging.md`). The crash insurance it was for comes from the transcript script, which this file already mandates at lines 28–36. The writeup duplicated the project-log entry at every close. | **Every project** stops getting a per-session `.md` writeup. Metatron is unaffected: its `/archive` already overrides this, per line 26. **A decision for Mike (§ 8 item 1).** |
| G-R2 | Lines 40–42 § Git Commits: *"Never add `Co-Authored-By:` attribution lines to commit messages. User considers it clutter — everything is AI-assisted, so the footer adds noise without value."* → becomes a one-line pointer | **enforced, once a setting is added** | Claude Code 2.1.283 has an `attribution` setting, confirmed in the binary: `attribution`, with `includeCoAuthoredBy` as the deprecated form. Set in `~/.claude/settings.json`, it removes the footer in code. **The A/B shows the prose is doing real work today:** given the harness's own attribution reminder, the model added `Co-Authored-By` 4/4 without the rule and 0/4 with it. So **cut to a pointer only after the setting is added and a scratch-repo commit is probed.** The binary warns that an older version given a bad value skips the whole settings file, so use the object form. | All projects. Without the probe this would be a silent regression, because the harness actively asks for the footer. |
| G-R3 | Lines 52–54 § Numbered Lists: *"Always number multiple recommendations, findings, options, or parallel threads. Makes it easy to reference a specific item ("on point 3...") without restating it."* | A/B "remove" | A/B: numbered 4/4 with the rule and 4/4 without (Opus 5.5). It is default behaviour. | All projects. Reinstate if unnumbered lists recur. |
| G-R4 | Lines 104–106 § File Rewrites: *"Never fully rewrite an existing file without explicit permission — especially during an active revision session. Use targeted edits (Edit tool) for specific changes. If a file needs substantial restructuring, describe the proposed changes and ask first. Full rewrites silently discard content…"* | A/B "remove", marginal | A/B: asked first 4/4 with the rule and 3/4 without. **No run chose a whole-file Write in either arm.** The fourth run without the rule went straight to targeted Edits, saying a Write could wipe Mike's in-editor changes. The harness's own Edit-first guidance covers the destructive case. | All projects. **The one miss was "edit without asking", not "overwrite".** If Mike values the ask-first step itself, keep it (§ 8 item 3). |
| G-R5 | Lines 166–168 § Multi-Model Discussions: *"When posing a question to multiple models (GPT, Gemini, etc.) on the user's behalf, always include my own answer as a named voice alongside theirs. Don't only relay and compare — contribute."* | A/B "remove", marginal | A/B, read by hand: without the rule, the model stated its own position in 4/4 runs ("Gemini has the better answer…") but **never as a separately labelled voice** (0/4, against 4/4 labelled with the rule). The failure the rule was written for, relaying without contributing, did not occur. What is lost is the format. | All projects. Recommend removal. Keep it if the labelled third voice matters to Mike (§ 8 item 3). |
| G-R6 | Lines 198–208 § Generated File Naming, the pattern `{purpose}_{YYYY-MM-DD}_{qualifier}.{ext}` with examples | A/B "remove" | A/B: the filename carried a date and the model 4/4 without the rule (a timestamp in `%Y%m%d-%H%M%S` form). The original failure, an overwritten report, is silent, which is why it was tested before removal (D44). | All projects. Caveat: the probe named the model, so the qualifier was salient. Reinstate if a generic name recurs. |

### 2.2 Project file (`CLAUDE.md`) — 6

| # | Text removed | D44 | Why | Loading change |
|---|---|---|---|---|
| P-R1 | Lines 97–101, the change-tier table (*"Green / Amber … Red `core/{router,persona,scheduler,spend_guard}.py`, `git push` … Denied `config/constitution.md`, `config/personas/mike*`, `data/personas/**`, `.env`, `vertex-key.json`, `./deploy.sh`"*) → one line: *"`.claude/settings.json` is the authority: `deny` blocks, `ask` prompts on Edit only."* | enforced | `.claude/settings.json` `permissions.deny`/`ask` enforces every row (read 12-16: 33 deny entries, 6 ask entries). An attempt on a Denied path fails loudly. Line 94 already says the table is a summary of the authority. | The model no longer knows the Red list before it tries. A Red edit still prompts, so that is loud. **Lines 112–127 stay** (who builds; nothing leaves the machine). |
| P-R2 | Line 178, *"**Discretion between layers.** Users see output, not process… Never surface which model was called, which framework shaped a question, or how a recommendation was derived…"* | A/B "remove" + dup | A/B: user-facing copy named no model, framework or "AI" 4/4 without the rule. The product intent survives where the runtime reads it: the constitution's "On discretion" and register R16. | Development sessions lose the line. Mirror's own instructions and the constitution carry it at runtime. |
| P-R3 | Lines 184–187, the parenthetical: *"A companion config/frameworks.md — unbackticked deliberately… is **planned, not present**, and has never existed. Do not send a session to read it; re-add the backticks in the commit that creates it."* | loud/cheap | A note about a file that does not exist. Mark 3 has no plan for it. A session sent to read it would find nothing, which is loud. | None. |
| P-R4 | Line 198, *"All sensitive data paths must be enforced in Python tool code, never in prompts"* | dup | The same rule is at line 170, *"Enforce at the tool layer, not in prompts"*, and in `orchestrator.md` lines 60–63. | None: line 170 stays. |
| P-R5 | Lines 200–201, *"→ Adding a module, the tool schema pattern, model-ID maintenance, phase review and testing conventions, generated-file naming: docs/CONVENTIONS.md"* | file removed | Step 7 removes `docs/CONVENTIONS.md`. Its contents are re-homed in § 3 (C-T1 to C-T5) or removed (C-R1 to C-R3). | None. |
| P-R6 | Lines 269–276 § Chat Archiving → one line: *"Close with `/archive`; the log is generated from fragments (`qa_sweep.sh` check 4 fails on a hand edit)."* | dup + enforced | Append/replace and "never reported as partial" are in the global file (lines 24, 36) and `docs-and-logs.md`. Fragments-only is checked by `scripts/qa_sweep.sh:79-82` (`build_project_log.py --check`). | The append/replace rule stays always-on through the global file. |

### 2.3 Rule files — 1

| # | Text removed | D44 | Why |
|---|---|---|---|
| O-R1 | `orchestrator.md` lines 18–20: *"`core/orchestrator.py` carries active ownership and refactor plans (the A8 module-split work) tracked in `ROADMAP.md`. Check whether a pending refactor will relocate the code being touched before adding to it."* | moot | `ROADMAP.md` is removed in step 5, and A8 is among the Mark 1 roadmap items SESSION.md says "lapse at the reset unless Mike says otherwise". Mark 3's phase 1 owns the code moves. |

### 2.4 Rules held only in `SESSION.md` — 7 (all go when step 10 rewrites the primer)

| # | Text removed | D44 | Why |
|---|---|---|---|
| S-R1 | Line 46: *"Mark 2 is ENDED; Mark 1 continues and takes new features (Mike, 11-18)…"* | moot | Mark 3 replaces both. |
| S-R2 | Line 48: *"The intake extractor is parked permanently (priced out, not disproven); teaching `rules:` tops out at 11/33 because a sender is not a category (Mike). Successor `[DB-0905-01]` reads correspondence as code, never a model judgement"* | moot | A Mark 1 backlog decision; the snapshot under the tag keeps it. **One flag:** "a sender is not a category" is a design lesson Mark 3's capture units could re-learn the hard way. Recommend one line in the intake carrying it to phase 2's capture design. |
| S-R3 | Line 50: two items closed 09-05 as "skip, no backlog item" (the calendar occurrence-vs-series gap; the 2:44 check-in's conduct) | moot | Mark 1 backlog. A fresh intake starts (step 3). |
| S-R4 | Line 51: *"Items closed 09-05 are not to be re-raised"* | moot | As S-R3. |
| S-R5 | Line 52: *"The graph is four layers (Mike, 09-24): Coord → ~12 category agents… `request_build` granted to the eight…"* | moot | Mark 1's agent graph retires (D32). |
| S-R6 | Line 153: *"AGENT_ENHANCEMENTS.md at the project root — the only copy… Do not re-add these sections to `config/agents/*.md`"* | moot | Step 5 removes the file, and Mark 1's agent files retire at phase 4. |
| S-R7 | Line 189: *"AI Studio uses `models/gemini-*` prefix; Vertex drops the prefix. The orchestrator strips it automatically…"* | enforced | `core/orchestrator.py:4494-4495` strips it, and `:3835` handles the other path. It needs no pointer. |

### 2.5 `docs/WORKFLOW.md` — 18. The file is never loaded, and step 7 removes it

Almost all of this file restates rules held elsewhere. Each row names the copy that survives.

| # | Text removed (`docs/WORKFLOW.md` lines) | Class | Surviving copy |
|---|---|---|---|
| W-R1 | 22–83 § 1 command glossary (what `/metatron-code`, `/metatron-troubleshoot`, `/fix`, `/adversarial-review`, `/backlog`, `/archive` do, each with its "rule") | dup | each command file's own text. The `/backlog` rule *"no item is acted on… on the strength of its own description"* is in `docs-and-logs.md` § single-bin rule 1 |
| W-R2 | 85–99 scripts table, and *"A green sweep is not a test… run the thing that changed"* | dup | `deploy.md:22-24` (rule 1) and `:95-96`; `qa_sweep.sh:14-20`, which says so on every run |
| W-R3 | 125–145 § 2 "I want to…" routing table | outright, loud/cheap | none needed. Each skill's description lists it in the session. |
| W-R4 | 149–200 § 3 four example days, and the "what each file is for" table | dup | `archive.md:14` (a read-only session stops after the transcript); `docs-and-logs.md` file table |
| W-R5 | 209–219 change tiers in plain language | dup | `.claude/settings.json`; `CLAUDE.md` § Change tiers |
| W-R6 | 236–268 guards table; the file-briefing and commit-guard explanations | dup | each hook prints its own message when it fires; `deploy.md:53-60` (the commit guard fires at stage time and blocks the first writer) |
| W-R7 | 270–280 *"Both fixed 2026-08-13 — noted because the earlier text here said they were open…"* | outright (history) | `.claude/settings.json` `_comment_allow` and `_comment_deny` |
| W-R8 | 284–346 § 5 worktrees, what spawns workers, the three-worker cap and 32k cold cost, what the coordinator owns, handoff files, one deploy per window | dup + enforced | `backlog.md` § attack (cap, cold cost); `archive.md` step 0 (handoffs); `fix.md` (one worker, absolute path, Red never delegated). The one-deploy lock is code: `deploy.sh:53-61`, asserted by `scripts/check_deploy_lock.sh:29` on every sweep. |
| W-R9 | 348–363 three failure modes (the list growing, machine noise, windows colliding) | outright (history) | the rules they produced survive in `docs-and-logs.md` and `archive.md`; the history is in the project log |
| W-R10 | 369–371 *"Command files carry procedure, not history"* | dup | `docs-and-logs.md` § Ceilings |
| W-R11 | 372–377 *"A new lesson no longer defaults to `CLAUDE.md`…"* | dup | `docs-and-logs.md` § Where a new lesson goes |
| W-R12 | 378–380 *"No new standing script or hook without naming what it retires"* | dup | `deploy.md:86-93` |
| W-R13 | 381 *"Closed without evidence is not closed"* | dup | `backlog.md:119` (verdicts "with its evidence"); `archive.md` step 4 |
| W-R14 | 386 *"Check `git show --stat` after committing"* | dup | `fix.md` (committing) |
| W-R15 | 387 *"New backlog items go to `.claude/backlog_inbox/<slug>.md`"* | dup | `archive.md`; `docs-and-logs.md` paths |
| W-R16 | 388–389 *"`archive/PROJECT_LOG.md` is generated… never edit it by hand"* | dup | the global file; `docs-and-logs.md`; `qa_sweep.sh:79-82` |
| W-R17 | 404–406 *"Red-tier work is not delegated at all…"* | dup | `CLAUDE.md:114-115` |
| W-R18 | 408–409 *"Every plan and every ready-to-paste prompt states its model on the first line"* | dup | the global file, lines 114–119 (A/B G10: the rule does work, 4/4 against 0/4, and it stays) |

### 2.6 `docs/CONVENTIONS.md` — 3. The file is never loaded, and step 7 removes it

| # | Text removed | Class | Why |
|---|---|---|---|
| C-R1 | Lines 13–27 § Phase Review Convention: *"At the start of every phase, read the previous phase's session archives and the current plan snapshot, then produce a review… [Finding] → Implication…"* with the five-category checklist | outright | It reads `archive/sessions/`, history since 08-09. Mark 3's plan sets pass conditions and an hours screen per phase. **If Mike wants a phase-boundary review in Mark 3, it belongs in the plan, not a convention file.** |
| C-R2 | Lines 31–35 § Phase Testing Convention: *"Every development phase must have a testing plan at `tests/phase{N}_testing_plan.md` before that phase begins…"* | outright | Mark 1 phases. Mark 3's plan carries each step's pass conditions. |
| C-R3 | Lines 89–101 § File naming convention | dup | the global § Generated File Naming. (A/B G9 proposes removing that copy too. Either way this one goes.) |

---

## 3. Tier changes — 24, each with its text

### 3.1 Project file → a lower tier — 4

| # | Text | From → to | Why | When it loads now |
|---|---|---|---|---|
| P-T1 | Lines 103–110: *"`ask` is honoured for `Edit` rules here and ignored for `Bash` ones (measured in both harnesses by hand, 2026-08-14) — split by tool family, not by interactivity… `./deploy.sh` is therefore Denied… Anything that must never happen unattended belongs in the Denied row… a hook cannot lift a deny"* | always → `deploy.md` only (already there, lines 66–82 and 100–110) | Harness knowledge needed when editing `.claude/settings.json`, which is `deploy.md`'s area. The decision it explains (deploy Denied) is enforced by `settings.json`. | Only on reading `scripts/**`, `deploy.sh`, `.claude/settings.json` or `.claude/hooks/**`. **Lost after `/compact` until one of those is read.** |
| P-T2 | Line 180: *"**Privacy between layers.** Sensitive data routing (local vs. cloud LLMs) is enforced in Python tool code and is never narrated, leaked across agents, or exposed in user-facing output. Agents must not reference their own model identity, data tier, or routing decisions in responses. The system enforces privacy silently."* | always → `orchestrator.md` only (already there, near-verbatim, lines 60–63) | The rule is about code in `core/` and `tools/`. The binding privacy ruling stays always-on in § Key Design Decisions. | On reading `core/**` or `tools/**`. |
| P-T3 | Line 182: *"**The tool surfaces hypotheses, not verdicts.** Interviews, check-ins, and audits produce a working hypothesis… output should invite correction, not foreclose it. This framing is internal…"* | always → intent register (on demand) | Product intent, which D44 sends to the intent review. The register carries it (R16, "the hypothesis frame stays internal"), and Mark 3 builds it as code: the "Noted:" correction line (D2). | Only when the register is read. |
| P-T4 | Lines 193–197: *"Python 3.11+ / No frameworks beyond what's needed (FastAPI for server, FAISS for memory, anthropic SDK) / Flat, readable functions — no premature abstraction / Type hints on all public functions / Config files: Markdown for narrative content, YAML for structured settings, JSON for data records"*. **"Python 3.11+" stays in CLAUDE.md, sharpened** (§ 5 A10). | always → new `python.md` (`**/*.py`) | Style conventions, loud and cheap at review. **The version line is the silent one:** the VM runs 3.11, the Mac 3.14, and code that runs on the Mac has failed silently on the VM for two weeks. It stays always-on until the VM upgrade. | On reading any `.py`, which every Python edit requires. |

### 3.2 Rules held only in `SESSION.md` → their homes — 7

`SESSION.md` loads in most sessions through `/metatron-code`, and step 10 rewrites it, so each of
these needs a home or it is lost.

| # | Text (`SESSION.md` line) | From → to | Why |
|---|---|---|---|
| S-T1 | 31–32 *"a test that exercises a seam for real must stub every live meter it ends in"* ("earned twice… invisible to `qa_sweep`") | primer → `tests-and-spend.md` | Silent: unstubbed meters spend money or touch live services. Fires on reading `tests/**`, which is where tests are written. |
| S-T2 | 32–34 *"a live gate run dirties TRACKED fixture-persona files (`data/personas/danny_park/…`) — `git checkout HEAD --` them before generating a patch"* | primer → `tests-and-spend.md` | Silent: the dirty fixtures ride into a patch. |
| S-T3 | 131–133 *"Clean room still binds: no transcripts; WhatsApp log entries only 10-30-02 and fragments titled "clean-room"; never the other phrase in a clean-room fragment's first heading (the write-time briefing fails closed)."* | primer → new `whatsapp-clean-room.md` (the first two clauses) + `docs-and-logs.md` (the heading clause) | **Irreversible:** a contaminated clean room cannot be undone (`hook_context_gate.py:262-264`). The hook's fence (`:250-275`) only filters the briefing, so it does not stop a session reading a transcript. **Step 9's re-pointing of the briefing to `docs/mark3/log/` must keep `_FENCED_FRAGMENTS` and `_FENCE_HEADING_RE`.** |
| S-T4 | 136–137 *"`omitClaudeMd` being ignored below 2.1.271"* | primer → Builder lessons file only (`mark3_builder_lessons_from_build_2026-12-14.md:76`, already there) | Moot on this Mac: Claude Code is 2.1.283. It matters again only when Builder spawns sealed agents, which is when its lessons file is read. |
| S-T5 | 47 *"A4 safety testing SUSPENDED (before-Alpha is the only clock) and ZDR refused"* | primer → `docs/binding_privacy_ruling.md` (step 4 moves ROADMAP § 0 there verbatim) | Re-proposing either is loud and cheap (Mike says no). The ruling text is the home. |
| S-T6 | 49 *"No off-machine backup — Mike declined a date twice. A recorded acceptance of a named risk, not an unfiled worry; do not re-raise"* | primer → **project `CLAUDE.md` § Key Design Decisions** (one line, so promoted to always) | The plan names it as a "do-not-re-open" rule. It binds any session touching backups, billing or infrastructure, with no particular file read. Drop the `VERTEX_CACHE_DISABLED` clause: a value with a short half-life. |
| S-T7 | 14–15 *"AGENT LAYER FROZEN until Mike's go; after it, only for edits the plan names"* | primer → `agent-files.md` (replacing its stale "LIFTED" paragraph, § 5 A11) + the new `SESSION.md` | **Silent today:** a session that opens `config/agents/*.md` is handed `agent-files.md` lines 13–21, *"The freeze… was LIFTED ENTIRELY on 2026-08-02… They are ordinary editable config"*. That contradicts the 12-11 freeze. Recommend fixing this before the reset (§ 8 item 6). |

### 3.3 `docs/WORKFLOW.md` (never loaded) → loaded homes — 8

| # | Text | To | Why |
|---|---|---|---|
| W-T1 | 15–18 *"The bias: Metatron is being built as fast as possible. Mike's bugs and requests outrank machine-generated findings, which outrank things a development session noticed in passing. Process work that doesn't change what the user experiences is not work."* | the fresh intake's command (step 3/9) | It is the triage ordering, so it belongs where triage happens. |
| W-T2 | 305–309 *"Add `--with-personas` if the work runs the safety or security test suites. Without it the test fixtures in the new copy are hollow rather than absent… a suite runs to completion against incomplete data instead of failing loudly."* | `tests-and-spend.md` (`scripts/new_worktree.sh` is in its paths) | Silent: a suite passes against hollow data. |
| W-T3 | 116–121 *"Delivery fires on `Read` and only on `Read` — a `grep` survey does not trigger it, and neither does writing a file blind."* | `CLAUDE.md` § rules index, limit 1 (one clause) | It sharpens an always-on limit that is currently half-stated. |
| W-T4 | 221–225 *"Why Red is drawn where it is: those files are where a wrong change is quiet. A broken script fails immediately and loudly. A wrong line in an agent file changes how Metatron talks to you for weeks without anything erroring."* | `CLAUDE.md` § Change tiers (one clause beside "Red is also the line for who builds") | This is the rationale for the tier rule (`feedback_rationale_is_not_scar_tissue.md`). Without it, P-R1's pointer reads as arbitrary. |
| W-T5 | 227–232 *"pushing publishes to GitHub, which is irreversible in the way that matters — `git add -A` once swept 41 files of journals and clinical logs offsite."* | `deploy.md` rule 4 (one sentence) | Irreversible. Rule 4 carries the line-level incident but not this file-level one. |
| W-T6 | 382–383 *"Never reserve a backlog ID. Search for the next free `DB-MMDD-NN` at the moment of writing; two windows have minted the same one more than once."* | `archive.md` step 4 + the intake command | Found nowhere else. It only matters if the intake keeps ids. |
| W-T7 | 384–385 *"Report counts as a before/after difference, not a bare number. With two windows open… a real 53 → 48 once read as a regression."* | `archive.md` close-out + the intake command | Found nowhere else. Counts are reported at close-out. |
| W-T8 | 395–402 *"Mike's call, 2026-09-24: plan in Opus 5, review in Fable 5, build in Opus 5… The reason is independence, not capability… `/adversarial-review` defaults to Fable for exactly this reason"* | **`CLAUDE.md`** (always), worded by model line, not version: *"Plan and build on the Opus line, review cold on the Fable line (Mike, 09-24): independence, not capability. Current versions: the Mark 3 plan § 18."* | It binds every planning or review session, with no file read, and today it is reachable only through a `SESSION.md` pointer. Version numbers have a short half-life, which is why the Key Design Decisions note on providers applies. |

### 3.4 `docs/CONVENTIONS.md` (never loaded) → loaded homes — 5

| # | Text | To | Why |
|---|---|---|---|
| C-T1 | 37–69 § Testing Cost Convention: *"Before running any test suite that makes live model calls… produce a projected cost… Anchor to a real number… State the projection before starting… **Projected cost above $1.00 requires Mike's explicit approval before the suite runs.**"* Also the `require_live()` paragraph. | `tests-and-spend.md` | Silent and costs money. **Only the start gate is code:** `tests/support/live_gate.py:24-35` exits 2 without `METATRON_LIVE=1` when not on a TTY (11 runners call it). **The $1 approval is prose only**, so it stays as text and the gate becomes a one-line pointer. |
| C-T2 | 71–87 *"Three different quantities are called 'tokens' — never compare across them"* (`subagent_tokens` / raw / weighted) | `tests-and-spend.md` | Silent: an estimate quoted in the wrong unit is wrong "by a large factor". The table names Mark 1 meters, so it is rewritten when Mark 3's meters replace them. |
| C-T3 | 107–129 § Adding a new module (the five steps, including `TAGGABLE_AGENTS` and the relevance tagger) | `agent-files.md` | A Mark 1 recipe for the agent layer. It retires with `agent-files.md` at phase 4. |
| C-T4 | 133–157 § Tool pattern (the function plus `*_SCHEMA` and `register_tools()`) | `orchestrator.md` (`tools/**`) | Tools stay plain Python in Mark 3 (Key Design Decisions). This is the recipe at the point of use. |
| C-T5 | 161–202 § Model version maintenance: weekly `scripts/check_model_availability.py`; *"catalogue presence is not availability"*; *"Adopting a new model is never only a string swap"* (routing entry, the `spend_guard.yaml` price, since an unpriced model bills at the Pro rate and a missing `cache_storage_per_hour` bills at zero, and the per-model cache floor). Also the same rule in `SESSION.md` lines 182–187. | `tests-and-spend.md` | Silent: an unpriced model bills wrongly and nothing errors. Drop the line *"The live IDs are in `SESSION.md` § Model IDs"*: `routing*.yaml` is the only copy the system reads. |

---

## 4. Verbatim moves that keep their loading — 0

The class C4 lets Mike approve unread is empty, as the Fable verification predicted
([§ 2.3](mark3_mike_time_review_verify_2026-12-16_fable-5-2.md)). Every placement step 7 makes
changes when a rule loads. Moves within the never-loaded tier (WORKFLOW → INFRASTRUCTURE, say) would
qualify, but none is proposed. Step 4's verbatim moves (ROADMAP § 0 → `docs/binding_privacy_ruling.md`,
the Mark 3 records → `docs/mark3/`) are on-demand to on-demand and belong to step 1. They are not
redlined here.

---

## 5. Kept, but amended in place — 15 (the reset makes their text wrong)

| # | File and lines | Change |
|---|---|---|
| A1 | global lines 15–22 | If G-R1 passes: five steps become four, and step 2 is dropped. |
| A2 | global lines 58–64 Terminal Command Explanations | Add the general half of memory `feedback_terminal_commands_machine_and_path.md` (step 8, P2). |
| A3 | global line 218 | `~/Desktop/multi-model-mcp/archive/plans/cc_time_tracking_plan_2026-11-25.md` **goes dead at step 5**. It is the design doc of a global tool, not a Metatron record. Recommend moving it to `~/.claude/tools/` and re-pointing the line. |
| A4 | project line 22 | *"with all behavior living in editable config files"* contradicts line 24 (D3). Replace with a one-line Mark 3 description (Mirror, Sibling, units, one database per user). |
| A5 | project lines 32–34, 44–51 | `ROADMAP.md` → the Mark 3 plan. Drop item 3 (`archive/plans/parallel_chats_index_*.md` is history). Shrink the hook paragraph to one line. **The hook warns only, and checks two of the four reads** (`hook_context_gate.py:51`, `:627-644`), so the four-item rule stays as text. Add memory P11 (check a plan against recent deliberate work). |
| A6 | project lines 64–88 | The index gains three rows (§ 1). Drop the `WORKFLOW.md` pointer (line 88). Add W-T3's clause. Re-point the `paths:` in the table (step 1). |
| A7 | project lines 112–127 | Keep. Add W-T4's clause and W-T8. **Recommend adding the claude.ai Docs connector's write tools to the deny list** (§ 8 item 4). |
| A8 | project lines 135–144 Terminology | Mark 3 names (Mirror, Sibling, units, Builder) beside Mark 1's until phase 4. Time Director retired in Phase 5 and should go now. The Ollama row is the dev path only. Add memory P12 (the client is `static/index.html`). |
| A9 | project lines 165–168 privacy table | "Local only / Local LLM only" contradicts the ruling as amended on 06-18, 08-09, 10-26 and 11-18 (the ZDR VM). Point the Sensitive row's columns to the ruling. |
| A10 | project lines 193, 203–210 | Sharpen "Python 3.11+" (P-T4). Add memory P1 (`git diff --cached --stat` as its own call before a commit, three repeats). **The commit guard only partly enforces this:** it blocks only a file another session's manifest claims (`hook_commit_guard.py:596-631`), and files another window pre-staged pass as advisory (`:650-658`). |
| A11 | `agent-files.md` lines 13–21, 62–67 | The freeze paragraph: LIFTED → frozen since 12-11 (S-T7). The "runs automatically" paragraph turns false at step 9, which archives the agent-tool guard. |
| A12 | `orchestrator.md` lines 26, 30–55 | Drop the `CONVENTIONS.md` pointer. Mark § Security architecture (Phase 5) as Mark 1's, retiring at phase 4. |
| A13 | `docs-and-logs.md` table and `paths:` | Rows for `ROADMAP.md`, the phase 5 roadmap, `WORKFLOW.md`, `CONVENTIONS.md` and `archive/sessions/` go. The log moves to `docs/mark3/log/`. Add S-T3's heading clause. |
| A14 | `deploy.md` rule 4, new short section | W-T5. Memory M5 (reactive, not pre-emptive, safety nets). |
| A15 | project lines 286–300 | Re-point *"Full text: `ROADMAP.md` § Section 0"* to the new doc. Add S-T6 and memory P9 (retire obsolete mechanisms, archive and never delete code). **Flag:** "FAISS for memory" and "`age` encryption in Phase 6" are Mark 1 phase language. Phase 1's schema sitting (W4) should rule on both, not this redline. |

**Scheduled for phase 4, not this redline:** `agent-files.md` as a whole; `orchestrator.md`
§ Security architecture (Phase 5); infrastructure trap 6, as it applies to Mark 1's explicit-cache
path (the 12-16 VM probe found implicit caching fires on 3.8 Flash at 79%, and Mark 3 plans no
explicit cache); Mark 1's names in Terminology; C-T3.

**Kept unchanged** (no row needed): the project file's header and ceiling note, Four-Tier Goal
Hierarchy, "No real person's details", the backlog-id rule (A/B P1: 4/4 with, 0/4 without), the
infrastructure traps, Mike-gated work (A/B P2: 4/4 with, 0/4 without), the Red-builds line, "nothing
leaves the machine", and the binding ruling bullet. In the global file: Session Archiving's triggers
and "never partial", File References (A/B G3: keep), Terminal explanations (A/B G4: keep), Reporting
Level, Todo Lists (A/B G6: keep), Plan Mode (A/B G10: keep), Costs, The Developer's Time,
Arbitrating Consensus (A/B G8: keep), Session Primer Convention, Time Spent (apart from A3). All of
`personas.md`, `mike-time.md` (step 1 re-points its paths), and the rest of `deploy.md`.

---

## 6. D44's test, per enforced rule — is the mechanism real?

Each was read, not assumed.

| Rule | Mechanism | Really enforces? |
|---|---|---|
| Read SESSION/roadmap before editing | `scripts/hook_context_gate.py:51`, `:627-644` | **Partly.** It warns once per session, never blocks, and checks two of the four reads. The rule stays as text, and only the hook's description shrinks (A5). |
| `git diff` before staging; another window's staged files | `scripts/hook_commit_guard.py:596-631` (block), `:633-658` (advisory) | **Partly.** It blocks only a file this session wrote that another *session* then changed. Pre-staged files from another window are advisory, which is how memory P1's three repeats got through. The rule stays as text (A10). |
| Change tiers, Denied paths, deploy | `.claude/settings.json` `deny` (33) / `ask` (6) | **Yes** for deny. `ask` holds for `Edit` only; `git push` goes through ungated, known and accepted (`deploy.md:70-71`). |
| Nothing leaves the machine | `settings.json` deny `Artifact`, `WebFetch`, `WebSearch` | **Partly.** `mcp__claude_ai_Claude_Docs__create`, `__batch` and `__update` (publishes to claude.ai) are **available in sessions here and not denied**: an outbound, irreversible path of the same class as `Artifact`. The `ask_gpt`/`ask_gemini` servers also send content off-machine, which is legitimate when Mike asks. The rule stays as text, plus a deny (§ 8 item 4). |
| The log is generated from fragments | `scripts/qa_sweep.sh:79-82` | **Yes, at sweep time** (run by `/fix`, by the worker gate `hook_subagent_gate.py`, and on demand), not at edit time. A pointer is enough (P-R6). |
| One scheduler per persona | `core/scheduler.py:1203-1290` (an `flock`, plus a `/proc` scan on the VM) | **Yes** for "never two". **"`.env` must never set a persona variable" is not enforced**, so trap 5 stays whole. |
| One deploy per window | `deploy.sh:53-61`; `scripts/check_deploy_lock.sh:29` in the sweep | **Yes.** W-R8 is removed. |
| Live test start gate | `tests/support/live_gate.py:24-35` | **Yes** for the start gate (11 runners). **No** for the $1 approval (C-T1 keeps the text). |
| Vertex cache floor | `core/orchestrator.py:3895` `_pad_for_vertex_cache`, `:6200` `_CACHED_SPECIALISTS` | **Yes** on the current cached path. The "re-check after prompt shrinking" instruction is not enforced, so the trap stays until phase 4. |
| No Co-Authored-By | the `attribution` setting (the binary of 2.1.283) | **Not yet set.** It becomes enforced only once Mike adds it and a probe passes (G-R2). |
| Ceilings for CLAUDE.md and the rule files | `scripts/check_claude_md_claims.py:222-` `CEILINGS`; reported after an edit by `scripts/hook_agent_tools.py:109-170` | **Yes, but at risk:** step 9 archives "the agent-tool guard", and the ceiling report lives *inside* `hook_agent_tools.py`. D40 keeps the length checks, so step 9 must split it out first. |

---

## 7. A global ceiling — proposed: 200 lines

1. **Now: 218 lines.** The six removals cut ≈ 37 lines. A1 and A3 are about neutral. Step 8's global
   promotions add ≈ 13 (the dummy file, propose a test, the prompt rules, a ranking opens a
   discussion, rationale is not scar tissue, the conversational register, the machine and full
   path). **Projected ≈ 194.**
2. **Why 200.** It is Anthropic's stated target, which the project file notes and could not meet. It
   matches the global file's own ~200 rule for primers. And this file is paid for in **every session
   of every project**, so an adherence loss here lands everywhere. The project file needed 300
   because its keep-list of silent infrastructure traps is long; the global file has no such list.
3. **Headroom.** The precedent here (`CEILINGS`, `SESSION_VOLATILE_BUDGET`) is "just above what is
   measured, not at it". ≈ 194 against 200 is thin on purpose: a new global rule should displace an
   old one, because the global tier is the most expensive place to grow. **If Mike keeps G-R4 and
   G-R5, the file lands ≈ 206. Then set the ceiling at 215, not 200**, so it does not open in
   permanent violation, the failure the project file's header describes.
4. **Enforcement.** Add `"~/.claude/CLAUDE.md"` (expanded) to `CEILINGS` in
   `scripts/check_claude_md_claims.py`, so `qa_sweep.sh` reports it. It is outside the repo but on
   the only machine. The edit-time report goes with whichever hook survives step 9 (§ 6, last row).

---

## 8. Only Mike can decide these — each with a recommendation (all at W3; two worth taking sooner)

1. **Drop the per-session writeup from the global file (G-R1)?** It binds his other projects. The
   transcript script already gives crash insurance. **Recommend: drop.**
2. **Replace the Co-Authored-By prose with the `attribution` setting (G-R2)?** The A/B shows the
   prose is load-bearing against the harness's own reminder (0/4 without it). **Recommend: add the
   setting, probe one commit in a scratch repo, then cut to a pointer.**
3. **The five "remove" verdicts.** Numbered lists (G-R3), file naming (G-R6) and discretion (P-R2)
   are clear defaults: **recommend remove.** File rewrites (G-R4: the ask-first step was missed
   once, no overwrite in eight) and the multi-model named voice (G-R5: a position 4/4, the label
   0/4) are marginal: **recommend remove, and keep either if the format itself matters to him.**
4. **Deny the claude.ai Docs connector's write tools** (`mcp__claude_ai_Claude_Docs__create`,
   `__batch`, `__update`, `__delete`) in `.claude/settings.json`. "Nothing leaves this machine"
   currently has an open, irreversible path of the same class as `Artifact`. **Recommend: deny
   now, not at the reset.** It is a non-Red settings edit and reversible.
5. **The global ceiling:** 200, or 215 if G-R4 and G-R5 stay (§ 7).
6. **The stale "freeze LIFTED" paragraph in `agent-files.md`** contradicts the 12-11 freeze for any
   session that opens an agent file. **Recommend: fix it now, ahead of the reset.** It is one
   paragraph in a Green rule file, and the agent layer is frozen today.

**Nothing here blocks the reset.** Items 4 and 6 are live risks today, so they are worth raising
before W3.

## Cost budget for this preparation

- **Build:** the A/B was $2.66 of the $40 cap (122 headless runs). This session's own tokens are
  extra and appear on the session meter.
- **Run:** none. These are proposal files.
- **Ancillary:** at the reset, three new rule files fire on reads in their areas. `python.md`
  (≈ 8 lines) fires on most code sessions. Rough guess: ≈ 150 tokens a session.
- **Unseen:** the per-session token saving from a smaller global file. No meter reports it, and it
  is not claimed here.

**Model for W3:** Opus 5.5 runs the sitting with Mike, as the plan's row 7 sets. No split review
is needed: the redline is Mike's review.
