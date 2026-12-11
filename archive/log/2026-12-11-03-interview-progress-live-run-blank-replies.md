### 2026-12-11, third (Live run of the interview progress line — the cue is right; the interviewer sent blank replies)

**Incoming handoff:** § 12-11 second — progress line committed (`522d195`); Mike deployed it during this session (VM at `522d195`).

**The ask (Mike):** run the five-turn check myself as a test persona.

**How it ran:** on the Mac, not the VM — there is no Mac→VM write path, and creating an account on the live server for a smoke test was a bigger step than needed. A throwaway persona `zz_progress_live` in a temp dir (account, consent record, empty goals), `DEPLOYMENT_MODE=cloud` for that process only (the Mac's `routing.yaml` sends the interviewer to the local model), real spend gate. Seven turns: the opening plus six scripted answers covering the day, the household and goals. Script: scratchpad `live_progress_test.py`. **Model confirmed in every trace: `models/gemini-3.8-flash`. Spend from the meter: $0.25 billed estimate, 19 calls** (interviewer plus capture extractor).

**Results:**
1. **The progress cue is right.** "Mark progress this turn" appeared on reply 5 only; every figure matched the record at that moment, which was 0% throughout, because nothing was saved until turn 6.
2. **Replies 3–5 were blank.** Each was one round of 28–77 s with 120–379 output tokens and ~3.6–3.9k thinking tokens, yet the trace holds no text, no tool call and an empty finish reason. The answer was lost reading the stream back, not refused. Not caused by the cue: replies 3 and 4 were blank before it ever appeared. The phrasing of the progress line is therefore **still unseen**.
3. **Reply 6 ran 372 s and ~117k input tokens over several rounds**, made every save the blank turns had missed, and returned the `write_contact` PENDING_CONFIRMATION JSON as the reply text.
4. Run stopped before turn 7 (it was hanging on the network and added nothing).

**Believed, then corrected mid-run:** "the progress line stays at 0% although saves happened" looked like a fault in the tracker. It was not — every save timestamp fell inside turn 6. The line was right; the interviewer had saved nothing.

**Filed (Mike asked):** the blank / JSON replies, to the Inbox, with the VM-or-Mac-only question first and the in-app five-turn check as the close test. Not investigated further: Mac-only is plausible (slow connection all run; the Mac rarely runs cloud models), and the VM check answers that for free.

**Rejected:** creating a trial account on the VM via SSH and a socket client (the 10-28 smoke-test pattern) — touches live server state for a question Mike's in-app check answers.

