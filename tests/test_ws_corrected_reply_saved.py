"""
tests/test_ws_corrected_reply_saved.py — a reply corrected after it streamed is saved as shown.

Found by live QA on 2026-12-01: "Add two contacts: …" on the app's WebSocket produced a reply the
pending-approval check corrected ([RETRACT_WITH]), the app showed the correction, and the exchange
was never saved — no conversation row, no log line — because only the plain `done` path saved.
Every corrected reply had the same fate: the pending-approval receipt, a false goal or action
claim replaced, the crisis line delivered in place of a suppressed reply.

Pinned here: a [RETRACT_WITH] reply is saved and logged with the corrected text; a plain [RETRACT]
(confidentiality suppression) is still saved nowhere; an ordinary reply is unchanged.

Usage:
    python3 tests/test_ws_corrected_reply_saved.py
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ.setdefault("METATRON_AUTH_PASSWORD", "test-password-not-the-real-one")

_results: list[tuple[str, bool, str]] = []
_PERSONA = "dp_wiring"


def check(name: str):
    def wrap(fn):
        try:
            fn()
            _results.append((name, True, ""))
        except Exception as exc:  # noqa: BLE001
            _results.append((name, False, f"{type(exc).__name__}: {exc}"))
        return fn
    return wrap


_DB: list = []


def _db_path():
    if not _DB:
        import tempfile
        _DB.append(Path(tempfile.mkdtemp(prefix="ws_corrected_")) / "metatron.db")
    return _DB[0]


def _run(chunks: list[str]):
    import uuid
    xid = f"x-{uuid.uuid4().hex[:8]}"
    import core.server as S
    from core import auth
    from fastapi.testclient import TestClient
    saves, logs = [], []

    async def _recent(*a, **k):
        return []

    async def _none(*a, **k):
        return None

    async def _save(persona, xid, user, assistant, proactive=False, attachments=None,
                    channel=None):
        saves.append(assistant)
        return 1

    async def _bind(*a, **k):
        return None

    def _fake_stream(*a, **k):
        yield from chunks

    patch = {"_get_recent_exchanges": _recent, "_get_exchange": _none, "_save_exchange": _save,
             "_bind_attachments": _bind, "run_pipeline_session_stream": _fake_stream,
             "_log_conversation": lambda *a, **k: logs.append(a[1]),
             # The socket also reads recent attachments straight from the conversation
             # database. Unredirected, that was the REAL data/conversations/metatron.db on the
             # Mac, and the suite failed anywhere that file is absent (a fresh checkout, a
             # worktree). A throwaway database instead (plan 1.2, 2026-12-16).
             "DB_PATH": _db_path()}
    saved = {k: getattr(S, k) for k in patch}
    for k, v in patch.items():
        setattr(S, k, v)
    import asyncio
    asyncio.run(S._init_db())
    S._session_history.pop(_PERSONA, None)
    frames = []
    try:
        client = TestClient(S.app, base_url="https://testserver")
        with client.websocket_connect(f"/ws?persona={_PERSONA}") as ws:
            ws.send_json({"type": "auth", "token": auth.issue_token()})
            assert ws.receive_json()["type"] == "auth_ok"
            assert ws.receive_json()["type"] == "history"
            ws.send_json({"type": "send", "exchange_id": xid, "input": "add two contacts"})
            while True:
                f = ws.receive_json()
                if f.get("type") == "ping":
                    continue
                frames.append(f)
                if f.get("type") in ("done", "error", "retract", "held"):
                    break
    finally:
        for k, v in saved.items():
            setattr(S, k, v)
    return frames, saves, logs


@check("a corrected reply ([RETRACT_WITH]) is saved and logged as the corrected text")
def _():
    frames, saves, logs = _run(["I've added both ", "contacts.",
                                "[RETRACT_WITH]Marcus Sample is saved; Marcus Example is waiting "
                                "on your approval in the app."])
    assert frames[-1]["type"] == "retract" and "waiting" in frames[-1].get("text", ""), frames
    assert saves == ["Marcus Sample is saved; Marcus Example is waiting on your approval in "
                     "the app."], saves
    assert logs == saves, logs


@check("a plain suppression ([RETRACT]) is still saved nowhere")
def _():
    frames, saves, logs = _run(["leaked text", "[RETRACT]"])
    assert frames[-1]["type"] == "retract" and "text" not in frames[-1], frames
    assert saves == [] and logs == [], (saves, logs)


@check("an ordinary reply is saved once, unchanged")
def _():
    frames, saves, logs = _run(["Hello ", "there.", "[DONE]"])
    assert frames[-1]["type"] == "done", frames
    assert saves == ["Hello there."] and logs == ["Hello there."], (saves, logs)


if __name__ == "__main__":
    failed = 0
    for name, ok, detail in _results:
        print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"\n        {detail}" if detail else ""))
        failed += 0 if ok else 1
    print(f"\n{len(_results) - failed} passed, {failed} failed, {len(_results)} total")
    sys.exit(1 if failed else 0)
