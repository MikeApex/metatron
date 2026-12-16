"""
tools/input_journal.py — the input journal: everything a user puts into Metatron, append-only.

Plan: archive/plans/mark3_plan_2026-12-14.md § 4 "Build first" (D19, D47, D57, D58; RS4 in
docs/research/research_data_structure_2026-12-14.md).

    data/personas/<p>/input_journal/<YYYY-MM-DD>.jsonl    one entry per line, mode 600
    data/personas/<p>/input_journal/blobs/<sha256><ext>   an imported file, kept whole

Not `journal/` — that is the Diarist's.

WHY IT EXISTS. It is the save point's guarantee (D47, amended by D58): if the data is ever lost
after the save-point tag, the tarball is restored and a Claude Code session reads this journal
from the tag onward and re-enters what matters into Mark 1's stores. So it must hold every input
in a form that session can use, and every deletion and withdrawal, so a revert leaves out what
the user took back. From phase 1.5 every write records the journal id of the input that caused
it, so each entry carries an `id` and the native ids (`ref`) that link it to the stores it fed.

THE RECORD — format v1, from the first entry:

    {"v": 1, "id": "ij_<32 hex>", "ts": "<UTC ISO>", "channel": "...", "kind": "...",
     "test": false, "origin": "user" | "device" | "job:<name>", "ref": {...}, "data": {...}}

`test` is false on every entry today; 2.11's test mode sets it without a format change.

WHAT EACH CHANNEL KEEPS (D19) — one writer function per channel, below, and no caller writes
its own format:

    chat, voice, tap, card, phone   verbatim
    attachment                      the file's pointer and hash (the bytes stay in the attachment
                                    store, which no longer expires — core/attachments.py)
    mail, calendar                  a pointer to the original plus what changed
    whatsapp                        the code-extracted fact only, never the text; tombstoned at
                                    90 days with the store (tools/intake_whatsapp.py RETENTION_DAYS)
    location                        zone changes only — never a coordinate
    contacts                        an imported file, kept whole as a blob
    control                         consent, connection, share-list, pairing and deletion acts

ERASURE IS A REDACTION TOMBSTONE (RS4), NEVER A REWRITE OF HISTORY. A deletion keeps every
matched entry in place — its id, time, channel and kind — and removes its `data` and `ref`,
stamping `redacted: {at, reason, by}`. A `tombstone` entry is then appended naming what was
redacted and why, with no deleted content. So the content is gone from the working record (what
the v2 consent texts promise), and the record still shows that something was said and later
taken back, which is what a revert needs. Until 1.5, matching is by id where the deleting code
has one, otherwise by channel and by the deleted item's own text.

A FAILING WRITE NEVER FAILS THE USER'S TURN. Every public function here catches everything,
logs it at ERROR with the traceback, and returns None. The caller carries on.

Persona: every write resolves its user through `persona_data_dir`, fail-closed like every
per-user path — no persona, no write (and a loud log line).
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import logging
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

from core.persona import persona_data_dir

logger = logging.getLogger(__name__)

FORMAT_VERSION = 1
DIRNAME = "input_journal"

CHANNELS = ("chat", "voice", "attachment", "tap", "card", "phone", "location", "mail",
            "calendar", "whatsapp", "contacts", "control")

# Mirrors tools/intake_whatsapp.py RETENTION_DAYS (W6/V9). Read from there at call time where
# possible; this is the fallback so the journal never keeps WhatsApp longer than the store.
WHATSAPP_RETENTION_DAYS = 90

# An imported contacts file is kept whole only when it is named as one, and not past this size.
CONTACTS_SUFFIXES = (".vcf", ".csv")
BLOB_MAX_BYTES = 20 * 1024 * 1024

# Counted for tests and for the Book's disk line later; a failure is also logged at ERROR.
write_failures = 0


# ---------------------------------------------------------------------------
# Plumbing
# ---------------------------------------------------------------------------

def _now() -> datetime:
    return datetime.now(timezone.utc)


def _root(persona: str | None) -> Path:
    """The user's journal directory. Fail-closed twice: no persona resolves → PersonaError, and
    a persona whose data tree does not exist yet is refused rather than created — the journal
    never brings a user's tree into being (an account becomes a persona at approval, which
    creates it; a stray name on a service call must not, and a test persona's tree created this
    way once made its name read as taken)."""
    base = persona_data_dir(persona)
    if not base.is_dir():
        raise FileNotFoundError(f"no data tree for persona {base.name!r}; "
                                "the journal never creates one")
    return base / DIRNAME


# A lock wait is bounded: the chat entry is awaited before the turn runs, so a stuck holder must
# cost one lost entry (logged), never a stalled reply. A redaction rewrites every day file under
# the lock and is given longer; at today's size that is well under a second.
APPEND_LOCK_SECONDS = 5.0
REDACT_LOCK_SECONDS = 60.0

# Journal files are read and rewritten byte-faithfully: undecodable bytes round-trip instead of
# failing every later read and redaction of that file.
_ENC = {"encoding": "utf-8", "errors": "surrogateescape"}


@contextlib.contextmanager
def _locked(root: Path, timeout: float | None = None):
    """One lock per user's journal, across processes (the server and the user's scheduler both
    write: sweeps run in the scheduler, taps in the server). Raises TimeoutError past `timeout`
    (default APPEND_LOCK_SECONDS, read at call time)."""
    import time as _time
    timeout = APPEND_LOCK_SECONDS if timeout is None else timeout
    root.mkdir(parents=True, exist_ok=True)
    with contextlib.suppress(OSError):
        os.chmod(root, 0o700)
    with open(root / ".lock", "a") as lock:
        deadline = _time.monotonic() + timeout
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if _time.monotonic() >= deadline:
                    raise TimeoutError(f"input journal lock held past {timeout:.0f}s")
                _time.sleep(0.02)
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def _fail(what: str, persona: str | None) -> None:
    global write_failures
    write_failures += 1
    logger.error("[input_journal] WRITE FAILED — %s for persona=%r; the user's action went on "
                 "without a journal entry", what, persona, exc_info=True)


def _write_line(path: Path, line: str) -> None:
    """Append one line durably. If the file does not end in a newline (a write torn by a hard
    stop), one is written first, so the torn fragment cannot swallow this entry too."""
    fd = os.open(path, os.O_RDWR | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        size = os.fstat(fd).st_size
        if size and os.pread(fd, 1, size - 1) != b"\n":
            line = "\n" + line
        os.write(fd, line.encode(**_ENC))
        os.fsync(fd)
    finally:
        os.close(fd)


def _append(persona: str | None, channel: str, kind: str, data: dict | None = None,
            ref: dict | None = None, origin: str = "user",
            entry_id: str | None = None) -> str | None:
    """Write one entry. Returns its id, or None if it could not be written (logged)."""
    try:
        if channel not in CHANNELS:
            raise ValueError(f"unknown journal channel {channel!r}")
        root = _root(persona)
        now = _now()
        entry = {"v": FORMAT_VERSION, "id": entry_id or f"ij_{uuid.uuid4().hex}",
                 "ts": now.isoformat(timespec="milliseconds"), "channel": channel, "kind": kind,
                 "test": False, "origin": origin, "ref": ref or {}, "data": data or {}}
        line = json.dumps(entry, ensure_ascii=False, sort_keys=True, default=str) + "\n"
        with _locked(root):
            path = root / f"{now.date().isoformat()}.jsonl"
            _write_line(path, line)
            with contextlib.suppress(OSError):
                os.chmod(path, 0o600)
        return entry["id"]
    except Exception:  # noqa: BLE001 — a journal fault never fails the user's turn
        _fail(f"{channel}/{kind}", persona)
        return None


def _files(root: Path) -> list[Path]:
    """The day files only — `YYYY-MM-DD.jsonl`. Never a dotfile (the retry queue is JSONL too)."""
    return sorted(p for p in root.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].jsonl")
                  if p.is_file())


def _lines(path: Path) -> list[str]:
    """A file's lines, split on "\n" ONLY. str.splitlines() also splits on U+2028, U+2029 and
    U+0085, which json.dumps(ensure_ascii=False) writes raw — a pasted line separator would
    otherwise cut an entry in two and lose it (Fable review, 12-16)."""
    return path.read_text(**_ENC).split("\n")


skipped_lines = 0


def read_entries(persona: str | None = None, since: str = "") -> list[dict]:
    """Every entry, oldest first (by file, then line). `since` compares against `ts`. For tests,
    the reverse export and the revert session; never on a reply path. A line that does not parse
    (a write torn by a hard stop) is skipped, counted and logged — never silently."""
    global skipped_lines
    root = _root(persona)
    out: list[dict] = []
    if not root.is_dir():
        return out
    for path in _files(root):
        for line in _lines(path):
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                skipped_lines += 1
                logger.warning("[input_journal] unreadable line skipped in %s", path.name)
                continue
            if since and str(entry.get("ts", "")) < since:
                continue
            out.append(entry)
    return out


def _clip(value: Any, limit: int = 2000) -> str:
    return str(value or "")[:limit]


def _never_raises(fn: Callable) -> Callable:
    """Every public writer: a fault anywhere in it — even a bad call, raised before its own body
    runs its try — is logged and becomes None, never an exception in the user's path."""
    import functools

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any):
        try:
            return fn(*args, **kwargs)
        except Exception:  # noqa: BLE001
            _fail(f"{fn.__name__}()", args[0] if args else kwargs.get("persona"))
            return None
    return wrapper


# ---------------------------------------------------------------------------
# One writer per channel
# ---------------------------------------------------------------------------

@_never_raises
def chat(persona: str | None, text: str, /, *, exchange_id: str = "", source: str = "ui",
         attachments: Iterable[str] = (), via: str = "ws", origin: str = "user") -> str | None:
    """A typed (or dictated, then sent) message, verbatim, as received — before the turn runs.
    `exchange_id` is the conversation row it becomes; a client resend of the same id is the
    same message (the reader de-duplicates on it; a /session entry has none). `origin` is
    "user" for a signed-in person, "service" for a service token (the terminal client, a dev
    script) — so a reader can tell the user's own words from a tool's."""
    return _append(persona, "chat", "message",
                   data={"text": text or "", "source": source, "via": via},
                   ref={"exchange_id": exchange_id, "attachments": list(attachments)},
                   origin=origin)


@_never_raises
def voice(persona: str | None, transcript: str, /, *, audio_file: str = "",
          error: str = "") -> str | None:
    """A recording's transcript, verbatim, as Whisper returned it. The user may edit it before
    sending; what they send arrives as a `chat` entry. The audio stays where it was written —
    and a recording that could not be transcribed is journaled too, by its file and the error,
    since the audio is kept and is still something the user said."""
    data = {"transcript": transcript or ""}
    if error:
        data["error"] = error[:300]
    return _append(persona, "voice", "transcript" if not error else "untranscribed", data=data,
                   ref={"audio_file": audio_file})


@_never_raises
def attachment(persona: str | None, record: dict, sha256: str = "", /) -> str | None:
    """A stored photo or document: its pointer and hash. The bytes stay in the attachment
    store (no expiry since step 0); the message it is sent with names its id."""
    return _append(persona, "attachment", "upload",
                   data={"name": record.get("name"), "mime": record.get("mime"),
                         "size": record.get("size"), "sha256": sha256, "path": record.get("path")},
                   ref={"attachment_id": record.get("id")})


@_never_raises
def tap(persona: str | None, action: str, /, **detail: Any) -> str | None:
    """A tap in the app or on a notification — Today panel, remind-me, missed-the-mark, the
    interview chips — with every field the client sent, verbatim."""
    return _append(persona, "tap", action, data=detail,
                   ref={k: detail[k] for k in ("task_id",) if detail.get(k)})


@_never_raises
def card(persona: str | None, answer: str, /, **detail: Any) -> str | None:
    """An answer to a card — approve or decline an action, accept or refuse a proposal —
    with what the card said and what happened. Never the raw approval token: its fingerprint."""
    ref = {k: detail.pop(k) for k in ("token_fp", "proposal_id", "task_id") if detail.get(k)}
    return _append(persona, "card", answer, data=detail, ref=ref)


@_never_raises
def phone(persona: str | None, signal: str, payload: dict, /) -> str | None:
    """A signal the phone sends on its own (today: the WhatsApp reader's nightly run report,
    counts and a code only), verbatim."""
    return _append(persona, "phone", signal, data=payload, origin="device")


@_never_raises
def location(persona: str | None, zone: str, entered_at: str, /) -> str | None:
    """A zone change. Never a coordinate: only the zone's name and when it was entered."""
    return _append(persona, "location", "zone_change",
                   data={"zone": zone, "entered_at": entered_at}, origin="device")


@_never_raises
def mail(persona: str | None, env: Any, result: Any, /) -> str | None:
    """A message the mail sweep took in: a pointer to the original (its Message-ID, thread and
    headers) plus what changed — it arrived, and how it was filed. Never the body."""
    return _append(persona, "mail", "arrived",
                   data={"received": env.received, "sender": env.sender_address,
                         "sender_display": env.sender_display, "subject": _clip(env.subject, 200),
                         "category": result.category, "disposition": result.disposition,
                         "domain": result.domain},
                   ref={"envelope_id": env.id, "source_channel": env.channel,
                        "native_id": env.native_id, "thread_id": env.thread_id},
                   origin="job:intake.sweep")


@_never_raises
def calendar(persona: str | None, changes: dict, /, window: dict) -> str | None:
    """What changed in the calendar since the last read: events added, removed or changed,
    each by its CalDAV uid (the pointer back to the original) and its own fields."""
    return _append(persona, "calendar", "changed", data={"window": window, **changes},
                   origin="job:day_plan.refresh_snapshot")


@_never_raises
def whatsapp(persona: str | None, kind: str, envelope_id: str, /, **fact: Any) -> str | None:
    """WhatsApp: the code-extracted fact only — the same string the store keeps — never the
    message text. `kind` is `fact`, `update` (the fact replaced) or `held_back` (screened out;
    no fact). Tombstoned at 90 days, with the store."""
    entry_id = _append(persona, "whatsapp", kind, data=fact, ref={"envelope_id": envelope_id},
                       origin="device")
    if entry_id:
        # Marks that this user's journal holds WhatsApp entries, so the hourly expiry reads the
        # journal only for users who have any.
        with contextlib.suppress(OSError):
            (_root(persona) / _HAS_WHATSAPP).touch()
    return entry_id


_HAS_WHATSAPP = ".has_whatsapp"


def has_whatsapp(persona: str | None) -> bool:
    """True if this user's journal has ever held a WhatsApp entry, or a redaction is queued."""
    try:
        root = _root(persona)
    except Exception:  # noqa: BLE001
        return False
    return (root / _HAS_WHATSAPP).exists() or (root / _PENDING).exists()


@_never_raises
def contacts_file(persona: str | None, data: bytes, name: str, /, *, source: str,
                  fmt: str = "") -> str | None:
    """An imported contacts file, kept whole as a blob under the journal, named by its hash.

    Only a file named as a contacts export (.vcf, .csv) becomes a blob, and only up to
    BLOB_MAX_BYTES: the import tool takes any path, and a mistaken path (a credentials file, an
    .env) must never be copied into a permanent, backed-up file. Anything else is journaled by
    name, size and hash only (Fable review, 12-16)."""
    digest = hashlib.sha256(data).hexdigest()
    suffix = Path(name or "").suffix.lower()
    ref: dict = {}
    if suffix in CONTACTS_SUFFIXES and len(data) <= BLOB_MAX_BYTES:
        try:
            root = _root(persona)
            blobs = root / "blobs"
            blob = blobs / f"{digest}{suffix}"
            with _locked(root):
                blobs.mkdir(parents=True, exist_ok=True)
                with contextlib.suppress(OSError):
                    os.chmod(blobs, 0o700)
                if not blob.exists():
                    tmp = blob.with_name(blob.name + ".tmp")
                    tmp.write_bytes(data)
                    os.chmod(tmp, 0o600)
                    tmp.replace(blob)
            ref = {"blob": f"blobs/{blob.name}"}
        except Exception:  # noqa: BLE001
            _fail("contacts/blob", persona)
            return None
    return _append(persona, "contacts", "file",
                   data={"name": name, "size": len(data), "sha256": digest, "format": fmt,
                         "source": source, "kept": bool(ref)},
                   ref=ref)


@_never_raises
def control(persona: str | None, action: str, /, **detail: Any) -> str | None:
    """A control act — consent given or withdrawn, Google connected or disconnected, the
    WhatsApp share list changed, a phone paired or revoked, a deletion. Never a secret."""
    return _append(persona, "control", action, data=detail)


# ---------------------------------------------------------------------------
# Erasure — the redaction tombstone (RS4)
# ---------------------------------------------------------------------------

def _redact_where(persona: str | None, match: Callable[[dict], bool], reason: str,
                  by: str) -> list[str]:
    """Redact every live entry `match` accepts, in place, under the lock. Returns their ids.
    A redacted contacts entry's blob is deleted once no live entry still points at it."""
    root = _root(persona)
    if not root.is_dir():
        return []
    redacted: list[str] = []
    dropped_blobs: set[str] = set()
    live_blobs: set[str] = set()
    at = _now().isoformat(timespec="milliseconds")
    with _locked(root, REDACT_LOCK_SECONDS):
        for path in _files(root):
            out, changed = [], False
            lines = _lines(path)
            if lines and lines[-1] == "":
                lines.pop()                       # the final newline, not an empty entry
            for line in lines:
                try:
                    entry = json.loads(line) if line.strip() else None
                except ValueError:
                    entry = None
                if (entry is None or entry.get("redacted") or entry.get("kind") == "tombstone"
                        or not match(entry)):
                    if entry and not entry.get("redacted") and (entry.get("ref") or {}).get("blob"):
                        live_blobs.add(entry["ref"]["blob"])
                    out.append(line)
                    continue
                if (entry.get("ref") or {}).get("blob"):
                    dropped_blobs.add(entry["ref"]["blob"])
                kept = {k: entry[k] for k in ("v", "id", "ts", "channel", "kind", "test", "origin")
                        if k in entry}
                kept["redacted"] = {"at": at, "reason": reason, "by": by}
                out.append(json.dumps(kept, ensure_ascii=False, sort_keys=True))
                redacted.append(str(entry.get("id")))
                changed = True
            if changed:
                tmp = path.with_name(path.name + ".tmp")
                tmp.write_text("".join(x + "\n" for x in out), **_ENC)
                os.chmod(tmp, 0o600)
                with open(tmp, "rb+") as fh:
                    os.fsync(fh.fileno())
                tmp.replace(path)
        for rel in dropped_blobs - live_blobs:
            blob = (root / rel).resolve()
            if blob.parent == (root / "blobs").resolve():
                blob.unlink(missing_ok=True)
    return redacted


# Fields that describe an entry rather than hold what was said; text matching never reads them
# ("ws" must not match every chat entry through `"via": "ws"`).
_META_KEYS = {"source", "via", "status", "format", "event", "type", "kind", "category",
              "disposition", "domain", "mime", "sha256", "reason"}


def _strings(value: Any):
    """Every string leaf of an entry's data — what the user (or the source) actually said —
    never the keys, and never the metadata fields above."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for k, v in value.items():
            if k not in _META_KEYS:
                yield from _strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _strings(v)


_PENDING = ".pending_redactions.jsonl"


def _queue_pending(persona: str | None, request: dict) -> None:
    """A tombstone that could not be applied is kept as a request and retried at the next
    tombstone or expiry pass — erasure is retried, never dropped (Fable review, 12-16)."""
    try:
        root = _root(persona)
        root.mkdir(parents=True, exist_ok=True)
        _write_line(root / _PENDING, json.dumps(request, sort_keys=True, default=list) + "\n")
        logger.error("[input_journal] redaction %r queued for retry", request.get("reason"))
    except Exception:  # noqa: BLE001
        logger.error("[input_journal] REDACTION LOST — could not queue %r for persona=%r",
                     request.get("reason"), persona, exc_info=True)


def retry_pending(persona: str | None) -> int:
    """Apply queued redactions. Returns how many were applied; the rest stay queued."""
    try:
        root = _root(persona)
        path = root / _PENDING
        if not path.exists():
            return 0
        requests = [json.loads(x) for x in _lines(path) if x.strip()]
        path.unlink()
    except Exception:  # noqa: BLE001
        logger.error("[input_journal] pending redactions unreadable for persona=%r", persona,
                     exc_info=True)
        return 0
    done = 0
    for req in requests:
        reason = req.pop("reason", "retried")
        if _tombstone_now(persona, reason, req, queue_on_failure=True):
            done += 1
    return done


def _tombstone_now(persona: str | None, reason: str, req: dict,
                   queue_on_failure: bool) -> str | None:
    ids, envs = set(req.get("ids") or ()), set(req.get("envelope_ids") or ())
    keep = set(req.get("keep_envelope_ids") or ())
    channel, kind = req.get("channel"), req.get("kind")
    text, prefix = req.get("text"), req.get("value_startswith")
    everything = bool(req.get("everything_in_channel"))
    detail = dict(req.get("detail") or {})
    by = f"ij_{uuid.uuid4().hex}"

    def match(entry: dict) -> bool:
        env = (entry.get("ref") or {}).get("envelope_id")
        if env and env in keep:
            return False
        if entry.get("id") in ids or (env and env in envs):
            return True
        if channel is None or entry.get("channel") != channel:
            return False
        if kind is not None and entry.get("kind") != kind:
            return False
        if everything:
            return True
        leaves = list(_strings(entry.get("data")))
        if text and any(text in v for v in leaves):
            return True
        if prefix and any(v.startswith(prefix) for v in leaves):
            return True
        return False

    try:
        redacted = _redact_where(persona, match, reason, by)
    except Exception:  # noqa: BLE001
        _fail(f"tombstone/{reason}", persona)
        if queue_on_failure:
            _queue_pending(persona, {"reason": reason, **req})
        return None
    data = {"reason": reason, "redacted": redacted, "count": len(redacted)}
    if channel:
        data["channel"] = channel
    if kind:
        data["kind"] = kind
    # The deleted items' own ids, as the deleting code knew them: a revert restored from a copy
    # made before an item was journaled applies the deletion by these (D57).
    if envs:
        data["envelope_ids"] = sorted(envs)
    if ids:
        data["ids"] = sorted(ids)
    if text or prefix:
        data["matched_text"] = True
    data.update(detail)
    # The tombstone's own id is the `by` every redacted entry names.
    return _append(persona, "control", "tombstone", data, entry_id=by)


@_never_raises
def tombstone(persona: str | None, /, *, reason: str, ids: Iterable[str] = (),
              envelope_ids: Iterable[str] = (), channel: str | None = None,
              kind: str | None = None, text: str | None = None,
              value_startswith: str | None = None, everything_in_channel: bool = False,
              keep_envelope_ids: Iterable[str] = (), **detail: Any) -> str | None:
    """Erase matching entries' content and record the deletion. Matches an entry when:

    - its `id` is in `ids`, or its `ref.envelope_id` in `envelope_ids` (exact — the deleting
      code knows the item), or
    - it is in `channel` (and of `kind`, if given) and either `everything_in_channel`, or one of
      its data values contains `text` or starts with `value_startswith` (the deleted item's own
      text — the rule until 1.5; values only, never keys or metadata).

    `keep_envelope_ids` are never matched (a fact a task still carries, as the store keeps it).
    Always appends a `tombstone` entry, even when nothing matched — the record of the deletion
    is what a revert applies. If the redaction itself fails it is queued and retried. Returns
    the tombstone's id, or None (logged).
    """
    retry_pending(persona)
    req = {"ids": sorted(set(ids)), "envelope_ids": sorted(set(envelope_ids)),
           "channel": channel, "kind": kind, "text": text, "value_startswith": value_startswith,
           "everything_in_channel": everything_in_channel,
           "keep_envelope_ids": sorted(set(keep_envelope_ids)), "detail": detail}
    return _tombstone_now(persona, reason, req, queue_on_failure=True)


@_never_raises
def expire_whatsapp(persona: str | None, now: datetime | None = None,
                    held: Iterable[str] = (), retention_days: int | None = None) -> str | None:
    """The store's 90-day rule, applied to the journal itself (W6/V9): every WhatsApp entry whose
    message is past the retention period is tombstoned, except a fact a task still carries —
    exactly what `tools.intake_whatsapp.expire` keeps. A backstop to the per-fact tombstones
    `_forget` writes, so an entry the store never held (a revised fact's earlier version, a
    held-back message, a missed flag) cannot outlive the rule. Hourly, like the store's own
    expiry; writes nothing when nothing is due. Also retries any queued redaction."""
    root = _root(persona)
    if not root.is_dir():
        return None
    retry_pending(persona)
    # Hourly, as the store's expiry runs: this pass reads the whole journal, so the stamp keeps a
    # second sweep in the same hour from repeating it. Operational state, not an entry.
    stamp = root / ".whatsapp_expiry_hour"
    local_now = now or datetime.now()
    hour = local_now.strftime("%Y-%m-%dT%H")
    if stamp.exists() and stamp.read_text().strip() == hour:
        return None
    days = WHATSAPP_RETENTION_DAYS if retention_days is None else retention_days
    cutoff_local = (local_now - timedelta(days=days)).isoformat(timespec="seconds")
    # `ts` is UTC; a naive `now` is local time, which astimezone() reads as such.
    cutoff_utc = (local_now.astimezone(timezone.utc)
                  - timedelta(days=days)).isoformat(timespec="milliseconds")
    keep = set(held)

    def due(entry: dict) -> bool:
        if entry.get("channel") != "whatsapp":
            return False
        if (entry.get("ref") or {}).get("envelope_id") in keep:
            return False
        msg_time = (entry.get("data") or {}).get("time")
        if msg_time:
            return str(msg_time) < cutoff_local
        return str(entry.get("ts") or "") < cutoff_utc

    pending = any(due(e) for e in read_entries(persona) if not e.get("redacted"))
    stamp.write_text(hour)
    if not pending:
        return None
    by = f"ij_{uuid.uuid4().hex}"
    try:
        redacted = _redact_where(persona, due, "whatsapp_90_day_expiry", by)
    except Exception:  # noqa: BLE001 — the next hour tries again: the stamp is cleared
        stamp.unlink(missing_ok=True)
        raise
    return _append(persona, "control", "tombstone",
                   {"reason": "whatsapp_90_day_expiry", "channel": "whatsapp",
                    "redacted": redacted, "count": len(redacted)},
                   origin="job:intake_whatsapp.expire", entry_id=by)


# Keys never journaled from an approved action's arguments, at any depth: a coordinate (the
# add-zone card carries the place's own lat/lon — "never a coordinate", D19) or a secret.
_UNSAFE_ARG_KEYS = {"lat", "lon", "lng", "latitude", "longitude", "accuracy", "coordinates",
                    "password", "app_password", "token", "secret", "api_key"}


def safe_args(value: Any) -> Any:
    """An approved action's arguments, minus coordinates and secrets — what the user approved,
    in a form a revert can re-enter (Fable review, 12-16: the card's preview alone is cut at 400
    characters and was all the journal kept)."""
    if isinstance(value, dict):
        return {k: safe_args(v) for k, v in value.items()
                if str(k).lower() not in _UNSAFE_ARG_KEYS}
    if isinstance(value, (list, tuple)):
        return [safe_args(v) for v in value]
    return value


def token_fingerprint(token: str) -> str:
    """An approval token is a live secret until it is spent; the journal keeps 12 hex of its
    hash, enough to tie a card answer to its pending record, never the token itself."""
    return hashlib.sha256(str(token or "").encode("utf-8")).hexdigest()[:12]


# ---------------------------------------------------------------------------
# Counts only — how a session checks the journal without reading it (W2 row 8)
# ---------------------------------------------------------------------------

def counts(persona: str | None, since: str = "") -> dict:
    """Per channel and kind: live entries, redacted entries and the newest timestamp. Never a
    word of any entry — the WhatsApp clean room binds every session that runs this."""
    out: dict = {}
    for e in read_entries(persona, since=since):
        row = out.setdefault(f"{e.get('channel')}/{e.get('kind')}",
                             {"live": 0, "redacted": 0, "latest": ""})
        row["redacted" if e.get("redacted") else "live"] += 1
        row["latest"] = max(row["latest"], str(e.get("ts") or ""))
    return {"since": since, "skipped_lines": skipped_lines, "channels": dict(sorted(out.items()))}


def _main(argv: list[str] | None = None) -> int:
    """`python -m tools.input_journal --counts --persona p [--since ISO]` — counts only."""
    import argparse
    from core.persona import persona_scope, validate_persona_name
    ap = argparse.ArgumentParser(prog="python -m tools.input_journal")
    ap.add_argument("--counts", action="store_true", required=True)
    ap.add_argument("--persona", required=True)
    ap.add_argument("--since", default="", help="UTC ISO stamp, e.g. 2026-12-20T09:00")
    args = ap.parse_args(argv)
    persona = validate_persona_name(args.persona)
    with persona_scope(persona):
        print(json.dumps(counts(persona, since=args.since), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
