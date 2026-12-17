# Mark 3 reset, step 8: Claude Code's project memory, sorted (proposal for W3), 2026-12-16

*Prepared ahead of the reset, as C4 allows: a proposal only. No memory file was moved, edited or
created, and `memory_archive_mark1/` does not exist yet. Prepared by Opus 5.5. Notes are named by
filename. Any note that carries family or contact details is paraphrased, never quoted. Companion
files: [step 7 placement](mark3_reset_step7_placement_proposal_2026-12-16.md) and
[step 7 A/B](mark3_reset_step7_ab_test_2026-12-16.md).*

**Folders.** The auto-loaded folder is
`~/.claude/projects/-Users-md-homefolder-Desktop-multi-model-mcp/memory/` (63 notes, plus
`MEMORY.md` with 63 index lines, one per note). The archive is the sibling `memory_archive_mark1/`
named by D43: outside the auto-loaded folder and outside the repo.

## The count — before equals after

| Disposition | Notes | From | To | Index line in `MEMORY.md` |
|---|---|---|---|---|
| Mark 1 notes (they describe Mark 1 as current) | 9 | memory/ | archive | dropped |
| Already superseded | 4 | memory/ | archive | dropped |
| Duplicates of a CLAUDE.md or rule text | 23 | memory/ | archive | dropped |
| Promoted (the rule now lives in a CLAUDE.md file) | 12 | memory/ | archive, after the text lands | dropped |
| Moved to a command or rule file | 6 | memory/ | archive, after the text lands | dropped |
| Product intent, now held by the intent register | 5 | memory/ | archive, after the register holds it | dropped |
| Kept: the architecture note, updated to Mark 3 | 1 | memory/ | memory/ | rewritten |
| Kept as is | 3 | memory/ | memory/ | kept |
| **Total** | **63** | | | |

| Folder | Before | After |
|---|---|---|
| `memory/` (notes) | 63 | **4** |
| `memory/MEMORY.md` (index lines) | 63 | **4** |
| `memory_archive_mark1/` (notes) | 0 (does not exist) | **59** |
| **Both folders** | **63** | **63** ✓ |

**Check at the reset:** `ls memory/*.md | grep -v MEMORY.md | wc -l` plus
`ls memory_archive_mark1/*.md | wc -l` must equal 63. Every filename must appear exactly once
across the two folders, and `MEMORY.md` must have one line per remaining note.

**A tension Mike should see, between his own two rulings.** D42 (12-14) says *"the preference notes
are untouched by the reset"*. D44 (also 12-14, numbered later) sorts them: about 20 archived as
duplicates, about 10 promoted, about 7 moved to commands or rules. This proposal follows D44,
because it is the later and more specific ruling. Following it leaves 4 notes in the auto-loaded
folder. **If Mike meant D42 to protect the preference notes, then the 23 duplicates and 12
promotions would stay where they are, and only the Mark 1, superseded and intent notes would move:
`memory/` would keep 39.** Recommendation: D44's sort. A preference held both in memory and in
a CLAUDE.md file has two homes, and the memory copy is the one nobody updates. Three notes below
show that already happening: `feedback_archive_verbatim_timing.md` contradicts the global file;
`feedback_archive_chats.md` says "four steps" where there are five; and `project_privacy_never_cloud.md`
holds a carve-out the ruling withdrew.

**From then on** (D44): *"stable corrections are promoted at each `/archive`"*. Proposed line for
the slimmed `/archive` (step 9): *"A correction Mike has made twice becomes a rule in its home
(global, project, area rule or command), not a memory note."*

---

## 1. Mark 1 notes → archive (9), and the already superseded (4)

| Note | Why it goes |
|---|---|
| `project_diarist_architecture.md` | the Diarist is a Mark 1 agent; it retires at phase 4 |
| `project_model_comparison.md` | Phase 3–4 (May) model results: Sonnet 4.6, o3, Gemini 3.1 Pro, all superseded |
| `project_model_cost_analysis.md` | a preliminary May analysis of Mark 1 agents; Mark 3's costs are in its plan § 17 |
| `project_provider_config.md` | a May provider table (Sonnet 4.6, o3, 3.1 Pro preview); `routing*.yaml` is the authority |
| `project_local_llm.md` | the May decision "Ollama before any real data", hardened by the 06-10 ruling and then amended (ZDR VM) |
| `project_revision_notes.md` | Phase 5 revision checkpoints |
| `project_design_review_deferred.md` | a review of Pattern Miner and Coordinator routing; both retire |
| `feedback_goals_interview_design.md` | design of Mark 1's `goals_interviewer.md`. Mark 3: "the interview never ends" (D9); curiosity replaces the form |
| `project_workflow_commands.md` | the 08-09 workflow ("four commands", `docs/WORKFLOW.md`); step 7 removes that file and step 9 rebuilds the commands |
| *superseded:* `feedback_session_logging.md` | marked SUPERSEDED 08-09 in its own index line (D44's "1 superseded") |
| *superseded:* `project_agent_file_freeze_lifted.md` | marked SUPERSEDED 12-11 (D43's three) |
| *superseded:* `project_code_dominant_rebuild_notebook.md` | marked SUPERSEDED: the notebook closed 11-23 (D43) |
| *superseded:* `project_coordinator_synthesizer_architecture.md` | marked SUPERSEDED: slated for replacement 12-11 (D43) |

## 2. The architecture note → updated to Mark 3 (kept)

`project_architecture_rethink_mirror_sibling.md` currently says the agent layer is *"to be
replaced… frozen until the architecture discussion resolves"*, and names the 12-11 handoff prompt as
"the next step". Both turn stale at the reset. **Proposed text** (rename to `project_mark3.md`,
index line *"Mark 3 — what Metatron is now; read the plan first"*):

> **Metatron is Mark 3 (Twin)** since the reset of `<date>`. Mirror is the one voice and the one
> decider. Sibling is the background observer. Units of capability and Builder replace the
> Coordinator, the specialists, the Synthesizer and Build, migrated in place: the code and data
> layer stays and moves into one database per user. **Read first:** `docs/mark3/mark3_plan_2026-12-14.md`,
> the save-point doc, and `docs/mark1_archive_index_<date>.md` (how to retrieve any Mark 1 record
> from the tag). **The Mark 1 agent layer stays frozen** until phase 4 retires it; until then, only
> edits the plan names. Mark 1 memory notes are in `memory_archive_mark1/`.
> **Why:** the build had drifted toward admin and keeping a model chain honest, the watching was the
> smallest area, and agents were split by subject instead of by job (12-11). **How to apply:**
> treat Mark 1, Mark 2 and the June roadmap as input, not authority.

## 3. Duplicates → archive (23), shown side by side

**Only one is word-for-word identical,** and code checked that. Each note's sentences were
normalised and searched for in both CLAUDE.md files, the six rule files and `docs/INFRASTRUCTURE.md`.
`feedback_file_links.md` is the only note whose rule sentence appears verbatim. Every other pair is
a rewording, as the Fable verification predicted. **Marked by exception:** the "Residue" column
names anything the note holds that its pair does not. A blank residue means nothing is lost.

| # | Note: its rule, in its words | The text it repeats (file, lines) | Identical? | Residue (what archiving loses) |
|---|---|---|---|---|
| D1 | `feedback_file_links.md`: "Always write file references as markdown links: `[filename.py](path/to/filename.py)` — never as plain text or backtick-only strings." | global 48: the same sentence, plus "User wants to click files directly from chat." | **yes** | — |
| D2 | `feedback_no_coauthor.md`: "Never add 'Co-Authored-By: Claude...' lines to git commit messages… No exceptions." | global 42: "Never add `Co-Authored-By:` attribution lines to commit messages. User considers it clutter…" | reworded | — (step 7 G-R2 moves it into the `attribution` setting) |
| D3 | `feedback_numbered_lists.md`: "Always number multiple recommendations, findings, or parallel streams of thought… 2+ distinct… number them." | global 54: "Always number multiple recommendations, findings, options, or parallel threads…" | reworded | — (step 7 G-R3 proposes removing the global copy too: A/B default) |
| D4 | `feedback_terminal_command_explanations.md`: "include a brief explanation… What the command will do… What the key command/flags mean in plain English (e.g., 'ls is the list command…')" | global 60–64, the same two bullets | reworded | an `ls -la` example |
| D5 | `feedback_ask_criteria_before_deliberating.md`: "ask the user what criteria matter most… Don't impose a framework unilaterally… unless the user has already specified them." | global 174: "ask the user what criteria or direction matters to them. Don't impose a framework unilaterally…" | reworded | the "unless already specified" clause, which is implicit |
| D6 | `feedback_participate_in_group_discussions.md`: "always include my own answer alongside the others… clearly labeled." | global 168: "always include my own answer as a named voice alongside theirs…" | reworded | — (step 7 G-R5 proposes removal; archive this either way, or it keeps the rule alive) |
| D7 | `feedback_plan_mode_editing.md`: "The Plan Mode panel… is read-only… edit the plan `.md` file directly… `[PM: comment]` markers" | global 112: the same, condensed | reworded | "remind him when asking for a plan review" (implicit) |
| D8 | `feedback_report_filenames.md`: "name test output reports with date and model/provider in the filename (e.g. `phase4_report_2026-05-19_claude-sonnet-4-6.md`)" | global 198–208 § Generated File Naming | reworded | — (step 7 G-R6 proposes removal; archive this either way) |
| D9 | `feedback_reporting_level.md`: four numbered rules. The note itself says: "**The binding copy is `~/.claude/CLAUDE.md` § Reporting Level… do not restate a rule here.**" | global 68–94 | reworded (it says so itself) | — |
| D10 | `feedback_anchor_before_identifier.md`: "state the problem in plain language first, then the `[DB-XXXX-XX]` id…" | project 146–150 (the same example, `[DB-0810-13]`) | reworded | — (A/B P1 keeps the project copy) |
| D11 | `feedback_pre_edit_context_check.md`: "read `SESSION.md`, the roadmap it points to… and any file-ownership/freeze rules… Full rule now lives in the project's `CLAUDE.md`" | project 28–51 | reworded (it points to its pair) | the 07-27 incident narrative (in the project log) |
| D12 | `feedback_constitution_no_edit.md`: "Do not alter `config/constitution.md` without explicit instruction from the user." | project 101 (Denied) and `settings.json` deny `Edit(./config/constitution.md)`, **enforced** | reworded | "raise a constitution-shaped principle with Mike first", covered by D49's edit process |
| D13 | `feedback_discretion_no_sausage.md`: "Users should never see the methodology behind the tool's behavior…" | project 178 (Discretion between layers) | reworded | examples (the hypothesis opening, framework labels). The constitution's "On discretion" and register R16 carry the intent. Step 7 P-R2 proposes removing the CLAUDE.md copy (A/B default). |
| D14 | `feedback_hypothesis_internal.md`: "Keep [the hypothesis framing] in CLAUDE.md. Do not expose it to users." | project 182 | reworded | — (step 7 P-T3 moves the CLAUDE.md copy to the register) |
| D15 | `feedback_terminology_naming.md`: the five-row naming table; "never say 'Claude' to mean the runtime model…; 'Provider' is too abstract" | project 131–144, the same table | reworded (one table row identical) | "avoid 'Provider' in docs", which project line 144 covers |
| D16 | `feedback_never_publish_offmachine.md`: "Nothing about the Metatron project leaves Mike's machine unless he asks… write a file — `archive/plans/` is the convention." | project 117–127 (one sentence identical) and `settings.json` deny `Artifact`/`WebFetch`/`WebSearch` | reworded | — |
| D17 | `feedback_mike_input_is_design_by_default.md`: "the default is design → `config/agents/*.md`… Promotion deletes the original" | `agent-files.md` 122–146 § Two kinds of preference | reworded | — (and the rule retires with Mark 1's agent files at phase 4) |
| D18 | `project_privacy_never_cloud.md`: the 06-10 ruling and the 06-18 amendment; "**Do not over-apply… Persona testing… may use any cloud model freely**" | project 298 (the ruling and four amendments); `ROADMAP.md` § 0 | reworded, and **stale and unsafe** | **Do not carry the residue.** The "persona testing may use any cloud model" carve-out was **superseded 07-28** (`ROADMAP.md:290-293`: "nothing at runtime distinguishes a synthetic persona from a real one"). The note also says "head layer… run local", which the amendments overrode. Archiving it removes a silent risk. |
| D19 | `project_gcp_billing_infra.md`: "a hard-cap trip is an outage, not a cost event… read the numbers there [INFRASTRUCTURE], not here" | project 231–237 (traps 3, 4) | reworded | — |
| D20 | `project_vertex_cache_padding.md`: "Vertex AI rejects `CachedContent` creation for prompts under ~4096 tokens… `_pad_for_vertex_cache()`… re-check real prompt sizes" | project 241–246 (trap 6) | reworded | a dormant Anthropic-cache floor (1024), not live |
| D21 | `feedback_archive_chats.md`: "'archive this chat' = run `/archive`… **four steps**…" | project 269–276; `archive.md` | reworded, and **stale** (five steps now) | — |
| D22 | `feedback_archive_verbatim_timing.md`: the four triggers; "A mid-session run is a partial capture by design; **re-run after closing for the complete one.**" | global 28–36 | reworded, and **it contradicts its pair**: the global file says *"do not… propose re-running the script once the session closes"* | **Do not carry the residue.** Archiving it removes the contradiction. |
| D23 | `feedback_local_mac_switchover.md`: "`sudo pmset -a sleep 0 disksleep 0`… `launchctl load ~/Library/LaunchAgents/com.metatron.server.plist`… reverse with…" | `docs/INFRASTRUCTURE.md:507-508`, the same commands | reworded | "remind him proactively when he switches to local". Loud if missed (the Mac sleeps and the connection drops). Both copies cite an `archive/sessions/` file that step 5 removes, which step 1 must re-point. |

**Kept, not archived, although it repeats a project rule:** `feedback_no_real_names_in_code.md`
repeats project line 172 (no real person's details in code, config or agent files). **Its residue is
a list of the real names and personal details to check new text against.** That list must never go
into the repo, and memory is the right place for it, outside the repo. Recommend keeping it as
memory and trimming its body to the list and the check.

## 4. Promotions (12) — the rule moves into a CLAUDE.md file, then the note is archived

**Eight go to the global file, which changes their scope from this project to every project
(a tier change in C4's terms).** Four go to the project file. Each row gives the text to add.

| # | Note | To | Proposed text |
|---|---|---|---|
| P1 | `feedback_check_staged_before_commit.md` | project § Deploy safety (lines 203–210) | **"Before any commit, run `git diff --cached --stat` as its own tool call and read it, never chained to `git commit`.** Another window's staged files ride into a commit that names only yours, and an earlier empty check is stale: it happened three times (11-23 twice, 12-14), each time with the check chained. If anything staged is not yours, stop and ask Mike. The commit guard only advises on such files." |
| P2 | `feedback_terminal_commands_machine_and_path.md` | **global** § Terminal Command Explanations, plus project § Mike-gated work | Global: *"- Which machine it runs on, and full paths (or a `cd` first). Never assume the working directory: a command run from the wrong one fails with 'no such file'."* Project: *"Every VM command in a walkthrough comes with the tunnel command from the MacBook, in both forms (tunnel in, then the command; and one-shot `--command`) (Mike, 11-24)."* The tunnel command itself stays in `docs/INFRASTRUCTURE.md:567`. |
| P3 | `feedback_propose_tests.md` | **global** § Reporting Level, rule 5 | append: *"After a testable change, end with a short **To test:** one or two steps, what to observe, and the pass signal."* |
| P4 | `feedback_prompt_means_prompt.md` | **global** § Plan Mode (after the model-line paragraph) | *"**'Write a prompt' means deliver the prompt, not run the work.** Give it in chat or as a file he pastes, and execute nothing beyond what producing it needs: he keeps planning chats clean (08-27)."* |
| P5 | `feedback_reprovide_prompts_in_full.md` | **global** § Plan Mode (same paragraph) | *"Every prompt he will paste is written out in full where it is needed, with its model line, never as 'the earlier prompt with X changed' (09-19)."* |
| P6 | `feedback_ranking_opens_discussion.md` | **global** § Arbitrating Consensus | append: *"His first answer (a ranking, a pick) opens the discussion; it is not licence to write the plan. Deliberate with him, and write the document when he asks for one (rejected as premature 09-19 and 12-11)."* |
| P7 | `feedback_rationale_is_not_scar_tissue.md` | **global**, new section *Trimming instruction files* (3 lines; it could take the place of § File Rewrites if step 7 G-R4 passes) | *"When cutting an instruction file to a ceiling, never cut the sentence that explains why a rule holds. Without it the rule reads as fussiness and gets ignored. Cut duplicated history and restatements of other files instead; if only rationale is left, restructure to absorb the new lines (Mike, 08-10)."* |
| P8 | `feedback_dummy_file.md` | **global**, new one-line section *New projects* | *"Create an empty `dummy` file at the root of every new project; Mike clicks it to keep the IDE's open-file context empty."* |
| P9 | `feedback_remove_obsolete_legacy_decisions.md` | project § Key Design Decisions | *"- **A mechanism that a later, larger decision made obsolete is retired, not kept as a fallback** (Mike, 09-24: otherwise 'the tail wags the dog'), and **retired means archived, never deleted** (Mike, 12-14: 'No code should ever be deleted')."* |
| P10 | `feedback_pair_technical_with_plain.md` | **global** § Reporting Level, closing paragraph | append: *"The register is conversational: problem first, worked examples with real times and values, not compressed design-doc prose, even when he is reviewing code (08-28)."* The rest of the note is already superseded by Reporting Level, as the note itself says ("this one wins on scope"). |
| P11 | `feedback_check_plan_against_recent_work.md` | project § Mandatory Pre-Edit Context Check, item 5 | *"5. **What a recent session deliberately did to the same file**: `git log --oneline -- <file>`, its log entry, and `git show <sha>~1:<file>`. Say in the plan what the check confirmed and what it killed."* The write-time briefing shows recent commits, but only at the edit, after the plan is written. |
| P12 | `project_metatron_client_location.md` | project § Terminology | *"**The app** is `static/index.html`, the same file inside the APK (`android/`). `~/Desktop/chat`, an additional working directory, is Chorus, an unrelated app (an exploration once reported on the wrong one, 08-20)."* |

## 5. Moves to commands or rule files (6), then archived

| # | Note | To | Text to add |
|---|---|---|---|
| M1 | `feedback_backlog_cluster_at_item_level.md` | the fresh intake's command (step 3/9; `backlog.md` until it is replaced) | *"Group to-dos by feature, never by machine-log signature: a signature is evidence a problem is real, not work. Omit items only waiting (`@waiting:`, `@session:`) unless their condition has arrived. Say 'open an item', not 'file it'."* |
| M2 | `feedback_backlog_items_must_exit.md` | the intake command + `archive.md` step 4 | *"Confirm a fix in the session that makes it, or time-gate it with the date it becomes checkable. A closed item is removed, with its evidence moved to the closed file, and a sweep only shortens or removes. Don't ask Mike's permission for work already authorised: do it, make the cleanup provable, report."* |
| M3 | `feedback_check_deploy_targets.md` | `fix.md` step 5 + `archive.md` close-out report | *"Say whether the change needs a deploy: `core/` and `config/` go to the VM, the client goes to the APK, Mac-only tools need none."* |
| M4 | `feedback_live_run_verify_model_and_spend.md` | new `tests-and-spend.md` (step 7 § 1) | *"A live run is evidence only for the model it actually called. Before it, check each agent's model and set the runner's cap to the remaining authorisation. Report spend from the meter's deltas, and suspect the estimate first. Never let a subagent run a live script, and never run one from a worktree: with no `.env` it routes to Ollama (12-01/02: a run verified the wrong model and overspent ~50%)."* |
| M5 | `feedback_reactive_not_preemptive_automation.md` | `deploy.md`, new short section | *"A safety net's override triggers only on the failure it recovers from, never pre-emptively on routine runs (the billing override, 07-27)."* |
| M6 | `feedback_no_unrequested_backlog_filing.md` | `archive.md` step 4 + the intake command | *"File only concrete defects this session surfaced that clear the bar, never 'consider/link/decide' items from a discussion, unless Mike says to. Mention it in the close-out instead (reverted twice: `4559b91`, `f65836c`)."* |

## 6. Product intent (5) → the intent register, then archived

| Note | In the register? | Action |
|---|---|---|
| `project_family_mode.md` | **yes, R60** (and M12, "one database per user could rule out Family mode") | archive |
| `project_observer_agent.md` | **yes, R88** (Builder repair; D39) | archive |
| `project_future_revisions.md` | **yes, R89** (E6b approved) | archive |
| `feedback_dynamic_baselines.md` | **no.** R50 covers per-area baselines, not timing windows | **add R90:** *"Timing baselines are per-user variables over universal defaults, scoped to any set of days, with strong or preferred windows per activity; never a weekday/weekend split or one 'working hours' (Mike, 10-26)"*, then archive |
| `feedback_design_for_outcome_not_litmus.md` | **no** (searched: "litmus", "fiduciary", "starting point") | **add R91:** *"Design for the user's contentment overall, not a constitution litmus test per piece; rules and weights are per-user starting points tuned by magnitude and measured outcome; the fiduciary test is the boundary (Mike, 12-13)"*, then archive |

## 7. Kept as is (3)

| Note | Why it stays |
|---|---|
| `project_ask_gpt_mcp.md` | reference about the three global MCP servers (where they live, how conversations reset), not a rule. Its line "always include Claude's own answer" duplicates the global file (D6), so trim that line. |
| `project_wearables_research.md` | where the 11-16 wearables spec lives (a transcript, which step 5 leaves in place) and the decision state. Nothing else holds it. |
| `feedback_no_real_names_in_code.md` | see the end of § 3: its name list must stay out of the repo. |

---

## Only Mike can decide

1. **D44's sort or D42's "untouched"** (the tension above). It decides whether `memory/` ends at 4
   notes or 39. **Recommendation: D44.**
2. **The eight global promotions** (P2–P8, P10) bind all his projects. **Recommendation: promote.
   Each is a general working preference, stated by him and no longer Metatron-specific.** Mark any
   that should stay Metatron-only, and it goes to the project file instead.
3. **Registry rows R90 and R91** (§ 6). They are his intent in the register's words, so they need
   his yes before the notes are archived.

None of these blocks the reset. They are W3's agenda.
