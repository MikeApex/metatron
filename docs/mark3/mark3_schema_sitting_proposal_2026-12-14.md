# Schema sitting (W4, plan 1.1) — the proposal, 2026-12-14

**Form (C5, Mike 12-17 — hybrid):** decisions 1, 3, 6, 8 and 9 are discussed live; 2, 4, 5, 7, 10
and 11 are presented together in one quick pass, answered by number. 1.0–1.25 h; the timings
below are the original 2-hour plan's.

**What this is.** One numbered decision for each item in plan 1.1. Each gives the options, the
trade-off, a recommendation and its evidence. The sitting is 2 hours: about 10 minutes for each
of decisions 1–7, 9 and 10, and 30 minutes for the store split (8), whose table is the
appendix. **Nothing here is built.** Phase 1's database layer (1.2) builds what Mike decides.
Research: `docs/research/` (RS = `summary_for_mike_2026-12-14.md`); design D*n* =
`mark3_metatron_flow_chart_2026-12-13.md` § 10; M*n* = the intent register.

**One finding to carry into the sitting:** `core/persona.py` does **not** load goals; it holds
only path helpers (`:231`, `:236`). The per-turn goals load is in `core/orchestrator.py:688`
→ `_goals_section` (`:735-755`), which is Amber. So plan 1.2's conditional Red edit ("`persona.py`
only if goals' loading lives there") does not trigger. Phase 1's Red edits are `scheduler.py`
only.

---

## 1. Core kinds plus tags (D20, RS13)

- **Options.**
  - (a) A few core kinds plus one SKOS-shaped concept table **shared across users**: concept id,
    preferred label, alternative labels, hidden labels (misspellings), an optional broader
    concept. Each user's own words map in as alternative labels.
  - (b) The same, with a vocabulary per user.
  - (c) Rich types, one per thing.
- **Trade-off.** (a) needs a curator: a model proposes merges and a person confirms them. It is
  the only option that catches synonyms, which need data from many users. (b) is simpler but
  cannot learn that "gym" and "workout" are one thing. (c) is what D20 rejected.
- **Recommendation: (a).** Starting core kinds, each owned by one unit (§ 12 rule 2): person,
  place, event, task, goal, medication item, health log, finance item, observation, preference,
  life event, standing instruction, plus generic list items (rule 5). Everything finer is a
  tag. A new core kind is class D, which needs Mike's approval (D28).
- **Evidence.** `research_data_structure` findings 6–7, 9 and "What it means" 4:
  - taggers agree only 3–30%;
  - people prefer folders, so tags are never the user's chore;
  - no study favours rich types, and YAGO 4 simplified its hierarchy.

  Precedent here: `tools/wisdom.py` `_DOMAIN_ALIASES` (`:111`) is already alternative labels,
  and `tools/data_objects.py` keeps `aliases` and `merged_into` (`:368-375`).

## 2. Provenance and last-confirmed on every fact (D19)

- **Options.**
  - (a) Columns on every row: `source_kind` (stated / inferred / imported / observed),
    `journal_id` or `job_id`, `last_confirmed`, and `verified` (set only by code).
  - (b) A side table of provenance events per fact.
  - (c) Provenance per field, as `data_objects` does today (`{field}_source`).
- **Trade-off.** (a) is cheap and enough for "a stated fact outranks an inferred one" (R53). (b)
  keeps the full history, but the survey warns *"provenance metadata can outgrow the data"*.
  (c) is precise but multiplies columns.
- **Recommendation: (a), with (c) only for the people unit's contact details.** Contact details
  already carry `verified_details`, and an email address read by code from a real message is
  worth more than one guessed (`tools/crm.py:33-43`, `:939-955`). Migrated rows with no
  provenance get `source_kind = unknown` and never outrank a stated fact.
- **Evidence.** `research_data_structure` "What it means" 3 says keep provenance coarse.
  `research_anchoring` (RS10) says weight down a "yes" to a leading question, so `source_kind`
  has a value for that: `confirmed_by_prompt`. Nothing was found on how often users re-confirm,
  so `last_confirmed` is recorded but drives no decay yet.

## 3. The user's own cuts: worldview, preferences, life story (D22)

- **Options.**
  - (a) Three core kinds:
    - `observation` (opinions, riffs, reflections; collated by theme);
    - `preference` (item, occasion, what was liked, comparisons);
    - `life_event` / `period`.
  - (b) One "about the user" kind, with the cuts as tag views.
  - (c) Preferences as `data_objects`-style lists per type (films, books).
- **Trade-off.** (a) gives capture a target for most remarks. Without one, D21's "no link, no
  row" gate rejects them. (b) is one table, but each cut's write rule has nowhere to live. (c)
  loses the occasion, which the research says must be stored.
- **Recommendation: (a).** Wisdom's patterns become observations, re-scored (D19). Profile
  `passions` and the archive lists (films, books…) become preferences with their occasion.
  `aspirational_baseline.json` becomes a life-story period. Preferences' design stays Builder's
  first job (D33); the sitting fixes only the kind.
- **Evidence.**
  - `research_preferences` "What it means" 1–4: store the occasion; ratings plus "A or B";
    recommend from the user's own history.
  - `research_data_structure` "What it means" 5: the cuts give most remarks a target.
  - `research_friendship` "What it means" 5: McAdams' three levels, which structure life-story
    questions.

## 4. Standing instructions as a core kind (M2)

- **Options.**
  - (a) Its own kind: text, scope (an area or "everywhere"), source, journal id,
    `superseded_by`.
  - (b) Folded into preferences.
  - (c) Left in the persona `.md` file.
- **Trade-off.** (b) mixes "how to treat me" with "what I like", and the register ruled that
  out. (c) fails M2's "one entry per instruction, reconciled".
- **Recommendation: (a).** `assemble` always loads every live instruction. Capture reconciles a
  new instruction against existing ones and supersedes, never duplicates. Migrate from four
  scattered homes today:
  - `config/personas/<p>.md` interaction preferences (`tools/persona.py`);
  - profile language fields (`tools/profile.py:50-60`);
  - `routine_pauses.yaml` ("pause the virtue review");
  - the evening rule in `day_shape.yaml`.
- **Evidence.** Register M2 and R17. The replay's `facts_wanted` field reports how often the
  light call missed an instruction; see the read-out.

## 5. "Not in conversation" marks (M13)

- **Options.**
  - (a) A column on every row: `mention: normal | never`.
  - (b) A marks table keyed by (kind, row id), which also takes **topics**.
  - (c) Topic marks as a flag on the SKOS concept, which hides every row with that tag.
- **Trade-off.** M13 says "record, place **or topic**". A topic has no row, so (a) alone cannot
  do it. (c) is elegant but over-hides when tags are noisy (decision 1's 3–30% agreement).
- **Recommendation: (a) for rows plus (b) for topics.** `assemble` and the agenda builder skip
  both; Sibling still counts them (R66).
- **Evidence.** The same shape already works for places: a private place is out of day-to-day
  mention but Pattern Miner sees it (`tools/data_objects.py:984-990`,
  `tools/saved_places.py:462`). `research_disclosure_to_ai_over_time` "What it means" 1–2:
  people withdraw after visible exposure, so a cheap way to hide something is worth having.

## 6. IDs unique across users, and stable goal IDs (M12)

- **Today.**
  - People use `uuid4` (`tools/crm.py:1613`).
  - Places have **no id**; they are keyed by normalised name (`tools/saved_places.py:174-177`).
  - Tasks use `ob_YYMMDD_<6hex>`.
  - Goals take the **lowest unused number** per horizon (`tools/goals.py:233-243`), and
    removal pops the goal (`:926-929`). So after q2 is removed, the next quarterly goal is q2
    again. Tasks' `goal_id`, the day plan, goal talk, goal claims, project plans and ranking
    would then point at the new goal. `goal_hash` catches a content change, not a reuse.
- **Options.**
  - (a) UUIDv4 for every row.
  - (b) A prefix per kind over a ULID or UUIDv7 (`per_…`, `pla_…`, `evt_…`, `goal_…`):
    sortable by time and readable in logs.
  - (c) Per-user integers with a user prefix.
- **Recommendation: (b).** Unique across users by construction, so a group's shared person or
  event (M12) can be one row referenced by each member. Goals are **never popped**: a removed
  goal is archived with `merged_into` or `retired_at` (the archive-on-merge rule). Places get an
  id minted at migration. The old ids are kept as `legacy_id` so traces and the journal still
  resolve.
- **Evidence.** The M12 ruling (register § 4): phase 1 builds only the IDs; groups come later.

## 7. The area config: one versioned file, 5–7 groups (RS20)

- **Options.**
  - (a) One YAML in `config/`: version, groups, and areas, each with an id and SKOS labels. A row
    stores the area id and the config version.
  - (b) Areas as concepts in the tag table, with `broader` pointing at the group.
  - (c) (a) as the source, loaded into the concept table at startup.
- **Trade-off.** (a) is reviewable by the experts as one file (pending psychometrician review).
  (b) puts the dial's anchor in the same table as user tags. (c) gives both, at one loader's
  cost.
- **Recommendation: (c).** A starting draft, from `research_life_areas` "What it means" 1–3:
  - **Good-life axis:** health; close relationships; wider circle; work and learning; money;
    meaning; character; leisure; home and environment.
  - **Life-running axis:** household; admin and obligations; care for others; civic.
  - These fold into 6 dial groups: body and mind · people · work and learning · money and admin ·
    home and care · meaning and leisure.

  A record takes many area tags. The dial is set per group, and areas inherit it.
- **Migration.** Three taxonomies map in: wisdom's 11 `DOMAINS`, the specialist roster, and the
  interview's areas.
- **Evidence.** Rohrer & Schmukle (finding 4): weighting areas by stated importance adds
  nothing. That supports a dial per group rather than per area.

## 8. The store split — where each store file goes (D20)

- **Proposal**, from plan 1.1:
  - **database** — record stores;
  - **blob** — audio and attachments, as files referenced by rows;
  - **rebuildable** — FAISS and caches, which stay files;
  - **operational** — locks, cursors, sweep state, the push outbox, and traces (append-only
    JSONL), which stay files.
- **The count.** The reconcile's § 3 states "101 store files" (91 under `data/`, 10 under
  `config/`) but tabulates only the 16 that have bypass sites. The appendix rebuilds the full
  list from code: **107 data paths and 14 config paths**. It includes the markers and locks the
  101 left out.
- **Recommendation.** The appendix as drafted. Three calls in it need Mike:
  - (i) `context.json` **does not move**. It is Mark 1's Synthesizer state, frozen at cut-over
    (its open dose watches move to Mirror's agenda, 2.4a). Moving it costs bypass work for a
    store that retires.
  - (ii) Mark 1's **diary** (`journal/{date}.json`) moves as records. Nothing writes it for a
    cut-over user (N7), so it becomes history.
  - (iii) `horizon/ledger.json` is **operational**, not a record. It is a "raised once" memory.
    The agenda builder replaces it, and its items' facts already live in tasks and calendar.

## 9. The shared chat history (`data/conversations/metatron.db`)

- **Today.** One SQLite file for all users. Users are kept apart only by `WHERE persona=?` in
  each of 12 queries (`core/server.py:771-1047`), with no index on `persona`. `exchange_id` is
  unique across users.
- **Options.**
  - (a) Split per user into `record.db` (`exchanges`, `attachments`).
  - (b) Keep it shared and add an index.
  - (c) Split it, and also keep `conversations/*.jsonl` as the record of all five turn paths.
- **Trade-off.** Restoring a shared file rolls back **every** user's history (the re-review,
  N3). A user's deletion is a `DELETE` across a shared file instead of dropping a file. (b) is
  the least code. The database is written on only three of the five turn paths
  (`tools/conversations.py:7-25`), so (a) alone loses the other two.
- **Recommendation: (c).** Split into each `record.db`. The input journal (step 0) becomes the
  complete record of the user's side. The JSONL stays until the journal and the database
  together cover all five paths, then retires. The restore check (1.8, D62) proves a per-user
  revert.

## 10. Goals' home

- **Today.** `config/personas/<p>/goals.yaml`, which is Denied for `mike*` and git-ignored. It
  is written by `tools/goals.py` (atomic, mode 0600) and read per turn by
  `core/orchestrator.py:688`, by capture, tasks, day plan, ranking, task judge and project plan.
  The prime directive and mission are two `.md` files written only through
  `tools/config_writer.py`'s two-step approval.
- **Options.**
  - (a) Goals become rows with stable ids (decision 6), and the two narratives stay files.
  - (b) Everything goes into the database, the narratives as versioned text rows.
  - (c) Goals stay a file until the Goals unit exists.
- **Trade-off.** (c) conflicts with D18 ("the database is the master") and leaves the id reuse
  in place. (b) gains a version history of the narratives, but they change a few times a year
  and their approval flow works.
- **Recommendation: (a)**, as the plan proposed. The narratives stay persona files, read as
  layers 1–2 of D10's ranking.

---

## 11. The obligation mark on a goal (added 12-17, playbook review C6)

- **Why it is here.** The goal talk skips the "want or should" check only for an external
  obligation, one the goal's record marks (interview-method draft § 3). The review (C6) said the
  record has no field for it. **It has one:** `kind: goal | obligation` (`tools/goals.py:371`,
  described at `:1128`), read by the goal network (`tools/goal_network.py:552`) and by task
  weighting (`tools/obligations.py:616`). So the question is how the mark carries into the
  database, not whether to add it.
- **The collision.** Decision 1 uses *kind* for the core record kinds. A goal row with its own
  `kind` column means two things under one name.
- **Options.**
  - (a) Keep `kind` on the goal row as today.
  - (b) A boolean `obligation` on the goal row; migration maps `kind: obligation` → true.
  - (c) A tag in decision 1's tag scheme.
- **Trade-off.** (a) costs nothing now and collides with decision 1's vocabulary in every query
  and log. (c) makes a mark that code branches on (the skip, task weighting) depend on a tag
  vocabulary that is versioned and expected to change. (b) is one column, read exactly.
- **Recommendation: (b).** The three readers switch to the boolean in 1.2's owner accessor.
  Reversible: a column rename. Its meaning stays as C6 fixed it: an external duty, never a felt
  "should".

---

## Appendix — the store split, file by file

`data/personas/<p>/` unless marked **C** (`config/personas/<p>/`). **DB** = database ·
**Blob** · **Rebuild** = rebuildable · **Op** = operational (traces are JSONL, kept as Op).
Owner is the module that builds the path.

| Store | Owner | Place |
|---|---|---|
| `crm/contacts.json` | tools/crm.py:138 | DB (people) |
| `crm/name_resolutions.json` | crm.py:615 | DB |
| `crm/misheard_names.json` | tools/heard_names.py:191 | DB |
| `crm/name_questions.json`, `crm/proposals.jsonl`, `crm/sweep_state.json`, `crm/sweep_digest.json` | crm.py:824; tools/crm_sweep.py:209-217 | Op |
| `archive/crm/{merge_id}_{date}.json` | crm.py:164 | DB (archived rows, `merged_into`) |
| `archive/{category}.json` (12 templates + user lists) | tools/data_objects.py:197; diarist.py:336 | DB (generic lists; preferences per decision 3) |
| `archive/places.json` | data_objects / saved_places.py | DB (places, ids minted) |
| `data_objects.json` (list registry) | data_objects.py:188 | DB |
| `data_object_pending.json`, `data_objects.json.lock` | data_objects.py:192 | Op |
| `journal/{date}.json` (Mark 1's diary) | tools/diarist.py:26 | DB (history; call ii) |
| `logs/{date}.json` | tools/logger.py:225 | DB (logs) |
| `logs/quality_events.json`, `logs/scheduler_errors.json` | logger.py:1042; scheduler.py:49 | Op (trace) |
| `logs/scheduler_last_fired.json`, `logs/scheduler.lock`, the five `logs/.…_seen` / `_reported` markers | scheduler.py:143, 1208; caldav.py:187; calendar_audit.py:74; calendar_reconcile.py:108; rule_audit.py:60; travel_watch.py:96 | Op |
| `traces/{date}.jsonl`, `traces/a4_runs/*` | core/trace.py:496 | Op (trace) |
| `conversations/{day}.jsonl` | core/server.py:692 | Op until the journal covers all paths (decision 9) |
| `context.json`, `.context.lock`, `context_audit.jsonl` | context_tracker.py:1277, 802, 1281 | Op (frozen at cut-over; call i) |
| `context.json.lastgood` | context_tracker.py:807 | Rebuild |
| `obligations.yaml` | tools/obligations.py:190 | DB (tasks) |
| `tasks.yaml` | obligations.py:194 | DB (tasks) |
| `tasks.yaml.lock` | obligations.py | Op |
| `task_history.jsonl` | obligations.py:198 | DB (task history) |
| `schedules.yaml` | tools/schedule.py:70 | DB (scheduler bypass at :969 routed first) |
| `routine_pauses.yaml` | tools/routines.py:67 | DB (standing instructions, decision 4) |
| `day_shape.yaml` | tools/day_shape.py:174 | DB (day plan) |
| `zones.yaml` | tools/location.py:123 | DB (places) |
| `location_transitions.jsonl` | location.py:247 | DB (location changes, D19) |
| `location_last.json` | location.py:396 | Op |
| `place_stats.json` | saved_places.py:147 | Rebuild |
| `place_unsaved.json` | saved_places.py:579 | Op |
| `place_mentions.jsonl` | saved_places.py:812 | Op (trace) |
| `consents.json` | core/consent.py:67 | DB (kept also as a file until phase 6; legal record) |
| `devices.json` (+lock) | core/auth.py:298 | Op |
| `push_log.jsonl` | core/push.py:239 | Op (trace) |
| `pending_confirmations.json` | tools/confirm.py:115 | Op |
| `declined_confirmations.json` | confirm.py:121 | DB (stops re-offers; a user decision) |
| `baselines.json` | tools/baselines.py:71 | Rebuild |
| `aspirational_baseline.json` | baselines.py:79 | DB (life story, decision 3) |
| `ambient_context.json` | tools/ambient.py:27 | Rebuild |
| `reconcile_candidates.json` | calendar_reconcile.py:112 | Op |
| `satisfaction_state.json` | tools/satisfaction.py:106 | DB (pairs) |
| `google_oauth_token.json` | tools/google_contacts.py:45 | Op (secret; never in the database) |
| `specialist_requests.json` | tools/specialist_requests.py:276 | Op (Mark 1; retires) |
| `ranking_signals.jsonl` | tools/ranking_review.py:312 | Op (trace) |
| `interview/state.json` (+lock) | core/interview.py:60 | Op (retires, D9) |
| `interview/goal_talk.json` | tools/goal_talk.py:120 | DB (goal talk state, kept by 2.9) |
| `connections/google.json` | core/connections.py:262 | Op |
| `clinical/escalations.json` | tools/escalation.py:65 | DB (kept until phase 6's clinical unit) |
| `wishes/wishes.json` | tools/wishes.py:35 | DB (Life Admin, M10) |
| `wisdom/wisdom.json` | tools/wisdom.py:327 | DB (observations, decision 3) |
| `wisdom/pending.json`, `.wisdom.lock`, `wisdom.json.bak-*` | wisdom.py:271, 331 | Op |
| `archive/wisdom/{key}_{date}.json` | wisdom.py:905 | DB (archived observations) |
| `memory/index.faiss`, `memory/metadata.json` | core/memory.py:104, 108 | Rebuild |
| `memory/.memory.lock` | memory.py:112 | Op |
| `config/{agent}.json` (seven specialists' profiles, incl. the medication profile) | tools/agent_config.py:25 | DB (the medication unit's profile; the rest per unit) |
| `capture/state.json`, `capture/pending.json`, `capture/noticed.json` (+locks) | tools/capture.py:257, 1173; noticed_logs.py:123 | Op |
| `capture/outcomes.jsonl`, `capture/uncategorised.jsonl`, `capture/weekly.jsonl`, `capture/derived_labels.jsonl` | capture.py:1150, 1246, 1743; noticed_logs.py:1012 | Op (trace) |
| `capture/baseline.json` | capture.py:1680 | Rebuild |
| `capture/derived.jsonl` | noticed_logs.py:711 | DB (shadow logs) |
| `day_plan/plan_{day}.json` | tools/day_plan.py:118 | DB (plans) |
| `day_plan/state.json`, `day_plan/.lock`, `day_plan/ranking_state.json`, `day_plan/judge.json` | day_plan.py:127, 165; ranking.py:462; task_judge.py:54 | Op |
| `day_plan/log.jsonl` | day_plan.py:131 | Op (trace) |
| `day_plan/travel_cache.json` | day_plan.py:135 | Rebuild |
| `day_plan/event_answers.json` | day_plan.py:1187 | DB |
| `day_plan/projects.json` | tools/project_plan.py:115 | DB |
| `intake/records.jsonl` | tools/intake.py:181 | DB |
| `intake/seen.json`, `ledger.json`, `cursors.json`, `digest_state.json`, `channel_health.json`, `.state.lock` | intake.py:338-1239 | Op |
| `intake/whatsapp_index.jsonl`, `intake/whatsapp_flags.jsonl` | tools/intake_whatsapp.py:146, 150 | DB (keeping the 90-day expiry) |
| `intake/whatsapp_state.json`, `intake/whatsapp_missed.jsonl` | intake_whatsapp.py:154, 158 | Op |
| `horizon/ledger.json` (+lock) | tools/horizon.py:129 | Op (call iii) |
| `insights/{date}.json` | tools/pattern_miner.py:121 | DB (until Sibling, 5.1) |
| `accountability/verdicts.jsonl` | tools/accountability.py:218 | DB |
| `accountability/weekly_state.json` | accountability.py:222 | Op |
| `analytics/cohort.json`, `analytics/daily.jsonl` | tools/analytics.py:98, 284 | Rebuild |
| `attachments/{date}/{id}.{ext}`; `audio/{date}/{ts}.wav` | core/attachments.py:138; server.py:2798 | Blob |
| `attachments/{date}/{id}.json`; `audio/{date}/{ts}.json` | attachments.py:155; server.py:2840 | DB (metadata rows pointing at the blob) |
| **C** `goals.yaml` | tools/goals.py:30 | DB (decision 10) |
| **C** `prime_directive.md`, `mission.md` | tools/config_writer.py:17 | File (decision 10) |
| **C** `profile.yaml` | tools/profile.py:202 | DB |
| **C** `config/personas/<p>.md` (interaction preferences) | tools/persona.py | DB (standing instructions, decision 4) |
| **C** `scheduler.yaml`, `caldav.yaml`, `email.yaml`, `intake.yaml`, `ranking.yaml`, `crm_sweep.yaml`, `preferences.yaml`, `self_development.md`, `*_ritual.md` | scheduler.py:45; caldav.py:105; mail.py:67; intake.py:166; ranking.py:136; crm_sweep.py:186; persona.py:78; orchestrator.py:640, 695 | File (config; `preferences.yaml` has no owner — give it one) |
| **C** `credentials.yaml` | core/connections.py:68 | Op (secret; never in the database or the pull) |

Outside the per-user folders, and staying global: `data/push_outbox.json`, the push subscription
and token files, `data/diagnostics/*`, `data/accounts/accounts.json`,
`data/baselines/semantic_anchors.json`. **Housekeeping found:** stray test folders under
`data/personas/` (`probe`, `t`, `x`, `test*`, `no_such_persona_at_all`…), and root-level
`config/goals.yaml`, `mission.md` and `prime_directive.md` left from before per-user config.
Recommend that 1.2 removes them, by archiving rather than deleting.
