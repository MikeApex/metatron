Model: Opus 5.5, high effort. This is a guided session with Mike present: judgement on the
blind-40 calibration, wording review and one small Vertex probe. Not Fable: nothing here is a
cold review.

# Mark 3 — Mike's actions from the 12-14/15 unattended session: a guided walkthrough

**What this is.** The session of 12-14 → 12-15 (log § 12-14 thirteenth and § 12-15 first) left
eight things only Mike can do. This session walks him through them **one at a time, in the
order below.** Prepare each step before he does it, and wait for his result before the next.
Report in his frame: what he will see or decide first, then a little of how. Never punt a
decision: put the options, the trade-off and a recommendation, then ask.

## Read first (in this order)
1. `SESSION.md`.
2. `archive/plans/mark3_replay_readout_2026-12-14.md`, the replay read-out, both rounds.
3. `archive/plans/mark3_plan_2026-12-14.md` § 3 (its RUN 12-14 block), § 5 step 3 and § 15 (W1,
   W1a).

## Hard limits
- **Model calls:** only step 2's VM probe: about 20 latency calls plus 5 cache-check calls of 3.8 Flash, **under $0.60**.
  Nothing else calls a model. The judge calibration in step 1 is this session's own reading.
- **Real messages never reach the pushed repository (D57).** The blind 40, its key and
  everything under `backups/mark3_replay/` stay git-ignored. Tracked files carry aggregates only.
- **Read-only** except: the read-out and plan § 3 / § 19 (to record Mike's rulings),
  `SESSION.md`, a log fragment, and the `/archive` close-out. **No `./deploy.sh`. The agent
  layer stays frozen.**

---

## 1. W1 — blind-mark the 40 (about 1.5–2 h; the main event)

**Why it matters:** nothing from the replay is acted on until Mike's marks show the judge
agrees with him. The judge said Mirror light makes about a third of Mark 1's errors; this
checks that claim on his own eyes.

- **Files:**
  - the pack: `backups/mark3_replay/blind40/blind40_pack.md`, 40 items, each one reply with its
    context; "What the record held" is folded;
  - the sheet: `backups/mark3_replay/blind40/blind40_marks.csv`. Columns: `wrong`,
    `consequential`, `heavier` (Y/N), `voice_ok` (Y or a word), `notes`;
  - **the key: `blind40_key.json`. Neither Mike nor this session opens it until all 40 are
    marked.**
- **How to run it:** Mike reads and marks. Offer to go through items with him if he wants a
  second pair of eyes, but **never reveal or guess which system wrote an item.** Ten items at a
  time, with a pause between.
- **Then the calibration:** open the key and compare his marks with the judge's, item by item:
  - agreement on "any issue", yes or no (the judge agreed with itself 84–91% across rounds);
  - his count against the judge's count of wrong or consequential statements;
  - his `heavier` calls against the judge's `needs_heavy`.

  Report the agreement, and say whether the judge reads **high or low** against him. Recompute
  D52's ratio with his marks on those 40: the 14 Flash items against the 13 Mark 1 items.
  - **If the judge and Mike agree within reason** (say 80% on "any issue", and no systematic
    lean), the read-out stands.
  - **If the judge leans one way,** say how much it moves the headline ratio. It has room: the
    worst-case ratio was 0.44 against a bar of 1.0.
- **Mike's decisions, each with its recommendation:**
  1. **The light model: 3.8 Flash** (recommended). It ties Hydrogen at 13% less cost, and
     Flash-Lite doubles the errors.
  2. **Any design change before step 0:** none needed. Two drafting notes go to Mirror's file
     (W6): firm up "no empty cheer", and say only what the committed intents do.
  3. **The depth estimator's starting bias:** route heavy on the classes the judge marked
     (re-planning, goal-opening interview turns, health, commitment conflicts). The light
     call's own flag catches only 1–2 in 10.
  4. **Stop or continue (D35):** continue.
- **Record** his rulings in the read-out (a "Mike's rulings, W1" section) and in plan § 19,
  calls 2 and 4.

## 2. The VM latency probe (about 15 min; under $0.50)

**Why:** time to first words is the one replay number not settled. The Mac's overnight figures
drifted with Vertex's load (Flash p50 5 s, p95 26 s; 1.2–1.5 s when quick).

- **Prepare** one self-contained script (standard library plus `google-genai`, which the VM
  venv has) and **20 prompts taken from the replay's assembled prompts.** They are real data
  already sent to Vertex, and the VM already holds the same data, so copying them there exposes
  nothing new.
- **What the probe does:** it streams each prompt to `gemini-3.8-flash` at thinking LOW, records
  time to first visible text, and stops at $0.50 counted (spend_guard's 2027 rates). It creates
  no cache and writes only to `/tmp`.
- **Mike runs** the `gcloud compute scp` and `ssh` commands, prepared with full paths and
  marked "on the MacBook" or "on the VM". Run it at an **ordinary daytime hour,** when the users
  are active.
- **Then delete** `/tmp/mark3_probe*` on the VM and report p50, p95 and the share over 4 s. A
  p95 over 4 s is flagged for voice, not a stop (RS17); the design's hold line covers it.
- **Also in the probe: an implicit-cache check** (5 more calls, under $0.10). Send five calls
  back to back with an identical ~6,000-token prefix, then report `cached_content_token_count`.
  In the replay, 3.8 Flash got **0 implicit hits in 150 calls**, while Flash-Lite hit on 29 of
  167 with the same prefixes. Either the alternation with Hydrogen in round 1 defeated it, or
  3.8 Flash does not cache implicitly on `global`. The answer decides whether Mirror's prefix
  is arranged for implicit hits or explicitly cached in phase 2 (plan § 19, call 4).
- **Do not deploy** for this. `scripts/mark3_replay/` is not on the VM and does not need to be.

## 3. Optional — a local-model probe (Mike decides yes or no; free)

The north star is private hardware. Round 2 proposed, but did not run, `qwen3:14b` on Ollama: no
cost per call, but likely tens of seconds to first words on a ~10k-token prompt on the Mac.
**Recommend: not now.** Run it when private hardware is costed, not before step 0. If Mike says
yes, it needs the Mac kept awake (`pmset sleep 0`, see memory "Local Mac switchover") and
about 20 messages; quality is judged by this session on 10 of them.

## 4. W1a — the consent texts, version 2 (about 20 min)

- **File:** `archive/plans/mark3_consent_v2_drafts_2026-12-14.md`.
- **Mike's tasks:**
  1. Approve or amend the shared paragraph and the three redlines. Read each as the second user
     would: plain words, no project jargon.
  2. **Rule on the prompt's two questions** (§ 5 of the file):
     - **A.** Until the user answers, the base text holds chat, and the optional scopes keep
       running on v1 terms for up to 7 days, then pause. Recommended; the alternative is to pause
       everything at once.
     - **B.** A "no" to an optional scope is a withdrawal, handled as turning it off today.
       Recommended; the alternative is "not now", asked again.
- **This is not the build.** The texts become `config/consent/<scope>_v2.md` at step 0 (plan
  § 4). **Both users accept before W2 step 1.** Record his rulings in the drafts file.

## 5. The reset's carried and closed list (about 10 min; can wait for the reset)

- **Where:** plan § 5 step 3, the proposed table, about 20 rows.
- **Mike's task:** confirm or change each row's disposition. Two are worth his attention:
  - **textless phone notifications `[DB-1126-01]`:** carried, to be fixed before his cut-over
    because openings arrive as notifications;
  - **Hydrogen `[DB-1210-01]`:** closed for Mark 3 by the replay.
- **Confirming now saves time at the reset.** Nothing in `DEV_BACKLOG.md` changes until the
  reset itself.

## 6. The four test failures (5 min — a decision, not a fix)

**File:** `archive/plans/mark3_test_suite_baseline_2026-12-14.md`. Two failures are behaviour a
user could notice:
- the leak filter can replace a reply with its canned fallback on a short phrase;
- restating "don't tell me to enjoy things" may create a duplicate rule.

The other two are test problems: a date that has gone off, and a crash. **Recommend:** leave all
four for phase 1.2's suite work, which starts from this baseline. Mark 1's live code is not
patched for them now. **Alternative:** fix the leak filter now (`core/orchestrator.py`, Amber),
because it can blank a live reply. Ask him which.

## 7. Billing — nothing to do now; two dates to know

- The caps are **$150 / $225** (raised 12-14; `docs/INFRASTRUCTURE.md` § Billing protection).
- **About 01-02:** confirm in the billing export that the 3.8 Flash promotion credit has stopped
  `[DB-0901-02]`.
- **About 01-10:** the January read confirms the $102–121 projection.
- **Revert to $100 / $175,** soft first, once both users are cut over to Mark 3.

## 8. The schema sitting (W4) and the Builder lessons: no action today

- `archive/plans/mark3_schema_sitting_proposal_2026-12-14.md` is for phase 1's 2-hour sitting.
  Mike may skim it now; three calls in its decision 8 need him then.
- `archive/plans/mark3_builder_lessons_from_build_2026-12-14.md` moves to `docs/mark3/` at the
  reset, unchanged unless he wants edits.

**Step 0's precondition, for when it comes (plan § 4, W2 row 0):** the working tree holds the
uncommitted Inquiry rewrite (`.claude/agents/build-inquiry.md`,
`archive/plans/inquiry_rewrite_2026-09-26.md`), the four 09-24 patches and two small edits from
another window (`.gitignore`,
`archive/handoffs/2026-12-14-mark3-literature-research-prompt.md`). They are committed before
the save point, not by this session.

## Close
- Report to Mike, leading with what changed:
  1. the judge's calibration and the light model chosen;
  2. the VM time to first words;
  3. the consent wording and rulings;
  4. what is next: step 0's journal build, then W2.
- **Cost:** say what this session cost, against a budget of about $15–30 of Claude Code plus at
  most $0.50 of Vertex.
- **Then run `/archive`.** Run `git diff --cached --stat` on its own first; stop if anything you
  did not write is staged.
