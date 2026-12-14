Model: Opus 5.5, xhigh effort — the plan is the most consequential single document in Mark 3 and must hold dozens of constraints at once; length is held by the writing rules below, not by lowering effort. Fable 5.2 checks it cold afterwards (`archive/handoffs/2026-12-14-mark3-plan-cold-check-prompt.md`).

# Mark 3 (Twin) — write the plan

Mike has decided a plan gets written. **This session writes the plan and nothing else**: no code,
config or agent-file edits; the agent-layer freeze still holds. Read the code wherever the plan
touches it — read, don't edit.

**Precondition:** the intent register exists (`archive/plans/mark3_intent_register_*.md`) and Mike
has ruled on its *changed* and *missing* rows. If it doesn't, stop and say so. The literature
research is done (12-14) and Mike has made his calls on its summary; anything it left for expert
review stays marked "pending expert review", and the plan sequences it accordingly.

## Read first, in order
1. `archive/plans/metatron_flow_chart_2026-12-13.md` — **the design.** Terms (top), the charts
   (§ 1–8, including § 3a, the interruption rules), the step vocabulary (§ 9), **decisions 1–46
   (§ 10)**, the research owed (§ 11), units of capability (§ 12). Where a later decision amends an
   earlier one, the later one stands.
2. `archive/plans/metatron_intent_architecture_discussion_2026-12-11.md` — the agreed intent and
   directions; § 4.10 the save point.
3. The intent register, with Mike's rulings on it.
4. `archive/plans/constitution_edits_mark3_2026-12-14.md` — every edit approved except the
   withdrawn E5. **Mike applies them at step 0, the save point** (Mike, 12-14), by copying
   `archive/plans/constitution_mark3_applied_2026-12-14.md` over `config/constitution.md` — the
   constitution is Denied to sessions, and Mark 1's live agents keep the text they were tuned on
   until then.
5. The research: `docs/research/summary_for_mike_*.md` with Mike's calls on it,
   `docs/research/README.md` (one line per topic — open a topic file only where the plan depends
   on it), and `docs/research/expert_consults_plan_*.md`.
6. `SESSION.md` and `CLAUDE.md`.

**The plan is tabula rasa** (record § 4.8): it merges in only what is relevant from old plans —
where the register or a decision points to one — and the reset then takes the old plans out of
reach. Mark 3 records use *Mark 3* in filenames (decision 23).

## What the plan must contain
1. **Step 0 — the save point**, taken the moment the input journal goes live (decision 32): an
   annotated git tag `savepoint-pre-mirror-<date>`; the VM's commit, matching the tag; a pull of the
   VM's data and persona config with the server and scheduler briefly stopped for a clean copy; the
   app build in use; `docs/save_point_pre_mirror_<date>.md` saying what was captured, how to
   restore, how replay works and what it costs, and when the save point retires. No disk snapshot.
2. **The reset, straight after** (decisions 40, 42–44): Mark 3 records moved to a home outside
   `archive/` (propose one, e.g. `docs/mark3/`) before old records are tagged and removed from the
   working tree; the one index file; hooks re-pointed or archived as evaluated; both CLAUDE.md files
   reviewed against current practice (web access lifted for the Claude Code documentation only),
   aiming smaller, with the A/B test for uncertain instructions; Claude Code's project memory sorted
   and the Mark 1 notes moved to `memory_archive_mark1/`; the lessons file from the old Build; the
   backlog archived as a snapshot and a fresh single intake started. Nothing is ever deleted —
   retired means archived (decision 34).
3. **Phases 1–7** as decision 32, amended by decisions 33, 35 and 41: foundations (the database
   move with its short window, the Book keyed by journal id with code steps timed); **the replay
   test wherever it is most useful — not tied to 1 January** (decision 46; it is offline and
   needs only last month's messages, so it may even run before the save point to test the design
   before it is committed), pricing both candidate light models at the 2027 rates; the new runtime
   answering; **test mode with sample chats** and a quick per-user
   cut-over (Mike first) with the switch back as safety net; Sibling and the follow-through work;
   curiosity and onboarding before friends-and-family alpha; before public use (clinical detection
   is built then, not before — decision 32). The repair loop from phase 2; the knowledge pipeline
   alongside the research; Builder as guided sessions from the end of phase 4, drafted fresh then
   compared with the old code.
4. **For each phase:** what a user notices; its exit criteria (decision 35's pass conditions);
   its switch and rollback; its files by change tier (Green/Amber/Red/Denied — `.claude/settings.json`
   is the authority; Red prompts Mike; Denied is Mike's to lift; `./deploy.sh` is Mike's).
5. **The first hand-built units** (§ 12) — each with its ten parts filled or marked not needed, and
   who owns which data (the strict partition). Include **social protocols** (thank-yous, gifts,
   occasions, invitations) as an early unit on the new foundation, after the save point and the
   database move — Mike's decision in a parallel session, `archive/log/2026-12-14-01-social-protocols-review.md`,
   which carries the proposed shape and what was found wrong; whether `[DB-1201-03]` and
   `[DB-1201-04]` fold into it is still open.
6. **Everything only Mike can do**, each as a proposed guided walkthrough, never a line on a list:
   capture labelling per kind before that kind moves to capture; the sample-chat sessions;
   applying the constitution edits; approvals by class; deploys.
7. **A cost budget in all four classes** (global `~/.claude/CLAUDE.md` § Costs): build, per phase;
   run, per user per day (today about $1.73 median; Mirror estimated $0.50–0.80 at 2027 rates;
   test-mode duplication while it lasts); ancillary (backups, the staged import, storage); unseen
   (repair attempts, Builder drafts, the import's runaway guard, the deep mail pass). Anything that
   persists between calls answers the three questions there.
8. **A model recommendation per phase**, and where execution and review should run on different
   models.
8a. **Mike's time, designed in** (decision 45, agreed — target about 20–35 of Mike's hours to
   "operational"; a phone notification whenever a worker finishes or needs him): label every step *steered* (Mike in the session —
   design judgement, Mirror's voice, schema decisions, Red-tier files) or *unattended* (a spun-off
   worker in a worktree with the existing guards, ending in one finished result Mike reviews, after
   a second model has reviewed it). Batch non-blocking decisions into one weekly sitting. Testing:
   an agent plays scripted users for the sample chats and Mike runs a final set; capture labelling
   is pre-labelled by a model, with Mike labelling a blind sample that decides whether the rest is
   trusted. Estimate Mike's hours per phase and the extra agent and review tokens this trade costs.
9. **What stays open** — pending expert review or a call of Mike's — by decision number.
10. **A coverage appendix — the error check.** Map every decision 1–46, every register row Mike
    ruled *carry*, and every research call to the plan section that carries it, or "not applicable"
    with a one-line reason. **Anything without a home is an error: fix it before handing over.**

## How to write it — Mike wants no errors and no extra verbosity
- Plain and brief. Tables over prose; one line per step where one line will do.
- **Cite decisions and records by number; never restate them.** The chart file, the register and
  the research are the detail — the plan says what happens, in what order, gated by what.
- Aim for about 400–600 lines. Length is held here, not by thinking less.
- Where you are unsure, say so in a line and name what would settle it — don't pad around it.

## Output
`archive/plans/mark3_plan_<YYYY-MM-DD>.md` (the reset moves it to the Mark 3 records' new home).
Then hand it to the Fable cold check — given the records, the plan and the code, not this session.

Run `python3 ~/.claude/tools/archive_chats.py` once the plan is written. Close with `/archive`.
