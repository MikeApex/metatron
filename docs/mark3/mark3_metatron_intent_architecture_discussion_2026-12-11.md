# Metatron — intent and architecture discussion, 2026-12-11

**Status: a discussion record, not a plan. Nothing here authorises a build.** Mike with Opus 5.5.
Next: the architecture and ecosystem discussion —
[2026-12-11-architecture-ecosystem-discussion-prompt.md](../handoffs/2026-12-11-architecture-ecosystem-discussion-prompt.md).
Opus plans; Fable 5.2 checks the plan cold before anything is built.

---

## 1. Why this happened

Mike asked whether Metatron has drifted from its purpose and whether a recast or simplification is
needed. Method: frame the intent first, with only `config/constitution.md` read, then compare it
with the build so the contrasts show.

## 2. The intent, as agreed — the yardstick

1. **Purpose:** help users live a more fulfilling, happy and meaningful life, long-term. **A product
   for many users**, not only Mike.
2. **Two gaps, both in scope.** (a) The user knows what they want and doesn't do it. (b) What the
   user says they want isn't what would fulfil them — goals contradict values under internal and
   external pressure. Metatron evaluates both. The machine's advantage is dispassionate observation
   the person can't do on themselves, and that dispassion lives **in the record** — memory and
   counting — not in a model's opinion, which drifts toward agreeing with the user.
3. **Mirror and Sibling** — § 4.2.
4. **Admin clears the table for meaningful action.** Where the big services can't be driven by
   another tool, Metatron does the admin itself — otherwise they capture the user's attention and
   Metatron can't compete. Where existing AI services can act for the user, use them. **Admin is
   held at steady state for now.**
5. **Anticipatory at every time range** — one or more steps ahead, from today's logistics to
   next year's patterns.
6. **Self-development:** a user's need or an error → automated build → generic capability for
   all users → human QA. It needs a gate (code and/or judgement, human or AI); the gate's design
   is secondary but required.
7. **The wider circle** (family, community) comes in from the wellbeing literature, not as a value
   the tool holds.
8. **New users:** forward momentum and curated early "aha" moments. The novelty window is when the
   relationship forms; capturing it is part of the engagement cycle.

## 3. What the build showed

1. **The watching exists, is well designed, and is small.** Pattern Miner (weekly; its brief: *"the
   gap between stated belief and measured reality is high-value signal"*); a nightly
   intentions-against-done check; the satisfaction gap (built 11-24, off until today). Tool code by
   area, sorted by filename, rough:

   | Area | Tool code | Commits |
   |---|---|---|
   | Admin — calendar, mail, contacts, messages, places | ~18k lines | 92 |
   | Daily direction — tasks, day plan, ranking, goal breakdown | ~18k | 81 |
   | Recording the user's days and lists, plus correctness checks | ~12k | 97 |
   | Self-knowledge and the gap | ~6.6k | 44 |

2. **The only defined success measure was an admin measure** — "absorbed work", things handled so
   the user didn't have to (`tools/analytics.py`, Mike 08-18). Mood is logged in fixed bands since
   08-09; nothing tracked whether it, or the gap, improves.
3. **Recent work went mostly into the tool's honesty about itself** — actions claimed and not
   taken, facts acknowledged and never saved, a Coordinator silently routing nothing. All seven
   backlog Now items are admin or app reliability. The cause is structural: a chain of model calls
   per message (Coordinator → specialists → Synthesizer), and each handoff loses or misstates.
4. **Agents were split by subject** (health, finance, relationships …) — a filing scheme, not a
   flow. Each specialist became a small Metatron (logs, contacts, its own interview, a mandatory
   proactive scan every turn, flags, suggestions) pushing its own agenda at the Synthesizer. The
   Synthesizer's file is a record of incidents (08-18 audit: *"almost entirely every-turn
   behavioural judgement"*, each rule *"bought with a live defect"*). Specialists also write the
   record, so knowledge enters only as a side effect of conversation.
5. **Project paperwork is heavy.** 398 of 1,089 commits (37%) touch only records; the project log is
   16k lines; `ROADMAP.md` is 1,177 lines, still organised around June's phases.
6. **Build never landed a capability**; paused 11-18. Its steps decide *how* to build, not
   *whether*.
7. **Nothing is designed for a new user's first month.**
8. **Mike's experience:** twin value is "not close" — it doesn't know enough, and telling it is
   effortful. Real results in organisation, admin and task management; minor in personal
   development.

## 4. Agreed directions

### 4.1 Architecture

1. **Tear down the agent layer; keep the code and data layer.** Replaced: the Coordinator, the
   subject specialists, the Synthesizer, and the chain that joins them. Kept where they fit the new
   design: the stores, procedures and code checks — goals, tasks and obligations, day plan, ranking,
   contacts, logs, data objects, places, intake, scheduler.
2. **Not clean-room.** Mark 2 ended (11-18) because a clean-room rebuild blocked working on the
   tool, and that still holds. **Design whole; migrate in place:** Mirror runs beside the
   Synthesizer and takes over one kind of input at a time; each specialist retires when its
   replacement is live; the data never moves.
3. **Design from Mirror inward; build foundation-up.** Start from Mirror's interaction with the
   user and derive the ecosystem that must exist behind it — what Mirror must know, where that comes
   from, who observes, who executes, how it flows. Data objects and the whole flow need clarity
   before building. The first build went from mission to development without this step.
4. **Split by job in the flow, not by subject.** Subjects become categories in the record and
   domain knowledge (playbooks).
5. **One decider: Mirror.** The planner, admin and every other executor work for Mirror. Every
   message on every channel — chat, push, morning brief — is Mirror's decision, even when code
   drafts it.
6. **One voice, two layers.** Code merges everything that could be raised (Sibling's observations,
   overdue items, the day plan, admin that needs the user) into **one ranked agenda** weighed
   against the user's goals; Mirror picks what matters now and says it. A conflict becomes one
   recommendation with a reason. Admin that doesn't need the user never reaches the agenda.
7. **Mirror's instructions hold only judgement and voice.** Everything procedural is code,
   delivered as settled fact — otherwise Mirror becomes the Synthesizer again.
8. **The unit of capability:** record categories + a playbook + code + any gates + how Mirror uses
   it. This is what Build lacked — somewhere to land — and where Build and the playbooks were already
   heading. Formalise it in the architecture; Build is redesigned against it, later.
9. **Latency and tokens: function first, then minimal, no target.** The user waits for one model
   call; everything else happens before or after. Cost per user per day visible from the start.
10. **Safety: function first.** Keep what is live for current users during migration; reserve a
    slot between Mirror's draft and the user; build it out before public use, from the literature
    and expert review. Safety work must not crowd out getting a functional tool.

### 4.2 Mirror and Sibling — the push

- **Mirror is the personal trainer.** First person, the user's proxy; decides, acts, speaks; the
  only voice the user hears. The far-sighted self, outside the user's head (the planner–doer model,
  Thaler and Shefrin).
- **Sibling is the therapist.** Third person; the background observer and analyst; no voice, no
  decisions; writes evidence-backed observations to the record.
- The user hears only the trainer — a trainer who has read the therapist's notes, so Mirror's
  manner needs the therapist's tact.

1. **The push is the product.** Without it Metatron is a chatbot and an organiser. Hiring Mirror is
   the consent, given once for the relationship — like hiring a trainer; Ulysses asking to be tied
   to the mast.
2. **Push, never block.** User agency is never meaningfully impeded. Mirror may set defaults, keep
   time clear, order the day and act for the user — visibly and reversibly. It never lies.
   Anything irreversible that goes against the user's wishes in the moment waits for the user.
3. **Methods vs goals.** Sibling's read on *what works on this user* — Mirror applies it directly,
   without argument. Sibling's read on *what the user should want* — raised and argued, acted on
   only once the user takes it on.
4. **No nagging, and no cap on engagement.** Never repeat the same move; change the move. Nagging is
   lazy and ineffective. The toolbox comes from the literature — implementation intentions,
   commitment devices, temptation bundling, friction and defaults, fresh starts, social
   accountability, timing to readiness — and what works is measured per user.
5. **The user sets how hard to push, by area,** adjustable any time; set at intake (itself an early
   "aha").
6. **Mirror's central judgement: avoidance, or a real limit?** Decided on evidence Sibling supplies —
   anticipated against experienced satisfaction, sleep, mood, past pattern — not in the moment.
7. **Every push is an experiment.** Success, failure or pushback goes back to the record, so Mirror's
   results check Sibling's theories and its determinations get stronger.
8. **The push is scaffolding and should fade.** Pressure felt as controlling undermines motivation;
   pressure the person endorses sustains it (self-determination research, Deci and Ryan) — consent
   and the dial are what make the push work, not only what make it ethical.

### 4.3 Knowledge is the binding constraint

The twin is limited by what it knows, and telling it is effortful. Intake paths are first-class:
bulk import from accounts (mail, contacts, calendar …) for people with a long digital history;
passive streams; and, for everyone else, conversation that doesn't feel like filling in a form —
Mirror's craft.

### 4.4 Measures

1. **Primary:** the gap closing (or the user knowingly revising the goal); the push fading for the
   same behaviour; wellbeing measures chosen from the literature.
2. **Secondary:** product health — activation, habituation, engagement. Needed, never the goal.
   "Amount of data shared" is never a target.
3. The whole area needs definition from the literature.

### 4.5 Design and trace share one vocabulary

- A flow chart of how every piece interacts with every other.
- **The Book** (`tools/metatron_monitor.py`, the trace viewer fed by `core/trace.py`) extended to a
  matrix: every input — user message, voice, attachment, WhatsApp, mail, calendar, scheduler tick,
  phone signal, import — tracked from initiation through each code step and judgement gate to each
  output — a Mirror message on any channel, a data write, an action in the world, a Sibling
  observation, a fault record.
- The same named steps in both, so a real trace can be laid over the design and the gaps show.
  Mark 2's trace requirement (R1, settled before the record format) carries forward.

### 4.6 Constitution — edits to review during planning

Not edited — Tier 0, Mike's edit. Review folds into planning; the architecture discussion may add more.

1. **Add the push:** consent by hiring Mirror; push, never block; a per-area dial; always
   overridable; never deceives.
2. **"Directs, it does not schedule" and "not a manager" are out of date** — Mirror runs the day and
   does admin.
3. **"Always explains its reasoning" contradicts "shares results, not process."** Resolve: explains
   its reasoning about the user's life when new or asked; never exposes the machinery; never deceives.
4. **Sibling's own view** — evidence-based, including where stated goals and fulfilment diverge;
   framed as evidence, compatible with "no position on values".
5. **The privacy paragraph is stale** — the `private_why`/`shareable_what` split was collapsed; cloud
   processing with consent; account import ahead.
6. **Success means being needed less** for the same behaviour. Optionally recast the relationships
   paragraph as evidence.

### 4.7 Literature and experts

- A deep review is needed: behavioural science, habituation, wellbeing measures, motivational
  interviewing and related practice.
- **Web research is lifted for this work** (Mike, 12-11) — lift it scoped, in the session that runs
  the research.
- Build **a depository of literature**, plus **a list of sources wanted but not accessible**, each
  with what it would add.
- **Experts are available** for big-picture direction and possibly ongoing advice. Interim designs
  are marked "pending expert review"; questions are prepared in advance so a consult is one focused
  session.

### 4.8 Development environment — reset

1. **Tabula rasa.** Once relevant elements are merged into the new plan, former plans, flags and
   milestones are archived **out of reach** of sessions and hooks; git history keeps everything; one
   index file says where hard-earned knowledge lives and how to search it.
2. **Carry forward only what fails silently, plus binding rulings** — the infrastructure traps, the
   privacy ruling, deploy safety, the constitution. (Mark 2's test: if the failure a rule prevents
   is silent, it cannot be archived.)
3. **Keep the reset small** — "merge in the relevant elements" must not become an audit of 16k lines.
4. **Archive, Backlog and Build keep their purpose and lose the drag.** Rebuild the environment —
   project `CLAUDE.md` included — from three purposes: nothing said or decided is lost; nothing
   actionable is forgotten; nothing that fails silently is forgotten. A guard returns only when a
   failure shows it is still needed; some current guards compensate for older Claude behaviour.
   Mike's personal preferences (global `~/.claude/CLAUDE.md`, memory) are untouched.
5. **What is rebuilt vs replaced:** the product's agent layer is replaced and migrated in place; the
   development environment is rebuilt from its purposes. The product is not rebuilt from scratch.

### 4.9 Where each agent's job goes

The first row is agreed (Mike). The rest is the proposal Mike confirmed as the shared picture on
12-11, for the architecture discussion to settle in detail. Of today's 24 routed agents, 13 go and
11 stay.

| Today | What replaces it |
|---|---|
| Coordinator, Synthesizer, the 8 subject specialists | **Removed** (agreed) |
| Coordinator | Code assembles the context and resolves references. Routing disappears. Asking about an ambiguous message becomes Mirror's call. |
| Synthesizer | Mirror takes the voice and judgement; code ranks the agenda; its rules become code guarantees. |
| Diarist | Intake — the capture extractor plus code writers. |
| Goals Interviewer | Folded into Mirror (one voice). Code computes what the record still lacks, as the 12-11 interview progress line already does. |
| Research agent | A lookup tool any part can call. |
| Time Director | Already inactive. |

**What the subject specialists did, by job, and where each job goes:**
1. Noticing and logging what the user says → intake.
2. Keeping records (contacts, medication, sleep, money, places) → code stores (they exist).
3. Counting and flagging → code rules (mostly moved 11-23).
4. Knowing the subject → playbooks and the literature store.
5. Reading patterns → Sibling.
6. Profile questions → Mirror, asking from a code-computed gap list.
7. The every-message scan → code builds the agenda ahead of time; Mirror picks.
8. Clinical detection → kept as it is through migration, then rebuilt as the safety gate before public use.
9. Finance arithmetic → code (already).
10. Logistics actions → executors.

**Kept, each with a new job:**
- Pattern Miner → the core of Sibling.
- Accountability judge → feeds Sibling.
- Capture extractor, intake extractor, the data-object tagger and matcher → intake.
- Task judge → feeds the ranked agenda.
- Day planner and project planner → executors for Mirror.
- CRM sweep and tone profiler → admin.

**Open — talk it out in the architecture chat (Mike, 12-11): catching nuance and detail on a
subject.** It still matters. Correction to the 12-11 framing: the eight specialists did not read
every message. Each read only when the Coordinator dispatched it, so their "breadth of attention"
was already gated. The direction to explore: **a set of tools Mirror consults when a message
needs a subject's depth — certainly not a set of subagents.**

### 4.10 The save point (Mike, 12-11)

A defined place to revert to if the redesign needs a redraw. It is written explicitly, not left
to git history alone.

- **What it holds, captured together:**
  - an annotated git tag (`savepoint-pre-mirror-<date>`);
  - the commit the VM runs, which must match the tag;
  - a pull of the VM's user data and persona config to the Mac (`scripts/metatron-backup.sh`);
  - the app build in use.
- **Where it is written:** one short file that survives the reset,
  `docs/save_point_pre_mirror_<date>.md`, saying what was captured and where, how to restore, and
  when the save point is retired. The new primer points to it.
- **When it is taken:** step 0 of the plan — immediately before the reset moves anything or the
  first Mirror change, whichever comes first.
- **Data written after the save point is back-propagated on a revert,** not lost. The verbatim
  record of user interactions is replayed through the original tools onto the restored base
  (Mike). This makes one thing a requirement: **every input that writes user data is kept
  verbatim and replayable** — messages, and also intake (mail, calendar, WhatsApp, phone signals).
  The plan should price a replay and accept that it is not bit-exact, because models vary between
  runs.
  > **Amended 12-14 (decision 47, design § 10):** a revert re-enters facts from the kept
  > transcripts (the input journal) through a Claude Code session; it is not a replay through
  > the original tools, which could not work at the tag. `mark3_plan_reconcile_2026-12-14.md`, A1.
- **No disk snapshot** (Mike).
- Most redraws won't need the save point: Mirror migrates in place behind switches, so a redraw is
  usually a switch turned off. The save point is for abandoning the redesign as a whole.

## 5. Decisions on live work (Mike, 12-11)

1. **Agent-layer freeze:** no Synthesizer, Coordinator, specialist, routing or Build changes until
   the architecture discussion resolves. Code and data work continues.
2. **Mid-build items close out**, except:
   - **Data objects phase 4 (background location) — held.** A new build, not a close-out, and its
     prompt edits the Synthesizer, Coordinator and routing.
   - **The January before-Alpha safety re-run — dropped.** It tests specialists due for replacement
     against the old Alpha gate. The cost half stays: Gemini's 01-01 price change
     (`[DB-1210-01]`, `[DB-0901-02]`).
   - **The uncommitted Build Inquiry rewrite — stopped.** `.claude/agents/build-inquiry.md` and
     `archive/plans/inquiry_rewrite_2026-09-26.md` (uncommitted since 11-25) and four 09-24
     `archive/handoffs/2026-09-24-build-phase-*.patch` files — snapshot into the archive at the reset.
3. **`satisfaction_gap` switched on** (`config/modules/day_plan.yaml`) — committed; needs deploy.

## 6. Considered and rejected

1. **A clean-room rebuild** (the Mark 2 shape) — blocks working on the tool; rejected 11-18 and again here.
2. **Revising the Synthesizer and specialists in place** — revision is clunkier than redesign (Mike).
3. **Keeping agents split by subject.**
4. **"Raise once" as a cap** — Mirror changes the move instead.
5. **Enforcing Sibling's theories about what the user should want** without the user — argued, not
   enforced. Methods are applied.
6. **Engagement, or "absorbed work", as the primary measure.**
7. **Safety first** — it would crowd out getting a functional tool (Mike).
8. **Record-first vs Mirror-first as a forced choice** — they are intertwined; the design starts at
   Mirror's interaction and derives the ecosystem.

## 7. Open — for the architecture discussion

1. How every piece interacts with every other; the flow chart; every input to every output.
2. The data-object architecture, reviewed against the recent data objects work (phases 1–3) and the
   stores the code layer already has.
3. Sibling's loop — cadence, inputs, how observations are stored and expire, how Mirror's results
   feed back.
4. The ranked agenda — what ranks it; how the current ranking carries over.
5. The push toolbox and the per-area dial — how they live in the record.
6. The unit of capability, and how Build and playbooks produce it.
7. Intake — import paths, passive streams, the onboarding conversation. Evidence, 12-11: in three
   weeks of real use, no uncategorised fact recurred 3 times in 30 days, so the "start a list?" offer
   has never fired outside tests (`archive/backlog_closed_2026-12.md`, `[DB-1125-01]`).
8. Migration order — which kind of input Mirror takes over first.
9. Measures — which wellbeing measures, from the literature.
10. Reset scope — what carries forward; the index pointer.
11. The constitution edits (§ 4.6).
12. Catching nuance and detail on a subject without subagents — the tools Mirror consults (§ 4.9).
13. The save point as step 0, and keeping every data-writing input replayable (§ 4.10).

## Pointers

- Verbatim transcript: `archive/transcripts/` (this session, 2026-12-11).
- Earlier thinking — input, not authority:
  [code_vs_agent_architecture_2026-08-22_discussion.md](code_vs_agent_architecture_2026-08-22_discussion.md);
  [mark2_endeavour_plan_2026-09-02.md](mark2_endeavour_plan_2026-09-02.md) (§ 3 Phase B derivation
  order; § 4b.4 the Book);
  [synthesizer_audit_2026-08-18.md](synthesizer_audit_2026-08-18.md).
- Constitution: [config/constitution.md](../../config/constitution.md).
