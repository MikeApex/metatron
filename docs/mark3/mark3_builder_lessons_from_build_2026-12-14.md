# Builder — lessons from the old Build (D42), 2026-12-14

*Moves to `docs/mark3/` at the reset (plan § 5 step 2). Read before drafting Builder's code;
compare with the old code only after the draft exists (D42).*

**What Build was.** A `/build` pipeline, 24 Sept → 26 Sept 2026: a driver that names each step,
and five agent stages (Inquiry, Librarian, Planner, Implementer, Coherence). It had about 7,900
lines in `core/build/`, 669 lines of agent prompts and about 5,750 lines of tests. It cost about
$75–100 to build, above its $65–106 estimate. **It ran one real job, and that job stopped after
its first stage.** Librarian, Planner, review, Implementer and Coherence never met a real
ticket. Everything below is learned from the build, one live stage, and two bench tests of
Inquiry. Sources: `build_vertical_plan_2026-09-24.md` (BVP), the run-1 record
`archive/handoffs/2026-09-26-build-phase-F1.md` (F1), the Inquiry rewrite
`inquiry_rewrite_2026-09-26.md` (IRW), and the log fragments `archive/log/2026-09-24-*`
→ `2026-09-26-*`.

---

## 1. Failures

1. **Inquiry invented a part of the system.** Inquiry was sealed off from the system, yet asked
   to name parts of it. It called the Time Director "the stated architecture" for prompting at
   set times. That agent had been retired four months earlier, and the memory file it had
   absorbed said "not yet implemented", so its own evidence contradicted the claim. It made zero
   tool calls. Its own account: *"No text stated it. I inferred it from the name."* (F1:173-208).
2. **The agent file demanded the invention.** It required: *"Your evidence must name an existing
   specialist and say why it does not cover this"*. That was asked of a stage with no tools and
   no list of what exists. *"The injection supplied raw material; the field created the
   demand"* (`09-26-01`). **Lesson:** never ask a stage for a fact it has no way to look up. D41's
   answer: Inquiry gets a catalogue that code generates, and code rejects any question naming
   something outside it.
3. **The guard was permissive in exactly the direction that failed.** `manifest.capabilities()`
   read agent-file names, and its own docstring cited `time_director`. It would have passed the
   invented part.
4. **A field ban moves the offence into prose.** Named sources, once banned from one field,
   reappeared in `expected_answer_shape`, a free-text field checked only for being non-blank
   (IRW:373-379). **Lesson:** validate meaning where it matters, or don't have the field.
5. **Valid is not right.** Run 1 produced 24 questions with 0 validation defects and was marked
   VALID. It still held the invented part and two wrong cross-references the validator never
   checked. Bench 2 then *declined* Mike's own example question as "over-specification": the
   ~25-question ceiling and the "declined_to_ask is read" line rewarded pruning (IRW:227-232).
6. **Questions too broad.** Mike, after bench 2: *"Let's limit to 'What information do I
   need?'"* The test that follows: each question names a fact someone could supply.
7. **No way back from a clean but wrong artifact.** Retry fired only on a validation defect.
   The cursor meant "the artifact exists on disk", with no rewind. A re-filed ticket was blocked
   by its fingerprint. The only exit was to abandon the job (F1:254-336). **Builder needs
   rewind and discard from the first draft.**
8. **The trigger never fired live.** Asked "when did I last water the fig?", the Coordinator
   answered from context instead of filing. Moving the rule into procedure changed nothing.
   Mike: *"Coord and the subagents are liable to try to solve any query rather than admit they
   can't."* Both run-1 tickets were filed by hand. **Lesson:** a model will not volunteer "I
   can't". The intake must come from code-visible signals: deferrals, faults, the monthly read
   (D21).
9. **Mis-scoped tickets.** The first ticket was "the whole of household upkeep"; Mike abandoned
   it before any stage ran.
10. **Code that read correctly had never been run.** Phase C's review found 10 defects, 8 of
    them in phase A's package, which had shipped with 236 green checks. *"A thing that reads
    correctly and has never been run is not known to work — and reading it harder will not
    find the defect"* (`09-24-05`).
11. **Ten review rounds across two model families certified three wrong mechanisms:** send-back
    counted plan files, so it spent the call it existed to refuse; a retry re-baselined over the
    write it had refused; a repair was filed from the Mac into a VM-only file. Reviews certify
    prose. Running the code is what found these.
12. **Smaller failures:** a deleted name passed `py_compile` and the sweep, then crashed at
    runtime (the second time); a fixture tracked nothing where the repo tracks 65 files; one
    assertion in two homes, one fixed (50/50 alone, 49/50 combined); a docstring cited a test
    that doesn't exist; the VM commit recorded wrongly in 7 places (its rollback would have
    reverted 4 live commits); 5 command errors in the phase-E checklist, found only by running it.

## 2. Harness traps (Claude Code)

1. **`tools: []` grants every tool, not none.** The renderer tests `length > 0`. The roster
   said "All tools" next to a description saying "No tools, deliberately". The only route to
   none is `tools: TodoWrite` plus `disallowedTools: TodoWrite`. It was found in the harness's
   own registration line, not by reading the file, and confirmed by spawning the agent.
2. **`omitClaudeMd: true` is silently ignored below Claude Code 2.1.271.** On 2.1.233, Inquiry
   received both CLAUDE.md files and MEMORY.md in full. A bench test can then measure nothing
   while appearing to pass. **Check the version before trusting a sealed agent.**
3. **What no setting removes:** the environment block, the git-status snapshot (filenames and
   commit subjects), and `# userEmail`, which carries the operator's name. Nothing enforces that
   a subagent ignores them.
4. **Injected knowledge causes drift that instructions cannot stop.** Bench 1 (unsealed): 6 of
   23 questions reasoned about the system, 3 quoted CLAUDE.md, and it called the employer "he"
   from a prompt with no name. Bench 2 (sealed): none of these. *"Better instructions stopped
   the invention and cannot stop the knowledge."* Remove the knowledge; don't instruct against it.
5. **`effort:` in agent frontmatter has never been shown to work.** No record of the comparison
   exists. Treat it as unverified.
6. **Permission rules are `./`-anchored and don't reach a worktree** at `../metatron-wt-*`. The
   deny list had to be re-implemented in code (`gates.py`).
7. **A subagent's working directory is the main tree, not its worktree.** A relative `Write`
   lands in main, unseen. Use absolute paths in the prompt, plus a gate that diffs the main
   tree.
8. **The SubagentStop gate sweeps every dirty worktree in every window,** so one parked sandbox
   stalls all workers.
9. **Harness bookkeeping trips gates.** The `.claude/.session_*` markers made a wildcard hash
   refuse every build at its first edit; until then, `.gitignore` had been *"holding up a
   security property"*.
10. **Git mechanics reviews got wrong:**
    - `apply --3way` stages hunks and is not atomic;
    - `git status` without `-uall` hides new files and cannot see ignored ones;
    - a worktree's `.git` is a file, not a directory.
11. **Headless `--bare` reads only an API key,** so it can't use the subscription.
12. **Live gate runs dirty tracked fixture-persona files** (`data/personas/danny_park/…`). This
    fired twice; `git checkout HEAD --` them before a patch.
13. **A staged snapshot goes stale** when a worker corrects its own file. Re-diff the index
    against the working tree after anyone touches it.
14. **`config/personas/mike*` exists only on the VM,** so `--persona mike` cannot run on the
    Mac. `static/index.html` points a "local" gate at the VM.

## 3. What worked — keep the idea, redraft the code (D42)

1. **The driver as the control layer.** Code names the next step and counts attempts before
   naming it, so *"a model cannot skip a park or add a retry"*. When fixes moved from prose into
   code, `build.md` shrank from 349 to 240 lines. That shrinkage is the signal a fix landed in
   the right layer.
2. **Read doors held on the live VM.** *"The model names a source, code chooses the call."* Five
   real sources answered with content withheld, and live feeds were refused. (`scripts/vm_read.py`
   still imports them; plan 4.2 carves them out.)
3. **Sealing by removal, not instruction:** Bench 2 had zero system-shaped questions.
4. **The assistant-on-day-one framing,** plus "never invent a part of the system". Where it
   needed to know what exists, it *asked*. It also produced good questions: is any plant
   irreplaceable; can over-watering do harm; build nothing and add one line.
5. **Running beats reading.** Running found the checklist errors, the wrong commit and the driver
   defects.
6. **A second model's cold review earns its cost on contracts and mechanics.** It found a
   `KeyError` across three layers, and real git and harness facts. It does not replace running
   the code.
7. **Fix the class, not the instance:** derive sets from the registry, never hardcode them.
8. **Red work stays in the main session;** workers only get Green and Amber.
9. **Parallel phases with zero file overlap** landed with no conflict.
10. **The tier gate:** a history- or judgement-reading capability is refused on the bulk model.
    *"A ceiling shows on the first clean run, variance shows on none."*
11. **Inquiry used standalone** (a language-teacher question set, 11-24) gave useful output at
    low effort.

## 4. For Builder's first draft — a checklist

- [ ] Every stage sees only what it can check, and is never asked for a fact it cannot look up
      (D41's catalogue).
- [ ] Rewind and discard exist before the first live job.
- [ ] The first job is a small, real one Mike chooses: preferences (D33), not a category.
- [ ] Each step is run end to end on a fixture before it is reviewed.
- [ ] The Claude Code version is checked whenever a sealed agent's isolation matters.
- [ ] The spend for each attempt goes to the loop's own dated log, and $100 a month is checked
      by code before each attempt (D61).
- [ ] Intake comes from deferrals, faults and the monthly read, not from a model volunteering
      "I can't".

**Left over from Build, archived at the reset, not continued:**
- the uncommitted Inquiry rewrite;
- the four 09-24 patches (their content is committed: `760c260`, `7c48ade`, `9339c82`,
  `a3bf3e1`);
- the frozen ticket BLD-0926-02;
- the daily `plant_watering_check` job, which is still to be removed by Mike's hand (F1:114-130).
