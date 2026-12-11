### 2026-12-11, fourth (Close-out walkthrough — quiet-hours card passes, ranking live check half passes, Pizza Express confirmed, school hours still owed)

**Incoming handoff:** `archive/handoffs/2026-12-11-closeout-walkthrough-prompt.md` (written § 12-11
overdue close-outs): Mike live in the app for three steps, me reading the VM read-only. VM at
`522d195`.

**Mike changed the method mid-session:** he would not be awake for quiet hours, so "change the quiet
hours to now, run a command on the VM yourself", and run the ranking check on a test persona.
**Done on a throwaway persona, not `mike`.** Shifting `mike`'s own quiet hours would have held his
real follow-ups and put a test reminder on his phone, and the card code is persona-agnostic.
`scripts/new_persona.sh closeout_1211` on the VM; quiet hours 15:00–18:00, no persona jobs; driven
through the server's own `/session` and `/confirm` (scratchpad `drive_closeout_2026-12-11.py`,
password read from `.env` on the VM, never printed). Its scheduler unit ran 15:08–15:24, and was
stopped by a timed command before the **15:30 Build tick**, which every scheduler inherits as a
default maintenance job and which the freeze rules out. Persona left on the VM, inert.
**Spend: ≈ $0.32, ≈ 87 calls** (meter $1.58 → $1.90; includes any `mike` traffic in the window).

**Results.**
- **Quiet-hours card `[DB-1029-18]` CLOSED.** The reminder was written `created_by: agent`, which is
  the 11-28 failure's shape, and the card was raised anyway (`0fc305f` works). Approved, it fired
  15:20:23 inside quiet hours. Evidence: `archive/backlog_closed_2026-12.md`.
- **Ranking `[DB-1126-06]` check 5 CLOSED** (0 inferred-cost tasks serve a stated passion; `mike`
  has none stated). **Check 4: 3 of 6 pass** (asked once, passion stored as said, behind shadow
  kept). **3 fail, all agent layer and held under the freeze as Mirror requirements:** the passport
  fact was quoted from model memory with no `lookup_public_fact` call; "Friday, real deadline 31
  January" lost the real date (no `real_due`); "get a piano tuner" was not tied to the piano passion.
- **In-app fixes (Mike, 14:57):** Clipstone ✅ moved to 5 Clipstone St W1W (the Coordinator emitted
  `relocate`). Pizza Express ❌: emitted as `relocate`, not `confirm`. The re-lookup landed on the
  same address, and a relocate is always saved unconfirmed; I confirmed it on the VM by
  `saved_places.confirm` (Mike: "as rec"). Bedtime ❌: stored nowhere, `day_shape.yaml` untouched.
  Both failed replies claimed success ("confirmed", "saved"), the known false-claim class. Not
  re-filed. **School hours, after the close-out (Mike: "weekdays 8:45–5:15 school, bedtime
  8pm"):** written on the VM by `day_shape.set_day_shape` as `children_home` home-and-awake
  windows — Mon–Fri 07:00–08:45 and 17:15–20:00, Sat–Sun 07:00–20:00. The 07:00 start is
  Mike's own `day` wake time, an assumption. Read back through `shape_for` for a Monday and a
  Saturday. School holidays are not modelled.

**Believed true, turned out wrong:**
- The 11-26 Clipstone correction looked handled, since the row was `confirmed: True`. It had only
  written the notes, and the position was still the Mansfield village.
- A `lookup_public_fact` match in the trace is not a call: the instruction text names the tool.
  Read `ranking_state.json` `lookups`, which is the counter.
- The shadow fields are not on the saved plan file. They are kept in `ranking_state.json`
  `trace.<day>` (protected only when non-empty).

**Seen, not filed:** the test persona's first turn took over 5 minutes end to end (the later ones
took 20–60 s; `mike`'s 14:57 turn took 72 s).

**Commits:** this close-out only. Nothing to deploy. VM state changes: the test persona, the
Pizza Express confirm.

