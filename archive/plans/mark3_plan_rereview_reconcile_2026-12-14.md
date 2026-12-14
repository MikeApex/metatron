# Mark 3 plan — reconcile of Fable's re-review, 2026-12-14

**What this is.** The reconcile of Fable 5.2's re-review
([mark3_plan_rereview_2026-12-14_fable-5-2.md](mark3_plan_rereview_2026-12-14_fable-5-2.md))
with [the plan](mark3_plan_2026-12-14.md). It was done by Opus 5.5 in the session that ran the
[first reconcile](mark3_plan_reconcile_2026-12-14.md), with Mike. The re-review judged the 27
original dispositions (12 resolved, 12 partly, 3 resolved by a fix that breaks something, none
unresolved) and raised 25 new findings. The lead checked the key citations in the code; the
verdicts are the lead's. **Mike's rulings are decisions 55–61** (design § 10). Mike: "all as rec".
The plan was then revised by targeted edits. Nothing was built.

**Mike's criterion this round — decision 55, his waiver confirmed and widened:** *"With an accept
from me, it can apply to anything non operational that is a blocker for Mark 3 development … let's
build the operational first, then save all the non operational for the end once we have 'proof of
concept'."* So each item below was sorted as operational (fixed now) or non-operational (offered
for deferral, deferred only with his accept). The waiver does not reach a new user (D50 stands).

**Code checked by the lead, all confirmed:**
- `config/agents/physical_health.md:135` is the only setter of `discontinuation_risk` (N1);
- `tools/goal_talk.py:60` and `core/server.py:1736-1747`: goal talk is the Goals Interviewer (N20);
- `scripts/hook_session_tokens.py` writes no date (N13);
- no `pytest.ini`, `conftest.py` or `pyproject.toml` exists (N15);
- `deploy.sh:108, 152` ships only `main` (N21);
- `core/orchestrator.py:2151-2152`: the filter reads only `config/constitution.md` (N9);
- `scripts/check_claude_md_claims.py:194-199` also scans `.claude/rules/*.md` (N14);
- `scripts/backup.sh:76-84` keeps 7/4/12 restic snapshots (N5).

---

## 1. One row per new finding

Verdicts: **S** stands · **SP** stands in part. Every new finding stands; two stand in part.

| # | Finding, as a user or Mike would notice it | Verdict | Disposition | Ruling | Plan changed |
|---|---|---|---|---|---|
| N1 | A medication added after cut-over never gets its "dangerous to stop" mark | **S** | The mark is set by code from a list of medication classes | **D56** (carry) | 2.4a; phase 2 pass conditions |
| N2 | Phase 2's gate requires protections the same step retires; open threads at cut-over | **S** | The gate counts "retired or deferred by a cited decision", and the step lists which; open dose watches move into Mirror's agenda at cut-over | D56 | 2.4a; 3.1; pass conditions |
| N3 | The revert's source holds only the user's half of each conversation | **S** | From intact data, a revert keeps both halves. The fallback keeps the chat history aside before restoring | **D58** | § 4 save-point doc |
| N4 | Deleted material comes back on a revert | **S** | From intact data, deletions are already applied. The fallback applies every deletion recorded after the tag | **D57**, D58 | § 4 |
| N5 | The consent texts name two copies; at least eight exist | **S** | The texts name copies by kind; development copies live on the Mac, outside the pushed repository | **D57** | § 4 consent texts; § 17 table |
| N6 | Step 0's deletion matching needs links built in 1.5 | **S** | Channel-and-text matching until 1.5, per record from 1.5 | D57 | § 4 |
| N7 | Two kept jobs read a diary nothing writes after cut-over | **S** | The neglect clock and the accountability check read the input journal; a second inventory finds rules in agent files that kept code depends on | correction | 2.9; 2.4a |
| N8 | Mirror is told about a dial that doesn't exist yet | **S** | Until phase 5, "go easier on X" is a standing instruction; Mirror's file says so | correction | 2.1 |
| N9 | The confidentiality filter doesn't know Mirror's constitution | **S** | The filter reads whichever constitution the agent loads; phase 4's copy-over follows a fixed order | correction | 2.4a; 4.2 |
| N10 | The switch-back drill can't produce what it tests | **SP** | Mike's own switch-back day replaces it. The "needs a sandbox" part stands; "cannot make state days old" is answered by using real time | **D60** | 2.15 → 3.1a; § 8; W10 |
| N11 | The ruled capture bar blocks cut-over unless every kind is near 99%; sparse kinds | **S** | A new bar: 3 or fewer in 50 (12 kinds each 98% accurate all pass ≈ 80%; a kind wrong 1 in 10 slips through ≈ 25%), a second 50 at 4–5, sparse kinds under watch | **D59** | phase 2 pass conditions; W7 |
| N12 | The replay bar: an undefined zone, a format tell, noise | **SP** | Between 1.0× and 1.5× goes to Mike; formatting is stripped; the rate comes with its range. "Not like for like" is inherent to any replay, so it is not a defect | correction | 2.13; pass conditions |
| N13 | The repair cap has no figure and no dated ledger | **S** | $100 a month, from the loop's own dated spend log | **D61** | 2.14; § 17 |
| N14 | The reset can't be green after every step | **S** | Steps 4–5 and all path updates (CLAUDE.md and rules) form one main-session step and one commit; CLAUDE.md content waits for Mike's redline | correction | § 5 steps 1, 4, 5 |
| N15 | "The test suite passes" has no suite | **S** | Defined in 1.2: `pytest` over `tests/`, live runners excluded by a marker, green baseline first | correction | 1.2; phase 1 pass conditions |
| N16 | Latency from the VM spends the live users' daily stop | **S** | A small latency probe on the VM (about 20 messages, under $1); the bulk replay runs on the Mac | correction | § 3 |
| N17 | The wellbeing clock can run with nothing scored | **S** | The push clock starts at the first scored reading; the licence check is put to Mike's scoped lift | correction | 3.2; § 19 |
| N18 | Phase 6 depends on two unnamed costs | **S** | Named: psychologist ≈ $300–900; clinical check ≈ $0.01–0.05 per user per day (first estimates) | correction | § 11 item 4; § 17 |
| N19 | Stale leftovers | **S** | 2.8 at 30 minutes; trade cost at ≈12 kinds ($450–900); D41 → 2.14; 1.8 is now a Mac-copy check | correction | 2.8; § 16; appendix; 1.8 |
| N20 | Goal talks are a Mark 1 agent and break at phase 4 | **S** | The turn is rebuilt in Mirror's heavy depth; state, verdict and realism code kept; ≈ $60–120 | correction (D51's intent) | 2.9; § 17 |
| N21 | The revert can't be run on the VM | **S** | The VM restore script is written when a revert is needed; the switch-back covers safety meanwhile | **D55, D58** (deferred) | § 4 |
| N22 | The replay re-run uses today's date and record | **S** | A settable clock through `tools/ambient.py` `_now_local`; faults whose state can't be set back are marked not reproducible; ≈ $40–80 | correction | 2.13 |
| N23 | A missed direct file read has nothing to detect it | **S** | The old files stay read-only for 14 days under an open watch that records a fault on any read; then they are renamed | correction | 1.4; phase 1 pass conditions |
| N24 | A real tap or location change in test mode is treated as a test | **S** | Only scripted inputs, which carry a test marker, are tests | correction | 2.11 |
| N25 | The alpha opens on a two-user budget | **S** | The per-user spend stop moves to phase 6; Mike sets caps before a third account (a billing call then) | correction | § 11 item 4; § 12 item 7 |

## 2. The 15 originals not fully resolved — where each now stands

| # | The re-review's remainder | Now |
|---|---|---|
| A1, A2 | the user's half only; deleted material returns; copies undercounted; matching order | D57, D58 (N3–N6) |
| A5 | goal talks are the Interviewer; no phase 2 step for the coverage table; rules in agent files | N20 rebuild; 2.4a's second inventory; 4.1 built with 2.4a |
| A6 | the headroom rule is prose; repair replays unchecked | D61's dated log covers repair; batch runs name their cost (§ 17). The January billing read stays open |
| A7 (RB) | Mirror told about the dial early | N8 correction |
| A10 | the reset is red between steps | N14: one step |
| A11 | real events in test mode | N24 |
| A15 (RB) | the filter's constitution | N9 |
| A17 (RB) | the VM probe on the shared stop | N16: kept small |
| A18 | the licence; the clock | N17; Mike's lift |
| A19 | no figure, no dated ledger | D61 |
| B1 | missed reads undetectable | N23: the watch |
| B2 | the gate contradiction; rules in agent files | N2, N1, N7 |
| B3 | the drill | D60 |
| B6 | no suite | N15 |

## 3. Mike's calls this round — options put, and the ruling

1. **The two live hard-fail checks** — (a) carry them, defer the other 10; (b) defer all 12.
   **Ruled (a) → D56.**
2. **Re-consent and the copies** — (a) keep D48, with the gaps fixed; (b) defer the consent work.
   **Ruled (a) → D57.**
3. **Revert from today's data** (amends D47). **Yes → D58.**
4. **The capture bar** (amends D54). **Yes → D59.**
5. **Mike's own switch-back day.** **Yes → D60.**
6. **A $100 a month repair and Builder cap.** **Yes → D61.**
7. **Deferred under D55:** the VM restore script, the re-entry drill, and the 10 clinical
   behaviours. **Accepted.**

## 4. Open

1. **The WHO-5 licence:** a 5-minute web check under Mike's scoped lift, proposed for the reset's
   (§ 5 step 7).
2. **The January billing read:** around 01-10, against the $100 soft cap.

## 5. A third check?

**Not recommended.** These revisions are local, and each lands in a build step that already has
a Fable 5.2 review (plan § 18): the journal at step 0, the store switches in phase 1, the runtime
and 2.4a in phase 2. Those reviews see each change in context with its code, which a plan-level
pass cannot. The count did not fall (27, then 25), so this is not diminishing returns. What
changed is where the findings sat: the second pass's findings were on the first reconcile's
fixes, not on the plan's shape. A third pass would mostly check fixes to those fixes. *(Corrected
on Fable's reply, 12-14. Fable concurs with no third check. Its reasons: the findings were plan
prose meeting code it had not read, which the build steps' reviews find faster with the code
open; the silent failures now have detectors; pre-0 is offline and reversible; and it would be
grading fixes to its own findings.)* D55's
operational-first direction weighs the same way. **Saved: ≈ $35–60.**

If Mike wants one anyway, use a fresh Fable 5.2 at high effort, scoped to decisions 55–61 and
the sections they changed, at ≈ $20–40. A third session in the same chat would grade its own
second findings.

**This round's cost:** ≈ $8–15 at list price (verification and edits in this session). Fable's
re-review was ≈ $35–60 (its estimate).

## 6. Fable's reply, and two more rulings

Fable read this record and the lines `a486dd1` changed, without re-checking the code citations.
It concurs with no third check, and corrected § 5's reasoning (done above). It raised:

1. **A residual:** the revert's main path is checked once, in phase 1, before the data holds
   Mark 3's kinds, and 4.3 then retires the switch-back. **Mike: re-run the check before 4.3 →
   D62** (plan 4.3). The option of listing it under D55 was rejected.
2. **A build note on 2.4a part 3:** users name drugs, not classes, so the code needs a
   name-to-class lookup, and the plan did not say which way an unknown name falls. **Mike:
   dangerous to stop until the user answers one question → D63** (plan 2.4a). Rejected: the
   ordinary tier until answered, which is today's direction.
3. **A build note on 1.4:** the daily pull reads every old file, so the watch would fire every
   day. **Correction:** the watch tells the pull's process apart, and the pass condition reads
   "no read but the daily pull's".
