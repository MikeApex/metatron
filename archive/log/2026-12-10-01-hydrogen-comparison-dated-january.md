### 2026-12-10 (Hydrogen vs 3.8 Flash dated for New Year's Day; the before-Alpha safety re-run moves to January with it)

**Incoming handoff:** unchanged from § 12-04. The 12-03 brief read, the Coordinator `MAX_TOKENS` count, and the before-Alpha safety re-run (clinical deep + MW crisis on routed models, plus Hydrogen) were all still owed. This short session touched none of them and made no code, config or VM change.

**What changed:**
1. **New backlog chore: `[DB-1210-01]`, `due: 2027-01-01` (Mike asked for it).** It tests Gemini 4 Hydrogen against 3.8 Flash once their prices match: 3.8's 50% promotion ends 01-01, and Hydrogen's list price ($1.50/$7.50, no introductory rate) equals 3.8's post-promotion price. The item carries the conditions the comparison depends on:
   - The promotion's end is confirmed only once the billing export shows no promotion credit; the end date itself has never been confirmed (`[DB-0901-02]`).
   - The same list price does not give the same bill: Hydrogen used ~1.7× the thinking tokens and has no explicit caching ($62–77/mo vs $67, or $118 if implicit caching misses; § 12-04).
   - Adopting Hydrogen is a code change, not a routing edit.
2. **The before-Alpha safety re-run moves from December to January (Mike: "we won't get to that until January anyway").** It now runs as one session with the Hydrogen comparison, so Hydrogen's testing is still paid for once. Recorded as a dated note on ROADMAP § 0's owed line; the 12-04 text is left as written. `[DB-0901-01]`'s pointer was updated to match.

**Rejected:** keeping a separate Hydrogen pass in December, because the run it would have joined isn't happening in December.

**Not done:** a macOS Reminders entry for 01-01. AppleScript was refused (`-1743`, no Automation permission for Reminders). Mike either adds it by hand or grants the permission. The backlog `due:` date flags the item at session start either way.

**Commits:** this close-out only. Nothing to deploy.

