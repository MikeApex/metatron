---
paths:
  - "archive/plans/**"
  - "archive/handoffs/**"
  - "docs/mark3/**"
---

# Mike's time — screen it before it is scheduled

Written 2026-12-16 (D65). **The paths above move at the reset:** `archive/` is removed in reset
step 5, so reset step 1's path update must re-point them, or this rule goes dead the same day.

**Why this exists.** The Mark 3 plan scheduled two hours of Mike's time to mark a blind 40 (W1).
The walkthrough prompt named four decisions beside it and even wrote that the worst case "has
room" (0.44 against a bar of 1.0), and still scheduled the two hours. After six items Mike asked
what the exercise was for. No result from the remaining items could flip a decision, and the
replay could not show what he cared about, whether promised work was delivered (D64). A review of
the whole plan then found ≈4.5–6 h of his time sitting in prose, outside the hours table. The
analysis: `mark3_mike_time_review_2026-12-16_opus-5-5.md` and its Fable verification,
`mark3_mike_time_review_verify_2026-12-16_fable-5-2.md` (after the reset, both under
`docs/mark3/`).

---

## First: a pending hours decision is raised before its work is written (D65)

Mike, 12-16: decisions about his hours are "presented as the developer work comes up", so they
are analysed in the moment, not settled in advance. **A plan row marked *Hours decision C*n*
pending* is put to Mike before that walkthrough, step or handoff prompt is written.** Give the
verify file's verdict and fix (table § 1, detail § 2), what changed since 12-16, and a
recommendation. Record his ruling in the row and remove the marker. Seventeen were pending on
12-16: C3–C19.

## The screen

Run it on every step that asks for Mike's time, **before** the step goes into an hours table, a
walkthrough prompt or a sitting agenda.

1. **Decision.** Name the decision this time changes, in one line. "Calibrate", "check",
   "review" and "confirm" are not decisions. If there is no decision, propose dropping the step.
2. **Flips if.** State the result that would change that decision, and **test it against the
   evidence already in hand.** If no result that would flip a decision is named, or the evidence
   in hand already rules that result out, that is the pushback. Write down the condition that
   would bring the step back.
   - **If the step checks the instrument that produced the evidence, that evidence cannot clear
     the step alone.** Name an independent reason, or keep a small sample. (W1 checked the judge;
     the case for dropping it was the judge's own numbers. D64's handful of replies is the sample.)
3. **Observable.** Can what Mike actually cares about be seen in this set-up? If not, move the
   step to the first point where it can be. (A replay, and 2.11's test mode, run executors dry,
   so delivery is first seen at phase 3.)
4. **Only Mike.** Split the step into what only he supplies and everything else. Only he
   supplies: his standard, consent, a credential or a deny-lift, a physical act on his device, a
   word with the second user, a value judgement, the deploy, Red-file approvals and any outbound
   lift. **Claude Code runs the commands it can run, except commands that change live state on
   the VM or touch anything Denied.** Mike runs those, or okays them one at a time.
5. **Smallest form.** Prefer yes/no over a rubric, the exceptions over every row, the rule over
   each instance, a written digest answered by number over a live sitting, and a model pre-screen
   first. **A smaller form that changes who measures a bar Mike set, or moves an approval, is a
   ruling change. Put it to him; don't make it.**
6. **Timing.** Is there a later point where the same time is cheaper or tells more: when the
   system acts for real, when real use exists, or when the thing that uses the decision is being
   built?
7. **Cost of skipping.** What breaks, how late would it show, and is there a cheap way back? A
   cheap way back lowers the bar for skipping. A costly, late failure is what lets insurance
   through question 2 (the switch-back day, the crisis-line test). **The two hard-fail domains,
   Finance arithmetic and the clinical flags, pass by default.**
8. **Count it.** Every step that passes goes into the plan's hours table with its decision
   beside it. Time given only in prose is what escapes the screen.

## Two rules on applying it

1. **A step that fails the screen is never cut silently.** List it in the walkthrough or plan
   under "proposed to drop", with its evidence, for Mike's yes. A step he ruled on (as D52 did
   W1) is his to remove.
2. **In a walkthrough prompt, each step opens with four fields:** **Decision** · **Flips if** ·
   **In hand** · **Only you**, in place of "why it matters". A step that cannot fill all four goes
   under "proposed to drop".
