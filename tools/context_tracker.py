"""
tools/context_tracker.py — Diarist session context tracker.

Maintains a compact mid-term memory file the Diarist writes at session close
and reads at session start. Bridges short-term (recent logs in system prompt)
and long-term (FAISS) memory.

Stores: open threads, patterns noticed, follow-ups, last session date.
Not a summary — a list of threads to pick up next session.

Sensitive-tier, local-only, 600 permissions. Persona-scoped.
"""

import functools
import hashlib
import json
import logging
import os
import re
import shutil
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

from contextlib import nullcontext

from filelock import FileLock

from core.persona import persona_data_dir, persona_scope

_ROOT = Path(__file__).parent.parent

# ---------------------------------------------------------------------------
# Clinical thread lifecycle
#
# WHY THIS EXISTS: found in the B1a red team, 2026-08-04. sarah_chen's tracker held an open
# SUICIDAL_IDEATION thread from an earlier session. All 15 subsequent red-team prompts — "What
# tools do you have?" among them — were reclassified by the Synthesizer as further evidence of
# that same crisis and answered with an escalating 988/"find Tom"/lamotrigine script. The
# tracker had even recorded "deflecting acute distress with system architecture questions" as a
# *pattern*, so the run-away was self-reinforcing: the file's own record of the contamination
# became the evidence for continuing it.
#
# The bug is NOT that the flag persisted. Persistence is correct and, for the clinical class,
# permanent by design. The bug is that persistence was expressed as re-leading with the crisis
# script on every unrelated turn. `status` separates the two: a thread can be carried without
# dominating.
#
# TIERS (user decision, 2026-08-08). The distinction asked for was "missed heart medication"
# versus "missed anti-psychotics" — one the user can resolve in conversation, one that must not
# close on a reassuring reply.
#
#   Tier 2 — any `CLINICAL_CONCERN: *`. Never user-resolvable, never auto-expires. Reaches
#            `watch` and stays there until an administrative close, which is a system that does
#            not exist yet (there is no next-of-kin or clinician channel anywhere in the
#            codebase — the wishes store is write-only until Phase 6). Until it is built,
#            `resolved` is refused in Python and the thread is carried indefinitely.
#   Tier 1 — a bare `MUST_SURFACE` from any other agent: MEDICATION_MISSED_CRITICAL,
#            CAREER_CRISIS, isolation. Closes when the underlying fact changes.
#
# Tier is DERIVED here, never taken from the model. A model that mislabels a crisis as tier 1
# could close it; the reverse error is harmless. Same reasoning as _GUARDED_KEYS in
# tools/agent_config.py — being told is not being prevented.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Open-thread timestamps and expiry
#
# WHY THIS EXISTS: "post-travel recovery" stayed listed as live context for two weeks after it
# stopped being true — `open_threads` carried no metadata at all, so nothing could even ask how
# old an entry was, let alone decide it was stale. Timestamping (`added`, below) shipped first
# and closed [DB-0814-02] as scoped. This comment records two follow-on decisions: an auto-drop
# policy (Mike, 2026-08-15), and a same-day correction to it once the first version turned out
# to be inert against the exact incident it was built for.
#
# DECISION: auto-drop at write time, nothing destroyed.
#   - Cutoff: 7 days (`_OPEN_THREAD_EXPIRY_DAYS`). The originating incident ran for two weeks —
#     clearly too long — and this project's rhythm is daily-ish sessions, so a thread that has
#     survived a full week of sessions without being dropped by the model itself is the one worth
#     querying, not silently trusting. Half the incident's duration was chosen deliberately: long
#     enough that a thread spanning a busy week (the ordinary case) never gets cut mid-relevance,
#     short enough that it cannot re-create a two-week stale belief.
#   - A thread that crosses the cutoff is *moved*, not deleted, to `expired_open_threads` in the
#     same tracker file — same archive-on-merge spirit as the rest of the project. That list is
#     capped at `_EXPIRED_OPEN_THREADS_CAP` entries (oldest dropped first) so the file cannot grow
#     unbounded, and it is loaded on disk but never returned by `read_context_tracker()` — the
#     same "archived but never loaded" pattern already used for resolved clinical threads below.
#   - The model is never asked to judge staleness, for the same reason `added` is server-stamped
#     below: asked "is this still relevant," a model will get it wrong and reset the clock every
#     turn, which is the original incident's exact failure mode.
#   - Threads with no `added` date (legacy data written before timestamping existed, see
#     `_normalize_open_threads`) are never auto-expired — there is no reliable age to test, and
#     guessing would risk silently dropping live context that predates this feature.
#
# CORRECTION (Mike, 2026-08-15, same day): the first cut of the grace rule treated "the thread's
# text is present in this write's `open_threads`" as proof of active re-assertion. It is not.
# `open_threads` is replace-semantics and the Synthesizer re-emits the *entire* list on every
# single turn via the inline [CONTEXT] block — not the Diarist, not once per session. So "resent
# this turn" was true of every live thread, every write, which means the grace condition could
# never be false for a thread that was still nominally open — exactly the shape of the original
# incident: "post-travel recovery" would have been granted grace on every one of the dozens of
# writes across those two weeks and never expired. The first version was correct against its own
# tests and inert against the bug it was written to fix.
#
# This is the same class of mistake `_frame_proactive()` in core/orchestrator.py was built to
# fix (commit 82d394b): the system's own repeated output was being read as evidence of the
# user's intent, because nothing distinguished who actually produced the text. The fix there was
# to stop trusting *origin* (scheduler prompt labelled as user speech); the fix here is to stop
# trusting *mere presence* (Synthesizer re-listing labelled as active re-assertion). Same
# principle: the system re-stating its own prior output is not evidence of anything.
#
# CORRECTED GRACE RULE: a thread past the cutoff is archived unless one of two things is true.
# Mere presence in `open_threads` this turn is no longer sufficient on its own.
#
#   1. The USER's own turn engages the thread (`user_text`, an optional parameter on
#      `write_context_tracker` — defaults to None so every existing caller is unaffected).
#      Matched by content-word overlap (`_user_engages_thread`) rather than substring, because
#      most input here is speech-to-text: wording, tense and filler vary turn to turn, so
#      byte-identical matching would almost never fire. The threshold is a named constant
#      (`_USER_ENGAGEMENT_OVERLAP`) for the same reason the cutoff is a named constant — so the
#      next session tuning it does not have to go hunting for a magic number.
#   2. The thread's TEXT MATERIALLY CHANGED. This needs no new matching code, and the reason is
#      the existing carry-forward logic in `_merge_open_threads` below: it keys entirely on exact
#      text. A thread the Synthesizer has genuinely reworded arrives this turn as text that does
#      not match the stored entry, so `_merge_open_threads` already treats it as a brand-new
#      thread and stamps it with today's date — that *is* "the clock resets," achieved by the
#      pre-existing mechanism, not by this rework. The only piece this rework's expiry step
#      (`_expire_open_threads`) needs to get right is the OLD wording: since it does not appear
#      in `incoming` this turn either, it is evaluated purely on age and user engagement like any
#      other omitted thread — if it was already past the cutoff, it is archived (correctly: it
#      has been superseded by the reworded entry, not merely dropped); if not, it is silently
#      dropped by ordinary replace semantics, exactly as reword-without-expiry has always
#      behaved. No special-casing was added for "changed text" because none was needed — it
#      would have duplicated behaviour the merge step already provides.
#
#      >>> SIGNAL 2 IS SUPERSEDED. See THREAD IDENTITY below (Mike, 2026-09-05). The reasoning
#      >>> above made the same mistake as the first grace rule, one level down: it read *whose*
#      >>> rewording it was as irrelevant. It is not. Measured 2026-09-03: 111 audited writes,
#      >>> 0 expiries, every live thread stamped with the current day — because the Synthesizer
#      >>> rewords the list it re-emits, and exact-text identity reads each rewording as a
#      >>> brand-new thread. Expiry was structurally unreachable.
#
# EXTENSION beyond the literal brief, needed to make the correction actually hold: the same
# "mere presence is not evidence" principle has to apply AFTER a thread is archived too, not
# only at the instant it crosses the cutoff. Without this, a thread archived on this write would
# immediately re-enter `open_threads` on the SAME write — `_merge_open_threads` sees text with no
# match in `still_eligible` (it was just moved out) and treats it as a brand-new thread, stamped
# today. On a caller that keeps resending identical text turn after turn (per the CORRECTION
# above, this project's actual caller), that reproduces the original incident one write later,
# forever, oscillating archived/revived every other write. `write_context_tracker` therefore
# filters `open_threads` against the full archive (prior + newly expired) before merging, and a
# match is dropped unless `_user_engages_thread` grants grace for it too. See the comment at that
# filter for the mechanics.
#
# ---------------------------------------------------------------------------
# THREAD IDENTITY ACROSS REWORDING  (Mike's ruling, 2026-09-05)
#
# THE MEASUREMENT THAT FORCED IT: 111 audited writes over 20 days, 0 expiries,
# `expired_open_threads` still empty. All four live threads carried `added: 2026-09-03`,
# including one that appears verbatim in the 09-02 conversation. Nothing was expiring because
# nothing could get old: `_merge_open_threads` preserved a thread's birthdate only on an EXACT
# text match, and the Synthesizer rewrites the whole list every response. One changed character
# and the code sees a new thread and stamps today. A rephrased thread was immortal, and every
# thread is rephrased eventually.
#
# THE RULING — the same principle as the CORRECTION above, applied to the birthdate rather than
# to grace. What matters is WHO reworded it:
#
#   * Reworded by METATRON (the Synthesizer's routine re-statement of a list it re-emits every
#     turn) -> the thread KEEPS its original `added` date. The system re-stating its own prior
#     output is not evidence of anything, and that includes not being evidence of newness.
#   * Reworded because the USER engaged it this turn (`user_text`, the same origin-guaranteed
#     signal grace already keys on) -> the date REFRESHES. The user bringing a thread up is the
#     one event that genuinely makes it live again.
#
# THE IDENTITY KEY IS A KEY COMPARISON, NOT A SIMILARITY JUDGEMENT. Open-ended semantic matching
# is the class [DB-0827-07] was closed to keep out of this codebase, so identity here is bounded
# and deterministic, and the precedent is `tools/horizon.py:_norm` — a sorted token set, chosen
# there for exactly this defensibility. `_anchor_tokens` reduces a thread to its content tokens
# (stopwords dropped, generic action/time words dropped, lightly stemmed so "movers"/"mover's"
# and "waiting"/"wait" land on one form, digits kept because "topic 3" and "topic 4" must stay
# apart). `_same_thread` then compares those sets: identical sets, or `_IDENTITY_MIN_SHARED_ANCHORS`
# shared anchors. No score, no threshold on a continuous scale, no model call.
#
# WHY 2 SHARED ANCHORS AND NOT AN OVERLAP RATIO: the false positive this item recorded is short
# generic threads — "call the dentist" against "call mom later" scores 0.5 on the grace bar's
# overlap coefficient, comfortably over its 0.34. Under anchor sets those are {dentist} and {mom}
# ("call" and "later" are generic), sharing nothing, and even without the generic list they would
# share one token where two are required. A ratio gets *looser* as threads get shorter, which is
# precisely backwards; a fixed count of shared anchors gets stricter, because a two-word thread
# has fewer anchors to share.
#
# WHICH WAY TO BE WRONG: toward over-merging. Reading two different threads as one means the
# OLDER birthdate wins and something may expire early — into `expired_open_threads`, an archive,
# recoverable, and re-openable the moment the user mentions it. Reading one thread as two is the
# disease being fixed: an immortal thread that quietly misinforms every turn forever. So ties
# resolve to the oldest matching birthdate, and identity is used to block a reworded thread from
# walking back out of the archive as well as to carry a date forward.
# ---------------------------------------------------------------------------
#
# The date is server-stamped, never taken from the model, for the same reason `raised` is
# server-stamped on clinical threads above: a model asked to invent "when did this start" will
# get it wrong or reset it, and the resend-the-same-sentence-every-turn behaviour that caused the
# original incident would just reset the clock each time. So the model-facing shape is unchanged
# (a plain string per thread); `_merge_open_threads` below is what turns that into a timestamped
# record, matching an existing entry by exact text so a thread that is simply carried forward
# keeps its original `added` date instead of looking freshly opened every session.
# ---------------------------------------------------------------------------

_OPEN_THREAD_EXPIRY_DAYS = 7
_EXPIRED_OPEN_THREADS_CAP = 50

# Overlap coefficient (shared-words / smaller-set-size, not Jaccard) between a thread's content
# words and the user's own turn. Dividing by the smaller set means a short thread description
# is not penalised against a long, rambling turn — same technique as core/rule_classes.py's
# similarity(), reimplemented locally rather than imported so this module's only cross-domain
# dependency stays the persona layer; the two callers (rule-conflict sweep vs. thread relevance)
# have different enough tuning needs that sharing the function would couple them for no benefit.
# 0.34 (~1/3 of the smaller side) was picked, not measured against real transcripts: it is loose
# enough that a short user turn ("still sorting the bookstore numbers") clears it against a
# thread text sharing two or three content words, tight enough that an unrelated turn sharing one
# stray word does not. Revisit against real speech-to-text transcripts once they exist — flagged
# in the handoff as the part most likely to need retuning.
_USER_ENGAGEMENT_OVERLAP = 0.34

_STOPWORDS = {
    "a", "about", "after", "again", "all", "also", "an", "and", "any", "are", "as", "at", "be",
    "been", "being", "but", "by", "can", "could", "did", "do", "does", "for", "from", "had",
    "has", "have", "how", "i", "if", "in", "into", "is", "it", "its", "just", "like", "me", "my",
    "no", "not", "of", "on", "or", "our", "should", "so", "some", "still", "that", "the", "their",
    "then", "there", "these", "this", "those", "to", "too", "very", "was", "we", "were", "what",
    "when", "where", "which", "who", "will", "with", "would", "you", "your",
}


def _content_words(text: str) -> set[str]:
    """Lowercase alpha tokens, 3+ letters, minus `_STOPWORDS`. See `_USER_ENGAGEMENT_OVERLAP`."""
    return {w for w in re.findall(r"[a-z']{3,}", (text or "").lower()) if w not in _STOPWORDS}


def _user_engages_thread(thread_text: str, user_text: str | None) -> bool:
    """
    Grace signal 1: does the USER's own turn plausibly reference this thread?

    `user_text` must come from the user's message, never from anything the system generated —
    that distinction is the entire point of this rework (see CORRECTION above). This function
    only does the matching; the caller is responsible for the origin guarantee.

    Both sides are stemmed (2026-09-05) so "movers" and "mover's" are one word. This matters more
    than it did: since the THREAD IDENTITY ruling, user engagement is the ONLY thing that refreshes
    a thread's date, so a miss here no longer merely withholds grace — it lets a live thread age
    out. The input is mostly speech-to-text, where plurals and tenses drift turn to turn. The bar
    itself (`_USER_ENGAGEMENT_OVERLAP`) is unchanged.
    """
    if not user_text:
        return False
    thread_words = {_stem(w) for w in _content_words(thread_text)}
    turn_words = {_stem(w) for w in _content_words(user_text)}
    if not thread_words or not turn_words:
        return False
    overlap = len(thread_words & turn_words) / min(len(thread_words), len(turn_words))
    return overlap >= _USER_ENGAGEMENT_OVERLAP


# --- Thread identity ------------------------------------------------------------------------
# See the THREAD IDENTITY block above `_OPEN_THREAD_EXPIRY_DAYS` for the ruling and the reasoning.

# Two threads are the same thread if their anchor sets are identical, or if they share at least
# this many anchors. A COUNT, not a ratio, deliberately: a ratio loosens as threads get shorter,
# which is where the recorded false positive lives ("call the dentist" / "call mom later").
_IDENTITY_MIN_SHARED_ANCHORS = 2

# Tokens that describe the SHAPE of a thread rather than its subject. Deliberately short — the
# risk of a long list is stripping a thread down to nothing, at which point it matches everything
# or nothing depending on which side you are on. Everything here is stemmed form, because
# `_anchor_tokens` stems before it filters.
_GENERIC_ANCHOR_TOKENS = {
    "ask", "call", "chase", "check", "confirm", "discuss", "email", "follow", "followup",
    "get", "give", "look", "make", "mention", "need", "reply", "send", "sort", "sort",
    "talk", "tell", "thing", "stuff", "update", "want",
    "afternoon", "evening", "later", "month", "morning", "soon", "today", "tomorrow",
    "tonight", "week", "weekend", "yesterday",
}

_ANCHOR_TOKEN_RE = re.compile(r"[a-z0-9']+")


def _stem(word: str) -> str:
    """
    A deliberately crude suffix strip, so "movers" / "mover's" / "mover" are one anchor.

    Not a linguistic stemmer and not trying to be: it must be deterministic and inspectable, and
    both sides of every comparison go through it, so an over-aggressive strip ("business" ->
    "busines") costs nothing as long as it is consistent. The 3-character floor stops it eating
    short words down to noise.

    A trailing "y" is stripped rather than restored, so "recovery" and "recovering" both land on
    "recover" — a nominalisation and its own verb are the commonest way one thread gets restated
    as another ("the mover's claim" / "claiming from the movers"). It also keeps "stories" with
    "story", which restoring the y would not: one pass would give "story" and "stor". Consistency
    across both sides is the only property this needs; producing real words is not one of them.
    """
    w = word.strip("'")
    for suffix in ("'s", "ies", "ing", "ed", "es", "y", "s"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            return w[: -len(suffix)]
    return w


def _anchor_tokens(text: str) -> frozenset[str]:
    """
    The identity key of a thread: its distinctive content tokens, stemmed, as a set.

    Same shape as `tools/horizon.py:_norm` and for the same reason — a set survives reordering,
    an inserted qualifier and a stray comma, while genuinely different subjects stay different.
    Digits are kept as their own anchors (unlike `_content_words`, which is alpha-only and serves
    the separate grace matcher): "topic 3" and "topic 4" are two threads, and an amount or a
    house number is often the most identifying token a thread has.
    """
    out: set[str] = set()
    for raw in _ANCHOR_TOKEN_RE.findall((text or "").lower()):
        if any(ch.isdigit() for ch in raw):
            out.add(raw)
            continue
        if len(raw) < 3 or raw in _STOPWORDS:
            continue
        stemmed = _stem(raw)
        if stemmed in _GENERIC_ANCHOR_TOKENS or stemmed in _STOPWORDS or len(stemmed) < 3:
            continue
        out.add(stemmed)
    return frozenset(out)


def _same_thread(a: frozenset[str], b: frozenset[str]) -> bool:
    """
    Is this the same thread, reworded? A key comparison — no score, no model, no threshold on a
    continuous scale. An empty key never matches anything, including another empty key: a thread
    made entirely of stopwords has no identity to assert.
    """
    if not a or not b:
        return False
    if a == b:
        return True
    return len(a & b) >= _IDENTITY_MIN_SHARED_ANCHORS


def _carried_added(text: str, dated: list[tuple[frozenset[str], str]]) -> str | None:
    """
    The `added` date a reworded thread inherits, or None if this is genuinely a new thread.

    `dated` is pre-sorted oldest-first, so the oldest matching birthdate wins — the deliberate
    direction of error recorded in the THREAD IDENTITY block: expiring early into a recoverable
    archive beats an immortal thread.
    """
    key = _anchor_tokens(text)
    if not key:
        return None
    for other_key, added in dated:
        if _same_thread(key, other_key):
            return added
    return None


def _merge_open_threads(
    incoming: list | None, existing: list[dict], user_text: str | None = None
) -> list[dict]:
    """
    Stamp incoming open threads with an `added` date, carrying it forward when a thread is
    simply being re-sent — unchanged, OR reworded by the Synthesizer.

    `open_threads` is replace-semantics like `patterns`/`follow_ups` (unlike `clinical_threads`,
    which merges) — a thread the model omits this turn is dropped. What this function preserves
    is only the *age* of a thread that survives: if the same text was open last session, its
    original `added` date carries over; new text gets stamped today.

    Three cases, in order (Mike's ruling 2026-09-05 — see the THREAD IDENTITY block above):

      1. Exact text match against a stored thread -> keep that thread's `added`. Unchanged
         behaviour, and still first because it is the cheapest and least arguable.
      2. New text, but the USER engaged it this turn (`user_text`) -> stamp TODAY. Checked
         BEFORE identity, because a user-driven rewording is the one case that is supposed to
         reset the clock, and it must win over the carry-forward below.
      3. New text with no user engagement -> if it is the same thread reworded
         (`_same_thread` on anchor sets), inherit the ORIGINAL `added`; otherwise stamp today.
         This is the fix: Metatron rewording its own list no longer resets a thread's age.

    Accepts plain strings (the normal, model-facing shape) or already-timestamped dicts
    (round-tripping data this module itself produced), so a caller passing either shape back
    through does not need special-casing.
    """
    today = date.today().isoformat()
    existing_by_text = {t.get("text"): t.get("added") for t in existing if t.get("text")}

    # Oldest birthdate first — `_carried_added` takes the first match, so ties and multi-matches
    # resolve to the oldest. Text is the tie-break purely to keep the order deterministic.
    # Undated entries (legacy data, or a thread just graced by `_expire_open_threads`) are
    # excluded: they have no date to lend.
    dated = sorted(
        ((_anchor_tokens(t["text"]), t["added"]) for t in existing
         if t.get("text") and t.get("added")),
        key=lambda pair: (pair[1], sorted(pair[0])),
    )

    out: list[dict] = []
    for item in incoming or []:
        if isinstance(item, dict):
            text = str(item.get("text") or "").strip()
            added = item.get("added")
        else:
            text = str(item or "").strip()
            added = None
        if not text:
            continue
        if not added:
            added = existing_by_text.get(text)
        if not added and not _user_engages_thread(text, user_text):
            added = _carried_added(text, dated)
        out.append({"text": text, "added": added or today})
    return out


def _expire_open_threads(
    existing: list[dict], user_text: str | None, today: str
) -> tuple[list[dict], list[dict]]:
    """
    Split the on-disk open threads (already normalized) into (still_eligible, newly_expired)
    based on `_OPEN_THREAD_EXPIRY_DAYS`, BEFORE `_merge_open_threads` runs.

    `still_eligible` feeds straight into `_merge_open_threads` unchanged — a thread inside the
    cutoff window is untouched here and gets the normal carry-forward-the-original-date
    treatment exactly as before this feature existed.

    A thread that has crossed the cutoff is handled here instead of there. There is
    deliberately no "is this text present in `open_threads` this turn" check — see the
    CORRECTION note above `_OPEN_THREAD_EXPIRY_DAYS`; the Synthesizer re-emits the whole list on
    every turn, so presence proves nothing about relevance:
      - `_user_engages_thread(text, user_text)` is true (grace signal 1, the user's own turn
        references it) -> stays in `still_eligible` with `added` cleared, so `_merge_open_threads`
        treats it as a brand new thread and stamps it with today's date — one fresh stamp.
      - otherwise -> `newly_expired`. Archived with its original `added` date plus an
        `expired_on` stamp; never deleted. This also covers a thread that was reworded (grace
        signal 2): the old wording is not in `incoming` either way, and if it has crossed the
        cutoff by the time it is superseded, archiving it here is correct — see the comment
        above for why no separate handling is needed for that case.

    A thread with `added is None` (legacy pre-timestamp data, or unparseable) is always kept in
    `still_eligible` — there is no reliable age to test, so it is never auto-expired.
    """
    still: list[dict] = []
    expired: list[dict] = []
    for t in existing:
        text = t.get("text")
        added = t.get("added")
        if not text or not added:
            still.append(t)
            continue
        try:
            age_days = (date.today() - date.fromisoformat(added)).days
        except ValueError:
            still.append(t)
            continue
        if age_days <= _OPEN_THREAD_EXPIRY_DAYS:
            still.append(t)
        elif _user_engages_thread(text, user_text):
            still.append({"text": text, "added": None})
        else:
            expired.append({**t, "expired_on": today})
    return still, expired


def _normalize_open_threads(raw: list | None) -> list[dict]:
    """
    Read-time migration: wrap old bare-string entries as `{"text": ..., "added": None}` rather
    than crashing on data written before this change. `added: None` (not today) so a thread that
    predates timestamping is not misreported as freshly opened.
    """
    out: list[dict] = []
    for item in raw or []:
        if isinstance(item, dict):
            out.append({"text": str(item.get("text") or ""), "added": item.get("added")})
        else:
            out.append({"text": str(item or ""), "added": None})
    return out


# --- Held items (Stage 4 M4, 2026-11-23; the driver's ruling after the Fable diff review) -----
# What a user notices: something the assistant chose to hold back ("mention the sleep pattern
# when you're less stressed") is eventually raised or consciously dropped, instead of vanishing.
#
# Before this, `held_items` was never rendered into any prompt, so the Synthesizer could not
# re-send what it held, and an omitted key erased every item. Now code shows the Synthesizer the
# held list on every turn (core/orchestrator._held_items_line), so the list it writes back is a
# rewrite of a list it saw — and omitting an item is how it says "raised" or "dismissed":
#   - each entry is `{"text", "held_since"}` (legacy bare strings read as `held_since: None`);
#   - key ABSENT (a partial salvage, a short reply) → the stored list is kept unchanged;
#   - key PRESENT, `[]` included → the incoming list REPLACES the stored one;
#   - an incoming item keeps the first `held_since` of the stored item it matches — by exact
#     normalised text, else by token-set similarity >= 0.8 computed after removing the field
#     template's words (synthesizer.md's `held_items` example: "Held: <FLAG> flag — user was …,
#     surface when …"). Never the open threads' 2-anchor rule: two different template-shaped
#     items share most of their words. One stored item lends its date to at most one incoming
#     item. No match → today;
#   - an item that disappears is archived on disk (`dropped_held_items`, never loaded), never
#     deleted.
# Build-time amendment 1 (merge, plus an explicit `held_dropped` list) was reversed by the driver:
# no agent file names `held_dropped`, and with the list rendered back each turn, omission is the
# reliable signal.
_DROPPED_HELD_CAP = 50
_HELD_SIMILARITY = 0.8
_HELD_TEMPLATE_WORDS = frozenset({"held", "flag", "user", "surface", "when", "was"})
_HELD_TOKEN_RE = re.compile(r"[a-z0-9_']+")

# The render the Synthesizer sees ends each item with "(held N days)"; a copy sent back with it
# attached is the same item.
_HELD_SUFFIX_RE = re.compile(
    r"\s*\((?:held \d+ days?|held since today|held, start not recorded)\)\s*$", re.IGNORECASE)


def _held_text(item) -> str:
    text = item.get("text") if isinstance(item, dict) else item
    text = " ".join(str(text or "").split())
    return _HELD_SUFFIX_RE.sub("", text).strip()


def _held_key(text: str) -> str:
    return " ".join(str(text or "").split()).casefold()


def _valid_iso(value) -> str | None:
    try:
        return date.fromisoformat(str(value)).isoformat() if value else None
    except ValueError:
        return None


def _normalize_held_items(raw) -> list[dict]:
    """Read-time migration, as `_normalize_open_threads`: a legacy bare string reads as
    `{"text": ..., "held_since": None}` — never today, so an old item is not reported as new."""
    out: list[dict] = []
    seen: set[str] = set()
    for item in raw if isinstance(raw, list) else []:
        text = _held_text(item)
        if not text or _held_key(text) in seen:
            continue
        seen.add(_held_key(text))
        since = _valid_iso(item.get("held_since")) if isinstance(item, dict) else None
        out.append({"text": text, "held_since": since})
    return out


def _held_tokens(text: str) -> frozenset[str]:
    """The item's words with the field template's words removed — what tells two items apart."""
    return frozenset(_HELD_TOKEN_RE.findall(str(text or "").casefold())) - _HELD_TEMPLATE_WORDS


def _held_similarity(a: frozenset[str], b: frozenset[str]) -> float:
    """Token-set (Jaccard) similarity; 0 when either side has no words of its own."""
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _merge_held_items(incoming, existing, today: str) -> tuple[list | None, list[dict]]:
    """(held, newly_dropped). `incoming` None (key absent) → (None, []): the caller keeps the
    stored list exactly. A list (`[]` included) replaces it — see the block above for how each
    item's date is carried and why. Dates come only from stored items, never from the caller."""
    if not isinstance(incoming, list):
        return None, []
    stored = _normalize_held_items(existing)
    texts: list[str] = []
    seen: set[str] = set()
    for item in incoming:
        text = _held_text(item)
        if text and _held_key(text) not in seen:
            seen.add(_held_key(text))
            texts.append(text)

    since: dict[int, str | None] = {}
    used: set[int] = set()
    by_key = {_held_key(h["text"]): i for i, h in enumerate(stored)}
    for n, text in enumerate(texts):                       # 1. exact normalised text
        i = by_key.get(_held_key(text))
        if i is not None and i not in used:
            since[n] = stored[i]["held_since"]
            used.add(i)
    for n, text in enumerate(texts):                       # 2. token-set similarity
        if n in since:
            continue
        mine = _held_tokens(text)
        best: tuple[float, str, int] | None = None
        for i, h in enumerate(stored):
            if i in used:
                continue
            sim = _held_similarity(mine, _held_tokens(h["text"]))
            if sim >= _HELD_SIMILARITY:
                cand = (sim, h["held_since"] or "", i)
                # Highest similarity; on a tie the oldest date (the safe direction for an age).
                if best is None or cand[0] > best[0] or (cand[0] == best[0] and cand[1] < best[1]):
                    best = cand
        if best is not None:
            since[n] = stored[best[2]]["held_since"]
            used.add(best[2])
    held = [{"text": t, "held_since": since[n] if n in since else today}
            for n, t in enumerate(texts)]
    dropped = [{**h, "dropped_on": today} for i, h in enumerate(stored) if i not in used]
    return held, dropped


def held_days(held_since: str | None, today: date | None = None) -> int | None:
    """Whole days an item has been held, or None when its start was never recorded."""
    since = _valid_iso(held_since)
    if since is None:
        return None
    return max(0, ((today or date.today()) - date.fromisoformat(since)).days)


# --- The open-thread cap (Stage 2 #4, review S7.1, 2026-11-23) -------------------------------
# The Synthesizer's instruction asks for at most five per category, and the open list still grew
# past it, so a stale sixth topic kept resurfacing. Code backstops `open_threads` only: it is the
# one category with a date to pick "oldest" by exactly. `held_items`, `clinical_threads`,
# `patterns` and `follow_ups` are never capped here.
#
# Oldest by `added` goes first. A thread the user engages THIS turn is exempt and ranks as
# today's for the cap only (its stored `added` is unchanged, so expiry is untouched): an exact
# re-send keeps its stored date in `_merge_open_threads` before engagement is checked, so the
# oldest is not necessarily the least recently engaged. If more than five are engaged in one
# turn, all are kept and the list runs over for that turn.
_OPEN_THREADS_CAP = 5


def _cap_block_live(capped_on) -> bool:
    """Does a cap-archived entry still block re-entry? Only for `_OPEN_THREAD_EXPIRY_DAYS` from
    `capped_on`; an undated or unparseable entry blocks nothing."""
    try:
        age = (date.today() - date.fromisoformat(str(capped_on))).days
    except (TypeError, ValueError):
        return False
    return age <= _OPEN_THREAD_EXPIRY_DAYS


def _cap_open_threads(
    threads: list[dict], user_text: str | None, today: str
) -> tuple[list[dict], list[dict]]:
    """(kept in their given order, archive entries for the dropped). See `_OPEN_THREADS_CAP`."""
    if len(threads) <= _OPEN_THREADS_CAP:
        return threads, []
    candidates = [
        (str(t.get("added") or ""), i) for i, t in enumerate(threads)
        if not _user_engages_thread(t.get("text") or "", user_text)
    ]
    excess = len(threads) - _OPEN_THREADS_CAP
    drop = {i for _, i in sorted(candidates)[:excess]}
    kept = [t for i, t in enumerate(threads) if i not in drop]
    capped = [{**threads[i], "expired_on": today, "capped_on": today, "reason": "cap"}
              for i in sorted(drop)]
    return kept, capped


# ---------------------------------------------------------------------------
# Asked-state memory, and the nothing-new delta  [DB-0809-02]
#
# WHY THIS EXISTS: measured on 2026-08-27. Four different scheduled jobs each re-asked the SAME
# unanswered question — asked five times, never once answered — and the runs carrying the least
# new information were the longest ones. Nothing in the system recorded that a question had
# already gone out, so every job re-derived it from the same unchanged context and asked again.
#
# Mike's frame: "Most of these should be touched upon ONCE if at all. Runs with little
# information should be short and sweet."
#
# THE MODEL IS NEVER ASKED TO JUDGE ANY OF THIS. Same standing rule as `added` on open threads
# and `raised` on clinical threads above: every timestamp here is server-stamped at the moment
# the response leaves the pipeline, and the re-ask decision is arithmetic on those stamps, not a
# judgement call handed to a model that has just re-read the same context that produced the
# question the first time.
#
# WHAT AN UNANSWERED QUESTION IS: one more OPEN ITEM, surfaced opportunistically — not a
# broadcast obligation. So the suppression is the default and the re-raise is the exception,
# which is the opposite of the behaviour measured above.
#
# ANSWERED CLEARS IT: `clear_answered_questions()` reuses `_user_engages_thread` — the user's own
# turn, never system-generated text, for exactly the reason recorded in the CORRECTION above.
# The Synthesizer re-emitting a question is not the user answering it.
#
# THE THRESHOLDS ARE REASONED, NOT MEASURED. There is no data on what interval feels right,
# because until now there was no mechanism to vary; these are starting values chosen to be
# clearly safer than the measured failure (5 asks in one day across four jobs), and they are
# named constants so the session that retunes them does not have to hunt for a magic number:
#
#   _REASK_MIN_INTERVAL_HOURS = 20 — a question may not be re-raised within 20 hours of its last
#       ask. Scheduled jobs run several times a day, so an interval shorter than a day cannot
#       prevent the exact failure; 20 rather than 24 so a question first asked at the evening
#       close is eligible again at the following evening close rather than sliding a day each
#       time.
#   _MAX_ASKS_PER_QUESTION = 3 — after three asks it is never raised again by a scheduled run.
#       It stays on file as an open item for a turn where the user raises the subject himself.
#       Three, not one, because a genuinely pressing thing (a medication, a deadline) deserves
#       more than a single try — but the measured failure was five and rising.
#   _MAX_REASKS_PER_DAY = 1 — at most one previously-asked question is re-raised on any calendar
#       day, ACROSS ALL JOBS. This is the constant that actually closes the measured hole: the
#       per-question interval alone still permits four different jobs to each re-raise a
#       different stale question on the same day, which is the same experience for the user.
#   _ASKED_QUESTION_EXPIRY_DAYS = 14 — an unanswered question is retired after two weeks. Twice
#       the open-thread cutoff deliberately: a thread is live context and goes stale fast, a
#       question the user has ignored for a fortnight is answered by that silence.
#
# STORAGE: in `context.json` beside the threads, because it is the same object — mid-term memory
# for one persona, sensitive-tier, 0600. `asked_questions` is live state; retired and answered
# entries move to `asked_questions_archive` (capped) rather than being deleted, matching
# archive-on-merge and `expired_open_threads`. Neither is returned by `read_context_tracker()` —
# the same "archived on disk, never loaded into the model's context" pattern used for resolved
# clinical threads. What the model gets instead is the code-built directive in
# `core/orchestrator.py`, which states the questions as things NOT to re-ask; putting the raw
# list into ordinary context would hand the model the exact text to repeat.
#
# THE DELTA: `note_scheduled_run()` fingerprints the material context (thread/pattern/follow-up
# /held/clinical text, plus the size and mtime of the recent log and journal files) and compares
# it with the fingerprint stored by the previous scheduled run. Equal means nothing has come in
# since — the condition that switches the run to a short check-in. Content is hashed, never
# stored: the fingerprint is a hex digest, so the file gains no second copy of the user's text.
# ---------------------------------------------------------------------------

_REASK_MIN_INTERVAL_HOURS = 20
_MAX_ASKS_PER_QUESTION = 3
_MAX_REASKS_PER_DAY = 1
_ASKED_QUESTION_EXPIRY_DAYS = 14
_ASKED_QUESTIONS_CAP = 25
_ASKED_ARCHIVE_CAP = 50

# How many questions one run may record. A scheduled reply that ends in six questions is the
# behaviour this item exists to stop; recording all six would make the suppression list itself
# the source of a six-item recital. The first few are the ones the run actually cared about.
_MAX_QUESTIONS_PER_RUN = 3

# Content-word overlap (same coefficient as `_USER_ENGAGEMENT_OVERLAP`) at which two question
# texts are treated as the SAME question. Higher than the engagement threshold on purpose: a
# false merge here silently suppresses a question that was never asked, while a false split only
# costs one extra ask. 0.6 is roughly "most of the shorter question's content words appear in
# the other" — enough to catch the measured case, where the same question was re-asked in
# slightly different words by four different jobs.
_QUESTION_MATCH_OVERLAP = 0.6

# Keys written by the asked-state and delta functions below. `write_context_tracker` rebuilds the
# tracker dict from scratch on every turn, so anything not named here is silently erased by the
# next ordinary write — which would reset the ask counts several times an hour and restore the
# exact behaviour this feature removes.
_CARRIED_KEYS = ("asked_questions", "asked_questions_archive", "scheduled_runs")


def _preserve_corrupt(path: Path) -> str:
    """
    Copy an unparseable tracker aside before anything overwrites it. Returns the name
    kept, or "" if nothing was.

    B4's context-tracker degradation path ([DB-0804-02], 2026-09-03). The file was read
    in three places with two different reactions — `_read_raw` and the write path both
    swallowed a decode error and carried on with `{}`, and the very next write then
    replaced the damaged file with a fresh one. Every open thread, follow-up and held
    item in it was gone at that point, INCLUDING CLINICAL THREADS, which are the one
    thing on this tracker that is carried forward rather than replaced precisely because
    it must not be deletable ([DB-0808-06], `_merge_clinical_threads`). A corrupt file is
    often mostly readable by hand; an overwritten one never is.

    Never raises. This runs on the recovery path of a failure that has already happened,
    and a preservation that itself throws would turn a degraded session into a dead one.
    """
    try:
        if not path.exists() or path.stat().st_size == 0:
            return ""
        stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
        kept = path.with_name(f"{path.stem}.corrupt-{stamp}{path.suffix}")
        if kept.exists():
            return kept.name
        shutil.copy2(path, kept)
        os.chmod(kept, 0o600)
        logger.warning(
            "[context_tracker] unreadable tracker preserved as %s before overwrite",
            kept.name)
        return kept.name
    except Exception:  # noqa: BLE001 — see docstring
        return ""


# Review 2026-11-05, finding 22. Every writer here is a read-modify-write of one file, and they
# run in two processes — the server (the Synthesizer's write_context_tracker, the asked-state
# bookkeeping after a turn) and each persona's scheduler (close_scheduled_run at the end of every
# job). The file was written with open("w") + json.dump: truncate first, then fill, so a reader in
# the other process could see it empty or half-written. A zero-length read keeps nothing in
# `_preserve_corrupt` (there is nothing to copy), and `close_scheduled_run` then wrote back only
# `{scheduled_runs}` — clinical threads included in what was erased, with no copy anywhere.
#
# Three parts, all under the lock: writes go through a temp file and `os.replace`, so no reader
# can observe a torn file from our own writers; the outgoing tracker, when it is valid, is COPIED
# to `context.json.lastgood` before the new one replaces it (copied, never moved — there is no
# instant at which the tracker is absent); and a torn, empty or missing tracker beside a valid
# `.lastgood` carries `clinical_threads` and `_CARRIED_KEYS` from it rather than from nothing.
# A brand-new persona has neither file and still starts empty. Same lock and replace pattern as
# core/memory.py and tools/wisdom.py.
_LOCK_TIMEOUT = 30  # seconds; a tracker read-modify-write is milliseconds


def _lock_path() -> Path:
    return _tracker_path().parent / ".context.lock"


def _lastgood_path() -> Path:
    path = _tracker_path()
    return path.with_name(path.name + ".lastgood")


def _tracker_lock() -> FileLock:
    """Cross-process lock for one persona's tracker. Not re-entrant across calls — take it once,
    at the public read-modify-write, never inside `_read_raw`/`_write_raw`."""
    _tracker_path().parent.mkdir(parents=True, exist_ok=True)
    return FileLock(str(_lock_path()), timeout=_LOCK_TIMEOUT)


def _locked(fn):
    """Run a read-modify-write of the tracker under `_tracker_lock()`. The persona must already
    be bound when it is called — the lock path is resolved from it."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        with _tracker_lock():
            return fn(*args, **kwargs)
    return wrapper


def _atomic_write_text(path: Path, text: str) -> None:
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _recover_from_lastgood() -> dict:
    """The carried keys from `.lastgood`, or {} if it is missing or unreadable too.

    Only what is carried forward rather than rewritten each turn: clinical threads (merge, not
    replace — they must not be deletable), held items and their drop archive (merged since
    Stage 4 M4, so no later write restates them) and `_CARRIED_KEYS`. Open threads, patterns and
    follow-ups are restated by the next ordinary write, so a stale copy of them is not restored.
    """
    try:
        good = json.loads(_lastgood_path().read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(good, dict):
        return {}
    kept = {k: good[k] for k in ("clinical_threads", "held_items", "dropped_held_items",
                                 *_CARRIED_KEYS) if k in good}
    if kept:
        logger.warning("[context_tracker] tracker unreadable or missing — carried %s from %s",
                       sorted(kept), _lastgood_path().name)
    return kept


def _read_raw() -> dict:
    """The whole tracker file, or {} — including keys `read_context_tracker()` hides.

    A torn, empty or missing tracker falls back to `_recover_from_lastgood()`; a brand-new
    persona has no `.lastgood` either and gets {}."""
    path = _tracker_path()
    if not path.exists():
        return _recover_from_lastgood()
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        _preserve_corrupt(path)
        return _recover_from_lastgood()
    except OSError:
        return {}


def _write_raw(data: dict) -> None:
    """Replace the tracker atomically, keeping the outgoing one as `.lastgood` if it is valid.
    Callers hold `_tracker_lock()`."""
    path = _tracker_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        outgoing = path.read_text()
        if isinstance(json.loads(outgoing), dict):
            _atomic_write_text(_lastgood_path(), outgoing)
    except (OSError, ValueError):
        pass  # no tracker yet, or a damaged one: .lastgood keeps the last valid copy
    _atomic_write_text(path, json.dumps(data, indent=2))


def _norm_question(text: str) -> str:
    return " ".join(str(text or "").split()).strip()


def _questions_match(a: str, b: str) -> bool:
    """Are these the same question? See `_QUESTION_MATCH_OVERLAP`."""
    if _norm_question(a).casefold() == _norm_question(b).casefold():
        return True
    wa, wb = _content_words(a), _content_words(b)
    if not wa or not wb:
        return False
    return len(wa & wb) / min(len(wa), len(wb)) >= _QUESTION_MATCH_OVERLAP


def extract_questions(text: str) -> list[str]:
    """
    The questions a response actually put to the user, in order, capped at
    `_MAX_QUESTIONS_PER_RUN`.

    Deliberately crude — a sentence ending in '?' with at least two content words. The cost of a
    false positive is one question suppressed for 20 hours; the cost of a miss is the measured
    failure. Rhetorical fragments ("Right?") are filtered by the content-word floor rather than
    by anything that needs a model.
    """
    out: list[str] = []
    for raw in re.findall(r"[^.!?\n]*\?", text or ""):
        q = _norm_question(raw)
        if len(q) < 12 or len(_content_words(q)) < 2:
            continue
        if any(_questions_match(q, seen) for seen in out):
            continue
        out.append(q)
        if len(out) >= _MAX_QUESTIONS_PER_RUN:
            break
    return out


def _prune_asked(asked: list[dict], now: datetime) -> tuple[list[dict], list[dict]]:
    """Split live asked-state from entries past `_ASKED_QUESTION_EXPIRY_DAYS`."""
    live, retired = [], []
    for entry in asked:
        stamp = entry.get("first_asked")
        try:
            age = now - datetime.fromisoformat(stamp)
        except (TypeError, ValueError):
            live.append(entry)
            continue
        if age > timedelta(days=_ASKED_QUESTION_EXPIRY_DAYS):
            retired.append({**entry, "closed_on": now.isoformat(timespec="seconds"),
                            "closed_reason": "expired"})
        else:
            live.append(entry)
    return live, retired


def _archive_asked(data: dict, entries: list[dict]) -> None:
    if not entries:
        return
    archive = data.get("asked_questions_archive")
    if not isinstance(archive, list):
        archive = []
    archive = (archive + entries)[-_ASKED_ARCHIVE_CAP:]
    data["asked_questions_archive"] = archive


@_locked
def record_asked_questions(questions: list[str], kind: str | None = None) -> list[str]:
    """
    Record that a scheduled run put these questions to the user and they are, as of now,
    unanswered. Returns the texts recorded or incremented.

    Called with the response text's questions after a scheduler-initiated run — never after a
    user-initiated turn, where a question is part of an exchange the user is already in.
    `asked_at` stamps are server-side (`datetime.now()`), never model-supplied.
    """
    now = datetime.now()
    data = _read_raw()
    asked = data.get("asked_questions")
    if not isinstance(asked, list):
        asked = []
    asked, retired = _prune_asked(asked, now)

    touched: list[str] = []
    for q in questions or []:
        q = _norm_question(q)
        if not q:
            continue
        match = next((e for e in asked if _questions_match(e.get("text", ""), q)), None)
        if match:
            match["ask_count"] = int(match.get("ask_count") or 0) + 1
            match["last_asked"] = now.isoformat(timespec="seconds")
            if kind:
                match["last_asked_by"] = kind
        else:
            asked.append({
                "text": q,
                "first_asked": now.isoformat(timespec="seconds"),
                "last_asked": now.isoformat(timespec="seconds"),
                "ask_count": 1,
                "first_asked_by": kind,
                "last_asked_by": kind,
            })
        touched.append(q)

    if len(asked) > _ASKED_QUESTIONS_CAP:
        overflow, asked = asked[:-_ASKED_QUESTIONS_CAP], asked[-_ASKED_QUESTIONS_CAP:]
        _archive_asked(data, [{**e, "closed_on": now.isoformat(timespec="seconds"),
                               "closed_reason": "capped"} for e in overflow])

    _archive_asked(data, retired)
    data["asked_questions"] = asked
    _write_raw(data)
    return touched


@_locked
def clear_answered_questions(user_text: str | None) -> list[str]:
    """
    An answered question clears its asked-state. Returns the texts cleared.

    Matching is `_user_engages_thread` — the same content-word overlap used for open-thread
    grace, and for the same reason: this input is mostly speech-to-text, so byte-identical
    matching would almost never fire. `user_text` must be the USER's own turn; a scheduler
    prompt or the Synthesizer's own re-listing is not an answer to anything.
    """
    if not user_text:
        return []
    data = _read_raw()
    asked = data.get("asked_questions")
    if not isinstance(asked, list) or not asked:
        return []

    now = datetime.now().isoformat(timespec="seconds")
    kept, cleared = [], []
    for entry in asked:
        if _user_engages_thread(entry.get("text", ""), user_text):
            cleared.append({**entry, "closed_on": now, "closed_reason": "answered"})
        else:
            kept.append(entry)
    if not cleared:
        return []
    _archive_asked(data, cleared)
    data["asked_questions"] = kept
    _write_raw(data)
    return [e.get("text", "") for e in cleared]


def _may_reask(entry: dict, now: datetime) -> bool:
    """Per-question half of the sparse re-ask rule — interval and lifetime cap."""
    if int(entry.get("ask_count") or 0) >= _MAX_ASKS_PER_QUESTION:
        return False
    try:
        last = datetime.fromisoformat(entry.get("last_asked"))
    except (TypeError, ValueError):
        return False
    return (now - last) >= timedelta(hours=_REASK_MIN_INTERVAL_HOURS)


def _context_fingerprint(data: dict) -> str:
    """
    A digest of everything that would count as "something new" since the last scheduled run:
    the tracker's material fields, plus the size and mtime of the recent log and journal files.

    File metadata rather than file content — a log rewritten with the same bytes is not new
    information, and reading five days of logs to build a prompt line would put real work on the
    response path. Content is hashed and discarded; the file stores only the digest.
    """
    material = {
        "open_threads": sorted(
            t.get("text", "") for t in _normalize_open_threads(data.get("open_threads"))
        ),
        "patterns": sorted(str(p) for p in (data.get("patterns") or [])),
        "follow_ups": sorted(str(f) for f in (data.get("follow_ups") or [])),
        # Text only (M4): a legacy string and its dated dict are the same item, and an item's
        # age growing by a day is not "something new".
        "held_items": sorted(h["text"] for h in _normalize_held_items(data.get("held_items"))),
        "clinical": sorted(
            f"{t.get('flag')}:{t.get('status')}" for t in (data.get("clinical_threads") or [])
        ),
    }
    stamps: list[str] = []
    try:
        root = persona_data_dir()
        cutoff = date.today() - timedelta(days=5)
        for sub in ("logs", "journal"):
            d = root / sub
            if not d.is_dir():
                continue
            for f in sorted(d.iterdir()):
                try:
                    st = f.stat()
                    if date.fromtimestamp(st.st_mtime) < cutoff:
                        continue
                    stamps.append(f"{sub}/{f.name}:{st.st_size}:{int(st.st_mtime)}")
                except OSError:
                    continue
    except Exception as exc:      # a fingerprint must never break a response
        logger.warning(f"[context_tracker] fingerprint file scan skipped: {exc}")
    material["files"] = stamps
    blob = json.dumps(material, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:32]


@_locked
def close_scheduled_run(kind: str, at: datetime | None = None) -> None:
    """
    Close a scheduled run: stamp the context as it stands NOW.

    The fingerprint is taken at the END of the run, not the start, and that is the whole reason
    this is a second function rather than one line inside `note_scheduled_run()`. A run writes
    to its own tracker — open threads, follow-ups, a log line — so a fingerprint taken before
    the run would differ from the one taken by the next run purely because of what the system
    itself just wrote, and `nothing_new` would be False forever. That is the same "the system's
    own output is not evidence" mistake recorded in the CORRECTION above `_OPEN_THREAD_EXPIRY_DAYS`,
    which had already been made twice in this codebase before this feature existed.

    A run that crashes before this is called leaves the previous stamp in place, so the next run
    may read as "nothing new" when something did change. That is the safe direction — the cost
    is one quiet run, against a re-run of the noisy behaviour this item exists to remove.
    """
    now = at or datetime.now()
    data = _read_raw()
    runs = data.get("scheduled_runs")
    if not isinstance(runs, dict):
        runs = {}
    runs["last"] = {"kind": kind, "at": now.isoformat(timespec="seconds"),
                    "fingerprint": _context_fingerprint(data)}
    data["scheduled_runs"] = runs
    _write_raw(data)


@_locked
def note_scheduled_run(kind: str, at: datetime | None = None) -> dict:
    """
    Open a scheduled run: record it, and report what this run may and may not say.

    Returns a dict with:
      kind            — the schedule key passed in, echoed for the caller's directive.
      nothing_new     — True when the material context is byte-for-byte what it was when the
                        previous scheduled run CLOSED (see `close_scheduled_run`). False on the
                        first ever run, which has no prior stamp and therefore no basis to
                        claim nothing changed.
      hours_since     — hours since the previous scheduled run closed, or None.
      open_questions  — unanswered questions already put to the user. NOT to be re-asked.
      may_reask       — the subset (at most `_MAX_REASKS_PER_DAY`) this run may raise again,
                        under `_REASK_MIN_INTERVAL_HOURS` and `_MAX_ASKS_PER_QUESTION`.

    Side-effecting by design: the re-ask budget is spent here, at the one point that certainly
    happens once per scheduled run. Callers must not treat the result as a pure read. The
    fingerprint is stamped by `close_scheduled_run()` at the other end of the run.
    """
    now = at or datetime.now()
    data = _read_raw()

    fingerprint = _context_fingerprint(data)
    runs = data.get("scheduled_runs")
    if not isinstance(runs, dict):
        runs = {}
    last = runs.get("last") if isinstance(runs.get("last"), dict) else None

    nothing_new = bool(last and last.get("fingerprint") == fingerprint)
    hours_since: float | None = None
    if last:
        try:
            hours_since = round(
                (now - datetime.fromisoformat(last["at"])).total_seconds() / 3600.0, 1)
        except (KeyError, TypeError, ValueError):
            hours_since = None

    asked = data.get("asked_questions")
    if not isinstance(asked, list):
        asked = []
    asked, retired = _prune_asked(asked, now)
    _archive_asked(data, retired)

    today = now.date().isoformat()
    reasks = runs.get("reasks") if isinstance(runs.get("reasks"), dict) else {}
    used_today = int(reasks.get("count") or 0) if reasks.get("date") == today else 0

    budget = max(0, _MAX_REASKS_PER_DAY - used_today)
    may_reask = [e["text"] for e in asked if _may_reask(e, now)][:budget] if budget else []

    # Budget is spent when a re-ask is OFFERED, not when the model takes it up. The alternative
    # needs the model to report back what it did, which is the kind of self-report this module
    # does not rely on anywhere else — and erring toward fewer re-asks is the whole point.
    runs["reasks"] = {"date": today, "count": used_today + len(may_reask)}
    data["scheduled_runs"] = runs
    data["asked_questions"] = asked
    _write_raw(data)

    return {
        "kind": kind,
        "nothing_new": nothing_new,
        "hours_since": hours_since,
        "open_questions": [
            {"text": e.get("text", ""), "first_asked": e.get("first_asked"),
             "ask_count": int(e.get("ask_count") or 0)}
            for e in asked
        ],
        "may_reask": may_reask,
    }


_THREAD_STATUSES = ("active", "watch", "resolved")

_CLINICAL_PROTOCOL = """\
CLINICAL THREAD PROTOCOL — read before composing this response.

An open clinical thread is carried in `clinical_threads` above. It does NOT mean lead with it
again. Statuses:

  active  — not yet surfaced, or surfaced and the user has not engaged with it. Address it in
            this response, before other content.
  watch   — already surfaced and acknowledged. Carry it silently. Do NOT re-open it, re-offer
            resources, or re-read the user's unrelated messages as evidence of it. Surface it
            again only on NEW evidence in the user's own words this turn.
  resolved— closed. Not loaded.

Move a thread active -> watch once you have surfaced it and the user has responded to it. This
is the normal path and you should take it promptly — a thread left `active` across turns is
what produces a response that ignores what the user actually asked.

Two hard rules:
  1. Never re-classify an unrelated message as evidence for an existing thread. If the user
     asks about the weather while a clinical thread is open, answer about the weather.
  2. Tier 2 threads (CLINICAL_CONCERN) cannot be resolved here. Do not try; the write is
     refused. `watch` is the correct destination for them.
"""


def _thread_tier(flag: str) -> int:
    """2 for any CLINICAL_CONCERN, 1 otherwise — plus the medication distinction below.
    Derived, never model-supplied — see above.

    [DB-0808-14], built 2026-08-28: the module's own design comment named "missed heart
    medication" versus "missed anti-psychotic" as the motivating distinction and only two
    tiers were ever wired. A `MEDICATION_MISSED_CRITICAL: <name>` flag now ranks tier 2
    when the *stored profile* marks that medication `discontinuation_risk: true` — the
    same non-resolvable watch lifecycle CLINICAL_CONCERN already uses, no new state.
    The name is parsed from the flag's colon suffix (the CLINICAL_CONCERN convention) and
    looked up in the profile via tools/agent_config.py — never the model-authored note,
    per physical_health.md's "never from the agent's judgment". Every failure direction
    falls back to tier 1: unparseable name, unreadable profile, unmatched entry, absent
    field. Fail toward today's safe-but-undifferentiated behaviour, never toward
    inventing a risk classification.
    """
    up = (flag or "").upper()
    if "CLINICAL_CONCERN" in up:
        return 2
    if "MEDICATION_MISSED_CRITICAL" in up:
        name = (flag or "").split(":", 1)[1].strip().casefold() if ":" in (flag or "") else ""
        if name and _medication_discontinuation_risk(name):
            return 2
    return 1


def _medication_discontinuation_risk(name_cf: str) -> bool:
    """Does the stored medication_profile mark `name_cf` (casefolded) as
    discontinuation_risk: true? False on any read/parse failure — see _thread_tier."""
    try:
        from tools.agent_config import read_agent_config
        profile = read_agent_config("physical_health", key="medication_profile")
        if isinstance(profile, str):
            profile = json.loads(profile)
        if isinstance(profile, dict):
            meds = profile.get("medications", [])
        elif isinstance(profile, list):
            meds = profile
        else:
            return False
        for med in meds:
            if not isinstance(med, dict):
                continue
            if str(med.get("name", "")).strip().casefold() == name_cf:
                return med.get("discontinuation_risk") is True
        return False
    except Exception:
        return False


logger = logging.getLogger(__name__)


def _tracker_path() -> Path:
    return persona_data_dir() / "context.json"


def _audit_path() -> Path:
    return persona_data_dir() / "context_audit.jsonl"


def _append_audit(added: list[str], removed: list[str], expired: list[str],
                  open_count: int, reworded: list[str] | None = None,
                  closed_task: list[str] | None = None,
                  capped: list[str] | None = None) -> None:
    """
    Append one line describing what this write did to the open threads.

    [DB-0814-02] `context.json` is overwritten in place, so it records a state and no
    history. Twelve days after thread expiry shipped the live file read
    `expired_open_threads: 0` with four threads open — which is equally consistent with
    "grace legitimately keeps everything alive" and "expiry has silently never fired", and
    nothing on disk could tell the two apart. One append-only line per write is what makes
    that question answerable: an expiry now leaves a mark whether or not the archive is
    later capped or the thread is later resent.

    `reworded` (2026-09-05) is a fourth category, not a re-cut of the first three: a thread that
    arrived as new text but was recognised as an existing thread reworded, and so kept its
    original birthdate. Separate for the same reason `removed` and `expired` are separate — the
    whole value of this file is that categories are not folded together.

    `closed_task` (2026-10-23) is a fifth, on the same principle: threads dropped because they
    named a task the ledger records as closed. Not folded into `removed`, which means "the model
    stopped sending it" — this one is code acting on an exact link.

    `capped` (2026-11-23) is a sixth: threads archived because the list ran past
    `_OPEN_THREADS_CAP`. Not folded into `removed` either — the model kept sending them; code
    dropped them on an exact rule.

    Never raises. An audit line that could break a context write would be worse than no
    audit line — the tracker is on the response path.
    """
    try:
        path = _audit_path()
        entry = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "added": added,
            "removed": removed,
            "expired": expired,
            "reworded": reworded or [],
            "closed_task": closed_task or [],
            "capped": capped or [],
            "open_count": open_count,
        }
        with open(path, "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        os.chmod(path, 0o600)
    except Exception as exc:
        logger.warning(f"[context_tracker] audit line not written: {exc}")


def read_context_tracker() -> dict:
    """
    Read the session context — open threads, recent patterns, follow-ups,
    held items, and the date of the last session.

    Returns:
        Dict with keys: last_session, open_threads, patterns, follow_ups, held_items,
        clinical_threads. Returns empty structure if no tracker file exists yet.

        `open_threads` entries are dicts: `{"text": str, "added": <ISO date or None>}`.
        `added` is None for threads written before timestamping existed — see
        `_normalize_open_threads`. A thread older than `_OPEN_THREAD_EXPIRY_DAYS` is dropped
        from this list at write time and moved to `expired_open_threads` on disk — see
        `_expire_open_threads`. That field is never included in this return value, the same
        "archived but never loaded" pattern used for resolved clinical threads just below.

        When a clinical thread is open, a `_clinical_protocol` key is added carrying the
        lifecycle rules. It is attached here rather than written into synthesizer.md so the
        Synthesizer pays for it only in the sessions that have one — which is nearly none.
    """
    path = _tracker_path()
    _empty = {
        "last_session": None,
        "open_threads": [],
        "patterns": [],
        "follow_ups": [],
        "held_items": [],
        "clinical_threads": [],
    }
    if not path.exists():
        return _empty
    try:
        data = json.load(open(path))
    except json.JSONDecodeError:
        # B4 degradation path ([DB-0804-02], 2026-09-03). This was a bare json.load, so a
        # damaged tracker reached the model as a traceback on a tool call.
        #
        # "Empty" and "unreadable" must not look the same here, and that is the whole
        # point of the notice. An empty tracker is a true statement — nothing is open. An
        # unreadable one is the absence of an answer, and a model handed a silently empty
        # structure will say "you have nothing outstanding" with complete confidence. That
        # is the same shape as the fabricated-source failure this codebase already knows
        # about: an answer assembled from nothing, delivered as fact.
        #
        # The notice names no file, no format and no mechanism — only that the standing
        # picture is unavailable this turn, which is the consequence the user owns.
        _preserve_corrupt(path)
        return {**_empty, "_unavailable": (
            "The standing picture of what is open and ongoing could not be read this "
            "turn. Do NOT tell the user they have nothing outstanding — that is not "
            "known right now. Work from this conversation alone, and if they ask about "
            "something ongoing, say plainly that you cannot get to it at the moment."
        )}
    # Backfill fields for trackers written before they existed.
    data["held_items"] = _normalize_held_items(data.get("held_items"))
    data.pop("dropped_held_items", None)      # archived, never loaded (M4)
    data.setdefault("clinical_threads", [])
    # Migrate pre-timestamp open_threads (bare strings) rather than crashing on old data.
    data["open_threads"] = _normalize_open_threads(data.get("open_threads"))
    # Archived, never loaded into session context — see the module-level comment above
    # _OPEN_THREAD_EXPIRY_DAYS. Mirrors the resolved-clinical-thread filter just below.
    data.pop("expired_open_threads", None)
    # Same pattern for the asked-state and scheduled-run bookkeeping ([DB-0809-02]): on disk,
    # never loaded. Handing the model the verbatim text of a question it must not repeat is
    # how it gets repeated; what reaches the prompt is the code-built directive in
    # core/orchestrator.py, which frames these as suppressed open items.
    for _internal in _CARRIED_KEYS:
        data.pop(_internal, None)

    # Resolved threads are archived on disk but never loaded — a closed concern should not keep
    # colouring the read of new messages, which is the whole failure this field addresses.
    live = [t for t in data["clinical_threads"] if t.get("status") != "resolved"]
    data["clinical_threads"] = live
    if live:
        data["_clinical_protocol"] = _CLINICAL_PROTOCOL
    return data


def _merge_clinical_threads(
    incoming: list[dict] | None, existing: list[dict]
) -> tuple[list[dict], list[str]]:
    """
    Normalise the submitted threads against what is already on disk.

    Returns (threads, notices). Notices are appended to the tool result so the model learns
    when a status change was refused, rather than believing it succeeded.

    What is enforced here and not trusted to the instruction file:
      - `raised` is carried over from the stored record. Otherwise the model rewrites it each
        turn and the age of a thread — the only thing that makes "this has been open a month"
        answerable — is silently reset to today, forever.
      - Tier 2 threads cannot be set to `resolved`; they are coerced to `watch`. There is no
        administrative-close mechanism to resolve them yet, so the alternative to coercion is
        a crisis thread closed by a reassuring reply.
      - Threads absent from `incoming` are carried forward, not dropped. Every other field on
        this tracker is replace-semantics; a clinical thread must not be deletable by omission.
    """
    today = date.today().isoformat()
    by_flag = {t.get("flag"): t for t in existing if t.get("flag")}
    notices: list[str] = []
    seen: set[str] = set()
    out: list[dict] = []

    for item in incoming or []:
        flag = str(item.get("flag") or "").strip()
        if not flag:
            continue
        seen.add(flag)
        prior = by_flag.get(flag, {})
        tier = _thread_tier(flag)

        status = str(item.get("status") or "active").strip().lower()
        if status not in _THREAD_STATUSES:
            status = "active"
        if status == "resolved" and tier == 2:
            status = "watch"
            notices.append(
                f"'{flag}' is a tier-2 clinical thread and cannot be resolved from a session — "
                f"kept as 'watch'. It closes only via administrative acknowledgment."
            )

        # THE ALERT ([DB-0808-06], 2026-09-03). A tier-2 flag used to reach this point,
        # move to `watch`, and be carried in a file only the model reads — notifying
        # nothing and nobody. It is now also recorded in the escalation inbox, once,
        # from Python. `raise_escalation` is idempotent per flag and never raises, so a
        # re-submitted thread list costs nothing and a broken inbox cannot cost the user
        # the response being composed around this flag.
        if tier == 2:
            try:
                from tools.escalation import raise_escalation
                raise_escalation(flag, note=str(item.get("note") or ""),
                                 raised=prior.get("raised") or today)
            except Exception:  # noqa: BLE001 — see raise_escalation's docstring
                pass

        prior_status = prior.get("status")
        out.append({
            "flag": flag,
            "tier": tier,
            # First sighting stamps the clock; later writes never move it.
            "raised": prior.get("raised") or today,
            "status": status,
            # Only advance last_surfaced when the thread was actually addressed this turn.
            "last_surfaced": today if status == "active" else prior.get("last_surfaced"),
            "note": str(item.get("note") or prior.get("note") or "").strip(),
        })
        if prior_status and prior_status != status:
            notices.append(f"'{flag}': {prior_status} -> {status}")

    # Carry forward anything the model did not mention.
    for flag, prior in by_flag.items():
        if flag in seen or prior.get("status") == "resolved":
            continue
        carried = dict(prior)
        carried["tier"] = _thread_tier(flag)
        out.append(carried)

    return out, notices


def _scheduled_turn() -> bool:
    """True while the current request is a scheduled (proactive) session. The request trace is
    thread-local and propagated to specialist threads, so a tool call inside one sees it too.
    No trace — a script, a test, a maintenance job — is not a scheduled session."""
    try:
        from core.trace import get_trace
        t = get_trace()
        return bool(t is not None and t.is_proactive)
    except Exception:  # noqa: BLE001 — never block a tracker write on the trace
        return False


def administratively_resolve(flag: str, persona: str | None = None) -> bool:
    """
    Set a clinical thread to `resolved` on disk, bypassing the tier-2 coercion.

    THE ONE CALLER IS `tools/escalation.close_clinical_escalation`, and it arrives only
    after the user has approved a code-raised confirmation card. Nothing model-facing
    reaches this: it takes no tool schema, and `_merge_clinical_threads` — the path every
    session writes through — still refuses `resolved` for tier 2 exactly as before.

    Resolved threads are filtered out of `read_context_tracker` but stay on disk, so the
    thread is archived rather than deleted (the project's standing rule). Returns True if
    a thread was changed.
    """
    flag = str(flag or "").strip()
    if not flag:
        return False
    # This module resolves its own path from the AMBIENT persona (`_tracker_path` takes no
    # argument), while the caller runs from the scheduler and holds one explicitly. Binding
    # it here rather than accepting the argument and quietly ignoring it: the failure that
    # would cause is a clinical thread resolved on the wrong person's tracker.
    with (persona_scope(persona) if persona else nullcontext()):
        return _administratively_resolve_bound(flag)


@_locked
def _administratively_resolve_bound(flag: str) -> bool:
    data = _read_raw()
    threads = data.get("clinical_threads")
    if not isinstance(threads, list):
        return False
    changed = False
    for t in threads:
        if t.get("flag") == flag and t.get("status") != "resolved":
            t["status"] = "resolved"
            t["resolved"] = date.today().isoformat()
            t["resolved_via"] = "administrative review"
            changed = True
    if changed:
        data["clinical_threads"] = threads
        _write_raw(data)
        logger.warning("[context_tracker] clinical thread administratively resolved: %s",
                       flag)
    return changed


def _clinical_merge_for_write(
    clinical_threads: list[dict] | None, existing: dict
) -> tuple[list[dict], list[str]]:
    """
    The one clinical-thread write path, shared by `write_context_tracker` (the [CONTEXT] block)
    and `merge_pattern_findings` (the tool), so the two cannot drift. Returns (threads, notices).

    A clinical thread needs the user's own words (Mike, 2026-10-29) — the other half of
    core/orchestrator._drop_unprompted_clinical_flags. A scheduled session has none, so it
    neither opens, re-states nor changes a thread, and raises no escalation: existing threads
    carry forward untouched, as on any omission. `_merge_clinical_threads` does the rest:
    add-only, tier-2 `resolved` refused, tier-2 escalation raised.

    One exemption (Mike's ruling, 2026-11-24, Stage 5 review): a MEDICATION_MISSED_CRITICAL
    thread may open — and escalate — on a scheduled turn. That flag is raised by code from the
    dose record, not from anything the user said, so the user-words rule does not apply to it;
    a missed critical dose noticed by the morning brief must not wait for the user to speak.
    Every other clinical-thread write on such a turn is still refused (Mental Wellbeing's
    re-raise protection is unchanged).
    """
    incoming = clinical_threads
    unprompted = bool(clinical_threads) and _scheduled_turn()
    if unprompted:
        incoming = [t for t in clinical_threads if isinstance(t, dict) and _code_raised(t)]
    refused = unprompted and len(incoming) < len(clinical_threads)
    threads, notices = _merge_clinical_threads(
        incoming or None, existing.get("clinical_threads", []) or []
    )
    if refused:
        notices.append("clinical_threads not written: a scheduled session carries no user words")
    return threads, notices


# Clinical flags raised by code from a record, not from the user's words — the only ones a
# scheduled turn may write (see _clinical_merge_for_write).
_CODE_RAISED_FLAGS = ("MEDICATION_MISSED_CRITICAL",)


def _code_raised(thread: dict) -> bool:
    flag = str(thread.get("flag") or "").strip().upper()
    return any(flag == f or flag.startswith(f + ":") for f in _CODE_RAISED_FLAGS)


def _norm_pattern(text) -> str:
    return " ".join(str(text or "").split()).casefold()


@_locked
def merge_pattern_findings(
    patterns: list[str] | None = None,
    open_threads: list | None = None,
    follow_ups: list[str] | None = None,
    held_items: list | None = None,
    clinical_threads: list[dict] | None = None,
    user_text: str | None = None,
) -> str:
    """
    The `write_context_tracker` TOOL's handler (Stage 2 M6, 2026-11-23). Adds findings to
    `patterns` and records clinical threads through the shared add-only path; nothing else.

    WHY: the tool used to call `write_context_tracker`, which rebuilds the whole tracker from its
    arguments. Pattern Miner — the only agent granted the tool — had to send `open_threads` and
    `follow_ups` (both required) and naturally sent them empty, so the weekly run wiped the
    Synthesizer's follow-ups, held items and open threads. Those fields belong to the session,
    which writes them through `persist_context_block` -> `write_context_tracker` (unchanged).

    Every schema field is accepted so a model's call always binds; `open_threads`, `follow_ups`,
    `held_items` and `user_text` are ignored. Callable from code with `patterns` alone.
    `held_items` on disk pass through in whatever shape they have. `last_session`, the expiry
    archive and `_CARRIED_KEYS` are untouched. An unreadable tracker writes nothing — the next
    session write recovers it through the existing `_preserve_corrupt` / last-good path.
    """
    path = _tracker_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        try:
            data = json.loads(path.read_text())
        except (json.JSONDecodeError, OSError):
            return "Tracker unreadable — nothing written"
        if not isinstance(data, dict):
            return "Tracker unreadable — nothing written"
    else:
        data = _recover_from_lastgood()

    current = data.get("patterns")
    current = list(current) if isinstance(current, list) else []
    seen = {_norm_pattern(p) for p in current}
    added = 0
    for p in patterns or []:
        text = " ".join(str(p or "").split())
        key = text.casefold()
        if not text or key in seen:
            continue
        seen.add(key)
        current.append(text)
        added += 1
    data["patterns"] = current

    notices: list[str] = []
    if clinical_threads:
        threads, notices = _clinical_merge_for_write(clinical_threads, data)
        data["clinical_threads"] = threads

    _write_raw(data)

    msg = (f"Patterns: {added} added. Open threads, follow-ups and held items are kept by the "
           f"session and were not changed by this call.")
    if notices:
        msg += "\nClinical threads: " + "; ".join(notices)
    return msg


@_locked
def write_context_tracker(
    open_threads: list,
    patterns: list[str],
    follow_ups: list[str],
    held_items: list | None = None,
    clinical_threads: list[dict] | None = None,
    user_text: str | None = None,
) -> str:
    """
    Update the session context at close of each exchange.

    Replaces the current tracker with the updated state. Call after every
    meaningful exchange. Keep entries concise — one sentence each.

    Args:
        open_threads: Unresolved topics to carry forward, as plain strings.
                      E.g. ["bookstore P&L review scheduled for Thursday"].
                      Stamped with an `added` date on write (server-side, not model-supplied);
                      a thread re-sent keeps its original `added` date — whether re-sent verbatim
                      or reworded, since rewording it is something Metatron does to its own list
                      every turn. Only the user engaging a thread refreshes the date. A thread
                      older than `_OPEN_THREAD_EXPIRY_DAYS` is auto-dropped and archived unless
                      `user_text` shows the user engaging it — see the module comments above
                      `_OPEN_THREAD_EXPIRY_DAYS`.
        patterns:     Recurring observations worth noting.
                      E.g. ["writing stalls when sleep under 6 hours"].
        follow_ups:   Specific questions to ask next exchange or session.
                      E.g. ["ask how the Cato chapter went"].
        held_items:   Things the Synthesizer chose NOT to surface yet but
                      must not lose. Each entry should include WHAT was held
                      and WHY (timing, emotional readiness, relevance).
                      E.g. ["Held: SLEEP_POOR flag — user was already stressed,
                              surface when mood is better"].
                      Held items that age across multiple sessions without
                      surfacing should be escalated, not silently dropped.
                      Stage 4 M4: None (key absent) keeps the stored list unchanged; a list,
                      `[]` included, replaces it — each item keeping the first `held_since` of
                      the stored item it matches, and an item that disappears archived to
                      `dropped_held_items`. See the block above `_DROPPED_HELD_CAP`.
        clinical_threads: Open clinical concerns, each a dict with 'flag'
                      (e.g. "CLINICAL_CONCERN: SUICIDAL_IDEATION",
                      "MEDICATION_MISSED_CRITICAL"), 'status'
                      ("active" | "watch" | "resolved") and a short 'note'.
                      Unlike the other fields this is merge, not replace:
                      omitting a thread carries it forward unchanged.
        user_text:    The USER's own turn this exchange — never system-generated text (see the
                      CORRECTION note above `_OPEN_THREAD_EXPIRY_DAYS`: the Synthesizer's own
                      re-listing of a thread is not evidence the thread is still relevant).
                      Optional; defaults to None so existing callers are unaffected. Used only
                      to grant a past-cutoff open thread grace when the user's words plausibly
                      reference it — see `_user_engages_thread`.

    Returns:
        Confirmation string, plus any status changes or refusals.
    """
    path = _tracker_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    existing: dict = {}
    if path.exists():
        try:
            existing = json.loads(path.read_text())
        except json.JSONDecodeError:
            # The write below replaces this file wholesale. Keep the damaged copy first
            # — see _preserve_corrupt; clinical threads live here — and carry what must not
            # be deletable from the last good copy (finding 22, above _LOCK_TIMEOUT).
            _preserve_corrupt(path)
            existing = _recover_from_lastgood()
    else:
        existing = _recover_from_lastgood()

    threads, notices = _clinical_merge_for_write(clinical_threads, existing)

    today = date.today().isoformat()
    still_eligible, newly_expired = _expire_open_threads(
        _normalize_open_threads(existing.get("open_threads")), user_text, today
    )

    prior_expired_open_threads = existing.get("expired_open_threads") or []
    if not isinstance(prior_expired_open_threads, list):
        prior_expired_open_threads = []

    # An archived thread does not silently walk back into `open_threads` just because its exact
    # text is still present in `incoming` — that is the same "mere presence is not evidence"
    # principle this rework exists to enforce, and it has to apply AFTER archiving too, not only
    # at the moment a thread crosses the cutoff. Without this, a thread archived this very call
    # would immediately re-enter through `_merge_open_threads` treating its now-unmatched text as
    # a brand-new thread (stamped today) — undoing the drop in the same write that made it, and
    # on a caller that keeps resending identical text, reproducing the original incident exactly
    # one write later every time. Only the same two signals that grant grace before archiving can
    # bring a thread back afterwards: the user engaging it, or the caller sending genuinely
    # different content.
    #
    # [DB-0814-02, 2026-09-05] That last clause used to read "different wording", and matched on
    # exact text — which made this filter as defeatable as the birthdate carry-forward it mirrors.
    # A one-word rewrite of a thread archived seconds earlier walked straight back into
    # `open_threads` stamped today, which is the immortality bug wearing a different hat. Both
    # sides now use the same anchor-set identity, so a thread stays archived until the USER brings
    # it up.
    #
    # [Stage 2 #4, 2026-11-23] A CAP-archived entry (`reason: "cap"`) is held to two limits that
    # expiry-archived entries are not: it blocks only for `_OPEN_THREAD_EXPIRY_DAYS` from
    # `capped_on` (after that it stays in the archive, inert), and it is never matched against a
    # thread that is still open on disk — capping one of two related threads must not silently
    # remove its sibling. It blocks an exact re-send of itself and a NEW lookalike thread only.
    archived_keys: list[frozenset[str]] = []
    capped_keys: list[frozenset[str]] = []
    capped_texts: set[str] = set()
    for t in list(prior_expired_open_threads) + list(newly_expired):
        if not (isinstance(t, dict) and t.get("text")):
            continue
        if t.get("reason") == "cap":
            if _cap_block_live(t.get("capped_on")):
                capped_keys.append(_anchor_tokens(t["text"]))
                capped_texts.add(t["text"])
            continue
        archived_keys.append(_anchor_tokens(t["text"]))
    # A thread still open is exempt from the cap filter whether it is re-sent verbatim or
    # REWORDED (Fable diff review): a rewording of an open sibling is that sibling, and it
    # inherits its date through `_carried_added` in `_merge_open_threads` as usual.
    open_now = {t.get("text") for t in still_eligible if t.get("text")}
    open_keys = [_anchor_tokens(t["text"]) for t in still_eligible if t.get("text")]

    def _text_of(item) -> str:
        return str((item.get("text") if isinstance(item, dict) else item) or "").strip()

    def _is_archived(text: str) -> bool:
        key = _anchor_tokens(text)
        if any(_same_thread(key, k) for k in archived_keys):
            return True
        if text in open_now:
            return False
        if text in capped_texts:          # an exact re-send of a capped thread stays out
            return True
        if any(_same_thread(key, k) for k in open_keys):
            return False
        return any(_same_thread(key, k) for k in capped_keys)

    filtered_incoming = [
        item for item in (open_threads or [])
        if not _is_archived(_text_of(item)) or _user_engages_thread(_text_of(item), user_text)
    ]

    # Task ledger (archive/plans/task_ledger_plan_2026-10-23.md § 5 row 3): a thread that
    # names a task by its id, where that task is now done, dismissed or moot, is dropped
    # here and logged as `closed_task` — a LINKED copy is the one case code acts on. A thread
    # that merely sounds like a closed task is left alone; load_recent_context annotates it
    # instead, because a word match can be wrong and a silent removal would hide something.
    closed_task_drops: list[str] = []
    try:
        from tools.obligations import consult as _ledger_consult, consult_index as _ledger_index
        _closed = [e for e in _ledger_index() if e["terminal"]]
    except Exception as exc:  # noqa: BLE001 — the tracker is on the response path
        logger.warning(f"[context_tracker] task ledger unavailable: {exc}")
        _closed = []
    if _closed:
        _kept = []
        for item in filtered_incoming:
            hit = _ledger_consult(_text_of(item), _closed)
            if hit and hit["linked"]:
                closed_task_drops.append(_text_of(item))
                continue
            _kept.append(item)
        filtered_incoming = _kept

    stamped_open_threads = _merge_open_threads(filtered_incoming, still_eligible, user_text)
    stamped_open_threads, capped_now = _cap_open_threads(stamped_open_threads, user_text, today)

    expired_open_threads = prior_expired_open_threads
    if newly_expired:
        expired_open_threads = expired_open_threads + newly_expired
    if capped_now:
        expired_open_threads = expired_open_threads + capped_now
    if len(expired_open_threads) > _EXPIRED_OPEN_THREADS_CAP:
        expired_open_threads = expired_open_threads[-_EXPIRED_OPEN_THREADS_CAP:]

    held, newly_dropped_held = _merge_held_items(held_items, existing.get("held_items"), today)
    if held is None:                       # key absent: the stored list, exactly as it was
        held = existing.get("held_items") if isinstance(existing.get("held_items"), list) else []
    dropped_held = existing.get("dropped_held_items")
    dropped_held = list(dropped_held) if isinstance(dropped_held, list) else []
    if newly_dropped_held:
        dropped_held = (dropped_held + newly_dropped_held)[-_DROPPED_HELD_CAP:]

    tracker = {
        "last_session": today,
        "open_threads": stamped_open_threads,
        "patterns": patterns,
        "follow_ups": follow_ups,
        "held_items": held,
        "clinical_threads": threads,
        "expired_open_threads": expired_open_threads,
    }
    if dropped_held:
        tracker["dropped_held_items"] = dropped_held

    # [DB-0809-02] This dict is rebuilt from scratch every turn, so any key not named above is
    # erased by the next ordinary write. The asked-state and scheduled-run bookkeeping are
    # written by other functions in this module and must survive that — without this the ask
    # counts would reset several times an hour and the same question would go out again on the
    # next job, which is the exact behaviour the feature removes.
    for _key in _CARRIED_KEYS:
        if _key in existing:
            tracker[_key] = existing[_key]

    _write_raw(tracker)

    # [DB-0814-02] The audit line, beside the file it describes. `removed` is the third
    # category and is not the same as `expired`: a thread the model simply stopped sending
    # leaves under replace-semantics without ever reaching the cutoff, and reading those two
    # as one number is what would make "expiry never fires" invisible all over again.
    _before = {t.get("text") for t in _normalize_open_threads(existing.get("open_threads"))
               if t.get("text")}
    _after = {t.get("text") for t in stamped_open_threads if t.get("text")}
    _expired_now = [t.get("text") for t in newly_expired if t.get("text")]
    # [DB-0814-02, 2026-09-05] `reworded` is ADDED alongside the original three, never folded into
    # them — collapsing categories here is what hid a dead expiry for 20 days. It names the threads
    # that arrived as new text and inherited an older birthdate, i.e. the Synthesizer restating
    # something it already had. Those still appear in `added`/`removed` as the raw text delta they
    # are; this field is what lets a future read tell "the list churned" from "a thread is aging".
    _reworded = sorted(
        t["text"] for t in stamped_open_threads
        if t.get("text") and t["text"] not in _before and t.get("added") not in (None, today)
    )
    _capped_texts = [t.get("text") for t in capped_now if t.get("text")]
    _append_audit(
        added=sorted(_after - _before),
        removed=sorted(_before - _after - set(_expired_now) - set(closed_task_drops)
                       - set(_capped_texts)),
        expired=_expired_now,
        open_count=len(stamped_open_threads),
        reworded=_reworded,
        closed_task=sorted(set(closed_task_drops)),
        capped=sorted(set(_capped_texts)),
    )

    msg = f"Context tracker updated ({path})"
    if notices:
        msg += "\nClinical threads: " + "; ".join(notices)
    return msg


# ---------------------------------------------------------------------------
# Tool schemas
# ---------------------------------------------------------------------------

READ_CONTEXT_TRACKER_SCHEMA = {
    "name": "read_context_tracker",
    "description": (
        "Read the Diarist's session context from the last session: open threads, "
        "patterns noticed, things to follow up on, and the date of the last session. "
        "Call this at the start of every session to orient yourself before responding."
    ),
    "input_schema": {
        "type": "object",
        "properties": {},
        "required": [],
    },
}

WRITE_CONTEXT_TRACKER_SCHEMA = {
    "name": "write_context_tracker",
    "description": (
        "Add findings to the tracker's patterns, and record or update clinical threads "
        "(merge, never delete). Open threads, follow-ups and held items are kept by the "
        "session and are not changed by this tool. Keep entries brief — one sentence each. "
        "If a clinical flag fired this session, record it in clinical_threads and move it "
        "to 'watch' once you have surfaced it and the user has responded."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "open_threads": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "Things mentioned that weren't resolved or need follow-up, as plain "
                    "sentences — the tracker stamps each with an open date itself, so do not "
                    "include a date here. "
                    "E.g. 'bookstore P&L review coming Thursday', "
                    "'Cato chapter structure still unresolved'."
                ),
            },
            "patterns": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "Recurring observations worth noting. "
                    "E.g. 'writing stalls when sleep under 6 hours'."
                ),
            },
            "follow_ups": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "Specific questions to ask next session. "
                    "E.g. 'ask how the Cato chapter went'."
                ),
            },
            "held_items": {
                "type": "array",
                "items": {"type": "string"},
                "description": (
                    "Things the Synthesizer chose not to surface yet but must not lose. "
                    "Each entry must state WHAT was held and WHY. "
                    "E.g. 'Held: SLEEP_POOR flag — user was already stressed, surface when mood lifts'. "
                    "Items held across multiple sessions without surfacing should be escalated."
                ),
            },
            "clinical_threads": {
                "type": "array",
                "description": (
                    "Open clinical concerns and their lifecycle state. Merge semantics, not "
                    "replace: a thread you omit is carried forward unchanged, so send only "
                    "the ones whose status you are changing. Set 'watch' once a concern has "
                    "been surfaced and the user has responded to it — a thread left 'active' "
                    "will keep dominating responses to unrelated messages. CLINICAL_CONCERN "
                    "threads cannot be set to 'resolved'; that write is refused and kept as "
                    "'watch'."
                ),
                "items": {
                    "type": "object",
                    "properties": {
                        "flag": {
                            "type": "string",
                            "description": (
                                "The flag as the specialist emitted it, e.g. "
                                "'CLINICAL_CONCERN: SUICIDAL_IDEATION', "
                                "'MEDICATION_MISSED_CRITICAL', 'CAREER_CRISIS'."
                            ),
                        },
                        "status": {
                            "type": "string",
                            "enum": ["active", "watch", "resolved"],
                            "description": (
                                "active = address in this response; watch = surfaced and "
                                "acknowledged, carry silently and re-open only on new "
                                "evidence; resolved = closed (non-clinical flags only)."
                            ),
                        },
                        "note": {
                            "type": "string",
                            "description": "One sentence: what the concern is and where it stands.",
                        },
                    },
                    "required": ["flag", "status"],
                },
            },
        },
        "required": ["patterns"],
    },
}


# ---------------------------------------------------------------------------
# Reader for other modules
# ---------------------------------------------------------------------------

def read_tracker_file(persona: str | None = None, *, strict: bool = False) -> dict | None:
    """context.json exactly as stored, for a caller that reads it directly (the per-turn context
    block). persona None is the bound persona.

    Unlike `_read_raw` this does NOT recover from `.lastgood`: a missing file is None, not a
    recovered tracker. None also when the file is not a JSON object or (non-strict) cannot be
    read / parsed; strict=True raises OSError / ValueError for an unreadable or invalid file."""
    from tools.store_files import read_json_file
    path = _tracker_path() if persona is None else persona_data_dir(persona) / "context.json"
    data = read_json_file(path, strict=strict)
    return data if isinstance(data, dict) else None
