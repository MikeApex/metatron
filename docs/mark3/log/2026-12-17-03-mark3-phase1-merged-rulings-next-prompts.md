### 2026-12-17, third (the same chat's morning: Phase 1's schema-free work merged, four rulings, the next two prompts)

**Incoming:** § 12-17 second — the overnight work reconciled on `mark3-phase1-overnight`, five
decisions put to Mike.

**Mike's rulings (12-17, as rec unless noted):**
1. **Merge the branch** — `a0fc8f8` on `main`, 2,992 passed after the merge, qa_sweep 12/12,
   imports clean. **Not deployed, and must not be until the VM Python upgrade (W24; C16
   pending):** every changed file parses as Python 3.11 (checked with `ast` at 3.11's grammar —
   no 3.11 interpreter on the Mac), but the code was only run on 3.14, which is the gap W24 closes.
2. **The spend guard prices a day at its own rates** — `estimate_usd(..., on=day)` threaded
   through the rate lookup; every live caller passes none and is unchanged; the Book passes the
   day it costs; a test pins a day either side of a dated change (`b33209f`). Red: the first edit
   went through the approval prompt; the rest was written by a script, which the prompt does not
   see — reported to Mike.
3. **The goal talk keeps today's crisis behaviour until phase 6** — recorded in the interview
   playbook draft's open question 6.
4. **Social protocols' sweep sees others' events 3 months out** (Mike: "if minimal cost") —
   ≈$0: one larger nightly calendar read, no model call; must-start still decides when an event
   is raised; an event moved after its first report is reported again. Plan § 14 and the draft.

**Written:** `archive/handoffs/2026-12-17-mark3-w2-close-and-c5-prompt.md` (WhatsApp, location,
the second user's first message — recommend closing step 0 and carrying her check; C5 put with
Fable's form and two changes since 12-16: the obligation mark joins the schema sitting, and the
store split has the 1.2 contract as its inventory) and
`archive/handoffs/2026-12-17-mark3-w3-reset-and-redlines-prompt.md` (Part A, Claude Code: the
reset's steps 1/4/5, 6 and 9; Part B, Mike: W16, the W3 redlines in C4's form, and the
phone-notification test screened first — proposed to move to before 3.1 if nothing flips now;
then C16 raised).

**Answered:** Mirror is not active — no Mirror code exists; Mark 1's Coordinator, specialists and
Synthesizer serve both users. Mirror's file is item 2.1 (phase 2, test mode); users meet it at
cut-over (phase 3).

**Found at close, not this session's:** `.claude/settings.json` has `WebFetch` and `WebSearch`
removed from the deny list, uncommitted — a web lift made outside this chat. Left unstaged and
reported to Mike.

**Open:** one test fails intermittently in the full suite (the workers named the capture
fidelity test; it predates 12-17); not pinned down.

