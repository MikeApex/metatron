### 2026-12-14 (Mark 3, "Twin", designed — the runtime behind Mirror and Sibling, the flow chart, data objects, units of capability, Builder split in three, constitution edits approved; prompts written for research, intent review, plan and cold check)

**Incoming state:** `SESSION.md` as of 12-11 — the agent layer frozen; next was the architecture and
ecosystem discussion (`archive/handoffs/2026-12-11-architecture-ecosystem-discussion-prompt.md`,
Opus 5.5). This entry covers that discussion, 12-13 to 12-14, Mike interviewed throughout; no code,
config or agent-file changes.

**What was decided, all recorded as decisions 1–44 in `archive/plans/metatron_flow_chart_2026-12-13.md`
§ 10** (seven Mermaid charts, the interruption rules § 3a, the step vocabulary § 9, research owed
§ 11, units of capability § 12): an input journal keeping every input verbatim, every store a view
of it; capture the only saver; actions as intents with code receipts; one Mirror at two depths
(light while the user waits, heavy otherwise), depth set by code; the user waits only for
transcribe → receive → journal → estimate → assemble → reply; open deferral tracked by code; the
agenda (code proposes, five layers) separate from the plan (Mirror decides); Sibling's loop
(nightly code, weekly model, monthly blind re-derivation on a different model, scored
observations of three types, conclusions reached, fading by missed opportunity); curiosity via
blind question sets per kind; worldview, preferences and life story as cuts; interruption by code
rules built from ranking and intake; **one relational database per user as the master, lists as
cuts** ("no link, no row"); units of capability (ten parts, nothing outside a unit names a unit,
strict data ownership, playbooks the only nesting); **Builder split** into repair (`/fix` grown into
an automated loop with a self-committing lane), knowledge (the research pipeline) and new units
(guided sessions first, Inquiry given the structure but not the data, code drafted fresh then
compared with old Build); staged import; test mode with sample chats and a fast per-user cut-over;
migration order; the reset's scope; both CLAUDE.md files reviewed to get smaller. **Name: Mark 3,
also Twin; Build becomes Builder.** **Constitution:** twelve edits drafted, each a diff
(`archive/plans/constitution_edits_mark3_2026-12-14.md`, redline
`archive/plans/constitution_redline_mark3_2026-12-14.md`); all approved except E5 (privacy), which
Mike withdrew — the constitution states the north star, today's cloud processing is a temporary,
consented exception. Mike applies them.

**Rejected:** a reasoner call on every turn; retracting a reply after release; a database beside the
files as a lasting state ("a middling fix"); one Builder for repair, knowledge and new units; porting
old Build code; weeks of passive shadow; deleting retired code (never — archived); keeping old records
reachable in-tree; a cost cap on the import (a threshold guard instead); full two-way account sync
(one way in plus approved write-back of plain facts, for now — merits reconsideration).

**Believed true, turned out wrong:** capture "doesn't save" — the derived log-entry writer is on;
the turn's first step was "receive" — it is transcribe; a talker that never commits — it commits by
default; Builder belonged last — it moves up; product health is "never optimised" — it can be, within
the fiduciary bound; social > financial presented as principle — it was a ranking placeholder (Mike:
design for user contentment, not a litmus test per piece — memory updated); the dial "belongs to no
unit" — the motivation unit owns it; the old agent layer's code "deleted after a hold" — never;
Build's Inquiry failed for being sealed off yet asked to name parts of the system it never saw.

**Also:** the Mermaid preview extension installed in VS Code on the Mac; charts rendered once via
`npx @mermaid-js/mermaid-cli` with Mike's approval. Claude Code project memory: two notes added or
extended (design for the outcome; retired means archived). **Commits:** this close-out only.
Nothing to deploy.

**After the close-out (decisions 45–46, `5385a7c`, `d2d7d86`):** Mike authorised applying the
constitution edits, but `config/constitution.md` is Denied and the edit was refused — not worked
around; the finished text is `archive/plans/constitution_mark3_applied_2026-12-14.md`, checked by
script against the approved diffs, and **Mike applies it at the save point**, so Mark 1's live
agents keep the text they were tuned on. The intent review does not wait on the research — they
can run in parallel. **Time:** Mike's tracker shows 33 attended hours on the project 11-01 → 12-13
(≈5½ h/week), about half of it with an agent working in front of him; at that pace "operational"
was ≈50–80 of his hours (≈March 2027) and friends-and-family alpha ≈80–130 (≈May–June). Agreed:
design his time down to ≈20–35 hours — steps labelled steered or unattended, unattended ones as
spun-off workers reviewed first by a second model, weekly decision batches, agent-run sample
chats with a final set by Mike, pre-labelled capture checked against his blind sample, phone
notifications. **The replay test is not tied to 1 January** ("an artificial deadline") — it may
even run before the save point.

**Next:** the literature research and the intent review in parallel, then the plan (Opus 5.5),
then Fable 5.2's cold check — prompts in `archive/handoffs/2026-12-14-mark3-*.md`. The ICP chat is
filed to the Inbox, not a blocker.

