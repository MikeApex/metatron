### 2026-12-15 (Mark 3 replay, round 2 — a lighter model doubles the errors, so 3.8 Flash is the sweet spot; the plan updated to what the replay and the billing read found; Mike's walkthrough prompt)

**Incoming state:** the same session as § 12-14 thirteenth (`1f6ccc8`). The replay passed D52,
3.8 Flash was recommended, and the caps were raised to $150/$225. Mike asked: "If Flash 3.8 is
working as well as Hydrogen, should we perhaps test an even lighter model to find the sweet
spot?" He re-authorised the spend, asked for the plan's statements to be updated, and asked for
a closing prompt that walks him through every action left to him.

**Candidates considered.** Gemini 4's other tiers cost more than Hydrogen (Neon and Carbon at
2–4×), and Argon is closed to new users. **The only lighter Gemini tier on Vertex is 3.5
Flash-Lite,** the fleet's bulk tier: 5× cheaper input and 3× cheaper output.
- **Not run:**
  - 3.8 Flash at MINIMAL thinking, since it already thinks 0 tokens at LOW;
  - local `qwen3:14b`: no cost per call, but it was barred by the handoff and is likely tens of
    seconds to first words on the Mac. It is put to Mike as an optional probe;
  - Model Garden partner models, which sit outside § 0's clearances.

**Round 2** used the same 150 messages, with Flash-Lite judged blind beside 3.8 Flash and Mark 1
by ten more Opus workers.
- **Flash-Lite against Flash:** 37.3 against 18.7 wrong or consequential per 100. The paired
  difference is +18.7 (95% range +9.3 to +28.0). Consequential: 26.7 against 9.3. Needing a
  correction: 28% against 12%.
- **It still beats Mark 1** (0.53×), but saves only about $0.012 a reply, about $6 a month at
  Mike's volume.
- **Verdict: 3.8 Flash is the sweet spot.** The cheaper lever is the prompt: 63% of it is the
  standing block, which phase 2's relevance-loaded `assemble` cuts.
- **The judge is repeatable:** judged again blind, Flash went 24.0 → 18.7 and Mark 1
  66.7 → 70.7, with 91% and 84% agreement on whether a reply had any issue.
- **Vertex, both rounds:** $7.01 counted against the $15 stop; about $4.40 billed.
- **A slip:** 17 Flash-Lite calls ran twice when a resume overlapped the run's tail (about
  $0.06). The analysis takes one reply per message.

**Plan updated** (`archive/plans/mark3_plan_2026-12-14.md`), in targeted edits:
- § 1's pre-0 row now reads "run; passes; W1 and the VM probe wait";
- § 3 gained a RUN 12-14 block with the results and what is still open (time to first words,
  the capped capture wait, W1);
- § 5 step 3's Hydrogen and latency rows now use measured figures;
- § 11 item 4 and § 17 Ancillary (4) now give the raised caps, that both budgets count credits,
  about $25 of infrastructure, and that an ordinary 2027 Mark 1 month does not fit $100;
- § 17's pre-0 cost row records the actual cost;
- § 17's run row records the light call at $0.0153 a reply;
- § 19 calls 2 and 4, and the open billing item, are settled;
- W1 now names the blind-40 pack and the VM probe.

**Mike's walkthrough:** `archive/handoffs/2026-12-15-mark3-mike-actions-walkthrough-prompt.md`
(Opus 5.5). It covers eight steps: the blind 40 and the judge's calibration; the VM probe; the
optional local probe; W1a's consent wording and its two rulings; the reset list; the four test
failures; the billing dates; and what waits (W4, the lessons).

**Not deployed.** `DEV_BACKLOG.md` untouched. **Cost of this round:** about $20–25 of Claude
Code (ten Opus judges and the analysis) plus $0.61 counted of Vertex.

