### 2026-12-11 (Intent vs reality: the agent layer is to be replaced by Mirror and Sibling, migrated in place; agent layer frozen; satisfaction gap switched on)

**Incoming handoff:** unchanged from § 12-10 second. `6b29a36` (off-chat handoff check) still undeployed; Hydrogen vs 3.8 Flash due 01-01 (`[DB-1210-01]`).

**The question (Mike):** has Metatron drifted from its purpose, and is a recast or simplification needed? A discussion, not a build. The intent was framed first with only the constitution read; the build was read afterwards so the contrasts would show. Full record: `docs/mark3/mark3_metatron_intent_architecture_discussion_2026-12-11.md`.

**What the build showed:**
- The watching (stated goals against actual behaviour) exists and is well designed, but it is the smallest area: ~6.6k lines of tool code and 44 commits, against ~18k/92 for admin, ~18k/81 for daily direction, and ~12k/97 for recording and correctness checks.
- The only defined success measure was admin ("absorbed work", 08-18).
- Recent effort went mostly into the tool's honesty about itself. The cause is the chain of model calls per message.
- 37% of commits touch only records.
- Build never landed a capability.
- Nothing is designed for a new user's first month.
- Mike: twin value "not close". It knows too little, and telling it is effortful.

**Decided (Mike):**
1. **Tear down the agent layer and keep the code and data layer.**
   - Replaced: the Coordinator, the subject specialists, the Synthesizer, and the chain that joins them.
   - **Not clean-room.** Design the whole thing, then migrate in place: Mirror runs beside the Synthesizer and takes over one kind of input at a time.
2. **Mirror and Sibling.**
   - **Mirror** is the one voice and the one decider, the "personal trainer", and the user's first-person proxy. The planner and admin work for it.
   - **Sibling** is the third-person observer, the "therapist". It has no voice.
   - **The push is the product:**
     - Push, but never block.
     - Methods Sibling finds work are applied without argument. Its theories about what the user should want are argued, not enforced.
     - No nagging, but no one-touch cap either: change the move.
     - The user sets how hard to push, per area.
     - The central judgement is avoidance vs a real limit, decided on evidence.
     - Every push is an experiment. A push that fades as the habit forms counts as success.
3. **Design from Mirror's interaction inward.**
   - Split the work by job in the flow, not by subject.
   - A defined unit of capability gives Build and playbooks somewhere to land.
   - A flow chart and the Book's trace matrix share one vocabulary of steps.
4. **Order of priorities:** function first, then latency and tokens (minimised, no target), then safety (a slot reserved, built before public use).
5. **Literature and experts:**
   - Web research is lifted for literature work only, scoped per session.
   - Build a literature store, plus a list of sources wanted but not accessible.
   - Experts are available.
6. **Tabula rasa reset of plans and the development environment.**
   - Only silent-failure knowledge and binding rulings carry forward.
   - The past is archived out of reach, with one index pointer.
   - Archive, Backlog and Build keep their purpose and lose the drag.
7. **Live work:**
   - The agent layer is frozen until the architecture discussion resolves.
   - Mid-build items close out, except:
     - data objects phase 4 is held;
     - the January before-Alpha safety re-run is dropped (its cost check stays);
     - the uncommitted Build Inquiry rewrite is stopped and gets archived at the reset.
   - **`satisfaction_gap` switched ON** (`config/modules/day_plan.yaml`).
8. **The constitution** needs about six edits (the push, scheduling/manager, explaining vs discretion, Sibling's view, the stale privacy paragraph, success = needed less). Not edited. Reviewing them folds into planning.

**Rejected:**
- A clean-room rebuild: it blocks working on the tool, which is why Mark 2 ended.
- Revising the Synthesizer and specialists in place: clunkier than a redesign.
- Agents split by subject.
- "Raise once" as a cap.
- Engagement, or absorbed work, as the primary measure.
- Safety first.
- Treating record-first vs Mirror-first as a forced choice: the two are intertwined.

**Believed true earlier that turned out wrong:**
- The admin-absorption metric was the product's success measure. It measured admin, not the purpose.
- Constitution's "directs, it does not schedule" and "not a manager": the intent now includes running the day and doing admin.

**Next:** the architecture and ecosystem discussion, `archive/handoffs/2026-12-11-architecture-ecosystem-discussion-prompt.md` (Opus 5.5). Fable 5.2 gives the plan a cold check.

**Not deployed.** The `satisfaction_gap` flag and `6b29a36` go out with Mike's next `./deploy.sh`.

**Later 12-11, close-out reads (Mike deployed `522d195`, which includes the other window's interview-progress change; Mike: "clear out what you can without my involvement").** Everything below was read-only on the VM.
- **Closed:**
  - Interview capture `[DB-1126-05]`: the second user's interview shows 21 of 21.
  - List offers and self-filed entries `[DB-1125-01]`: 10 of 11 entries since 12-01 are right and one is doubtful (a "one left" remark filed as a meal). The offer never fired on real use, because the only categories that crossed the bar were the build's 11-22 test rows. So the detector is alive and the yes rate is a question for the intake design.
- **Weekly look back `[DB-1126-06]` check 7 FAILS:** 12-07 gave the week ahead only. The fix is agent layer, so it is held under the freeze.
- **Model watcher run:** nothing new since 12-04.
- **Chorus pricing set to the 2027 rates early** (outside the repo; takes effect on restart).
- **Walkthrough prompt written for what needs Mike:** `archive/handoffs/2026-12-11-closeout-walkthrough-prompt.md`.
- **Corrected:** the close-out list called the meal-habit close and the 11-29 Pattern Miner read "the second user's leftovers". Both were the 11-28 walkthrough's, and both had already closed (12-01).

**Later 12-11, two more decisions (Mike):**
- **Where each agent's job goes** — record § 4.9.
  - 13 of 24 agents go: the Coordinator, the Synthesizer, the 8 specialists, the Diarist, the Goals Interviewer (folded into Mirror, because it was a second voice) and the Research agent (becomes a tool).
  - 11 narrow workers stay, each with a new job.
  - **Corrected:** the 8 specialists did not read every message. They read only when the Coordinator dispatched them, so "breadth of attention" was never what was lost. Catching nuance and detail on a subject still matters. Mike's direction for the architecture chat is a set of tools Mirror consults when needed, not subagents.
- **The save point** — record § 4.10. It is step 0 of the plan and covers:
  - a git tag;
  - the VM's commit;
  - a pull of the VM's data and persona config;
  - the app build;
  - one `docs/` file saying how to restore.

  **Rejected: a disk snapshot.** Data written after the save point is restored by replaying the verbatim inputs through the original tools. That makes every data-writing input a replayability requirement.

