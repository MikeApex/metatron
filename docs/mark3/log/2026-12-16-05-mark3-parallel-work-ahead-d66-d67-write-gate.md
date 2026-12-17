### 2026-12-16, fifth (the same chat as § 12-16 second, after its first close-out: automated work run ahead in parallel with the journal build; Mike's rulings C4, D66 and D67; two live risks closed; the persona write gate fixed for W2)

**Why:** while step 0's journal build ran in another chat, Mike asked what automated work could
safely run at the same time. **The rule set:** runtime code reaches `main` only if it should ship
in W2's deploy, because `./deploy.sh` ships the head of `main` and the save point must be Mark 1
plus the journal. Everything else goes on a worktree branch, merged later. Work that builds on the
schema (W4), Mirror's voice (W6) or a pending decision waits. **Rejected for now:** the 1.9
playbooks, because they are judgement content that would be redone after the schema and voice
and would queue approvals for Mike (C15).

**Run ahead, each pushed with a pointer on the plan row that needs it:**
1. **1.2 test suite** (branch `mark3-1.2-test-suite`, `e656ee1`): one `pytest` process gives
   2,876 passed and 0 failed, where before it had 405 failures and could hang. It still cannot
   spend: child processes are guarded too, and a stray model call from a capture thread was
   caught. Only `tests/` and `pytest.ini` changed. Merge after the journal build. **Believed
   wrong:** the "leak filter" failure was the test's word count, not the filter.
2. **1.7 backup hardening** (branch `mark3-1.7-backup-snapshot`, `79f8944`, `eb5221f`): an online
   SQLite snapshot plus an integrity check. Review found that today's chat history
   (`data/conversations/metatron.db`) had the same torn-copy risk the plan named only for
   `record.db`, so it is covered too. Proven locally through a bsdtar shim; the first VM run is
   the real proof. **Merge after W2**, whose step 3 runs today's script.
3. **C4 ruled (Mike, as recommended, Fable's form)**, then reset steps 7–8 prepared as proposal
   files: 41 removals, 24 tier changes and 0 same-loading moves, so the unread class is empty as
   Fable predicted. An A/B test (122 headless runs, $2.66) kept 10 rules, found 3 to be default
   behaviour and 2 marginal. Memory goes from 63 notes to 4 kept and 59 archived.
4. **2.4a protections map** (Opus), checked by Fable. Six gaps, plus eight more items from Fable,
   among them: Mirror's replies would bypass the leak filter (`core/orchestrator.py:2436`), and a
   missed-dose watch could never close after phase 4.

**Two live risks closed (Mike, as recommended), both found by the reset preparation:**
- `.claude/rules/agent-files.md` still said the agent-file freeze was "LIFTED"; it now says
  frozen since 12-11;
- the claude.ai Docs connector's write tools are denied like `Artifact`. The deny took effect
  mid-session.

**D66 (Mike): the safety, medication and crisis-line items wait until after main development,
past cut-over, amending D56.** I first told Mike these "don't affect current users"; that is true
only until cut-over, which moves both users onto Mirror. I put that to him, and he chose past
cut-over knowingly. Their home is phase 6, before alpha at the latest; the switch-back stays
available. **D67 (Mike, "for now"): replies stream and are corrected openly** when the leak filter
or a false-claim check fails, with one quick check before release for completion claims. Revisit
before production (phase 7).

**The persona write-gate fix (Mike, as recommended),** found by the suite work: short genuine
preferences were refused as "already in force" because a few words were scored against whole
rule paragraphs. Fixed on `main` (`b8c5aa2`, `7767693`, `7e304ec`) in three rounds, with two
Sonnet reviews:
- **round 1:** compare against each rule's lead sentence;
- **round 2** (the review): headings, curly apostrophes and other negators;
- **round 3:** two-word coincidences, "rather than" tails and "won't you?".

All 81 real short rules, re-typed with "Please", are still refused; the daily audit is
byte-identical. **The review's three-word floor was rejected:** the "enjoy" rule has only two
content words. **Known limit, not chased:** opposite words (more/less). It ships in W2's deploy,
with Mike's in-app test on W2 row 5.

**Cost:** about $45–70 for the workers (no metered figure taken). **Nothing deployed.**

