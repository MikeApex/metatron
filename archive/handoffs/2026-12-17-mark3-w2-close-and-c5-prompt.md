Model: Opus 5.5, medium effort — a short steered session: counts only, three plan edits, and one hours decision put to Mike with its analysis.

# Close the save-point window (W2, walkthrough) and rule the schema sitting's form (C5, hours decision)

**What this is.** The save-point window ran 12-16 23:58 – 12-17 00:17 UTC. Two of its live
journal checks are still owed, plus the second user's first message. Once they pass, step 0
(stage) closes. Then the schema sitting (W4, walkthrough) has an hours decision pending, C5, which
the rule says is put to Mike before that sitting's prompt is written (D65).

**Mike's time: about 10 minutes**, mostly two inputs on his phone and one ruling.

**Speaking rule:** plain name first, then the code with its kind — "the schema sitting (W4,
walkthrough)".

## Read first
1. `SESSION.md`.
2. `docs/save_point_pre_mirror_2026-12-16.md` § 6 (what is owed).
3. `archive/plans/mark3_plan_2026-12-14.md`: the key; § 4's W2 table; § 6 row 1.1; § 15 row W4.
4. `archive/plans/mark3_mike_time_review_verify_2026-12-16_fable-5-2.md` § 1 (row C5) and § 2.4.
5. `archive/plans/mark3_schema_sitting_proposal_2026-12-14.md` — its ten decisions, headings only.

## Hard limits
- **The WhatsApp clean room binds.** Never read journal entries, WhatsApp files, server logs or
  traces for content. Every journal check is
  `.venv/bin/python -m tools.input_journal --counts --persona <p> --since 2026-12-16T23:58` over
  SSH, counts only.
- **Do not deploy, and do not ask Mike to.** `main` now carries Phase 1 code (merged 12-17, D68),
  and the plan puts the VM Python upgrade (W24, walkthrough; hours decision C16 pending) before any
  Phase 1 deploy. The VM stays on `0572f01`.
- The second user's persona id is looked up (`scripts/accounts.py list` on the VM), never written
  into a repo file.
- Commits: `git diff` each file before staging; `git diff --cached --stat` alone; no Co-Authored-By.

SSH form: `gcloud compute ssh metatron-vm --zone=us-central1-a --project=metatron-ai-499810 --tunnel-through-iap --command "cd ~/multi-model-mcp && …"`

---

## Part 1 — the last journal checks

**1. A WhatsApp message.**
- **Decision:** whether the save point holds for WhatsApp, the one channel not yet proven live.
- **Flips if:** `whatsapp/fact` and `whatsapp/held_back` both count 0 after Mike's message.
- **In hand:** 46 offline tests pass; WhatsApp is on for `mike` (4 chats) since 12-15.
- **Only you:** one message in a shared chat. Then count. If 0, the nightly job may not have run
  (it does not start on its own — a known phone fault, plan § 5 step 3): ask Mike to open the
  Metatron app's WhatsApp screen once, then count again.

**2. A location change.**
- **Decision:** whether location changes reach the journal.
- **Flips if:** `location/zone_change` counts 0.
- **In hand:** journal tests pass; only changes are journaled, never each ping.
- **Only you:** tap share-location from somewhere other than your last recorded zone. Then count.

**3. The second user's first message.**
- **Decision:** close step 0 now, or wait for her.
- **Flips if:** Mike wants her chat path proven before the reset begins.
- **In hand:** at 12-17 09:00 her journal already held `mail/arrived` 3, `calendar/changed` 1 and
  three consent registrations, so her journal writes; the chat path is proven on Mike's account
  and shared code. Count her `chat/message` first; she may have used it since.
- **Only you:** a yes or no. **Recommendation:** close step 0 now and carry her chat count to the
  next weekly sitting as a one-line check. Waiting costs nothing but blocks nothing either; her
  other channels already prove her journal writes.

Also check, by count: `skipped_lines: 0` for both users, and
`sudo journalctl -u metatron-server --since '2026-12-16 23:58' | grep -c 'input_journal] WRITE FAILED'` is 0.

**Then close:** update `docs/save_point_pre_mirror_2026-12-16.md` § 6 with the results; in the plan,
mark step 0 and W2 done (§ 1 row 0, § 4's window heading, § 15 row W2), with anything carried.

## Part 2 — the schema sitting's form (C5, hours decision)

Put it to Mike in one message, then record his ruling in § 15 row W4 and remove its "pending"
marker. Content to give him:
- **The plan as written:** a 2-hour live sitting deciding the proposal's ten decisions.
- **Fable's verdict (verify § 2.4): stands with a fix, 1.0–1.25 h.** The proposal already gives
  options, trade-off and a recommendation for each of the ten, so it is the digest. Mike answers
  in writing by number ("as rec" where he agrees); a live discussion only on the five flagged
  decisions — 1 (the shared concept table: what crosses between users), 3 (the user's own cuts),
  6 (the ID scheme), 8 (the store split) and 9 (splitting the shared chat history). Remaining
  risk: a written "as rec" on something he would have questioned live.
- **What changed since 12-16:**
  1. The playbook review (12-17, finding C6) found that a goal needs an **obligation mark** — an
     external duty, not a felt "should" — and the goal record has no field for it. Added to plan
     row 1.1; the proposal gains it as an eleventh item before the sitting.
  2. **Decision 8 (the store split) now has a verified inventory:** 1.2's owner accessors
     (`archive/plans/mark3_1.2_owner_accessors_2026-12-17.md`) list every store and its owner.
- **Recommendation:** Fable's form — it saves 45–60 minutes, and the flagged five are the ones
  costly to undo after the move window.
- **If ruled:** say the next step is the schema sitting's own prompt, written in a later session
  (not executed here); add the obligation item to the proposal now.

## Close
Update `SESSION.md` (step 0 closed or what is carried; C5 ruled; next: the reset — the W3 prompt
`archive/handoffs/2026-12-17-mark3-w3-reset-and-redlines-prompt.md`). Run `/archive`.

## Cost
- **Build:** about $3–6 of Claude Code.
- **Run:** none new. **Ancillary:** none. **Unseen:** none.
