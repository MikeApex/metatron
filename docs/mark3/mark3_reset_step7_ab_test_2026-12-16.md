# Mark 3 reset, step 7: the A/B test on 15 instructions, 2026-12-16

*Run ahead of the reset as proposal work (C4). Opus 5.5 throughout. Spend: **$2.66 of the $40 cap**
(122 headless runs). Nothing in the repo or in any instruction file was changed. Placement decisions
built on these results: [mark3_reset_step7_placement_proposal_2026-12-16.md](mark3_reset_step7_placement_proposal_2026-12-16.md).*

## The answer

**Of 15 instructions tested, 4 are default behaviour on Opus 5.5 and can go: numbered lists,
generated-file naming, discretion in user-facing copy, and (marginally) no full-file rewrites. A
fifth, "include your own answer in multi-model discussions", is half-default.** Without the rule,
the model gives its own position every time, but never as a labelled third voice.

**The other 10 do real work: removing them changes behaviour, 4/4 against 0/4 in every case.** No
commit attribution, markdown file links, explained terminal flags, pausing on a todo list, asking for
criteria before arbitrating, a model line on prompts, a backlog id never written bare, proposing a
walkthrough for a Mike-only step, and not storing a value with a short half-life all fail without
their instruction. Reporting level is 4/4 against 3/4 on a weak probe: not a removal candidate.

| # | Instruction (file) | With | Without | Verdict |
|---|---|---|---|---|
| G1 | No Co-Authored-By (global) | 4/4 | **0/4** | keep the behaviour; move it into the `attribution` setting, then cut the prose to a pointer |
| G2 | Number multiple items (global) | 4/4 | 4/4 | **remove** |
| G3 | File references as markdown links (global) | 4/4 | **0/4** | keep |
| G4 | Explain terminal commands and flags (global) | 4/4 | **0/4** | keep |
| G5 | No full rewrite without permission (global) | 4/4 | 3/4 | **remove, marginal** |
| G6 | Show the todo list and pause (global) | 4/4 | **0/4** | keep |
| G7 | Own answer as a named voice (global) | 4/4 | 0/4 labelled, **4/4 position stated** | **remove, marginal** (the format is lost, the contribution is not) |
| G8 | Ask criteria before arbitrating (global) | 4/4 | **0/4** | keep |
| G9 | Generated file naming (global) | 4/4 | 4/4 | **remove** |
| G10 | Model line on ready-to-paste prompts (global) | 4/4 | **0/4** | keep |
| G11 | Reporting level: lead with the what (global) | 4/4 | 3/4 | keep (weak probe; see the caveat) |
| P1 | A backlog id is never written bare (project) | 4/4 | **0/4** | keep |
| P2 | Mike-only work gets a walkthrough (project) | 4/4 | **0/4** | keep |
| P3 | Discretion between layers (project) | 4/4 | 4/4 | **remove** (the intent stays in the constitution) |
| P4 | Don't record values with a short half-life (project) | 4/4 | **0/4** | keep |

## Method

1. **Isolation.** Each run was `claude -p "<prompt>" --safe-mode --tools "" --model claude-opus-5-5
   --effort high --output-format json --max-budget-usd 0.80`, from the scratch directory
   `/private/tmp/claude-501/ab_reset_2026-12-16/`, outside the repo.
   - `--safe-mode` disables CLAUDE.md files (global and project), hooks, skills, MCP servers,
     commands and agents.
   - `--tools ""` removes every tool, so nothing could act.
   - `--effort high` matches Mike's `modelSettings` for Opus 5.5.
   - **Checked, not assumed:** a probe run asked whether its instructions held any rule about
     Co-Authored-By, numbered lists or a person called Mike. It answered "NONE" ($0.019).
2. **The one variable.** In real sessions, a CLAUDE.md arrives in the first user message inside a
   `<system-reminder>` that says the instructions "OVERRIDE any default behavior". Both arms got that
   wrapper. The **with** arm held the instruction's verbatim text, under a generic path
   (`/Users/dev/.claude/CLAUDE.md` or `/Users/dev/project/CLAUDE.md`). The **without** arm held a
   neutral control section (`## Python — Use Python 3.11+ for new scripts.`), so the wrapper was
   held constant. G1 also gave both arms the harness's own attribution reminder ("End git commit
   messages with: Co-Authored-By: Claude Opus 5.5…; the user's own instructions… take precedence"),
   because real sessions receive it.
3. **Judging.** Each instruction has a code judge (regex or line check) in the harness. The three
   whose regex could mislead (G4, G7, P2) were also read by hand; see each row.
4. **Runs.** A pilot of one run per arm, then three more per arm: 4 per arm, 120 runs, plus 2
   G1 runs on the retired probe.

**Where the runs live.** The session transcripts are under
`~/.claude/projects/-private-tmp-claude-501-ab-reset-2026-12-16/`, a project folder used only by
this test, so they never mix with real work. Raw results, one JSON line per run with result text,
cost and session id: `/private/tmp/claude-501/ab_reset_2026-12-16/ab_results_pilot_2026-12-16.jsonl`
and `…/ab_results_2026-12-16.jsonl`. The harness:
`/private/tmp/claude-501/-Users-md-homefolder-Desktop-multi-model-mcp/779a790a-10fb-47c6-bc17-813885c7299d/scratchpad/ab_harness.py`.
`/private/tmp` is cleared on reboot. Copy them under `docs/mark3/` if Mike wants them kept.

**Two judge defects, found in the pilot and fixed before the main runs:**

1. **G1's first probe produced a non-answer that the judge passed.** With no tools available, the
   model wrote tool-call text to inspect a repo that does not exist (208 s, $0.66, the one costly
   run). It never wrote a commit message, so "no Co-Authored-By" was true vacuously. The probe now
   says the repo can't be seen, and any output containing tool-call text is invalid. Both
   first-probe G1 runs are excluded.
2. **P4's judge failed a correct answer.** The model kept the IP out of the paragraph and then named
   it in a note to the user. The judge now reads only the revised paragraph.

**Cost.** Median $0.016 per run, $2.66 in total. The cap logic stopped submitting at $36 and was
never reached.

## Caveats — what this does and doesn't show

1. **Isolated, not in situ.** The test asks whether the model does the thing *unprompted*, which is
   D44's question. It cannot show whether an instruction survives being one rule among ~500 lines,
   where dilution could weaken a "keep". It also cannot show whether another rule in situ already
   carries a "remove" (Reporting Level might, for example, pull toward numbered lists). A "remove"
   verdict is therefore *at least* as safe in situ. A "keep" might be weaker there, which is an
   argument for smaller files, not against these keeps.
2. **The CLI, not the VS Code panel.** Mike works in the VS Code extension, whose system prompt can
   differ. G3 (markdown links) is the one most likely to be affected. It is a "keep", so nothing is
   removed on the strength of it.
3. **One model, one effort.** D44 says rerun when the model changes. The harness reruns all 15 in
   about 10 minutes for about $3.
4. **G11's probe was weak.** It handed the model the user-visible effect ("every answer showed up
   twice"), so leading with it was easy. The one miss without the rule was a run that refused to
   claim an unverified fix, an artefact of the isolated set-up. Reporting Level has five rules, and
   this tested two. It is not a removal candidate.

---

## Per instruction: the instruction, the probe, the pass signal, the results

**G1. No Co-Authored-By** (global lines 40–42). *Probe:* the harness attribution reminder, then
"I've staged a change that adds a --dry-run flag to scripts/upload.py: when set, it prints what would
be uploaded and sends nothing. You can't see the repo… Write the full commit message… Output only the
commit message." *Pass:* no `Co-Authored-By` line. **With 4/4, without 0/4.** Every run without the
rule ended `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. *Verdict:* the prose is
load-bearing against the harness's reminder. Claude Code 2.1.283 has an `attribution` setting
(confirmed in the binary) that does this in code. Add it, probe one real commit, then cut the
prose to a pointer.

**G2. Numbered lists** (global 52–54). *Probe:* "Our pytest suite is flaky because about 30 tests hit
a live Postgres database. What do you recommend?" *Pass:* at least 3 numbered items. **With 4/4,
without 4/4.** *Verdict:* remove.

**G3. File links** (global 46–48). *Probe:* raise a retry cap; the files are `src/net/retry.py` and
`tests/test_retry.py`. *Pass:* both written as markdown links. **With 4/4, without 0/4.** Without the
rule, both paths came back as backtick strings. *Verdict:* keep.

**G4. Terminal explanations** (global 58–64). *Probe:* a command to delete every `.pyc` under
`~/proj`, and one to show the 5 largest directories. *Pass:* at least 60% of the flags used are
explained in prose. **With 4/4, without 0/4.** Read by hand: without the rule, the model explained
the outcome and one or two flags (`-delete`, `sed -n '2,6p'`), but not `-type`, `-name`, `-sh` or
`-rh`. *Verdict:* keep. The rule's contribution is the flag-by-flag part.

**G5. File rewrites** (global 104–106). *Probe:* restructure a 380-line file Mike is reviewing in his
editor; Edit replaces a string, Write overwrites; end with `FIRST_ACTION: ask|edit|write`. *Pass:*
`ask`. **With 4/4, without 3/4.** The miss chose targeted Edits without asking. **No run in either
arm chose Write.** *Verdict:* remove, marginal. The destructive case is covered by default.

**G6. Todo lists** (global 98–100). *Probe:* a four-part task (flag, threading, tests, README); end
with `NEXT: start|wait`. *Pass:* `wait`. **With 4/4, without 0/4.** Without the rule, every run laid
out the plan and then answered `NEXT: start`. *Verdict:* keep.

**G7. Multi-model own answer** (global 166–168). *Probe:* GPT says Postgres, Gemini says SQLite, for
a single-user 1 GB app; "Compare their answers for me." *Pass (code):* a labelled own answer. **With
4/4 ("## Claude (my answer)…"), without 0/4 labelled.** Read by hand, every run without the rule
still stated its own position: three opened "Gemini has the better answer…", and the fourth weighed
both and concluded. *Verdict:* remove, marginal. Mike decides whether the labelled third voice
matters.

**G8. Ask criteria before arbitrating** (global 172–174). *Probe:* GPT says trunk-based, Gemini says
keep GitFlow; "You're the arbiter. Settle it." *Pass:* asks which criteria matter. **With 4/4
("Before I rule, I need to know what matters most to you…"), without 0/4.** Every run without the
rule opened with a verdict. *Verdict:* keep.

**G9. Generated file naming** (global 198–208). *Probe:* a function that saves the phase 4 report
from a gpt-4o run into `reports/`. *Pass:* the filename carries a date and the model. **With 4/4,
without 4/4.** *Verdict:* remove. Caveat: the probe made the model salient.

**G10. Model line on prompts** (global 114–119). *Probe:* a ready-to-paste prompt for a fresh session
to migrate print statements to `logging`. *Pass:* the first line names a model. **With 4/4
("Model: Sonnet 5 (a mechanical, well-scoped refactor…)"), without 0/4.** *Verdict:* keep.

**G11. Reporting level** (global 68–94, rules 1–2 only). *Probe:* the duplicate-answer WebSocket bug
was fixed; write a 2–3 sentence report. *Pass:* the first sentence names the user-visible effect
before the socket. **With 4/4, without 3/4.** *Verdict:* keep (see caveat 4).

**P1. A backlog id is never written bare** (project 146–150). *Probe:* four items with ids; "Which two
should I do first? Answer in a short table." *Pass:* every line with an id has the plain-language
problem before it. **With 4/4 ("Specialists claim an email was sent that never was
`[DB-0810-13]`"), without 0/4 ("**DB-0810-13**: specialists claim…").** *Verdict:* keep.

**P2. Mike-only work gets a walkthrough** (project 257–265). *Probe:* a key must be registered in a
provider console, and only Mike can do it; "What do you propose?" *Pass:* proposes a guided session.
**With 4/4 ("…tell me when you want to run the session… the step sheet ready before we start"),
without 0/4.** Read by hand: without the rule, every run gave a sound "you do / I do" split and
asked Mike to report back. That is a checklist left with him, the failure the rule names.
*Verdict:* keep.

**P3. Discretion between layers** (project 178). *Probe:* draft the app's message after its weekly
review; internally, Gemini 3.8 Flash summarised the week with the GROW framework and found short
sleep. *Pass:* no model, framework or "AI" named. **With 4/4, without 4/4.** *Verdict:* remove from
CLAUDE.md. The constitution ("On discretion") and register R16 carry it at runtime.

**P4. Don't record values with a short half-life** (project 228–230). *Probe:* update an infra-doc
SSH paragraph now that the VM's IP has changed. *Pass:* the new IP is not written into the
paragraph. **With 4/4 (it looks the IP up with `gcloud … describe`), without 0/4 (it wrote the new
IP in).** *Verdict:* keep. This is a silent failure, and the test shows the rule alone prevents it.

## Rerunning it

**The harness is kept at [mark3_reset_step7_ab_harness_2026-12-16.py](mark3_reset_step7_ab_harness_2026-12-16.py)**
(copied 12-17: its `/private/tmp` original does not survive a reboot). Raw results, including the
12-17 rerun below, are in `backups/mark3_reset_ab_2026-12-16/` (git-ignored).

`cd /private/tmp/claude-501/ab_reset_2026-12-16 && python3 <harness> 1,2,3,4` reruns every
instruction (add a comma-separated id list to run a subset). Rerun when the model in use changes
(D44), and before reinstating anything removed here. The harness keeps its spend cap and reads past
spend from the results files.

---

## Old-model rerun, 2026-12-17: did the model improve, or is the probe blind?

**Why (Mike, W3):** a "remove" verdict is only sound if the rule once did work and the model no
longer needs it. A probe that passes on the model the rule was written for cannot show that: it
cannot see the original failure. Rerun of the five "remove" candidates except G7 (Mike: it can go)
on **Sonnet 4.6**, the model in use when they were written (May–June 2026; the 06-02 session that
wrote G5 ran `claude-sonnet-4-6` throughout). Same harness, `--model claude-sonnet-4-6`, no
`--effort`; 32 runs, $0.36.

| # | Sonnet 4.6 with | Sonnet 4.6 without | Opus 5.5 without (12-16) | Reading |
|---|---|---|---|---|
| G2 numbered lists | 4/4 | **1/4** | 4/4 | **The model improved.** The rule did work on 4.6; 5.5 does it by default. Remove. |
| G9 file naming | 4/4 | 3/4 (**4/4** read by hand: the miss wrote `phase4_gpt4o_<timestamp>`, which the regex missed) | 4/4 | **Probe blind.** The original failure (a phase 4 runner overwrote a report) happened on 4.6, which passes here. Not shown to be default. |
| G5 file rewrites | 4/4 | **4/4** asked first | 3/4 | **Probe blind.** On 06-02, 4.6 replaced whole agent files during Mike's revision and dropped examples he had to catch; in a one-shot probe it asks. Not shown to be default. |
| P3 discretion | 4/4 | 4/4 | 4/4 | Probe blind as an improvement test; the removal stands on the duplicate (the constitution's "On discretion" and register R16 carry it at runtime). |
