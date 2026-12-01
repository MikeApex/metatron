"""
tools/horizon.py — a horizon finding is put to the user once, and only once.

`[DB-0822-09]`. On 2026-09-02 the `logistics` specialist did its job exactly right: it read
the inbox, judged a concert-ticket confirmation to be worth Mike's attention, and
attached the coordination legs (travel, transit, pre-show dining near Troxy). It emitted all
of that as `HORIZON_ITEMS` in a 536-token package. The Synthesizer received 21,630 input
tokens including that package and replied with 177: *"Your focus window remains clear for the
Apex migration delivery, Mike."* The item never reached him, in any run, that day.

That is the second instruction-side fix for this behaviour to ship and not fire, so the report
moves out of the model's discretion — the same reasoning `enforce_pending_receipt` records.

**WHAT THIS MODULE DOES NOT DO: decide what is interesting.** That judgement is made upstream
by `logistics`, which reads the mail and knows the calendar, and it stays there. Measured
across the three runs where specialist output survives in the traces (2026-08-29, 08-30,
09-02), that judgement is sound: eight findings, zero junk. This module only answers a
question code *can* answer — **has the user already been told this?** — and that answer is
what makes guaranteed delivery safe rather than a daily false alarm.

**Why the ledger is load-bearing rather than a refinement.** The same three runs:

    08-29 10:31   dental · comedy night · Oakfield School socials
    08-30 20:46   dental · comedy night
    09-02 11:37   comedy night · a concert · Oakfield School

comedy night appears in all three; the dental appointment in two. Delivering horizon items
without a record of what was already said would have told Mike about the same comedy show
every day until 13 September — turning a silent drop into a groundhog day, which is the
`[DB-0822-06]` carried-state failure through a new channel and strictly worse than the bug it
replaces. The Synthesizer's dropping was doing double duty: it was the fault *and* the noise
filter. Removing the fault means supplying the filter deliberately.

**Identity, not similarity.** Two findings are the same finding when they share a date and a
venue. That is a key comparison, not a semantic judgement — deliberately so, because the
adjacent `[DB-0827-07]` was closed to keep guessing of that kind out of this codebase. Prose
could not support it: across the three runs the same show was written *"Comedy
night: September 13th at 9:30 PM at The Grand Theatre"* and *"Comedy night: Laughs
at The Grand Theatre — Sunday, September 13, 2026 at 9:30 PM"*, which no title match
survives. `logistics.md` now emits the fields separately for exactly this reason.

**Discharge.** An item is offered until the user engages with it or `_MAX_OFFERS` sessions have
carried it, whichever comes first. One offer would reproduce the original bug the first time a
Synthesizer dropped it; unlimited offers would reproduce the repetition above. Engagement is
`tools/context_tracker._user_engages_thread`, the content-word overlap already used to keep an
open thread alive when the user's own turn touches it.
"""

from __future__ import annotations

import fcntl
import json
import logging
import os
import re
import threading
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

from core.persona import persona_data_dir, resolve_persona

logger = logging.getLogger(__name__)

_LOCK = threading.RLock()
# Across processes too (goal–task network plan § 10 R1): the server files findings and charges
# offers on user turns while the scheduler's tick now stamps prep tasks onto them. Same shape as
# tools/obligations.py `_store_lock`: the fcntl lock is taken once per outermost entry.
_FLOCKS: dict[str, list] = {}


@contextmanager
def _locked(persona: str | None = None):
    with _LOCK:
        path = _store_path(persona)
        key = str(path)
        held = _FLOCKS.get(key)
        if held:
            held[1] += 1
            try:
                yield
            finally:
                held[1] -= 1
            return
        fh = open(path.with_name(path.name + ".lock"), "a+")
        try:
            fcntl.flock(fh, fcntl.LOCK_EX)
            _FLOCKS[key] = [fh, 1]
            try:
                yield
            finally:
                _FLOCKS.pop(key, None)
                try:
                    fcntl.flock(fh, fcntl.LOCK_UN)
                except OSError:
                    pass
        finally:
            fh.close()

# How many sessions may carry an undelivered finding before it is written off. Two, not one,
# because a single offer is what the Synthesizer already failed at on 09-02; and not more,
# because the whole hazard this module exists to bound is repetition. A finding still unsaid
# after two sessions is one the model has judged not worth the room twice, and pressing it a
# third time is nagging.
_MAX_OFFERS = 2

# Both head-layer agents load context inside one exchange; this collapses those two reads
# into a single offer. Longer than a session, shorter than the gap between two.
_OFFER_WINDOW_SECONDS = 300

# How near a finding must be to speak for itself. One, so "today and tomorrow" — Mike's own
# boundary, 2026-09-05, chosen over the three days first proposed to him. Anything further out
# needs a reason (`_due_now`): a deadline, or a precursor falling inside this same window.
_NEAR_DAYS = 1

# Findings whose date has passed are dropped rather than delivered (see `_is_past`): telling
# the user about a concert the morning after it happened is the staleness this system keeps
# failing at. `kind` is carried for the model's benefit and deliberately not validated — an
# unrecognised value is not worth discarding a real finding over.

# Punctuation and case vary run to run ("The Grand Theatre" / "the grand theatre,
# London"); the leading article does too. Normalised for the key only — the stored text the
# user sees is never rewritten.
_NON_WORD_RE = re.compile(r"[^a-z0-9]+")
_LEADING_ARTICLE_RE = re.compile(r"^(the|a|an)\s+")


def _store_path(persona: str | None = None) -> Path:
    directory = persona_data_dir(persona) / "horizon"
    directory.mkdir(parents=True, exist_ok=True)
    return directory / "ledger.json"


def _read(persona: str | None = None) -> dict:
    path = _store_path(persona)
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[horizon] ledger unreadable, starting empty: {exc}")
        return {}


def _write(data: dict, persona: str | None = None) -> None:
    path = _store_path(persona)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}.{threading.get_ident()}")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False))
    tmp.replace(path)


def _norm(text: str) -> str:
    """Normalise to a sorted set of content tokens.

    A **set**, not a string, and that is what makes the key survive real data. The same venue
    was written "The Grand Theatre" by one run and "the grand theatre, London" by
    another; as strings those differ, as token sets they are both {grand, theatre}. A
    trailing city qualifier, a repeated word and a stray comma all vanish, while genuinely
    different venues stay different — {troxy, london} is not {london}, so a finding at Troxy
    is never merged with one that says only "London".
    """
    lowered = (text or "").strip().lower()
    lowered = _LEADING_ARTICLE_RE.sub("", lowered)
    tokens = {t for t in _NON_WORD_RE.sub(" ", lowered).split() if t}
    return " ".join(sorted(tokens))


def item_key(item: dict) -> str:
    """The identity of a finding: its date and its venue.

    Falls back to the title only when there is no venue — an undated, unvenued finding has
    nothing stable to key on, and two of those with the same title are the same finding by
    the only evidence available. Never falls back to `detail`, which is the sentence most
    likely to be rewritten between runs.
    """
    date_part = _norm(str(item.get("date") or ""))
    venue_part = _norm(str(item.get("venue") or ""))
    anchor = venue_part or _norm(str(item.get("title") or ""))
    return f"{date_part}|{anchor}"


def _valid(item) -> bool:
    """A finding the ledger can hold. Rejects rather than repairs: a malformed item is the
    specialist's output to fix, and silently coercing one would put an invented date into a
    record whose whole purpose is being trustworthy about dates."""
    if not isinstance(item, dict):
        return False
    if not str(item.get("title") or "").strip():
        return False
    raw_date = str(item.get("date") or "").strip()
    if raw_date:
        try:
            date.fromisoformat(raw_date)
        except ValueError:
            return False
    raw_by = str(item.get("precursor_by") or "").strip()
    if raw_by:
        try:
            date.fromisoformat(raw_by)
        except ValueError:
            return False
    return item_key(item).strip(" |") != ""


def invalid_items(items: list) -> list:
    """The items `record()` counts as `invalid` — by the same check — so the caller can record
    what was rejected (core/orchestrator._file_horizon_items writes HORIZON_BLOCK_UNPARSED)."""
    return [i for i in (items or []) if not _valid(i)]


def _is_past(item: dict, today: date | None = None) -> bool:
    raw = str(item.get("date") or "").strip()
    if not raw:
        return False
    try:
        return date.fromisoformat(raw) < (today or date.today())
    except ValueError:
        return False


def record(items: list, persona: str | None = None) -> dict:
    """File this run's findings. Returns {"new": n, "known": n, "invalid": n}.

    A finding already in the ledger is *not* reset — that is the entire point. Its stored
    text is refreshed, because a later run's wording usually carries more detail (the 09-02
    a concert entry gained its ticket provenance), but its offer count and delivery state
    carry forward untouched.
    """
    tally = {"new": 0, "known": 0, "invalid": 0}
    if not items:
        return tally

    persona = resolve_persona(persona)
    now = datetime.now().isoformat(timespec="seconds")
    closed_tasks = [e for e in _ledger_index(persona) if e["terminal"]]
    with _locked(persona):
        data = _read(persona)
        for item in items:
            if not _valid(item):
                tally["invalid"] += 1
                continue
            if _is_past(item):
                # Not counted as new: there is nothing to tell the user about a date that
                # has gone by, and filing it would only give it two offers it cannot use.
                tally["known"] += 1
                continue
            if _is_todo(item) and _ledger_hit(item, closed_tasks):
                # The task ledger already records this one done (plan § 5 row 5): the
                # 10-22 inbox scan re-read the clinic's email and re-filed intake forms
                # submitted two days earlier. Counted as known, never filed.
                tally["known"] += 1
                continue
            key = item_key(item)
            existing = data.get(key)
            if existing:
                existing["item"] = item
                existing["last_seen"] = now
                tally["known"] += 1
            else:
                data[key] = {
                    "item": item,
                    "first_seen": now,
                    "last_seen": now,
                    "offers": 0,
                    "delivered_at": None,
                }
                tally["new"] += 1
        _write(data, persona)
    return tally


def _due_now(item: dict, today: date | None = None) -> bool:
    """Whether an undelivered finding has earned *this* exchange, or should wait for one
    nearer the day.

    Mike's correction, 2026-09-05: *"you're looking ahead too far in the future... only items
    with precursors, deadlines, or other reasons get highlighted deeply in advance."* Until
    this gate existed there was none — `context_block()` served every undelivered item at any
    distance and told the Synthesizer not to judge whether to mention them, so a hotel that
    was always a *maybe* was pressed on him alongside things happening that day.

    Four ways through, and they are his four:

    - **Today or tomorrow.** The near window is the default reason to speak.
    - **A deadline**, at any distance. A date that bites is worth the advance notice; that is
      what makes it a deadline rather than an event.
    - **A precursor falling today or tomorrow** — the thing that must happen *now* for a
      distant thing to work. The mover's claim is the shape: deadline the 9th, packet in
      Monday's post. The date that earns the mention is the posting, not the deadline.
    - **Undated.** Nothing to measure, so nothing to hold it on.

    A held finding is not discarded and is not charged an offer (`context_block` filters
    before `_charge_offers`) — it keeps its full `_MAX_OFFERS` for when it comes near. That
    is the difference between quieter and lossier, and it is the whole reason the gate sits
    at the point of service rather than at filing.
    """
    today = today or date.today()
    raw = str(item.get("date") or "").strip()
    if not raw:
        return True
    try:
        when = date.fromisoformat(raw)
    except ValueError:
        return True
    if (when - today).days <= _NEAR_DAYS:
        return True
    if str(item.get("kind") or "").strip().lower() == "deadline":
        return True
    raw_by = str(item.get("precursor_by") or "").strip()
    if raw_by:
        try:
            return (date.fromisoformat(raw_by) - today).days <= _NEAR_DAYS
        except ValueError:
            return True
    return False


# --- The task ledger's view of a finding (plan § 5 row 5) ----------------------------------
# Only to-do-shaped findings consult it. An EVENT is not a task even when a task is about it:
# booking Matty's swim class being done says nothing about the class itself, which still
# happens and is still worth knowing about. A deadline or an errand IS the to-do, so one the
# ledger already carries — open (the Tasks block shows it) or closed — is not raised twice.
_TODO_KINDS = {"deadline", "errand", ""}


def _is_todo(item: dict) -> bool:
    return str(item.get("kind") or "").strip().lower() in _TODO_KINDS


def _ledger_index(persona: str | None) -> list[dict]:
    try:
        from tools.obligations import consult_index
        return consult_index(persona)
    except Exception as exc:  # noqa: BLE001 — a ledger fault must not cost a finding
        logger.warning("[horizon] task ledger unavailable: %s", exc)
        return []


def _ledger_hit(item: dict, index: list[dict]) -> dict | None:
    if not index:
        return None
    from tools.obligations import consult
    text = " ".join(str(item.get(k) or "") for k in ("title", "detail"))
    return consult(text, index)


def _undelivered(data: dict, today: date | None = None,
                 gate: bool = True, ledger: list[dict] | None = None) -> list[tuple[str, dict]]:
    rows = []
    for key, row in data.items():
        if row.get("delivered_at"):
            continue
        if (row.get("offers") or 0) >= _MAX_OFFERS:
            continue
        item = row.get("item") or {}
        if _is_past(item, today):
            continue
        if ledger and _is_todo(item) and _ledger_hit(item, ledger):
            continue
        if gate and not _due_now(item, today):
            continue
        rows.append((key, row))
    # Soonest first: a thing happening this week matters more than one in October.
    rows.sort(key=lambda kv: (str((kv[1].get("item") or {}).get("date") or "9999-12-31"),
                              kv[0]))
    return rows


def context_block(persona: str | None = None, uncapped: bool = False) -> str:
    """The head layer's horizon block. "" when nothing is waiting.

    Registered in `core/orchestrator.load_recent_context()` alongside obligations, confirm,
    intake and the rest. Like `crm_sweep`'s, it carries its own delivery instruction rather
    than relying on one in `synthesizer.md`: that file is 44KB, its own audit named
    length-versus-adherence as the failure mode, and the rule this replaces was added on
    2026-08-29 and did not fire on its first live test.

    **An offer is counted here, when the item is actually served, and nowhere else.** The
    obvious alternative — counting once per turn from the pipeline's close-out — silently
    burns a chance: a finding is filed by `logistics` partway through the turn, long after
    this block was built, so it would be charged for an offer the user never saw. Counting at
    the point of service cannot make that mistake. The window collapses the two head-layer
    reads of one session (coordinator and synthesizer both load context) into a single offer.
    """
    try:
        persona = resolve_persona(persona)
        ledger = _ledger_index(persona)
        if capped() and not uncapped:
            # M2 (plan § 12, Mike 2026-11-18): new findings share the day plan's Important cap,
            # so the plan's block carries them — ranked, capped and charged there
            # (`new_findings` / `charge`). This block steps aside rather than deliver them all.
            return ""
        with _locked(persona):
            data = _read(persona)
            rows = _undelivered(data, ledger=ledger)
            if rows and _charge_offers(data, [key for key, _ in rows]):
                _write(data, persona)
        if not rows:
            return ""

        lines = []
        for _key, row in rows:
            item = row.get("item") or {}
            when = str(item.get("date") or "").strip() or "no date"
            where = str(item.get("venue") or "").strip()
            detail = str(item.get("detail") or "").strip()
            lines.append(
                f"- {item.get('title')} — {when}"
                + (f", {where}" if where else "")
                + (f". {detail}" if detail else ""))

        return (
            "[HORIZON — findings the user has NOT yet been told about. Each has been checked "
            "against a record of what has already been raised, so nothing here is a repeat "
            "and none of it needs hedging as 'you may already know'. Put these to the user "
            "in this exchange, in your own voice and wherever they sit naturally — one line "
            "each is usually enough, and the detail is there if they pick it up. Judge the "
            "placement and the wording; do not judge whether to mention them. Never present "
            "this as a list you were handed.]\n" + "\n".join(lines))
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[horizon] context block failed: {exc}")
        return ""


def _digest(persona: str | None, lo: date, hi: date, header: str) -> str:
    """A read-only digest of findings dated in [lo, hi], **ignoring delivery state**. "" when
    the window is empty.

    Used by `week_block`. (`review_block`, its evening twin, was replaced by `prep_items` on
    2026-10-30.) The important part is what this does NOT do: it never writes. No offer is charged, nothing is marked delivered, the ledger is not
    reopened for writing at all. A digest is a re-reading, not a raising — so a finding still
    awaiting its first proper mention keeps that status and `context_block()` will still serve
    it in the ordinary way.

    That read-only property is the whole safety argument for suspending raise-once here, and it
    is asserted by test rather than left to inspection.
    """
    try:
        persona = resolve_persona(persona)
        with _LOCK:
            data = _read(persona)

        rows = []
        for row in data.values():
            item = row.get("item") or {}
            raw = str(item.get("date") or "").strip()
            if not raw:
                continue
            try:
                when = date.fromisoformat(raw)
            except ValueError:
                continue
            if not (lo <= when <= hi):
                continue
            rows.append((when, item))
        if not rows:
            return ""

        rows.sort(key=lambda r: (r[0], str(r[1].get("title") or "")))
        lines = []
        for when, item in rows:
            where = str(item.get("venue") or "").strip()
            detail = str(item.get("detail") or "").strip()
            # The date is shown only when the window spans more than one day — on a
            # one-day digest every line would carry the same date, which is noise.
            when_part = f" — {when.isoformat()}" if lo != hi else ""
            lines.append(
                f"- {item.get('title')}{when_part}"
                + (f", {where}" if where and when_part else f" — {where}" if where else "")
                + (f". {detail}" if detail else ""))
        return header + "\n" + "\n".join(lines)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[horizon] digest failed: {exc}")
        return ""


def week_block(persona: str | None = None) -> str:
    """The coming week's findings for the weekly review, **delivered ones included**. "" when
    the week is empty.

    Mike's instruction, 2026-09-05: *"Weekly meeting should go over the week's coming
    obligations."* It once had an evening twin for tomorrow (now `prep_items`); it exists for the same
    reason: the proximity gate now holds anything past tomorrow, so without a session that
    deliberately widens the window, a commitment on Friday would not be seen until Thursday.
    **The gate is what makes this necessary — quieting the ordinary turn is only safe if some
    session still takes the long view.**

    Runs Monday morning by Mike's choice, covering today through the next six days.
    """
    today = date.today()
    return _digest(
        persona, today, today + timedelta(days=6),
        "[THE WEEK AHEAD — the weekly review. Everything below falls in the next seven days. "
        "Go through them with the user, including any already raised on an earlier turn: this "
        "is a review of the week, not a bulletin of new things, and the point is that they see "
        "the shape of it in one go. Lead with whatever needs doing soonest or needs something "
        "done first. Some of these may also appear in a block above — those are the same "
        "items, not additional ones, so cover each thing once. Say them in your own voice, "
        "never as a list you were handed.]")


def prep_items(persona: str | None = None, day: date | None = None) -> list[str]:
    """Findings for `day` that need something done first, **delivered ones included** — the
    paperwork for tomorrow's nursery session, a form to post today for a deadline next week.
    For the evening close (`day` = tomorrow) and the morning brief (`day` = today); "" rows
    never. Rendered by the day plan as Important candidates, not as a block of its own.

    Replaces `review_block` (Mike, 2026-10-30, S2): *"Only tonight, first thing tomorrow, the
    same major event threshold"* supersedes his 2026-09-05 *"run through all of tomorrow's
    events whether previously stated or not."* What that ruling protected is kept: a finding
    that was delivered, or used up its `_MAX_OFFERS`, is still re-read here when it needs
    something done — the 10-28 Red Book lines were exactly that. A finding that only *happens*
    tomorrow is not re-read; the user has it, and the plan's Next and nudges carry the day.

    Read-only, like `_digest`: nothing is charged, nothing marked delivered.
    """
    day = day or date.today()
    today = date.today()
    try:
        persona = resolve_persona(persona)
        with _LOCK:
            data = _read(persona)
        out = []
        for row in data.values():
            item = row.get("item") or {}
            if _prep_carried(row):
                # The plan holds it as a task now — nudged, checked, placed. Important would
                # only repeat it (synth plan § 9 rule 5).
                continue
            try:
                when = date.fromisoformat(str(item.get("date") or "").strip())
            except ValueError:
                when = None
            by = None
            if str(item.get("precursor_by") or "").strip():
                try:
                    by = date.fromisoformat(str(item["precursor_by"]).strip())
                except ValueError:
                    by = None
            # The precursor is the signal, never `detail`: every finding carries a detail
            # (measured on mike's ledger, 2026-10-30), so detail would flag every event.
            pre = str(item.get("precursor") or "").strip()
            if not pre or pre.lower() in ("none", "n/a", "no", "-"):
                continue
            if when is not None and when < today:
                continue
            due_by = by if by is not None else when
            if due_by is None or not (today <= due_by <= day):
                continue
            where = str(item.get("venue") or "").strip()
            out.append(f"{pre} — for {item.get('title')}"
                       + (f" ({when.isoformat()})" if when and when != day else "")
                       + (f", {where}" if where else "")
                       + f", by {due_by.isoformat()}")
        return sorted(out)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[horizon] prep items failed: {exc}")
        return []


def _flag(name: str) -> bool:
    try:
        from tools.day_plan_config import flag
        return flag(name)
    except Exception:  # noqa: BLE001
        return False


def capped() -> bool:
    """M2 is live: the day plan is built and read by the Synthesizer, and `horizon_cap` is on.
    Any of the three off restores the old block, which delivers every finding at once."""
    return _flag("horizon_cap") and _flag("build") and _flag("synth_reads_plan")


def _line(item: dict) -> str:
    when = str(item.get("date") or "").strip() or "no date"
    where = str(item.get("venue") or "").strip()
    detail = str(item.get("detail") or "").strip()
    return (f"{item.get('title')} — {when}" + (f", {where}" if where else "")
            + (f". {detail}" if detail else ""))


def new_findings(persona: str | None = None) -> list[dict]:
    """Undelivered findings that have earned this exchange (`_due_now`), soonest first, with
    nothing charged — the day plan ranks them into Important and charges only those it shows
    (`charge`). A held one keeps both its offers (plan § 12 M2)."""
    try:
        persona = resolve_persona(persona)
        ledger = _ledger_index(persona)
        data = _read(persona)
        return [{"key": key, "text": _line(row.get("item") or {}),
                 "date": str((row.get("item") or {}).get("date") or "")[:10]}
                for key, row in _undelivered(data, ledger=ledger)]
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[horizon] new findings failed: {exc}")
        return []


def charge(keys: list[str], persona: str | None = None) -> None:
    """One offer for each finding the day plan actually showed."""
    if not keys:
        return
    try:
        persona = resolve_persona(persona)
        with _locked(persona):
            data = _read(persona)
            if _charge_offers(data, keys):
                _write(data, persona)
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[horizon] charge failed: {exc}")


# --- Prep tasks (goal–task network plan § 4.7, § 10 R2) ------------------------------------
# The day plan's tick turns a finding's precursor into a task (tools/day_plan.py
# `_prep_sweep`). These two stamp the outcome on the findings, so a converted one is not
# repeated under Important and a refused one is never retried every five minutes (A8).

_NO_PRECURSOR = ("", "none", "n/a", "no", "-")


def precursor_of(item: dict) -> str:
    pre = str(item.get("precursor") or "").strip()
    return "" if pre.lower() in _NO_PRECURSOR else pre


def rows(persona: str | None = None) -> dict:
    """The ledger as stored, read-only."""
    return _read(resolve_persona(persona))


def stamp_prep(keys: list[str], persona: str | None = None, task_id: str | None = None,
               refused: str | None = None) -> None:
    persona = resolve_persona(persona)
    now = datetime.now().isoformat(timespec="seconds")
    with _locked(persona):
        data = _read(persona)
        changed = False
        for key in keys:
            row = data.get(key)
            if row is None:
                continue
            if task_id:
                row["prep_task_id"] = task_id
                row.pop("prep_refused", None)
            elif refused:
                row["prep_refused"] = {"at": now, "reason": refused[:160]}
            else:
                row.pop("prep_task_id", None)
            changed = True
        if changed:
            _write(data, persona)


def _prep_carried(row: dict) -> bool:
    """Whether the plan carries this finding's precursor now — its prep task is open, done, or
    dropped by the user. Only while `prep_tasks` is on: off, every precursor is said again (A3).
    A refused open, or a prep closed because the flag went off, is not carried."""
    tid = row.get("prep_task_id")
    if not tid or not _flag("prep_tasks"):
        return False
    try:
        from tools.obligations import _find, _load
        t = _find(_load(), tid)
    except Exception:  # noqa: BLE001
        return False
    if not t:
        return False
    return t.get("status") in ("open", "done", "dismissed")


def _charge_offers(data: dict, keys: list[str], now: datetime | None = None) -> bool:
    """Count one offer against each key, unless it was already counted this session.

    Returns True when anything changed. The window exists because `context_block()` runs once
    for the Coordinator and again for the Synthesizer inside a single exchange; charging both
    would halve every finding's real chances. Anything longer than a session and shorter than
    the gap between them works — the failure direction of too long is *more* chances, which is
    the safe one.
    """
    now = now or datetime.now()
    changed = False
    for key in keys:
        row = data.get(key)
        if row is None:
            continue
        last = row.get("last_offered_at")
        if last:
            try:
                if (now - datetime.fromisoformat(last)).total_seconds() < _OFFER_WINDOW_SECONDS:
                    continue
            except (TypeError, ValueError):
                pass
        row["offers"] = (row.get("offers") or 0) + 1
        row["last_offered_at"] = now.isoformat(timespec="seconds")
        changed = True
    return changed


def mark_engaged(user_text: str | None, persona: str | None = None) -> int:
    """Discharge every finding the user's own turn engages with. Returns how many.

    `user_text` must come from the user's message and never from anything the system
    generated — the same origin guarantee `_user_engages_thread` is documented under, and the
    reason the scheduler's own check-in prompt cannot silently discharge a finding it happens
    to word similarly.
    """
    if not user_text:
        return 0
    try:
        from tools.context_tracker import _user_engages_thread

        persona = resolve_persona(persona)
        now = datetime.now().isoformat(timespec="seconds")
        with _locked(persona):
            data = _read(persona)
            hit = 0
            for key, row in data.items():
                if row.get("delivered_at"):
                    continue
                item = row.get("item") or {}
                text = " ".join(str(item.get(f) or "") for f in ("title", "venue", "detail"))
                if _user_engages_thread(text, user_text):
                    row["delivered_at"] = now
                    hit += 1
            if hit:
                _write(data, persona)
            return hit
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"[horizon] mark_engaged failed: {exc}")
        return 0


# ---------------------------------------------------------------------------
# The tool — how findings actually arrive
# ---------------------------------------------------------------------------
#
# Live-tested 2026-09-03, after the template-slot version deployed: `logistics` emitted no
# `HORIZON_ITEMS:` line at all — not malformed, absent — returning conversational markdown
# with none of its documented output format, no `ACTIONS TAKEN:` and no `FLAGS:` either. The
# same agent on the same model had emitted the full structured block the day before. Output
# format adherence varies run to run, so a template slot is not a channel: it is a request.
#
# A tool call is structured by construction. It cannot be quietly replaced by prose, its
# arguments cannot be malformed and silently ignored, and a refusal is visible. That is
# already this codebase's answer wherever a relay must not be lost — `write_quality_event`,
# `open_task` — and it is what `.claude/rules/agent-files.md` means by a named tool
# being a specification rather than a suggestion.
#
# The prose parser in core/orchestrator.py is kept as a second channel rather than removed:
# it costs one substring check per specialist output, and a run that does emit the block
# should not have its findings dropped for using the older route. Both land in the same
# ledger, and `record()` dedupes by key, so a finding arriving twice is filed once.


def record_horizon_item(title: str, date: str = "", venue: str = "",
                        kind: str = "", detail: str = "",
                        precursor: str = "", precursor_by: str = "") -> str:
    """File one horizon finding. Called by the specialist, once per finding.

    Deliberately one call per item rather than a list: a model that has to assemble a JSON
    array is back to emitting a structure it can get wrong, which is the failure this tool
    exists to route around. Repeating a small call is the reliable shape.

    `precursor`/`precursor_by` added 2026-09-05. They are what let a distant finding earn an
    early mention without re-opening the door to every distant finding earning one — see
    `_due_now`. Both are optional and most findings have neither; filing is unchanged for
    them.
    """
    item = {"title": title, "date": date, "venue": venue, "kind": kind, "detail": detail,
            "precursor": precursor, "precursor_by": precursor_by}
    if not _valid(item):
        # Stated plainly so the model can correct itself on the next call. `date` is the
        # field that goes wrong, and it must never be guessed at on the model's behalf —
        # the whole ledger turns on it being real.
        return ("Not filed: a horizon item needs a non-empty `title`, and `date` must be "
                "YYYY-MM-DD or empty — never a phrase like 'next Tuesday'. Nothing was "
                "recorded; call again with the corrected fields.")
    if _is_past(item):
        return (f"Not filed: {date} has already passed, so there is nothing to warn the "
                f"user about. This is not an error.")

    tally = record([item])
    if tally["new"]:
        return f"Filed: {title}. The user has not been told about this one yet."
    return (f"Already on file: {title}. It has been recorded before, so it will not be "
            f"raised with the user again. Nothing further is needed.")


RECORD_HORIZON_ITEM_SCHEMA = {
    "name": "record_horizon_item",
    "description": (
        "File one upcoming thing the user should be told about — an event, appointment, "
        "booking, deadline, errand or opportunity you found while scanning. Call it once "
        "per finding, as you find them. The system tracks which findings the user has "
        "already been told about and raises each one exactly once, so call this for "
        "everything you judge worth their attention and never skip an item because it "
        "might have been mentioned before — that check is not yours to make. Filing is "
        "not telling: what reaches the user is decided downstream."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {
                "type": "string",
                "description": "What it is, in the user's terms. No reference numbers or ids.",
            },
            "date": {
                "type": "string",
                "description": (
                    "The date the thing happens, as YYYY-MM-DD. Use the start date for a "
                    "range. Leave empty if it genuinely has no date — never invent one and "
                    "never write a phrase like 'next Tuesday'."
                ),
            },
            "venue": {
                "type": "string",
                "description": (
                    "Where it happens, if anywhere — a venue or place name. Leave empty "
                    "otherwise. Together with the date this is what identifies the finding, "
                    "so give the venue as plainly as you can."
                ),
            },
            "kind": {
                "type": "string",
                "description": ("One of: event, appointment, booking, deadline, errand, "
                                "opportunity."),
            },
            "detail": {
                "type": "string",
                "description": (
                    "One sentence on what makes this worth the user's attention, including "
                    "anything a coordination check turned up. This is the part they hear."
                ),
            },
            "precursor": {
                "type": "string",
                "description": (
                    "If something must happen in advance for this to work — a form posted, a "
                    "booking made, travel arranged, a thing bought — say what it is, in a few "
                    "words. Leave empty when the finding needs nothing done beforehand, which "
                    "is most of them."
                ),
            },
            "precursor_by": {
                "type": "string",
                "description": (
                    "The last day the precursor can happen, as YYYY-MM-DD. This is what lets "
                    "a distant finding be raised early: it surfaces when this date is near, "
                    "not when the event is. Leave empty if there is no precursor or no real "
                    "cut-off — never invent one, and never write a phrase like 'next week'."
                ),
            },
        },
        "required": ["title"],
    },
}
