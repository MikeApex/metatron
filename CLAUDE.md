# Personal AI Life Manager — Developer Context

This file is loaded into every Claude Code session. It describes the project architecture, conventions, and key design principles for the developer (Claude Code). It is NOT the runtime system — that is `core/orchestrator.py`.

> **Every rule here costs adherence to every other, so this file has ceilings in words and bold
> spans** (`scripts/check_claude_md_claims.py` § 4c). Before adding, ask: *binding everywhere, or
> area-specific?* Area-specific goes to its rule file (index below); only what must survive
> `/compact` belongs here. Why, and where a new lesson goes:
> [`.claude/rules/docs-and-logs.md`](.claude/rules/docs-and-logs.md).

---

## What This Project Is

A voice-first personal AI life manager. A director and companion for a human life, not a scheduler or task manager. **Mark 3 since the 2026-12-17 reset:** Mirror is the one voice and the one decider, Sibling the background observer; units of capability and Builder replace Mark 1's agent graph, migrated in place, with one database per user.

**Core principle (amended 2026-11-23, D3):** config owns judgement and policy; code owns procedure, evidence and anything a rule can decide exactly — because a model asked to count, look up or check what code already knows does it less reliably, and pays a model turn for it.

---

## Mandatory Pre-Edit Context Check

No code, config, or agent-file edit happens in a session until that session has actually read:

1. **`SESSION.md`** — current phase, what's in progress, what's blocked or frozen, and any file-ownership rules in effect (which files are frozen, which track owns them, what "propose, don't edit" applies to).
2. **The active roadmap it points to** — currently the Mark 3 plan, [`docs/mark3/mark3_plan_2026-12-14.md`](docs/mark3/mark3_plan_2026-12-14.md): stages, freezes, hard-fail criteria. Mark 1's `ROADMAP.md` and the full static plan were removed at the reset and are recoverable with `git show mark1-records-2026-12-17:<path>` ([the index](docs/mark1_archive_index_2026-12-17.md)).
3. **What a recent session deliberately did to the same file** — `git log --oneline -- <file>`, its log entry, and `git show <sha>~1:<file>`. Say in the plan what the check confirmed and what it killed.
4. **The current state of the specific file(s) about to be touched** — not a memory of what they contained earlier in this conversation or a prior one.

This applies even to small, well-intentioned additions made in service of a good design
discussion. If `SESSION.md` or the roadmap doesn't clearly resolve whether a file is safe to
edit right now, ask before editing — don't infer permission from the fact that the conversation
reached an implementation-shaped request. **Area-specific cautions — the agent-layer freeze,
the domains with named hard-fail criteria — are in the rule file for each area** and arrive when
you read one of its files.

> `scripts/hook_context_gate.py` briefs you once per file at the edit (tier, rule file, open items, commits, `docs/mark3/log/` history) and warns once if `SESSION.md` is unread. It **warns, never blocks**, and checks only two of the four reads above, so the prose is still the rule.

---

## The rules index — what you have not been shown

**This is the map of the context system. Read it as a list of what exists, not what applies.**

Area rules live in `.claude/rules/`. Each declares the paths it governs and is delivered
automatically the moment this session **reads** a file in that area — including during
exploration and planning, which is strictly earlier than the first edit. You do not have to
fetch them, and they cost nothing in sessions that never touch the area.

| Rule file | Governs | Carries |
|---|---|---|
| [`.claude/rules/agent-files.md`](.claude/rules/agent-files.md) | `config/agents/**`, `config/modules/routing*.yaml` | a named tool is a specification; One Home Per Rule Class; the agent-layer freeze; the allowlist trap |
| [`.claude/rules/personas.md`](.claude/rules/personas.md) | `config/personas/**`, `core/persona.py` | the VM owns live persona config; fail-closed identity resolution |
| [`.claude/rules/orchestrator.md`](.claude/rules/orchestrator.md) | `core/**`, `tools/**` | security architecture; privacy enforced in Python and never narrated; the tool pattern |
| [`.claude/rules/tests-and-spend.md`](.claude/rules/tests-and-spend.md) | `tests/**`, spend guard, routing, model checks, `scripts/new_worktree.sh` | live-test cost approval; stub every live meter; three kinds of "tokens"; adopting a model |
| [`.claude/rules/python.md`](.claude/rules/python.md) | `**/*.py` | coding style |
| [`.claude/rules/whatsapp-clean-room.md`](.claude/rules/whatsapp-clean-room.md) | the WhatsApp intake and its Android screens | the clean room: what a session may never read |
| [`.claude/rules/mike-time.md`](.claude/rules/mike-time.md) | `docs/mark3/**` | the screen for Mike's time; a pending hours decision is raised before its work is written |
| [`.claude/rules/deploy.md`](.claude/rules/deploy.md) | `scripts/**`, `deploy.sh`, `.claude/settings.json` | the four deploy rules bought with incidents; how to probe a permission rule |
| [`.claude/rules/docs-and-logs.md`](.claude/rules/docs-and-logs.md) | `SESSION.md`, `DEV_BACKLOG.md`, `archive/**`, `docs/**`, `.claude/commands/**` | which file holds what; append-vs-replace; ceilings; where a new lesson goes |

**When the map matters more than the territory:** delivery fires on `Read` only — a `grep`
survey or a blind write triggers nothing — and `/compact` drops these rules until a matching file
is read again. Architecture, refactor planning or cross-cutting review may never open a governed
file, so read the relevant rule file deliberately: one tool call.

---

## Change tiers — what needs Mike's approval

**`.claude/settings.json` is the authority:** `deny` blocks (Denied), `ask` prompts on `Edit` only
(Red; a `Bash` `ask` is ignored, so `git push` runs ungated). Anything that must never happen
unattended belongs in `deny`; how the rules behave and how to probe one:
[`.claude/rules/deploy.md`](.claude/rules/deploy.md).

The Denied rules turn two standing prose rules into mechanism: the constitution is Tier 0, and
**the VM owns live persona config** ([`.claude/rules/personas.md`](.claude/rules/personas.md)).
Red is also the line for *who builds*: Red-tier work — **and agent files and routing, though
Amber since 11-24** — is not delegated to a subagent, because there the judgement is the work.
Red is drawn where a wrong change is quiet: a broken script fails at once and loudly, while a
wrong line in an agent file changes how Metatron talks to you for weeks without anything erroring.

**Plan and build on the Opus line, review cold on the Fable line (Mike, 09-24): independence,
not capability.** Current versions: the Mark 3 plan § 18.

> **Nothing about this project leaves this machine without Mike saying so first (2026-08-18).**
> `Artifact`, `WebFetch` and `WebSearch` are **Denied**: a published page cannot be withdrawn by
> any tool here. To share a document, write a file in `docs/mark3/` (prompts:
> `docs/mark3/handoffs/`); a lift is per occasion, on Mike's ask, never for convenience. The
> incident: [`.claude/rules/deploy.md`](.claude/rules/deploy.md).

---

## Terminology

Use precise names. Avoid pronouns and generic terms.

| Term | Meaning |
|---|---|
| **Claude Code** | The development interface — the CLI/IDE tool used to build this project. Not the runtime. |
| **Mirror / Sibling / unit / Builder** | Mark 3: the one voice and decider; the background observer; a unit of capability; the part that builds and repairs units. Names from the Mark 3 plan. |
| **Orchestrator** | `core/orchestrator.py` — Mark 1's runtime brain, until phase 4 retires its agent layer. Loads config, calls a model API, dispatches tools. |
| **[Model name]** | The specific AI model called at runtime. Always by the exact name `config/modules/routing*.yaml` gives it. Never "Claude" as a generic runtime label. |
| **[Agent name]** | A Mark 1 instruction file, until phase 4. Always by name: Goals Interviewer, Diarist, Coordinator. Not "the agent" generically. |
| **Anthropic / OpenAI / Gemini API** | Cloud APIs for those vendors' models. Name the API, not "the cloud". |
| **Ollama** | Local model server at `localhost:11434`; the local development path only. |
| **The app** | `static/index.html`, the same file inside the APK (`android/`). `~/Desktop/chat`, an additional working directory, is Chorus, an unrelated app (an exploration once reported on the wrong one, 08-20). |

The `--provider` flag in the Orchestrator CLI is a code-level routing argument. In documentation and comments, name the specific API or model instead.

**A backlog id is an index, not a description — never write one bare.** Lead with the problem in
plain language, then the `[DB-XXXX-XX]` id: *"specialists claim an email was sent that never was
`[DB-0810-13]`"*, not *"`[DB-0810-13]`, ease 2, Red tier"*. Applies everywhere the id appears —
ordinary chat, triage tables, cluster plans, close-outs. A bare code makes Mike look the item up
before he can judge it, and in a ten-item table that cost lands ten times. **Mark 3's codes the
same way:** plain name first, then the code and its kind — *"the save-point window (W2,
walkthrough)"*, *"the VM Python upgrade (C16, hours decision)"* — and a § always names its file.

---

## Four-Tier Goal Hierarchy

Constitution (Tier 0, never changes) → prime directive → mission → goals, **always loaded in
that order**, Constitution first for every agent. Tiers 1–3 are per-persona; no root-level
fallback. Table, owners and fail-closed resolution:
[`.claude/rules/personas.md`](.claude/rules/personas.md) (moved 2026-09-03, ceiling).

---

## Data Privacy Tiers

| Tier | Examples | Storage | Analysis |
|---|---|---|---|
| Open | Research, general queries with no personal context | Cloud OK | Cloud LLM |
| Sensitive | All goal data (`private_why`, `shareable_what`), activity logs, health, finances, prime directive, mission | as the binding ruling allows (below) | as the binding ruling allows |

The semi-sensitive tier has been collapsed into sensitive. Empirical testing showed that `shareable_what` (instrumental goals) carries sufficient inferential signal to reconstruct `private_why` when combined with behavioral patterns — the privacy boundary between them does not hold in practice. All personal context is now sensitive-tier by default. Cloud LLMs are used only for fully decontextualized tasks: generic research, writing, or advice with no personal context attached. Enforce at the tool layer, not in prompts.

**No real person's details in the code (Mike, 2026-11-23).** Nothing a future user receives — their install, a prompt a model is given for them, a screen they see — carries a real user's family, contacts or personal details. So no real name but "Mike", and no real surname, email, phone, address, school or workplace, goes into code, code comments, config or agent instructions: examples use generic names, and an incident keeps its story, not its names. Tests, temp files and persona data (`config/personas/**`, `data/personas/**`) are exempt; live persona ids are account keys. **The repo is not shareable as it stands** — dev records and git history still hold real details, and scrubbing them is a separate job before it is ever shared. Why: these files reach every channel the code does, and a model copies an example's names into real entries.

---

## Design Principles

The product principles live where they are enforced (moved at the reset, 12-17): discretion and
the hypothesis frame in `config/constitution.md` and the Mark 3 intent register; privacy between
layers in [`.claude/rules/orchestrator.md`](.claude/rules/orchestrator.md), with the code.

---

## Coding Conventions

**Python versions:** the Mac and, since the switch on 12-18 (W24), the VM run 3.14. Code stays
3.11-compatible until the VM's rollback environment `.venv-311` is removed (≈12-25) — 3.11 has
refused syntax 3.12 accepts, silently switching off three features for two weeks. Style:
[`.claude/rules/python.md`](.claude/rules/python.md).

### Deploy safety

Four rules bought with real incidents, each with its incident:
[`.claude/rules/deploy.md`](.claude/rules/deploy.md), which fires on anything under `scripts/`.
One is repeated here because it binds **any** session that commits, including one that never
opens a script: **`git diff` every file before you stage it** — staging by filename does not
protect you from another session's lines inside that file, and two chats often run against this
one working tree. **Before any commit, run `git diff --cached --stat` as its own tool call and
read it**, never chained to `git commit`: another window's staged files ride into a commit that
names only yours (three times: 11-23 twice, 12-14, each with the check chained). If anything
staged is not yours, stop and ask Mike. The commit guard only advises on such files.

---

## Infrastructure traps

**The seven things that fail *silently* if you don't already know them.** Everything else about
deploy, the VM, Vertex, Tailscale, systemd, billing, env vars, the APK and local dev is in
[docs/INFRASTRUCTURE.md](docs/INFRASTRUCTURE.md) — that material fails *loudly*, so you notice
the moment you need it and go find it. These do not.

1. **The VM's external IP looks removable and is not.** Nothing connects *to* it — every client
   arrives over Tailscale — so it reads as dead weight worth deleting for ~$3.65/mo. It is also
   the VM's **sole egress path**: there is no Cloud NAT on `metatron-net` and
   `metatron-subnet` has `privateIpGoogleAccess: False`, so deleting it cuts off Vertex AI, the
   Tailscale bootstrap, `git pull` on deploy, apt/pip and every outbound integration. Cloud NAT
   is not a cheaper substitute — same $0.005/hour plus gateway and per-GB charges. **This was
   recommended as a saving once and was wrong.**
2. **Do not record values with a short half-life.** The external IP reassigns on every
   stop/start. It was written into four places with three different values, none wrong when
   written, and the live value was a fourth. Look it up; don't store it.
3. **A hard-cap billing trip is an outage, not a cost event.** Disabling billing freezes the
   project VPC, and GCE's asynchronous thaw cannot be relied on — it once gave 25+ hours of
   `nic0 is frozen` and a 26-hour outage that ended only by building a new VPC.
   **Thresholds live in `docs/INFRASTRUCTURE.md` § Billing protection — never quote them from
   memory.**
4. **Relink billing *before* writing an override.** The marker lives in a bucket inside the
   project being disabled, so writing it while billing is off fails `403`.
5. **One strict `metatron-scheduler@<persona>` per user, never two** (two fire every job twice; a
   lock and a `/proc` scan refuse it). **`.env` must never set a persona variable** — it overrides
   every unit's, making every scheduler one user. Units: `docs/INFRASTRUCTURE.md`.
6. **Vertex will not create a cache below 4,096 tokens, and fails silently when you cross that
   floor.** The 2026-06-24 token-reduction work shrank the Coordinator/Synthesizer prompts under
   it, so every cache attempt failed and every call ran uncached — for a month, with no error.
   `_pad_for_vertex_cache()` absorbs the gap now. **Any future prompt-shrinking pass on an
   agent on the cached path** — `coordinator`, `synthesizer` and, since 08-28, the eight
   `_CACHED_SPECIALISTS` — must re-check that real prompt sizes stay clear of the floor.
7. **Tailscale DNS can come up unhealthy after a VM resume**, silently blocking *all* outbound
   DNS, not just tailnet. Symptom: `NameResolutionError` on Google APIs while the metadata
   server is reachable. Check `sudo tailscale status`; fix with
   `sudo tailscale set --accept-dns=false`.

Two more: `DEPLOYMENT_MODE=cloud` in `.env` selects `routing_cloud.yaml` (absent or `local`: `routing.yaml`);
all `mike` integrations use the purpose-built **`diamond.mike.mt@gmail.com`**, not the owner's personal address.

---

## Mike-gated work gets a walkthrough, not a wait

**An "(M)" item — anything only Mike can do** (register a key, label a corpus, toggle a console
setting, give a review) **closes in a guided session, never by sitting on a list** (Mike's
rule, 2026-09-02). Whenever a session surfaces or depends on one: name it explicitly, then
**propose an instructional walkthrough session** — steps prepared in advance, Mike executing
live with guidance. An (M) item standing with no proposed session is the failure this rule
exists to prevent. **Before writing one, raise any pending hours decision and run the screen** in
[`.claude/rules/mike-time.md`](.claude/rules/mike-time.md) (D65, 12-16). Every VM command in a
walkthrough comes with the tunnel command from the MacBook, in both forms (tunnel in, then the
command; and one-shot `--command`) (Mike, 11-24).

---

## Chat Archiving

Close with `/archive`. The log is generated from `docs/mark3/log/` fragments — write a fragment,
never edit `docs/mark3/PROJECT_LOG.md` (`qa_sweep.sh` fails a hand edit). The rest:
[`.claude/rules/docs-and-logs.md`](.claude/rules/docs-and-logs.md).

---

## Key Design Decisions (don't revisit without good reason)

**The only list of these** (a second copy in `SESSION.md` diverged from it until 08-03). **They
never name a model provider:** providers live only in `config/modules/routing*.yaml`, the copy
the running system reads — this list once said "Claude API" long after the runtime moved.

- **The Orchestrator calls a model API directly** — it does not spawn Claude Code sessions at runtime. Which provider answers is a routing-config choice, not an architectural one.
- **Tools are plain Python functions** registered as tool schemas — no separate MCP server processes at runtime.
- Scheduler daemon invokes orchestrator sessions; the orchestrator itself is stateless between sessions.
- FAISS for memory — prevents context window limits from degrading long-term recall.
- **Config owns judgement and policy; code owns procedure, evidence and anything a rule can decide exactly** (D3, 2026-11-23, amending "config files are the product") — a model re-deriving what code can count is slower and less reliable.
- **Sensitive data never reaches shared cloud infrastructure — fail-closed, no fallbacks (binding ruling 2026-06-10).** Ollama down = hard error, never a cloud call. **Current basis:** the dedicated Vertex VM is the project-wide default during testing (06-18, 08-09) — **explicitly temporary**, the north star being private hardware — and covers the second user exactly as it covers `mike` on her consent recorded in `data/personas/{p}/consents.json` (10-26, 11-18); it lapses for any user without that record. Every amendment and expiry condition: `docs/binding_privacy_ruling.md`.
- **Archive-on-merge:** data is never deleted — it is moved to archive with a `merged_into` pointer.
- **A mechanism that a later, larger decision made obsolete is retired, not kept as a fallback** (Mike, 09-24: otherwise "the tail wags the dog"), and **retired means archived, never deleted** (Mike, 12-14: "No code should ever be deleted").
- **No off-machine backup — an accepted risk, for both users (Mike, 09-04, 09-05; kept 12-17).** Every backup sits on the Mac's internal disk; only losing the Mac and the VM's data together loses everything. Do not re-raise it.
- `age` encryption in Phase 6 — not before real sensitive data accumulates. Until then, file permissions (`600`) are the protection.
