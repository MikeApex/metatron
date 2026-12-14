Model: Opus 5.5, high effort. The replay test, the consent wording and the schema proposal are
judgement work, and every item needs care around live meters.

# Mark 3 — while Mike is away: a billing projection, the replay test to its read-out, drafts for his sittings, and a test-suite baseline

Mike is away and wants four pieces of work done unattended. He chose all four on 12-14.
**Item 2, the replay test (plan § 3), is the only one that spends on Vertex.** It runs only if
item 1 shows room for it, and it stops before Mike's own part. Nothing here is built into the
product, and nothing is deployed.

## Read first
1. `SESSION.md`.
2. The plan: `archive/plans/mark3_plan_2026-12-14.md`, as revised through decisions 47–63.
3. The two reconcile records: `archive/plans/mark3_plan_reconcile_2026-12-14.md` and
   `archive/plans/mark3_plan_rereview_reconcile_2026-12-14.md`. Read the latter's § 3–6.
4. Design § 10, decisions 47–63, in `archive/plans/metatron_flow_chart_2026-12-13.md`.

## Hard limits
- **The only model calls allowed are item 2's**: the two candidate light models, through Vertex,
  **capped at $15 of Vertex in total, enforced by the harness itself**. The judge runs as Claude
  Code workers (Opus 5.5), not through any API from a script. Nothing else calls a model: no
  scripts, no tests, no OpenAI, no Ollama. No `./deploy.sh`. No web.
- **Real messages never reach the pushed repository** (D57). The replay set, every reply, the
  judge's notes and Mike's blind pack live under `backups/mark3_replay/`, which is git-ignored;
  check with `git check-ignore`. Tracked files carry only aggregates and message ids, never a
  user's words or anyone's name.
- **Write only:**
  - new draft files under `archive/plans/`;
  - the replay harness under `scripts/mark3_replay/` (Green), and its data under
    `backups/mark3_replay/`;
  - plan § 5 step 3 (item 3d below);
  - `tests/conftest.py` and a `pytest.ini` (item 4);
  - the `/archive` close-out files.
- **Read-only everywhere else.** That includes `config/` (consent texts too: the drafts are
  *not* written under `config/consent/`), `core/`, `tools/`, `scripts/` and every agent file. The
  agent-layer freeze holds.
- Read-only search workers may do the reading. The drafts and the verdicts are yours.

## 1. The billing projection (no spend)
Mike's question: does an ordinary month for both users still fit under the monthly cap once the
3.8 Flash promotion ends on 2027-01-01? And is there headroom in December for the replay test
($5–15 of Vertex) if he says go?
- **Thresholds:** only `docs/INFRASTRUCTURE.md` § Billing protection, the single source. Never
  quote a threshold from memory.
- **Prices:** `config/modules/spend_guard.yaml`, which carries the 2027-01-01 price change.
- **Spend:**
  - the VM's spend-guard state, read through `scripts/vm_read.py`;
  - the Mac's spend file;
  - `scripts/vertex_cost_reconcile.py` if it runs read-only against the billing export. **Read
    it before running it.** If it would make any call that costs money beyond a free-tier
    query, don't run it; say so.
- **Report:**
  - December month-to-date and its projection;
  - an ordinary month for two users at 2027 prices, including infrastructure;
  - the headroom under the soft cap;
  - whether January projects above about $85. If it does, that is a billing call for Mike.

  Mark what is measured and what is estimated.
- **Output:** `archive/plans/mark3_billing_projection_<YYYY-MM-DD>.md`, at most one page, leading
  with the answer.

## 2. The replay test, to its read-out (plan § 3; D15, D46, D52)
**Gate: run it only if item 1 shows more than $40 of December headroom under the soft cap.**
Otherwise stop, say why, and leave it for January's budget.

**What it is for:** the cheapest point to learn whether Mark 3's core bet holds. The bet is that
one light model call, given context assembled by code, answers real messages as well as Mark 1's
chain of agents did. It also picks the light model and sets the build's specs.

1. **The harness (Opus 5.5 builds; a Sonnet 5.5 worker reviews it before any spend).**
   - Last month's real messages from both users, from the latest pull in `backups/vm/`, put
     through `assemble` → `reply`.
   - Context is built by code from today's stores. It stands in for the agenda and the plan, and
     how good a stand-in it is gets measured too.
   - The harness keeps its own spend count and stops at $15 of Vertex. Read
     `config/modules/spend_guard.yaml` for prices; **do not edit it**, and do not raise any stop.
2. **Mirror light, first draft**, from register § 1 B and design §§ 1–2. Write it under
   `scripts/mark3_replay/`. It is a draft only: not `config/agents/`, and Mike's voice session is
   phase 2.
3. **Run both candidates through Vertex:** Gemini 3.8 Flash and Gemini 4 Hydrogen. Hydrogen has no
   explicit caching, so call it directly from the harness. Price both from counted tokens at 2027
   rates. Time to first words is measured on the Mac and labelled as such: the Mac runs with
   `VERTEX_CACHE_DISABLED` on, and the plan's small VM probe waits for Mike.
4. **Judge (Opus 5.5, as Claude Code workers, in batches).** Score each reply against the record
   for wrong or consequential statements, and for whether depth, a revision or a code-derived fact
   was needed. Score Mark 1's actual reply to the same message the same way, from the chat
   history in the pull, **blind** to which is which (D52). Strip formatting before judging.
5. **Prepare Mike's blind 40 (W1) and stop there.** 40 replies, shuffled, labels hidden, with the
   key in a separate file. Both go under `backups/mark3_replay/`.

**The read-out**, `archive/plans/mark3_replay_readout_<YYYY-MM-DD>.md`, aggregates only:
- wrong or consequential statements per 100, for each model and for Mark 1, each with its range;
- where each model sits against D52's bar;
- time to first words, p50 and p95 (Mac, labelled);
- the share of replies needing the heavy call, a revision or a code-derived fact;
- cost per reply per model at 2027 rates;
- explicit against implicit caching, from counted tokens;
- which facts `assemble` must supply;
- what the stand-in context missed;
- the Vertex actually spent.

**Clearance:** both users' messages go to Vertex and to Anthropic-served sessions, under § 0's
11-18 amendment (plan § 3).

## 3. Drafts for Mike's sittings (no spend beyond tokens)
**a. Consent texts, version 2 (D48, D57)** for W1a. Write
`archive/plans/mark3_consent_v2_drafts_<YYYY-MM-DD>.md`.
- Cover the three texts in `config/consent/` (`base_configuration_v1.md`,
  `tone_profile_v1.md`, `correspondence_read_v1.md`).
- Change only what D48 and D57 require:
  - a deletion removes the material from the working record and from all use;
  - copies may still hold it, **named by kind**: dated safety copies made for the rebuild,
    rotating backups, and development copies (replay sets, labelling samples, development
    session records);
  - those copies are never used to answer the user;
  - anything deleted after the save point is left out if one is ever restored.
- Same voice and length as v1. Show each as a redline against v1. Say what the re-consent prompt
  must do, but don't build it.
- **Second-user-facing text:** plain words; no project or model jargon; no real names.

**b. The schema-sitting proposal** for W4 (plan 1.1). Write
`archive/plans/mark3_schema_sitting_proposal_<YYYY-MM-DD>.md`.
- **One numbered decision per item in 1.1:**
  - core kinds plus tags (RS13);
  - provenance and last-confirmed;
  - the user's own cuts (D22);
  - standing instructions;
  - not-in-conversation marks;
  - IDs unique across users, and stable goal IDs;
  - the area config (RS20);
  - the store split, which places each of the 101 store files in the reconcile record's § 3,
    as database, blob, rebuildable or operational;
  - the shared chat history;
  - goals' home.
- **For each:** the options, the trade-off, a recommendation and its evidence. Research is in
  `docs/research/`.
- **Size:** fits a 2-hour sitting.

**c. The lessons file from the old Build** (reset step 2, D42). Write
`archive/plans/mark3_builder_lessons_from_build_<YYYY-MM-DD>.md`; it moves to `docs/mark3/` at
the reset.
- Contents: harness traps, failures and what worked.
- Read the Build records (`archive/plans/build_vertical_plan_2026-09-24.md`) and the
  `archive/log/` fragments from 09-24 onward that mention Build. Build's code is read-only.
- 100–150 lines. Decision 41's note on Inquiry inventing a part is the model for the tone.

**d. The reset's carried and closed list** (plan § 5 step 3). Write it into that step as a
**proposed** list for Mike to confirm at the reset. Each line leads with what a user would
notice, then the id, its disposition and the Mark 3 phase. This is the sort Mike saw on 12-14:

| Item | Disposition |
|---|---|
| 3.8 Flash price check `[DB-0901-02]` | carry; a 10-minute check after 01-01 |
| The Hydrogen comparison `[DB-1210-01]` | carry; settled by the replay test |
| The January billing read | carry; about 01-10 (item 1 above estimates it now) |
| The WhatsApp Phase 2 walkthrough | carry; by step 0, at the latest phase 2's sample chats; its prompt copied into the intake |
| The goal walkthrough misses | carry the 01-15 Stage 2 check; the code fixes land in the Goals unit (2.9); "Synth loses its place" dropped |
| The day planner's live checks `[DB-1029-01]` | carry; before 2.9 |
| The day plan overfills childcare gaps `[DB-1126-03]` | fix in the day-plan unit (2.9) |
| A schedule change doesn't propagate `[DB-1128-01]` | becomes a phase 2 sample chat with a pass condition |
| False "done" claims `[DB-1128-02]` | covered by 2.4a and 2.5; a phase 2 pass condition |
| Suggestions that can't be acted on `[DB-0902-03]` | agenda-builder timing rules (2.6) |
| Replies take about a minute `[DB-1029-09]` | close, superseded by the light call; measured at pre-0, judged at phase 2 |
| The weekly look-back that failed its check (`[DB-1126-06]` check 7) | drop the Mark 1 fix; phase 3's weekly priorities chat must carry a look back and the regret question |
| The ranking-signals review due 12-31 (`[DB-1126-06]`) | fold into 2.6's design |
| The Coordinator checks (`[DB-1126-07]`, `[DB-0902-01]`, the 12-03 brief trace, the routing-package count) | close, superseded |
| The interview progress line and blank-reply check | close; treat a blank reply in a live goal talk as a fault |
| No sign-out `[DB-1029-11]`; the WhatsApp link screen looks frozen `[DB-1126-02]` | by phase 6 (D55) |
| Data objects phase 4 (background location) | the post-build chat (D25) |

**Do not edit `DEV_BACKLOG.md`.** The reset does the carrying and closing; this is the proposal.

## 4. The test-suite baseline (N15; no spend)
There is no runner configuration today, and `tests/` holds about 219 files. Thirteen of them are
`tests/run_*.py` live runners that call models.
1. **Survey first, reading only.** List every test that could reach a live service: Vertex, the
   other model APIs, Ollama, Google Calendar or Gmail, FCM, any network. Note how each gets its
   credentials. `.env` is denied to read, so infer from the code.
2. **Make the suite unable to spend.** In `tests/conftest.py`, add an autouse fixture that refuses
   any non-loopback network connection. Add a `live` marker. In `pytest.ini`, set `testpaths =
   tests`, deselect `live` by default, and keep `run_*.py` out of collection. The project's
   standing rule: a test that exercises a seam for real must stub every live meter it ends in.
3. **Run it once.** Record passed, failed, errored, skipped and the duration. List each failure
   with a one-line cause. **Fix nothing.** This is a baseline.
4. **Clean up.** A test run can dirty the tracked fixture-persona files (`data/personas/danny_park/…`).
   Check `git status`, and restore any with `git checkout HEAD -- <path>`. Never commit them.
5. **Output:** `archive/plans/mark3_test_suite_baseline_<YYYY-MM-DD>.md`. Give the command that
   runs the suite and the result.

## Close
- **Report to Mike, leading with what he will see:**
  1. the billing answer;
  2. the replay read-out — or why it did not run — and that Mike's blind 40 waits under
     `backups/mark3_replay/`;
  3. the three drafts and where each is used (W1a, W4, the reset);
  4. the suite's baseline.

  Then the cost of this session. Budget: about $75–125 of Claude Code at list price, plus up to
  $15 of Vertex; correct it in your first report.
- **Then run `/archive`.** Another window may be live, so run `git diff --cached --stat` as its
  own step before committing. If anything you did not write is staged, stop and leave it for
  Mike.
