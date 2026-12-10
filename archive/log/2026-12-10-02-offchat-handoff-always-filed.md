### 2026-12-10 (A reply that sends Mike outside the chat now always leaves a backlog item, enforced in code)

**Incoming handoff:** unchanged from § 12-10 first. Still owed: the before-Alpha safety re-run with the Hydrogen comparison on 01-01 (`[DB-1210-01]`), and Iva's onboarding walkthrough.

**The question (Mike):** when Metatron tells a user that something needs a conversation outside their chat, is that always logged in the backlog?

**What was found:**
1. **The wording and the filing rule live only in `mike`'s persona file on the VM** (`config/personas/mike/self_development.md`, loaded as "Working on Metatron" for personas that have one). It says: reply "that's noted — it needs a change on my side, outside our conversation", and always add a `dev_request` to the `[CONTEXT]` block. The shared `synthesizer.md` never mentions `dev_request`, and its line 395 tells the Synthesizer never to say a capability is missing. So the guarantee covered `mike` only, and only as an instruction to the model.
2. **Measured on the VM (read-only, 45 days, 10-26 → 12-10):** 16 replies said "outside our conversation". 15 filed a request within ~10 s of the reply. The miss was **10-26 12:34**: the request for daily steps/sleep/diet logging filed nothing on that turn. It was filed 70 min later by a different turn, reached the backlog that night (`de60881`), and was triaged out in `4637dfb`. Every logged request was traced into the backlog: open in the Inbox, rewritten into a curated item, or closed with evidence (e.g. a blocked day still nudged → `[DB-1201-01]`).
3. Conclusion given to Mike: yes in practice, but not guaranteed. The one miss was caught by luck.

**What changed (Mike: "code enforce it"), `6b29a36`:**
- `tools/reply_checks.py`:
  - `find_offchat_handoff()` matches "outside (of) our/this/the conversation/chat", the shared core of every live variant.
  - `ensure_handoff_filed()` writes an `INSTRUCTION_CHANGE_REQUEST` (`source_agent: handoff_guard`) carrying the user's words and the reply sentence, but only when the turn filed nothing.
- `core/orchestrator.py`:
  - `persist_context_block()` and `_persist_dev_request()` now return whether a request was recorded.
  - `_trace_filed_change_request()` also counts a `write_quality_event` of a request type, or a `request_build` ticket, found anywhere in the turn's trace. Failed calls are not counted.
  - `_check_offchat_handoff()` runs on **both** pipeline twins right after the context block is persisted.
- Coverage: the check runs for every user, not only `mike`. Scheduled turns are skipped, because there are no user words to file and the logger refuses a change request without them.
- Tests: `tests/test_reply_checks.py` H1–H6, including both twins by behaviour; 12/12 pass. 39 neighbouring pipeline suites pass, and `qa_sweep` is 12/12.

**Decisions / rejected:**
- `SELF_APPLIED` does not count as filed. A reply saying the change happens elsewhere has, by its own account, not applied it.
- Pattern kept in code, not config. It is an exact-matchable promise (D3). The cost is that if the persona file's sentence is reworded away from "outside our/this/the conversation/chat", the check goes quiet. This is noted at the pattern.
- Accepted: a possible duplicate when the user's "app development backlog" list entry also files a `FEATURE_REQUEST`, since that write happens after the reply. A duplicate in the Inbox is cheaper than a miss.

**Not deployed.** `./deploy.sh` is Denied-tier and is Mike's to run. Live until then: the model-only behaviour measured above.

