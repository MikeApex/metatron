Model: Opus 5.5, high effort — architecture judgement is the work. The plan that follows is checked cold by Fable 5.2.

# Metatron — architecture and ecosystem discussion (follows 2026-12-11)

This is a discussion with Mike, not a build. No code, config or agent-file edits. The agent layer —
Synthesizer, Coordinator, specialists, routing, Build — is frozen until this discussion resolves.

**Read first, in order:**
1. `archive/plans/metatron_intent_architecture_discussion_2026-12-11.md` — the agreed intent, what
   the build showed, the directions agreed, and the open list (§ 7). This is the starting point; do
   not re-open what it records as agreed without a stated reason.
2. `config/constitution.md` — Tier 0. Six edits are queued for review during planning (record § 4.6).
3. `SESSION.md` — current state only.

Earlier plans — Mark 2, the June roadmap, the 08-22 discussion — are input, not authority. Read them
only where the record points to them.

**The goal:** design, at the highest level, the ecosystem behind Mirror — starting from Mirror's
interaction with the user and working inward. In order:
1. **The pieces and how each interacts with the others** — not a component list: who reads what, who
   writes what, who triggers whom, what waits on what, and what happens before, during and after the
   one model call the user waits for.
2. **A flow chart** (Mermaid, in a file under `archive/plans/`) tracing every input type through the
   code steps and judgement gates to every output.
3. **The shared vocabulary of named steps** the Book will use, so a real trace can be laid over the
   design and the gaps show.
4. **The data-object architecture** — read the recent data objects work (phases 1–3) and the stores
   the code layer already has; decide what the record must hold for Mirror and Sibling.
5. **The unit of capability** — record categories, playbook, code, gates, Mirror's use — and where
   playbooks and Build fit.
6. **Catching nuance and detail on a subject without subagents** (record § 4.9). Every specialist's
   job now has a new home, but depth on a subject has to come from somewhere. Mike's direction to
   explore: a set of tools Mirror consults when a message needs it. Note that the old specialists
   read a message only when the Coordinator dispatched them.
7. Then the remaining open items in the record's § 7, in the order Mike chooses.

**How to work — Mike's standing style for this work:**
- Interview Mike. Discussion, not artifact output, until he asks for one (the flow chart is the
  exception he has asked for).
- Plain, real-world language. Brief, in scope, covering everything relevant.
- Raise contradictions explicitly as they arise; play devil's advocate when there is a good reason.
- Lead with what the user would experience, then a little of how.
- Number options and give a recommendation; never hand back a choice without analysis.
- Before proposing to keep or replace a part of the code layer, read it — read, don't edit.

**When the discussion settles:** Mike decides whether a plan gets written. The plan is tabula rasa:
it merges in what is relevant from old plans, and the old ones are then archived out of reach
(record § 4.8). **Its step 0 is the save point** (record § 4.10), taken before the reset moves anything
or the first Mirror change lands. That means a git tag, the VM's commit, a pull of the VM's data and
persona config, the app build, and one `docs/` file saying how to restore. There is no disk snapshot.
Data written after the save point is restored by replaying the verbatim inputs through the
original tools, so every data-writing input must stay replayable. Every plan carries a cost budget (build, run, ancillary, unseen) and a model
recommendation. Fable 5.2 checks it cold — given the record, the plan and the code, not this
discussion.

**Web research** is lifted for literature work only (Mike, 12-11) — lift it scoped in the session
that runs that work. It is not needed for this discussion.
