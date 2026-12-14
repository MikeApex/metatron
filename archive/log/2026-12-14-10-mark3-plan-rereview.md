### 2026-12-14 (Mark 3 plan — Fable 5.2's re-review after the reconcile: 12 of 27 resolved, 12 partly, 3 fixed by something that breaks; 25 new findings; Mike's waiver of safety and consent checks stated, not yet recorded)

**Incoming state:** `SESSION.md` 12-14 (§ ninth) — the cold check was reconciled, Mike ruled
decisions 47–54, the plan was revised (`cfce923`), and **next was Fable 5.2's re-review, high, in
the chat that ran the cold check.** The agent layer stays frozen until that is reconciled. The
request arrived from the reconciling Opus session as a cross-session message; it was checked
against the commit, the handoff file and the reconcile record before anything ran.

**Written:** `archive/plans/mark3_plan_rereview_2026-12-14_fable-5-2.md` — one combined ranking,
the 27-row resolution table, 25 new findings (N1–N19 this session's, N20–N25 the reviewer's), and
the scoped `/adversarial-review` report verbatim. Nothing else was edited.

**The 27 originals:** 12 resolved, 12 partly, 3 resolved by a fix that breaks something (the dial
moved to phase 5 while Mirror's constitution still describes it; two constitutions while the
confidentiality filter fingerprints only Mark 1's; latency measured from the VM, on the live
users' daily stop), none unresolved.

**Of the six parts the reconcile judged not to stand, five are accepted** — including A3: the
11-05 review's item 11 named the read doors serving a second user's data to a Claude Code
session, and the 11-18 amendment settles it. **The sixth is accepted as stated and disputed in
its conclusion:** the missed-dose rule does have code (`tools/context_tracker.py:1222-1246`), so
the cold check's "has no code" was wrong, **but the code only reads `discontinuation_risk`, which
nothing sets except one instruction in `config/agents/physical_health.md:135`** — a file that
retires. A medication added after cut-over is tracked like a vitamin (N1, ranked first).

**The new findings that change the plan's shape:**
1. **Goal talks are the Goals Interviewer** (`tools/goal_talk.py:60`), so D51's "kept" goal talks
   are answered by a Mark 1 agent and break when 4.2 archives it (N20).
2. **The revert (D47):** its source holds only the user's half of each conversation, the restore
   overwrites the chat history that holds the other half (N3), material deleted after step 0 comes
   back with the tarball against D48's text (N4), and nothing can put a tag or data on the VM (N21).
3. **Phase 2's gate requires all 33 protections to have a live home while the same step retires
   the clinical ones** (N2); threads open on cut-over day are not moved.
4. **A direct file read the inventory missed has nothing that can detect it** (N23); the repair
   loop's cap has no figure and the token ledger has no date or label (N13); the reset cannot be
   green in the order given (N14); the replay re-run runs against today's date (N22).
5. **What the ruled bars cause:** twelve capture kinds each 98% accurate all pass together about
   38% of the time (D54, N11); the replay bar has an undefined zone between 1.0× and 1.5× (D52).

**Mike, in this chat, asked what putting off all safety and consent checks until a viable Mark 3
would clear, for the two current users.** Answer given: 6 of the 25 (N1, N2, N4, N5, N6, and N17
only if the wellbeing baseline counts), about $100–250 of build and an hour of his time, and no
calendar unless the six-week baseline goes too. **It is a stated willingness, not a recorded
decision** — it would amend D48, the 2.4a gate and call 8, and needs the list of what returns and
the gate at which it returns (recommended: phase 5's exit). One promise is not his alone: the
second user's accepted texts say tone-profile off "deletes what it has learned". The file's
ranking has a column showing what the waiver sets aside.

**Believed true earlier, and wrong:** the cold check's A5 item 4 (above); and the reconcile's
"the missed-dose rule is carried" (its readers are; its input is not).

**Commits:** this close-out only. Nothing to deploy. **Next:** Mike and the plan's author
reconcile the re-review, and record the waiver if Mike confirms it.
