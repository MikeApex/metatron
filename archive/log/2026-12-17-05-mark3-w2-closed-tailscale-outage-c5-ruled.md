### 2026-12-17, fifth (the save-point window closed; a 3-hour outage found and fixed on the way; the schema sitting's form ruled)

**Incoming:** § 12-17 third — the save-point window (W2) owed WhatsApp, location and the second
user's first message (mail passed); the schema sitting (W4) carried a pending hours decision, C5.
Handoff: `archive/handoffs/2026-12-17-mark3-w2-close-and-c5-prompt.md`.

**Step 0 closed (Mike, as rec), 13:30 UTC.** Counts only, over SSH, since T0 = 12-16 23:58:
- **WhatsApp passed** — `whatsapp/fact` 1 at 13:24, after Mike opened the app (the phone's batch
  does not send on its own, the known fault in plan § 5 step 3).
- **Mail passed** — `mail/arrived` 10 (Mike), 7 (second user).
- **Carried, one-line checks at the next weekly sitting:** a location zone change (a ping
  arrived but in the current zone, so correctly no entry — one message from outside the zone
  closes it), and the second user's first `chat/message` (her journal writes on three other
  channels; the chat path is shared code proven on Mike's).
- `skipped_lines` 0 both users; `WRITE FAILED` 0.

**Outage found: the VM's Tailscale node key expired at 10:14 UTC**; no client reached the server
until 13:15 (last request 09:22). The first WhatsApp counts of 0 looked like the known phone
fault; the server log showed no request of any kind since 09:22, and `tailscale status` read
"Logged out". Scheduler jobs ran on throughout. Mike re-approved the node and **disabled its key
expiry**; it returned as `metatron-vm`, same address, and the second user's shared-in phone is
still listed (offline at the time). The SessionStart sync's "VM running but unreachable" warning
was this — it was not followed up at session start. Recorded as a step in
`docs/INFRASTRUCTURE.md` § VM setup step 5.
- **Mike asked whether to disable expiry on his phone and Mac. Recommended no:** both leave the
  house and can be lost; an expiry there is noticed at once and fixed in 30 s by re-login. The
  VM differed because nobody logs into it by hand, so its expiry was silent. Mike's call; not
  recorded as done.
- **How the second user connects** (Mike asked): a Tailscale share of `metatron-vm` into her own
  tailnet (multi-user plan § 6.4), so her phone is not in Mike's machine list; her key expiry is
  on her account.

**C5 ruled (Mike, 12-17): a hybrid of Fable's form.** Live discussion on the five decisions
costly to undo after the move window (1, 3, 6, 8, 9); the reversible six (2, 4, 5, 7, 10, 11)
presented together in one quick pass, answered by number. 1.0–1.25 h (was 2 h); phase 1's hours
2.0–2.25. Recorded in plan § 15 row W4 and § 16, and at the top of the proposal.
- **Rejected:** the plan's 2-hour live sitting over all ten (Fable: the proposal is already the
  digest); pure written answers on the reversible six (Mike chose a presented quick pass).

**Corrected: the goal record already has the obligation mark.** The playbook review (C6) said
the record has no field for it and plan row 1.1 repeated that. `kind: goal | obligation` exists
(`tools/goals.py:371`) and is read by `tools/goal_network.py:552` and `tools/obligations.py:616`.
Decision 11 in the proposal is therefore how the mark carries over — recommendation a boolean
`obligation` column, since decision 1 uses "kind" for core record kinds. Plan row 1.1 corrected.

**Nothing deployed** (VM stays `0572f01`; main must not deploy before W24). **Next:** the reset
with W3 — `archive/handoffs/2026-12-17-mark3-w3-reset-and-redlines-prompt.md`. Cost: ≈$5 of
Claude Code; no run cost.

