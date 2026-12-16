### 2026-12-16 (WhatsApp Phase 2 walkthrough closed, clean-room: the link is ON for `mike` and 4 chats reach Metatron live and from the backup; the nightly job never starts on its own and "should have come up" is not usable; five phone-side points carried into one fix session; back-burnered) — **no code changed, nothing deployed; Mike edited his own `intake.yaml` on the VM**

**Incoming:** the same chat as 11-24/25 (log § 11-25 second), resumed 12-15 after Mark 3 work. Outgoing primer line: steps 1–4a passed; next were 4b and M4. Clean-room rules held: counts, codes and chat numbers only. Mike's chat labels, the test message and its sender never entered the chat.

**What passed:**
1. **4b, the nightly dry run:** the panel showed one on 12-02 at 05:39, the last night of the 7-night window, and after the 11-25 phone restart. A fresh dry run on 12-15 at 11:23 would send 1,492 messages and 766 markers. The chat lines summed to the totals; the nightly copies read 117 of 132 with text; no warning.
2. **Translation model on the VM:** 82 MB, Apache-2.0, 0.11 s a call, +107 MB while loaded, 265 MB after the idle unload.
3. **M4:** Mike appended `channels: whatsapp: true` to his `intake.yaml`. The merge kept `email: true`, and the check printed `True True`. The screen read "WhatsApp link is on", the share list was "Sent to Metatron", and notification access was granted after Android's restricted-setting unlock (needed for a sideloaded app since Android 13).
4. **First real run** (forced by opening the app after the 26-h rule, 12-16 15:21–15:57): 1,481 messages and 758 markers posted, 0 rejected, 0 dropped as not shared, no error. The VM indexed 1,458; the 23 others were held back or duplicates.
5. **Live feed:** after that run, a message in chat 1 reached the VM within a minute (1,458 → 1,459).

**What failed, and why:**
1. **The live feed was blind on switch-on day.** A one-to-one notification can carry a hidden id, and only a real nightly run stores the link map that resolves it (`ShareStore.canonicalShared`). Before the first real night, every such message is "not shared" and is left for the backup. Neither the plan nor the diff review saw this. It applies to every newly ticked chat until the night after.
2. **The nightly job never started** on the night of 12-15/16. The server log shows no device call between 21:19 and 07:51, and none after the phone woke either. Doze alone would have released the job on waking, so the job may not have been pending at all. Not diagnosed: `adb dumpsys` needs a USB cable.
3. **A run started from the app holds no wake lock** (`NightlyJob.start` is a plain thread). It can stall when the screen goes off; this one finished.
4. **"Should have come up":** WhatsApp has no Share for a text message (none under ⋮ either). The detour (copy → paste in a note → share) found Metatron's share target, which closed with no confirmation and posted nothing (no `/missed` call in the log; `--missed-report` 0). Its code shows a confirmation on every path except an incoming share that doesn't read as plain text. Not diagnosed (`adb logcat`). The likely redesign is a paste box on the WhatsApp screen.
5. The screen does not show the live feed's drop counters; that is what made point 1 an inference rather than a reading.

**Believed earlier, wrong:**
1. That the VM takes 0.1 s a message. That is translation alone; with screening, facts and classification it is about 1 s. This matters only for the 90-day backfill (36 min); a normal day is about 16 messages and 9 markers, under a minute.
2. That "long-press → Share → Metatron" exists for text in WhatsApp (plan § 3.11).
3. That the live feed works from switch-on (plan § 3.10).

**Confirmed to Mike:**
- Only ticked chats reach Metatron. Approval is per chat, so a group brings every member's messages; his own replies arrive as markers only.
- **Iva is not yet able to link.** There is no in-app `whatsapp` consent text (`config/consent/` has three scopes), her APK may predate Phase 2, and her `intake.yaml` needs the line.

**Decided (Mike, 12-16):**
- The five points are carried as one line in the Mark 3 plan's § 5 step 3 table, as one phone-side fix session (Opus, USB cable) due by phase 2.12, and are not filed separately.
- **WhatsApp is back-burnered.** Workaround: open Metatron once a day.
- The Mark 3 plan's step 0 check 8 is corrected: WhatsApp is on for `mike`.

