# Consent texts, version 2 — drafts for Mike's sitting W1a (D48, D57), 2026-12-14

**What this is.** Drafts of the three consent texts in `config/consent/`, changed only where
decisions 48 and 57 require: a deletion removes the material from the working record and from
all use; copies may still hold it, named by kind; those copies are never used to answer the
user; and anything deleted after a safety copy was made stays deleted if that copy is ever
restored. Nothing else in v1 is reworded. These are drafts, **not** written under
`config/consent/`. At step 0 they become `<scope>_v2.md`, with `CURRENT_VERSIONS` bumped in
`core/consent.py` (plan § 4).

**RULED at W1a, 12-16 (Mike, all as recommended):**
1. **Wording approved, with one amendment:** "for a while" struck from every form of the
   paragraph. It was true only of the safety copies and the backups; the developer's work-session
   transcripts and the replay sets are kept with no expiry.
2. **Both users' acceptance is registered directly.** Mike accepts his own by this approval. The
   second user gave her yes to Mike verbally on 12-16, covering all three of her scopes. At the
   window, each is recorded with `scripts/accounts.py seed-consent`, evidence "verbal, to Mike,
   12-16". If the wording changes materially before then, she is asked again.
3. **The re-consent prompt (§ 5) and questions A and B move to phase 6** (onboarding, before
   friends-and-family alpha). With both users registered, nobody needs re-asking at step 0. Step 0
   still writes the texts as `<scope>_v2.md` and bumps `CURRENT_VERSIONS`. A text change before
   phase 6 is collected by hand, as this one was.

**Mike's decisions at W1a (as drafted):** approve or amend the wording (1–3 below); rule on the two prompt
questions in § 5. Then accept his own, and check that the second user has accepted hers before
W2 step 1.

**Wording rules applied** (the second user reads these): plain words; no project or model
jargon ("save point", "journal", "replay set" and "labelling" are not used); no new names. The
only name is "Mike", already in v1 as the developer and allowed by CLAUDE.md.

---

## The shared paragraph

The base text carries this in full; the two optional texts carry a short form. Both name the
same three kinds of copy.

> **When you delete something.** Deleting something removes it from what Metatron keeps about
> you, and it is no longer used for anything. Copies may still hold it: safety
> copies, dated, made before a big change to Metatron; the regular backups, which replace
> themselves over time; and working copies used to build and test Metatron, such as past
> messages replayed to try a new version, samples checked by hand, and the developer's own
> work sessions. Those copies are never used to answer you. If a safety copy is ever put back,
> anything you deleted after it was made stays deleted.

What each phrase covers (for Mike, not for the text):

| Phrase in the text | What it is (plan § 4, § 17; D57) |
|---|---|
| safety copies, dated, made before a big change | the step-0 tarball and APK in `backups/savepoint/`; the `_pre_db_<date>` files (1.4) |
| the regular backups | the daily VM pull (`backups/vm/`, last 7) and the Restic drives |
| past messages replayed to try a new version | `backups/mark3_replay/` (this replay), 2.13's re-run, the repair loop's replays |
| samples checked by hand | the capture labelling blind 50s (W7) and the blind 40 (W1) |
| the developer's own work sessions | Claude Code transcripts (`archive/transcripts/`, git-ignored) and their JSONL |
| "stays deleted" if a safety copy is put back | D57/D58: a restore applies every deletion recorded after the tag |

---

## 1. `base_configuration` — redline against v1

`~~struck~~` = removed from v1 · **bold in a `+` line** = added. Unchanged lines are shown
plain.

```diff
 # Before you sign up

 Metatron is an early, unfinished personal assistant. Please read this before you ask for an
 account.

 - **What you tell it is processed by Google.** …(unchanged)…
 - **Some replies read aloud go to Microsoft.** …(unchanged)…
 - **The developer can read everything.** Mike built and runs Metatron. He can read everything
   you tell it and everything it keeps about you.
+- **When you delete something.** Deleting something removes it from what Metatron keeps about
+  you, and it is no longer used for anything. Copies may still hold it: safety
+  copies, dated, made before a big change to Metatron; the regular backups, which replace
+  themselves over time; and working copies used to build and test Metatron, such as past
+  messages replayed to try a new version, samples checked by hand, and the developer's own
+  work sessions. Those copies are never used to answer you. If a safety copy is ever put back,
+  anything you deleted after it was made stays deleted.
 - **It is early and incomplete.** …(unchanged)…

 You can stop using it at any time; ask Mike and your account is switched off.
```

183 → 266 words. The added bullet is the whole change.

## 2. `tone_profile` — redline against v1

```diff
 # Learn how I write to people (optional)

 With this on, Metatron studies how you write to particular people — formal with some, brief
 with others — so that a message it drafts for you sounds like you. It learns this from emails
 you have sent.

-You can turn it off at any time. Turning it off also deletes what it has learned.
+You can turn it off at any time. Turning it off also deletes what it has learned, and it is no
+longer used for anything. Copies may still hold it — the dated safety copies, the
+regular backups and the working copies used to build and test Metatron — but they are never
+used to answer you, and if a safety copy is ever put back, what you deleted stays deleted.
```

63 → 104 words.

## 3. `correspondence_read` — redline against v1

```diff
 # Read my calendar and mail

 Connecting your Google account lets Metatron read your calendar and your email — …(unchanged)…

 What it reads is processed by Google's Vertex AI, on the same terms as everything else you tell
 Metatron. Mike, as its developer, can read it too.

 Your app password is stored **only on Metatron's server, never in a backup**, where Mike can
 reach it. Disconnecting deletes it.

+If you delete something Metatron took from your calendar or mail, it is removed from what
+Metatron keeps and no longer used. Copies may still hold it — the dated safety
+copies, the regular backups and the working copies used to build and test Metatron — but they
+are never used to answer you, and if a safety copy is ever put back, what you deleted stays
+deleted. Your app password is never in any of these copies.
+
 Later, Metatron may offer to fill in a contact's details from their public profile — it will
 ask you separately before it does.
```

140 → 196 words. The last added sentence keeps v1's password promise true under the new
paragraph. `scripts/metatron-backup.sh` omits `credentials.yaml` (plan survey fact 9). The
replay set was built from that pull, so it holds no password either.

**WhatsApp** has no consent text yet. When it is written, it carries the base paragraph's short
form (plan § 4).

---

## 4. Is every copy named? A check against the plan

| Copy | Named by kind | Note |
|---|---|---|
| Step-0 tarball + APK | safety copies, dated | retired offline four weeks after phase 5 |
| `_pre_db_<date>` files | safety copies, dated | renamed, never deleted (1.4) |
| Daily pulls, Restic | regular backups | rotate |
| Replay sets (this one, 2.13, repair) | working copies — past messages replayed | Mac only, git-ignored |
| Labelling samples, the blind 40 | working copies — samples checked by hand | Mac only, git-ignored |
| Claude Code transcripts and JSONL | working copies — the developer's own work sessions | git-ignored; `~/.claude/projects/` |
| **Test-mode copy of `record.db` (2.11)** | **not named** | refreshed per session and overwritten; it is live data, not a copy that outlives a deletion. Recommend no wording; it is deleted when test mode retires (plan § 17) |
| **The input journal** | **not a copy** | it is the working record, and a deletion tombstones it (§ 4). The paragraph's first sentence covers it |

---

## 5. What the re-consent prompt must do (not built — plan § 4: `core/consent.py`, `core/server.py`, `static/index.html`)

Today the version is checked only at sign-up and at a grant (`core/server.py:537`, `:1445`).
The prompt must:

1. **Find** each user whose record holds an older version of any scope they have granted. The
   check runs when the app opens and when a scope's feature is used, not only at sign-up.
2. **Show what changed, first.** One line above the full text — *"One thing is new: what
   happens to copies when you delete something."* — then the full v2 text.
3. **Ask for an explicit yes per scope.** Never treat it as a bulk accept, and never default it
   to yes.
4. **Record** the accept as a new consent entry in `data/personas/<p>/consents.json`: scope,
   version 2, time, and the text's hash. Mike's record also cites D48, the way his seeded
   records cite his rulings. The v1 entry is kept, never overwritten.
5. **Report state, not process.** No mention of "version", "D48", the rebuild or the database
   in user-facing copy.

**Two questions for Mike:**

- **A. What happens until the user answers?** Recommend: the **base** text holds chat until it
  is answered, because it is the condition of the account. The two **optional** scopes keep
  running on v1 terms for up to 7 days with a daily reminder, then pause, never delete, until
  answered. Alternative: pause everything at once. It is simpler, but it cuts off the second
  user's mail and calendar the moment the prompt ships.
- **B. What does "no" to an optional scope do?** Recommend: it is a withdrawal, handled
  exactly as turning the scope off today, which for `tone_profile` deletes what was learned
  (v1's promise). The prompt says so before the tap. Alternative: "not now", which keeps
  asking. That is kinder, but it leaves a scope running on terms the user has not accepted.

**Gate (plan § 4):** both users accept before W2 step 1. A session prepares W1a's steps; Mike
runs them.
