### 2026-12-15, third (Iva's onboarding closed out three weeks late — she has been live since 11-24 and every step checked out on the VM; the goal walkthrough misses run as a records-only fix before Mark 3, the rest left to the Goals unit)

**Incoming state:** `SESSION.md` 12-15 listed the goal walkthrough misses as owed close-out 2, and
the 12-10 log still listed Iva's onboarding walkthrough as owed. Mike asked whether either needed
finishing before Mark 3, then asked for both chats to be closed out from here: the onboarding
chat (`4d871061`, 11-24 to 12-08, **never archived**) and the misses fix build (`94b1ab17`,
archived 11-25 as fragment `11-25-05`). Opus 5.5.

**1. Iva's onboarding ran live on 11-24 (chat `4d871061`) and was never logged.** What it did:
- APK: the plain `debug` build, `7e512fa2`, not `waprobe`. The VM was left 20 commits behind the
  Mac because none of the missing commits was needed for onboarding.
- Tailscale share, always-on VPN, permissions, battery. The phone has no Data Saver, so that
  step was skipped.
- Approved 11-24 11:10. A dedicated Metatron Gmail was connected. **2-Step Verification had to
  be turned on for the app password** (Google offers app passwords only with it), and Gmail no
  longer has an IMAP switch.
- Her calendar shares at first showed only the account's own calendar, until the shares were
  accepted. Four calendars are read.
- **Her work calendar was skipped:** Outlook, and her company forbids sharing. The interview's
  working hours stand in.
- Intake and the CRM sweep are on (her real address recorded as `own_addresses`). The missing
  `crm_sweep.yaml` ignore line was added to `.gitignore` on the Mac and **left uncommitted for
  three weeks**. It is committed with this entry and reaches the VM at the next deploy.
- Her interview took 27 answers over two weeks and completed 12-07 18:07.

**2. Verified today on the VM, read-only:**
- consents: `base_configuration`, `correspondence_read` and `tone_profile`, all 11-24, v1;
- interview `complete`; `location.timezone: Europe/London`; all config at mode 600;
- `metatron-scheduler@iva` active, no restarts;
- push log since 12-07: 31 sent, 1 fetch failure (12-13 20:12). That is the textless-notification
  fault `[DB-1126-01]`, already carried in Mark 3 plan § 5 step 3;
- **the week-long memory watch closes as a pass, recorded three weeks late:** 2.1 GB available
  of 3.9 GB with both users and both schedulers, no OOM kill since 11-24, uptime 116 days.

**Mike's ruling:** her quiet hours stay on the default 22:00–07:00. She asked for nothing from
midnight to 07:00, which the default covers.

**3. Open from the onboarding chat's 12-08 report, raised again today:**
- Her hourly inbox sorting flagged none of 181 emails (178 matched no rule): the same limit as
  Mike's, "a sender is not a category" `[DB-0905-01]`. That chat recommended asking her whether
  the digest helps, and switching the hourly sort off if it does not.
- Her calendars: one she reads has no role, and the nursery term calendar she described is not
  shared to the Metatron account.

**Believed wrong, corrected:** the first answer this session said she had no open to-dos. The two
open items above were found only on reading the chat's last report.

**3a. The data-objects phase 3 (Places) chat (`a0f1bde3`) is mothballed for Mark 3 (Mike).** It was
archived 11-26 (`a98fa10`). Two exchanges came after that commit:
- whether to split phase 4 into a server half now and an Android half after WhatsApp's M4. No
  ruling was made, and it is now overtaken: phase 4 is HELD and goes to the post-build chat
  (plan § 5 step 3, D25);
- "Do I need a deploy?" No: the VM had all of phase 3's code.

`archive/handoffs/2026-11-26-data-objects-phase-4-background-location-build-prompt.md` stays as
that chat's starting point. The split is an option for it to weigh, not a decision. The full
transcript is already exported.

**4. The goal walkthrough misses.** Plan § 5 step 3 already carried only the 01-15 Stage 2 check
and moved the code fixes to the Goals unit (2.9). A read of `goals.yaml` showed that **the
records themselves were still wrong, and they migrate into Mark 3's database as they are**:
- exercise `w4` and strength `w5` were `active` with no start date;
- `w5` still had its old name, and there was no stretching goal;
- Bulgarian `q4` and `d1` were `parked` with `revisit_on: 2027-01-15`, not active with
  `starts_on`. That breaks Stage 2's premise.

Recommended and taken: Test 1's messages only, sent by Mike in the app; Bulgarian left parked;
Stage 2 dropped. Message 3 (re-homing a misfiled stretching task) was moot, because the task was
dismissed 12-01. One of the two fitness wisdom keys was already gone.

- **Message 1 (hold) — PASS.** `w4` and `w5` are `active` with `starts_on: 2027-01-15` and
  a `hold_note` saying stretching only until the trainer is back. No goal code appeared in the reply. Synth
  asked unprompted about deferring the held goal's trainer task; Mike said yes, to 01-15.
- **Message 2 (rename, daily stretching) — PASS, with one miss.** `w5` is now "Strength
  training", still starting 01-15. A daily goal `d3` "Stretching" (15 minutes twice a day) was
  created as `proposed`, and Synth asked the goal check's question (what the 30 minutes displaces,
  and how it ranks). **Miss: the reply printed "goal w5".** No fix in Mark 1, because the agent
  layer is frozen; it is carried to the Goals unit (2.9) as a pass condition.
- **The stretching goal check — PASS.** Mike answered what the time displaces and how it ranks,
  and `d3` went `active`, as two 15-minute blocks folded into existing routines.
- **Message 3 (fitness note) — PASS.** `training_availability_constraints` is gone; the other key
  was already gone.

**Iva's two open questions go to her own assistant (Mike).** A one-off, `iva_setup_questions_1215`,
was written to `data/personas/iva/schedules.yaml` on the VM through `tools/schedule.write_schedule`
under `persona_scope("iva")`. It fires at 20:45 on 12-15 (after her children's evening window,
before her 22:00 quiet hours) as a push. It asks; it changes nothing. Her answers are read on the
VM. Switching her hourly sort off is Mike's call.

**The VM Python upgrade (Mike: as recommended)** had no home once the goal chat closed. It is now
carried in plan § 5 step 3: after step 0's save point, before phase 1's first deploy. Rejected: a
Mac-side 3.11 compile check, which catches syntax but not behaviour.

**Plan § 5 step 3 amended:** the goal row is closed (Stage 2 dropped, the code-in-reply miss
carried to 2.9), and a Python upgrade row is added. `SESSION.md`'s owed list has the goal item
replaced by the Python upgrade and tonight's question for Iva.

**All three chats can close:** the Iva onboarding chat, the goal misses chat and the Places chat.
Their transcripts are exported. **Commit:** this entry, the plan, `SESSION.md`, the machine
backlog sync, and the onboarding chat's `.gitignore` line. **Nothing deployed.** The
`.gitignore` line reaches the VM at the next deploy; until then her one untracked file holds only
`enabled: true`. **Live writes this session:** Mike's goal records, through the app, and one
scheduled job in `data/personas/iva/`.

