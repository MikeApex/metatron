"""
tests/test_input_journal.py — the input journal (Mark 3 plan § 4, step 0's build).

One check per channel proving its entry is written; one per deletion path proving its tombstone
is written; the write-failure check (a journal fault never fails the user's turn); the 90-day
WhatsApp tombstone; and the v2 consent texts. Offline: no model, no network, every per-user path
redirected into a temp directory, fixture personas only (danny_park; zz_journal is a throwaway
account created in a temp account store).

    .venv/bin/python -m pytest -q tests/test_input_journal.py
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import logging
import os
import shutil
import stat
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

os.environ.setdefault("METATRON_AUTH_PASSWORD", "journal-suite-password")
os.environ.setdefault("METATRON_PERSONA", "danny_park")

from fastapi.testclient import TestClient  # noqa: E402

import core.accounts as accounts  # noqa: E402
import core.attachments as ATT  # noqa: E402
import core.consent as CONSENT  # noqa: E402
import core.persona as P  # noqa: E402
import core.server as S  # noqa: E402
import tools.contacts_import as CI  # noqa: E402
import tools.day_plan as DP  # noqa: E402
import tools.input_journal as J  # noqa: E402
import tools.intake as intake  # noqa: E402
import tools.intake_whatsapp as W  # noqa: E402
import tools.location  # noqa: E402,F401 — bound before the redirect below
from core import auth  # noqa: E402
from core.persona import persona_scope  # noqa: E402

PERSONA = "danny_park"
USER = "zz_journal"            # a throwaway account; never a real persona
TMP = Path(tempfile.mkdtemp(prefix="input-journal-"))

# Every module that bound the real persona_data_dir at import now writes under TMP. Resolution
# stays fail-closed: the redirect goes through resolve_persona like the real one.
_ORIG_PDD = P.persona_data_dir


def _pdd(persona=None):
    return TMP / "personas" / P.resolve_persona(persona)


# Project modules only: under the one-process suite a third-party lazy module (transformers)
# is loaded, and getattr on it imports a missing optional package instead of returning None.
for _name, _m in list(sys.modules.items()):
    if not _name.startswith(("core.", "tools.", "scripts.")):
        continue
    if getattr(_m, "persona_data_dir", None) is _ORIG_PDD:
        _m.persona_data_dir = _pdd
P.persona_data_dir = _pdd
S.DB_PATH = TMP / "conversations" / "metatron.db"
S.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
import asyncio  # noqa: E402
asyncio.run(S._init_db())
auth.DEVICES_ROOT = TMP / "personas"
accounts.ACCOUNTS_PATH = TMP / "accounts" / "accounts.json"
intake._in_quiet_hours = lambda p=None: False

CLIENT = TestClient(S.app, base_url="https://testserver")
ANNA = "447700900111@s.whatsapp.net"

CFG = {
    "enabled": True,
    "channels": {"whatsapp": True, "email": True},
    "categories": {
        "action_required": {"disposition": "surface", "domain": "logistics"},
        "correspondence": {"disposition": "surface", "domain": "relationships"},
        "unclear": {"disposition": "surface", "domain": None},
    },
    "digest": {"max_items": 25, "show_reasons": True, "include_silent": True},
    "rules": [],
    "ledger": {"enabled": True, "min_observations": 5},
    "limits": {"max_per_sweep": 50, "seen_retention_days": 90, "max_queue_age_days": 7},
}

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


@pytest.fixture(autouse=True)
def _sandbox():
    shutil.rmtree(TMP / "personas", ignore_errors=True)
    for p in (PERSONA, USER):           # a user's tree exists before the journal writes into it
        (TMP / "personas" / p).mkdir(parents=True)
    J.write_failures = 0
    cfg = copy.deepcopy(CFG)
    saved = (intake.load_config, W._consent_granted, W._task_held_ids)
    intake.load_config = lambda p=None: cfg
    W._consent_granted = lambda p=None: True
    W.set_translator(lambda t: None)
    S._session_history.clear()
    yield
    intake.load_config, W._consent_granted, W._task_held_ids = saved


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _entries(persona=PERSONA, channel=None, kind=None):
    return [e for e in J.read_entries(persona)
            if (channel is None or e["channel"] == channel) and (kind is None or e["kind"] == kind)]


def _raw(persona=PERSONA) -> str:
    root = TMP / "personas" / persona / "input_journal"
    return "".join(p.read_text() for p in sorted(root.glob("*.jsonl"))) if root.is_dir() else ""


def _service() -> dict:
    return {"Authorization": f"Bearer {auth.issue_token()}"}


def _admin() -> dict:
    return {"Authorization": f"Bearer {auth.issue_token(persona=PERSONA, role='admin')}"}


def _user() -> dict:
    if accounts.get(USER) is None:
        accounts.register(USER, "Journal", "journal-password-123", "Europe/London",
                          {"scope": "base_configuration", "text_version": "v2"})
    entry = accounts.update(USER, status="active")
    token = auth.issue_token(persona=USER, role="user", cred_version=entry["cred_version"])
    return {"Authorization": f"Bearer {token}"}


def _ws_turn(sends: list[dict], stream=None, headers_token=None) -> tuple[list, list]:
    """Drive /ws with the pipeline, the DB and the conversation log stubbed. Returns (frames,
    journal snapshots taken inside the pipeline — proof the entry existed before the turn ran)."""
    seen_in_turn: list = []

    async def _recent(*a, **k):
        return []

    async def _none(*a, **k):
        return None

    async def _save(*a, **k):
        return 1

    async def _resolve(ids, persona):
        return []

    def _stream(*a, **k):
        try:
            seen_in_turn.append([e["data"].get("text") for e in _entries(channel="chat")])
        except Exception:  # noqa: BLE001 — the write-failure check breaks the journal on purpose
            seen_in_turn.append(None)
        yield from (stream or ["ok"])
        yield "[DONE]"

    patch = {"_get_recent_exchanges": _recent, "_get_exchange": _none, "_save_exchange": _save,
             "_bind_attachments": _none, "_resolve_attachments": _resolve,
             "run_pipeline_session_stream": _stream, "_log_conversation": lambda *a, **k: None}
    saved = {k: getattr(S, k) for k in patch}
    for k, v in patch.items():
        setattr(S, k, v)
    frames = []
    try:
        with CLIENT.websocket_connect(f"/ws?persona={PERSONA}") as ws:
            ws.send_json({"type": "auth", "token": headers_token or auth.issue_token()})
            assert ws.receive_json()["type"] == "auth_ok"
            assert ws.receive_json()["type"] == "history"
            for msg in sends:
                ws.send_json(msg)
                while True:
                    f = ws.receive_json()
                    if f.get("type") in ("ping", "accepted", "chunk"):
                        continue
                    frames.append(f)
                    if f.get("type") in ("held", "done", "error", "retract"):
                        break
    finally:
        for k, v in saved.items():
            setattr(S, k, v)
    return frames, seen_in_turn


def _share_anna():
    with persona_scope(PERSONA):
        W.set_share_list(None, {"chats": [{"chat": ANNA, "kind": "one_to_one", "label": "Anna"}]})


def _anna_message(text="Can you send the quarterly report to the office by Friday please",
                  t=None):
    t = t or int(datetime.now().timestamp()) - 60
    with persona_scope(PERSONA):
        return W.handle_events(None, {"events": [{"kind": "message", "chat": ANNA, "time": t,
                                                  "text": text}]})


# ---------------------------------------------------------------------------
# The record format
# ---------------------------------------------------------------------------

def test_record_format_path_and_permissions():
    eid = J.chat(PERSONA, "hello there", exchange_id="x1")
    assert eid and eid.startswith("ij_")
    root = TMP / "personas" / PERSONA / "input_journal"
    files = list(root.glob("*.jsonl"))
    assert len(files) == 1 and files[0].name[:4].isdigit()
    assert stat.S_IMODE(files[0].stat().st_mode) == 0o600
    assert stat.S_IMODE(root.stat().st_mode) == 0o700
    e = _entries()[0]
    assert e["v"] == 1 and e["test"] is False and e["id"] == eid
    assert e["channel"] == "chat" and e["data"]["text"] == "hello there"
    assert e["ref"]["exchange_id"] == "x1" and e["origin"] == "user"
    # Not the Diarist's journal/.
    assert not (TMP / "personas" / PERSONA / "journal").exists()


def test_the_journal_never_creates_a_users_tree(caplog):
    with caplog.at_level(logging.ERROR):
        assert J.chat("zz_nobody_here", "hello") is None
    assert not (TMP / "personas" / "zz_nobody_here").exists()
    assert J.write_failures == 1 and "WRITE FAILED" in caplog.text


def test_no_persona_no_write(monkeypatch, caplog):
    monkeypatch.delenv("METATRON_PERSONA", raising=False)
    monkeypatch.delenv("PERSONA", raising=False)
    with caplog.at_level(logging.ERROR):
        assert J.chat(None, "who am I") is None
    assert J.write_failures == 1 and "WRITE FAILED" in caplog.text
    assert not (TMP / "personas").exists() or not any((TMP / "personas").rglob("*.jsonl"))


# ---------------------------------------------------------------------------
# One check per channel
# ---------------------------------------------------------------------------

def test_chat_over_ws_is_journaled_verbatim_before_the_turn_and_proactive_is_not():
    frames, seen = _ws_turn([
        {"type": "send", "exchange_id": "e1", "input": "Remind me to call the dentist",
         "source": "headset"},
        {"type": "send", "exchange_id": "e2", "input": "SCHEDULER: morning brief",
         "proactive": True},
    ])
    assert [f["type"] for f in frames] == ["done", "done"], frames
    assert seen[0] == ["Remind me to call the dentist"], seen     # written before the turn ran
    chats = _entries(channel="chat")
    assert len(chats) == 1, chats
    assert chats[0]["ref"]["exchange_id"] == "e1"
    assert chats[0]["data"] == {"text": "Remind me to call the dentist", "source": "headset",
                                "via": "ws"}


def test_chat_over_session_routes(monkeypatch):
    monkeypatch.setattr(S, "run_session", lambda *a, **k: "fine")
    monkeypatch.setattr(S, "_log_conversation", lambda *a, **k: None)
    r = CLIENT.post("/session", headers=_service(),
                    json={"input": "What is on today?", "persona": PERSONA, "agent": "coordinator"})
    assert r.status_code == 200, r.text
    e = _entries(channel="chat")
    assert e and e[0]["data"]["text"] == "What is on today?" and e[0]["data"]["via"] == "session"


def test_voice_transcript(monkeypatch):
    import subprocess

    import numpy as np

    import core.voice_pipeline as VP
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(
        returncode=0, stdout=np.zeros(160, dtype=np.float32).tobytes(), stderr=b""))
    monkeypatch.setattr(VP, "transcribe", lambda audio, persona: "book the car service")
    monkeypatch.setattr(VP, "correct_known_addresses", lambda t, p: t)
    out = S._transcribe_blocking(b"fake-webm", PERSONA)
    assert out == {"transcript": "book the car service"}
    e = _entries(channel="voice")
    assert len(e) == 1 and e[0]["data"]["transcript"] == "book the car service"
    assert e[0]["ref"]["audio_file"].startswith(str(TMP))


def test_attachment_upload_and_no_expiry(monkeypatch):
    async def _noop(*a, **k):
        return None
    monkeypatch.setattr(S, "_insert_attachment", _noop)
    r = CLIENT.post(f"/upload?persona={PERSONA}", headers=_service(),
                    files={"file": ("receipt.png", PNG, "image/png")})
    assert r.status_code == 200, r.text
    e = _entries(channel="attachment")
    assert len(e) == 1
    assert e[0]["ref"]["attachment_id"] == r.json()["id"]
    assert e[0]["data"]["sha256"] == hashlib.sha256(PNG).hexdigest()
    assert ATT.RETENTION_SECONDS is None and ATT.CARRY_TTL_SECONDS == 24 * 60 * 60


def test_taps(monkeypatch):
    monkeypatch.setattr(DP, "remind_later", lambda *a, **k: "ok")
    h = _service()
    CLIENT.post("/tasks/act", headers=h, json={"task_id": "ob_000000_ffffff", "action": "done",
                                               "reason": "from the notification",
                                               "persona": PERSONA})
    CLIENT.post("/tasks/remind", headers=h, json={"task_id": "ob_1", "minutes": 30,
                                                  "persona": PERSONA})
    CLIENT.post(f"/feedback?persona={PERSONA}", headers=h)
    CLIENT.post("/interview/pause", headers=h, json={"persona": PERSONA})
    taps = _entries(channel="tap")
    assert [t["kind"] for t in taps] == ["task_act", "remind_later", "missed_the_mark",
                                         "interview_pause"], taps
    assert taps[0]["data"]["reason"] == "from the notification"
    assert taps[0]["ref"]["task_id"] == "ob_000000_ffffff"
    assert taps[0]["data"]["status"].startswith("refused"), taps[0]   # no such task
    assert taps[1]["data"]["minutes"] == 30 and taps[1]["data"]["status"] == "ok"
    assert taps[3]["data"]["status"].startswith("refused")            # no interview to pause


def test_a_tap_names_the_task_it_was_on():
    import tools.obligations as O
    with persona_scope(PERSONA):
        msg = O.open_task("Water the plants", kind="habit", every="day")
    tid = msg.split()[1]
    r = CLIENT.post("/tasks/act", headers=_service(),
                    json={"task_id": tid, "action": "done", "persona": PERSONA})
    assert r.status_code == 200, r.text
    t = _entries(channel="tap")[0]
    assert t["data"]["what"] == "Water the plants" and t["data"]["status"] == "ok"


def test_card_answers_never_keep_the_token():
    h = _service()
    secret = "tok-ABCDEF-very-secret"
    assert CLIENT.post("/confirm", headers=h, json={"token": secret,
                                                     "persona": PERSONA}).status_code == 404
    assert CLIENT.post("/decline", headers=h, json={"token": secret,
                                                     "persona": PERSONA}).status_code == 404
    CLIENT.post("/tasks/proposals/decline", headers=h, json={"proposal_id": "pp_1",
                                                             "persona": PERSONA})
    CLIENT.post("/tasks/act", headers=h, json={"proposal_id": "pp_2", "persona": PERSONA})
    cards = _entries(channel="card")
    assert [c["kind"] for c in cards] == ["approve_result", "decline", "decline_proposal",
                                          "accept_proposal"], cards
    assert cards[0]["ref"]["token_fp"] == J.token_fingerprint(secret)
    assert cards[0]["data"]["status"] == "unknown_or_failed"
    assert cards[2]["data"]["status"].startswith("refused"), cards[2]   # an unknown proposal
    assert secret not in _raw()


def test_card_approval_records_what_was_approved_before_it_runs(monkeypatch):
    import tools.confirm as CF
    seen_before_execute = []
    with persona_scope(PERSONA):
        card = CF.request("add_zone", {"name": "Gym", "lat": 51.5123, "lon": -0.1456,
                                       "radius_m": 150,
                                       "note": "x" * 900}, "Lock “Gym” in as a place?",
                          persona=PERSONA)
    token = card["confirm_token"]

    def _execute(tok, persona=None):
        seen_before_execute.extend(e["kind"] for e in _entries(channel="card"))
        return {"status": "executed", "action": "add_zone", "description": "Lock “Gym” in"}
    monkeypatch.setattr(CF, "execute", _execute)

    async def _save(*a, **k):
        return 1
    monkeypatch.setattr(S, "_save_exchange", _save)
    monkeypatch.setattr(S, "_log_conversation", lambda *a, **k: None)
    r = CLIENT.post("/confirm", headers=_service(), json={"token": token, "persona": PERSONA})
    assert r.status_code == 200, r.text
    assert seen_before_execute == ["approve"]          # on record before it was carried out
    approve, result = _entries(channel="card")
    assert approve["data"]["args"] == {"name": "Gym", "radius_m": 150, "note": "x" * 900}
    assert approve["data"]["action"] == "add_zone"
    assert result["kind"] == "approve_result" and result["data"]["status"] == "executed"
    raw = _raw()
    assert "51.5123" not in raw and "0.1456" not in raw and token not in raw


def test_phone_signal_whatsapp_run_report():
    _share_anna()
    with persona_scope(PERSONA):
        W.record_run(None, {"report": {"error": ""}})
    e = _entries(channel="phone")
    assert len(e) == 1 and e[0]["kind"] == "whatsapp_run" and e[0]["origin"] == "device"


def test_location_changes_only_and_never_a_coordinate():
    h = _service()
    body = {"lat": 51.501234, "lon": -0.141234, "persona": PERSONA}
    assert CLIENT.post("/location", headers=h, json=body).status_code == 200
    assert CLIENT.post("/location", headers=h, json=body).status_code == 200
    e = _entries(channel="location")
    assert len(e) == 1, e                       # the repeat is not a change
    assert e[0]["data"]["zone"] == "away"
    raw = _raw()
    assert "51.50" not in raw and "0.141" not in raw


def test_mail_is_a_pointer_plus_what_changed():
    env = intake.Envelope(channel="email", native_id="<m1@example.org>",
                          received="2026-12-16T09:00:00", sender_address="billing@example.org",
                          sender_display="Billing", subject="Your invoice",
                          body="CONFIDENTIAL BODY TEXT", thread_id="t1")
    with persona_scope(PERSONA):
        intake.ingest([env], PERSONA, cfg=CFG)
    e = _entries(channel="mail")
    assert len(e) == 1
    assert e[0]["ref"]["native_id"] == "<m1@example.org>" and e[0]["ref"]["envelope_id"] == env.id
    assert e[0]["data"]["subject"] == "Your invoice" and e[0]["data"]["category"]
    assert "CONFIDENTIAL BODY TEXT" not in _raw()


def test_calendar_records_what_changed(monkeypatch):
    today = DP._today()
    d = today.isoformat()

    def ev(uid, title, hour):
        start = f"{d}T{hour:02d}:00:00"
        return {"uid": uid, "key": f"{uid}@{start}", "title": title, "start": start,
                "end": f"{d}T{hour + 1:02d}:00:00", "location": "", "all_day": False,
                "calendar_ids": ["c1"]}
    reads = [[ev("u1", "Dentist", 9)],
             [ev("u1", "Dentist (moved room)", 9), ev("u2", "Lunch", 12)],
             [ev("u1", "Dentist (moved room)", 9), ev("u2", "Lunch", 12)]]
    monkeypatch.setattr(DP, "_fetch", lambda day, persona: {"events": reads.pop(0),
                                                            "discovery": "ok"})
    with persona_scope(PERSONA):
        for _ in range(3):
            DP.refresh_snapshot(PERSONA)
    e = _entries(channel="calendar")
    assert len(e) == 2, e                          # the third read changed nothing
    assert e[0]["data"]["window"]["first_read"] is True
    assert [a["uid"] for a in e[0]["data"]["added"]] == ["u1"]
    assert e[1]["data"]["changed"][0]["after"]["title"] == "Dentist (moved room)"
    assert [a["uid"] for a in e[1]["data"]["added"]] == ["u2"]


def test_whatsapp_keeps_the_extracted_fact_only():
    _share_anna()
    text = "Can you send the quarterly report to the office by Friday please"
    out = _anna_message(text)
    assert out["accepted"] == 1, out
    e = _entries(channel="whatsapp", kind="fact")
    assert len(e) == 1
    with persona_scope(PERSONA):
        rec = [r for r in intake.read_records(persona=PERSONA) if r["channel"] == "whatsapp"][0]
    assert e[0]["data"]["fact"] == rec["subject"]
    assert e[0]["ref"]["envelope_id"] == rec["id"]
    assert "text" not in e[0]["data"] and text not in _raw()
    assert ANNA not in json.dumps(e[0])            # never the chat id: the envelope id is a hash
    # The store's own (pushed) row does not also produce a mail entry.
    assert not _entries(channel="mail")


def test_contacts_file_kept_as_a_blob():
    vcf = TMP / "export.vcf"
    data = b"BEGIN:VCARD\nVERSION:3.0\nFN:Pat Example\nEMAIL:pat@example.org\nEND:VCARD\n"
    vcf.write_bytes(data)
    with persona_scope(PERSONA):
        CI.import_contacts_file(str(vcf))
    e = _entries(channel="contacts")
    assert len(e) == 1 and e[0]["data"]["sha256"] == hashlib.sha256(data).hexdigest()
    blob = TMP / "personas" / PERSONA / "input_journal" / e[0]["ref"]["blob"]
    assert blob.read_bytes() == data and stat.S_IMODE(blob.stat().st_mode) == 0o600


# ---------------------------------------------------------------------------
# Control entries
# ---------------------------------------------------------------------------

def test_consent_grant_and_google_are_control_entries():
    h = _user()
    assert CLIENT.post("/consents/tone_profile", headers=h,
                       json={"text_version": "v1"}).status_code == 409     # the text changed
    assert CLIENT.post("/consents/tone_profile", headers=h,
                       json={"text_version": "v2"}).status_code == 200
    assert CLIENT.delete("/connections/google", headers=h).status_code == 200
    c = _entries(USER, channel="control")
    assert [x["kind"] for x in c] == ["consent_granted", "google_disconnect"], c
    assert c[0]["data"]["text_version"] == "v2"


def test_google_connect_never_journals_the_password(monkeypatch):
    import core.connections as CONN
    monkeypatch.setattr(CONN, "connect_google", lambda p, a, pw: {"ok": True})
    with persona_scope(USER):
        CONSENT.grant("correspondence_read", USER, "v2")
    r = CLIENT.post("/connections/google", headers=_user(),
                    json={"address": "someone@example.org", "app_password": "abcd efgh ijkl mnop"})
    assert r.status_code == 200, r.text
    c = _entries(USER, channel="control", kind="google_connect")
    assert c and c[0]["data"]["address"] == "someone@example.org"
    assert "abcd efgh" not in _raw(USER)


def test_pair_and_revoke_are_control_entries_without_the_token():
    h = _admin()
    r = CLIENT.post("/whatsapp/device/pair", headers=h, json={"label": "Pixel", "persona": PERSONA})
    assert r.status_code == 200, r.text
    token, device_id = r.json()["token"], r.json()["device_id"]
    CLIENT.post("/whatsapp/device/revoke", headers=h, json={"device_id": device_id,
                                                            "persona": PERSONA})
    c = _entries(channel="control")
    assert [x["kind"] for x in c] == ["whatsapp_device_pair", "whatsapp_device_revoke"], c
    assert c[0]["data"]["device_id"] == device_id and token not in _raw()


# ---------------------------------------------------------------------------
# Deletion paths — each writes its tombstone
# ---------------------------------------------------------------------------

def _redacted(entry_id, persona=PERSONA):
    return next(e for e in J.read_entries(persona) if e["id"] == entry_id)


def test_redaction_keeps_the_entry_and_drops_its_content():
    keep = J.chat(PERSONA, "the weather is nice")
    gone = J.chat(PERSONA, "my dentist is Dr Example")
    tid = J.tombstone(PERSONA, reason="user_forget", channel="chat", text="dentist")
    g = _redacted(gone)
    assert "data" not in g and "ref" not in g
    assert g["redacted"]["by"] == tid and g["channel"] == "chat" and g["ts"]
    assert _redacted(keep)["data"]["text"] == "the weather is nice"
    t = _redacted(tid)
    assert t["kind"] == "tombstone" and t["data"]["redacted"] == [gone]
    assert "Dr Example" not in _raw()


def test_whatsapp_delete_all_tombstones_every_whatsapp_entry():
    _share_anna()
    _anna_message()
    with persona_scope(PERSONA):
        W.record_missed(None, {"keys": [f"{ANNA}|{int(datetime.now().timestamp()) - 60}|0"]})
    J.chat(PERSONA, "unrelated chat stays")
    r = CLIENT.post(f"/whatsapp/delete-all?persona={PERSONA}", headers=_admin())
    assert r.status_code == 200, r.text
    wa = _entries(channel="whatsapp")
    assert wa and all(e.get("redacted") for e in wa), wa
    kinds = [(e["kind"], (e.get("data") or {}).get("reason")) for e in _entries(channel="control")]
    assert ("whatsapp_delete_all", None) in kinds
    assert ("tombstone", "whatsapp_delete_all") in kinds
    assert _entries(channel="chat")[0]["data"]["text"] == "unrelated chat stays"
    assert ANNA not in _raw()


def test_unsharing_a_chat_tombstones_its_facts_and_flags():
    _share_anna()
    _anna_message()
    with persona_scope(PERSONA):
        W.record_missed(None, {"keys": [f"{ANNA}|{int(datetime.now().timestamp()) - 60}|0"]})
        W.set_share_list(None, {"chats": []})
    wa = _entries(channel="whatsapp")
    assert len(wa) == 2 and all(e.get("redacted") for e in wa), wa
    tombs = _entries(channel="control", kind="tombstone")
    unshared = [t for t in tombs if t["data"]["reason"] == "whatsapp_unshared"]
    assert unshared and unshared[0]["data"]["envelope_ids"], tombs   # by id, for a revert
    share = _entries(channel="control", kind="whatsapp_share_list")
    assert share and share[0]["data"]["removed"] == 1
    assert ANNA not in _raw()


def test_a_held_back_update_tombstones_the_earlier_fact():
    _share_anna()
    _anna_message()
    fact = _entries(channel="whatsapp", kind="fact")[0]
    with persona_scope(PERSONA):
        W._drop_fact(None, fact["ref"]["envelope_id"])
    assert _redacted(fact["id"]).get("redacted")


def test_tone_profile_off_is_a_control_entry_and_a_tombstone():
    with persona_scope(USER):
        CONSENT.grant("tone_profile", USER, "v2")
    assert CLIENT.delete("/consents/tone_profile", headers=_user()).status_code == 200
    c = _entries(USER, channel="control")
    assert [x["kind"] for x in c] == ["consent_withdrawn", "tombstone"], c
    assert c[0]["data"]["scope"] == "tone_profile" and c[0]["data"]["withdrawn"] is True
    assert c[1]["data"]["reason"] == "tone_profile_withdrawn"


def test_correspondence_withdrawal_is_a_control_entry():
    with persona_scope(USER):
        CONSENT.grant("correspondence_read", USER, "v2")
    assert CLIENT.delete("/consents/correspondence_read", headers=_user()).status_code == 200
    c = _entries(USER, channel="control", kind="consent_withdrawn")
    assert c and c[0]["data"]["scope"] == "correspondence_read" and "disconnected" in c[0]["data"]


def test_whatsapp_entries_are_tombstoned_at_90_days_except_what_a_task_holds():
    _share_anna()
    old = int((datetime.now() - timedelta(days=10)).timestamp())
    _anna_message("Please bring the blue folder to the meeting on Monday morning", t=old)
    _anna_message("Could you confirm the venue booking for the dinner next week", t=old + 5)
    facts = _entries(channel="whatsapp", kind="fact")
    assert len(facts) == 2
    held = facts[1]["ref"]["envelope_id"]
    W._task_held_ids = lambda p: {held}
    # A held-back mark the store's own expiry never sees: only the journal backstop takes it.
    J.whatsapp(PERSONA, "held_back", "ffffffffffffffff", category="abusive",
               time=(datetime.now() - timedelta(days=10)).isoformat(timespec="seconds"))
    with persona_scope(PERSONA):
        W.expire(None, now=datetime.now() + timedelta(days=85))
    by_id = {e["id"]: e for e in J.read_entries(PERSONA)}
    assert by_id[facts[0]["id"]].get("redacted"), "the 90-day fact was kept"
    assert not by_id[facts[1]["id"]].get("redacted"), "a fact a task holds was tombstoned"
    hb = _entries(channel="whatsapp", kind="held_back")
    assert hb and hb[0].get("redacted"), "the journal backstop missed an entry the store never held"
    reasons = {e["data"]["reason"] for e in _entries(channel="control", kind="tombstone")}
    assert "whatsapp_90_day_expiry" in reasons


def test_nothing_is_tombstoned_before_90_days():
    _share_anna()
    _anna_message()
    with persona_scope(PERSONA):
        W.expire(None, now=datetime.now() + timedelta(days=80))
    assert not any(e.get("redacted") for e in _entries(channel="whatsapp"))


# ---------------------------------------------------------------------------
# A failing journal write never fails the user's turn
# ---------------------------------------------------------------------------

def test_a_failing_write_never_fails_the_turn(monkeypatch, caplog):
    def _broken(persona):
        raise OSError("disk full")
    monkeypatch.setattr(J, "_root", _broken)
    monkeypatch.setattr(S, "run_session", lambda *a, **k: "still answered")
    monkeypatch.setattr(S, "_log_conversation", lambda *a, **k: None)
    with caplog.at_level(logging.ERROR):
        frames, _ = _ws_turn([{"type": "send", "exchange_id": "f1", "input": "are you there?"}],
                             stream=["yes"])
        r = CLIENT.post("/session", headers=_service(),
                        json={"input": "hello?", "persona": PERSONA, "agent": "coordinator"})
        h = _service()
        t = CLIENT.post(f"/feedback?persona={PERSONA}", headers=h)
        with persona_scope(PERSONA):
            W.delete_all(None)                       # a deletion still completes
    assert frames[-1]["type"] == "done", frames
    assert r.status_code == 200 and r.json()["response"] == "still answered"
    assert t.status_code == 200
    assert J.write_failures >= 4
    assert caplog.text.count("[input_journal] WRITE FAILED") >= 4


# ---------------------------------------------------------------------------
# The v2 consent texts
# ---------------------------------------------------------------------------

def test_v2_consent_texts_are_current_and_say_what_a_deletion_does():
    for scope in ("base_configuration", "correspondence_read", "tone_profile"):
        assert CONSENT.CURRENT_VERSIONS[scope] == "v2"
        version, text = CONSENT.current_text(scope)
        flat = " ".join(text.split())
        assert version == "v2" and "stays deleted" in flat and "never used to answer you" in flat
        assert "for a while" not in text
        v1 = CONSENT.text_path(scope, "v1").read_text()
        assert text.startswith(v1.split("\n\n")[0])          # same heading, a new version
    assert "never in any of these copies" in " ".join(
        CONSENT.current_text("correspondence_read")[1].split())


def test_accepting_v2_over_a_live_v1_keeps_both_records():
    CONSENT.grant("tone_profile", PERSONA, "v1")
    assert CONSENT.grant("tone_profile", PERSONA, "v1")["text_version"] == "v1"   # idempotent
    CONSENT.grant("tone_profile", PERSONA, "v2")
    recs = [r for r in CONSENT.records(PERSONA) if r["scope"] == "tone_profile"]
    assert [r["text_version"] for r in recs] == ["v1", "v2"]
    assert CONSENT.current("tone_profile", PERSONA)["text_version"] == "v2"
    assert CONSENT.is_granted("tone_profile", PERSONA)


def test_seed_consent_registers_v2_and_journals_it():
    spec = importlib.util.spec_from_file_location(
        "accounts_script", Path(__file__).parent.parent / "scripts" / "accounts.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    CONSENT.grant("correspondence_read", PERSONA, "v1")
    mod.cmd_seed_consent(argparse.Namespace(persona=PERSONA,
                                            scopes="base_configuration,correspondence_read",
                                            evidence="verbal, test", text_version="v2"))
    for scope in ("base_configuration", "correspondence_read"):
        assert CONSENT.current(scope, PERSONA)["text_version"] == "v2"
    c = _entries(channel="control", kind="consent_registered")
    assert [x["data"]["scope"] for x in c] == ["base_configuration", "correspondence_read"]


def test_bumping_the_version_withdraws_nobody():
    CONSENT.grant("correspondence_read", PERSONA, "v1")
    assert CONSENT.is_granted("correspondence_read", PERSONA)    # a live v1 still grants


# ---------------------------------------------------------------------------
# The Fable review's findings (12-16), each pinned
# ---------------------------------------------------------------------------

def test_a_line_separator_in_a_message_survives_reading_and_redaction():
    text = "first line\u2028second\u2029third\x85end"
    eid = J.chat(PERSONA, text)
    other = J.chat(PERSONA, "something else entirely")
    assert [e["data"]["text"] for e in _entries(channel="chat")] == [text,
                                                                     "something else entirely"]
    J.tombstone(PERSONA, reason="user_forget", ids={other})
    after = {e["id"]: e for e in J.read_entries(PERSONA)}
    assert after[eid]["data"]["text"] == text           # the rewrite kept it whole
    J.tombstone(PERSONA, reason="user_forget", channel="chat", text="second")
    assert J.read_entries(PERSONA)[0].get("redacted")


def test_a_torn_line_cannot_swallow_the_next_entry():
    J.chat(PERSONA, "before")
    root = TMP / "personas" / PERSONA / "input_journal"
    day = sorted(root.glob("*.jsonl"))[0]
    with open(day, "a") as fh:
        fh.write('{"v": 1, "id": "ij_torn", "chan')          # a write cut by a hard stop
    J.chat(PERSONA, "after")
    before = J.skipped_lines
    texts = [e["data"]["text"] for e in _entries(channel="chat")]
    assert texts == ["before", "after"] and J.skipped_lines == before + 1


def test_a_stuck_lock_costs_one_entry_never_the_turn(monkeypatch):
    import fcntl
    monkeypatch.setattr(J, "APPEND_LOCK_SECONDS", 0.2)
    J.chat(PERSONA, "warm up")                              # creates the lock file
    root = TMP / "personas" / PERSONA / "input_journal"
    with open(root / ".lock", "a") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        import time
        t0 = time.monotonic()
        assert J._append(PERSONA, "chat", "message", {"text": "x"}) is None
        assert time.monotonic() - t0 < 2
    assert J.write_failures == 1


def test_a_failed_redaction_is_queued_and_applied_later(monkeypatch):
    eid = J.chat(PERSONA, "delete me later")
    real = J._redact_where

    def _broken(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(J, "_redact_where", _broken)
    assert J.tombstone(PERSONA, reason="user_forget", ids={eid}) is None
    assert (TMP / "personas" / PERSONA / "input_journal" / J._PENDING).exists()
    assert not _redacted(eid).get("redacted")
    monkeypatch.setattr(J, "_redact_where", real)
    assert J.retry_pending(PERSONA) == 1
    assert _redacted(eid).get("redacted")
    assert not (TMP / "personas" / PERSONA / "input_journal" / J._PENDING).exists()


def test_the_hourly_journal_expiry_still_runs_after_delete_all_removed_the_store():
    _share_anna()
    _anna_message()
    J.whatsapp(PERSONA, "held_back", "eeeeeeeeeeeeeeee", category="abusive",
               time=(datetime.now() - timedelta(days=100)).isoformat(timespec="seconds"))
    with persona_scope(PERSONA):
        for path in (W._index_path(None), W._flags_path(None), W._state_path(None)):
            path.unlink(missing_ok=True)
        W.hourly(None, CFG)                                  # the store's files are gone
    hb = _entries(channel="whatsapp", kind="held_back")
    assert hb and hb[0].get("redacted")


def test_delete_all_also_removes_the_phones_run_reports():
    _share_anna()
    with persona_scope(PERSONA):
        W.record_run(None, {"report": {"error": ""}})
        W.delete_all(None)
    assert all(e.get("redacted") for e in _entries(channel="phone", kind="whatsapp_run"))


def test_text_matching_reads_values_never_keys_or_metadata():
    J.chat(PERSONA, "an ordinary message")                  # its data has "via": "ws"
    J.tombstone(PERSONA, reason="user_forget", channel="chat", text="ws")
    assert not _entries(channel="chat")[0].get("redacted")
    J.chat(PERSONA, 'she said "call me" at 5')
    J.tombstone(PERSONA, reason="user_forget", channel="chat", text='"call me"')
    assert _entries(channel="chat")[1].get("redacted")      # quotes no longer defeat it


def test_only_a_contacts_file_becomes_a_blob_and_redaction_removes_it():
    secret = TMP / "credentials.yaml"
    secret.write_bytes(b"password: hunter2\n")
    with persona_scope(PERSONA):
        CI.import_contacts_file(str(secret))
    e = _entries(channel="contacts")[0]
    assert e["data"]["kept"] is False and "blob" not in e["ref"]
    assert "hunter2" not in _raw()
    root = TMP / "personas" / PERSONA / "input_journal"
    assert not (root / "blobs").exists() or not any((root / "blobs").iterdir())
    vcf = TMP / "people.vcf"
    vcf.write_bytes(b"BEGIN:VCARD\nFN:Pat\nEND:VCARD\n")
    with persona_scope(PERSONA):
        CI.import_contacts_file(str(vcf))
    kept = _entries(channel="contacts")[1]
    blob = root / kept["ref"]["blob"]
    assert blob.exists()
    J.tombstone(PERSONA, reason="user_forget", ids={kept["id"]})
    assert not blob.exists()


def test_a_users_proactive_flag_does_not_keep_her_words_out():
    h = _user()
    token = h["Authorization"].split()[1]
    (TMP / "personas" / USER).mkdir(parents=True, exist_ok=True)
    saved = S.interview_mod.holds_proactive
    S.interview_mod.holds_proactive = lambda p: False
    try:
        frames, _ = _ws_turn_as(USER, token, [{"type": "send", "exchange_id": "u1",
                                               "input": "my own words", "proactive": True}])
    finally:
        S.interview_mod.holds_proactive = saved
    c = _entries(USER, channel="chat")
    assert c and c[0]["data"]["text"] == "my own words" and c[0]["origin"] == "user"


def _ws_turn_as(persona, token, sends):
    async def _recent(*a, **k):
        return []

    async def _none(*a, **k):
        return None

    async def _save(*a, **k):
        return 1

    async def _resolve(ids, p):
        return []

    def _stream(*a, **k):
        yield "ok"
        yield "[DONE]"
    patch = {"_get_recent_exchanges": _recent, "_get_exchange": _none, "_save_exchange": _save,
             "_bind_attachments": _none, "_resolve_attachments": _resolve,
             "run_pipeline_session_stream": _stream, "_log_conversation": lambda *a, **k: None}
    saved = {k: getattr(S, k) for k in patch}
    for k, v in patch.items():
        setattr(S, k, v)
    frames = []
    try:
        with CLIENT.websocket_connect("/ws") as ws:
            ws.send_json({"type": "auth", "token": token})
            assert ws.receive_json()["type"] == "auth_ok"
            while True:
                f = ws.receive_json()
                if f.get("type") == "history":
                    break
            for msg in sends:
                ws.send_json(msg)
                while True:
                    f = ws.receive_json()
                    if f.get("type") in ("ping", "accepted", "chunk", "interview"):
                        continue
                    frames.append(f)
                    if f.get("type") in ("held", "done", "error", "retract"):
                        break
    finally:
        for k, v in saved.items():
            setattr(S, k, v)
    return frames, None


def test_a_recording_that_cannot_be_transcribed_is_still_journaled(monkeypatch):
    import subprocess
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(
        returncode=1, stdout=b"", stderr=b"bad input"))
    with pytest.raises(S.HTTPException):
        S._transcribe_blocking(b"not-audio", PERSONA)
    e = _entries(channel="voice")
    assert e and e[0]["kind"] == "untranscribed" and e[0]["ref"]["audio_file"]


def test_the_phones_push_fetch_error_is_a_phone_signal(monkeypatch):
    import core.push as PUSH
    monkeypatch.setattr(PUSH, "save_fcm_token", lambda token, persona: "ok")
    monkeypatch.setattr(PUSH, "note_phone_failure", lambda persona, err: None)
    r = CLIENT.post("/push/fcm/register", headers=_service(),
                    json={"token": "fcm-secret-token", "persona": PERSONA,
                          "last_error": "timeout|ab12cd34|2026-12-16T10:00"})
    assert r.status_code == 200, r.text
    e = _entries(channel="phone", kind="push_fetch_error")
    assert e and e[0]["data"]["last_error"].startswith("timeout")
    assert "fcm-secret-token" not in _raw()


def test_deletions_made_in_conversation_are_control_entries():
    import tools.schedule as SCH
    with persona_scope(PERSONA):
        SCH._save({SCH._slug("plant check"): {"reason": "test", "prompt": "check the plants"}})
        SCH.delete_schedule("plant check")
    c = _entries(channel="control", kind="schedule_deleted")
    assert c and c[0]["data"]["name"]


def test_counts_never_show_content():
    J.chat(PERSONA, "a private sentence")
    J.whatsapp(PERSONA, "fact", "abcabcabcabcabca", fact="dinner from Anna", time="2026-12-16T10:00:00")
    J.tombstone(PERSONA, reason="user_forget", channel="chat", text="private")
    out = J.counts(PERSONA)
    assert out["channels"]["chat/message"] == {"live": 0, "redacted": 1,
                                               "latest": out["channels"]["chat/message"]["latest"]}
    assert out["channels"]["whatsapp/fact"]["live"] == 1
    blob = json.dumps(out)
    assert "private" not in blob and "dinner" not in blob and "Anna" not in blob


# ---------------------------------------------------------------------------
# The Book (Mark 3 plan 1.6): a turn runs with the journal id of its input bound, so the trace
# it starts is keyed by it (core/trace.py origin_scope)
# ---------------------------------------------------------------------------

class _OriginProbe:
    """Chunks for _ws_turn's stream stub that record the origin bound on the thread reading
    them — the executor thread the pipeline runs on."""

    def __init__(self):
        self.seen: list[dict] = []

    def __iter__(self):
        from core import trace as TR
        self.seen.append(TR.current_origin())
        yield "ok"


def test_a_ws_turn_runs_with_its_journal_id_bound_and_a_scheduled_one_with_a_job():
    probe = _OriginProbe()
    frames, _ = _ws_turn([
        {"type": "send", "exchange_id": "e1", "input": "Book the car in"},
        {"type": "send", "exchange_id": "e2", "input": "SCHEDULER: morning brief",
         "proactive": True},
    ], stream=probe)
    assert [f["type"] for f in frames] == ["done", "done"], frames
    chat = _entries(channel="chat")
    assert len(chat) == 1 and chat[0]["id"].startswith("ij_")
    assert probe.seen[0] == {"journal_id": chat[0]["id"], "exchange_id": "e1"}, probe.seen
    assert probe.seen[1] == {"exchange_id": "e2", "job": "scheduled"}, probe.seen
    from core import trace as TR
    assert TR.current_origin() == {}            # nothing left bound on this thread


def test_a_session_turn_runs_with_its_journal_id_bound(monkeypatch):
    from core import trace as TR
    seen: list = []
    monkeypatch.setattr(S, "run_session", lambda *a, **k: seen.append(TR.current_origin()) or "ok")
    monkeypatch.setattr(S, "_log_conversation", lambda *a, **k: None)
    r = CLIENT.post("/session", headers=_service(),
                    json={"input": "What is on today?", "persona": PERSONA, "agent": "coordinator"})
    assert r.status_code == 200, r.text
    assert seen == [{"journal_id": _entries(channel="chat")[0]["id"]}], seen


def test_the_book_matrix_route_returns_counts_and_refuses_a_bad_name_or_date():
    r = CLIENT.get("/monitor/book", headers=_admin(), params={"persona": PERSONA})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["rows"][0]["persona"] == PERSONA and "disk" in body["rows"][0]
    assert "steps" in body
    assert CLIENT.get("/monitor/book", headers=_admin(),
                      params={"persona": "../etc"}).status_code == 400
    assert CLIENT.get("/monitor/book", headers=_admin(),
                      params={"date": "../../x"}).status_code == 400
