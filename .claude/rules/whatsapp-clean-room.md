---
paths:
  - "tools/intake_whatsapp*.py"
  - "android/app/src/main/java/com/mike/metatron/whatsapp/**"
---

# WhatsApp intake — the clean room

Moved from `SESSION.md` at the reset (2026-12-17, placement row S-T3). Until then the primer was
its only home, and step 10 rewrote the primer.

**Why.** The WhatsApp backup reader was written clean-room (legal check L1, 10-30): the sessions
that build it never see third-party reference code for the backup format. One early session
(10-26) did read reference material, and everything it produced is fenced off. **A contaminated
clean room cannot be undone:** once a building session has read the reference, nothing it writes
afterwards can be shown to be independent.

1. **No transcripts.** `archive/transcripts/` holds that session verbatim. A session working on
   the WhatsApp intake never opens a transcript.
2. **WhatsApp log entries: only 10-30-02** (under the tag `mark1-records-2026-12-17`) **and
   fragments titled "clean-room"** in `docs/mark3/log/`. Never the 10-26-04 fragment.
3. **Never put "reference" followed by "reading" in a clean-room fragment's first heading.** The
   edit briefing (`scripts/hook_context_gate.py`, `_FENCED_FRAGMENTS` and `_FENCE_HEADING_RE`)
   skips any fragment whose first heading says that, failing closed, so a clean-room fragment
   titled that way would silently drop out of every briefing.
4. **Mike's chat contents stay out of the session:** counts, codes and chat numbers only. His
   chat labels, test messages and their senders never enter it (12-16).

The hook's fence filters only what the briefing shows. It does not stop a session reading a
transcript; these rules do.
