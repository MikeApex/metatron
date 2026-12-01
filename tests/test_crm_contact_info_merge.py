"""
tests/test_crm_contact_info_merge.py — [DB-1029-02] updating a contact's details can erase
the rest of them, and a contact can hold only one email.

Live 2026-09-07: Mike had Iva's address corrected from her work address to her personal one,
then said "You should have preserved both email addresses in the CRM." Metatron replied that
both were preserved. They were not: `write_contact` replaced `contact_info` wholesale on every
update, so the work address was gone — the model later reached for `social.work_email` as a
place to hide it. The same replacement drops a stored phone or address whenever an update
carries only an email.

Standalone runner (no pytest dependency), matching tests/test_crm_merge_guard.py.

Usage:
    python3 tests/test_crm_contact_info_merge.py

Exits 0 if every test passes, 1 otherwise.
"""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import tools.confirm as CF  # noqa: E402
import tools.crm as CRM  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _crm_new_contact import auto_approve_new_contacts  # noqa: E402
auto_approve_new_contacts(CRM)   # creation cards approved as a user would (12-01)

import tools.profile as PR  # noqa: E402

_results: list[tuple[str, bool, str]] = []


def check(name: str):
    def wrap(fn):
        try:
            fn()
            _results.append((name, True, ""))
        except AssertionError as e:
            _results.append((name, False, f"assertion: {e}"))
        except Exception as e:
            _results.append((name, False, f"{type(e).__name__}: {e}"))
        return fn
    return wrap


class _temp_persona_dir:
    """Same fixture as tests/test_crm_merge_guard.py."""

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name)
        self._orig = (CRM.persona_data_dir, PR.persona_config_dir, CF.persona_data_dir)
        CRM.persona_data_dir = lambda persona=None: self.path / "data"
        PR.persona_config_dir = lambda persona=None: self.path / "config"
        CF.persona_data_dir = lambda persona=None: self.path / "data"
        return self.path

    def __exit__(self, *exc):
        CRM.persona_data_dir, PR.persona_config_dir, CF.persona_data_dir = self._orig
        self._tmp.cleanup()


def _iva() -> str:
    out = CRM.write_contact(name="Iva Diamond", contact_info={
        "email": "iva.diamond@bp.com", "phone": "+44 7914 352 618",
        "address": "12 Clarendon Road", "social": {"linkedin": "iva-d"}})
    assert "PENDING_CONFIRMATION" not in out and not out.startswith("Error"), out
    return out.splitlines()[0]


def _info(cid: str) -> dict:
    return next(c for c in CRM._load_contacts() if c["id"] == cid).get("contact_info") or {}


@check("an update carrying only an email keeps the stored phone, address and social")
def _keeps_other_keys():
    with _temp_persona_dir():
        cid = _iva()
        CRM.write_contact(name="", contact_id=cid, contact_info={"email": "iva.stod@gmail.com"})
        info = _info(cid)
        assert info.get("phone") == "+44 7914 352 618", info
        assert info.get("address") == "12 Clarendon Road", info
        assert info.get("social") == {"linkedin": "iva-d"}, info


@check("a new email becomes primary and the previous one is preserved (the 09-07 case)")
def _preserves_old_email():
    with _temp_persona_dir():
        cid = _iva()
        CRM.write_contact(name="", contact_id=cid, contact_info={"email": "iva.stod@gmail.com"})
        info = _info(cid)
        assert info.get("email") == "iva.stod@gmail.com", info
        assert info.get("other_emails") == ["iva.diamond@bp.com"], info


@check("re-writing the same email adds no duplicate")
def _same_email_no_dup():
    with _temp_persona_dir():
        cid = _iva()
        CRM.write_contact(name="", contact_id=cid, contact_info={"email": "IVA.DIAMOND@bp.com"})
        assert "other_emails" not in _info(cid), _info(cid)


@check("swapping back does not list the primary in other_emails")
def _swap_back():
    with _temp_persona_dir():
        cid = _iva()
        CRM.write_contact(name="", contact_id=cid, contact_info={"email": "iva.stod@gmail.com"})
        CRM.write_contact(name="", contact_id=cid, contact_info={"email": "iva.diamond@bp.com"})
        info = _info(cid)
        assert info.get("email") == "iva.diamond@bp.com", info
        assert info.get("other_emails") == ["iva.stod@gmail.com"], info


@check("an explicit other_emails list is how an address is dropped")
def _explicit_drop():
    with _temp_persona_dir():
        cid = _iva()
        CRM.write_contact(name="", contact_id=cid, contact_info={"email": "iva.stod@gmail.com"})
        CRM.write_contact(name="", contact_id=cid, contact_info={"other_emails": []})
        info = _info(cid)
        assert info.get("email") == "iva.stod@gmail.com", info
        assert not info.get("other_emails"), info


@check("social handles merge per platform")
def _social_merge():
    with _temp_persona_dir():
        cid = _iva()
        CRM.write_contact(name="", contact_id=cid, contact_info={"social": {"twitter": "@iva"}})
        assert _info(cid).get("social") == {"linkedin": "iva-d", "twitter": "@iva"}, _info(cid)


@check("contact_info={} still clears, as documented")
def _empty_clears():
    with _temp_persona_dir():
        cid = _iva()
        CRM.write_contact(name="", contact_id=cid, contact_info={})
        assert _info(cid) == {}, _info(cid)


@check("a preserved address is still a permitted email recipient")
def _recipient_allowlist():
    from tools.mail import _known_recipients
    with _temp_persona_dir():
        cid = _iva()
        CRM.write_contact(name="", contact_id=cid, contact_info={"email": "iva.stod@gmail.com"})
        allowed = _known_recipients()
        assert "iva.stod@gmail.com" in allowed and "iva.diamond@bp.com" in allowed, allowed


# ---------------------------------------------------------------------------
# [DB-1128-02] A field can be cleared, and the reply says exactly what was.
# Live 11-28 `notes: ""` changed nothing and the reply said "cleared" twice.
# ---------------------------------------------------------------------------

def _bill(**kw) -> str:
    out = CRM.write_contact(name="Bill Example", notes="Likes hiking.", employer="Acme Ltd",
                            nickname="Billy", contact_info={
                                "phone": "+44 7914 352 618",
                                "social": {"work_email": "bill@acme-example.org", "linkedin": "b-ex"}},
                            **kw)
    assert "PENDING_CONFIRMATION" not in out and not out.startswith("Error"), out
    return out.splitlines()[0]


def _rec(cid: str) -> dict:
    return next(c for c in CRM._load_contacts() if c["id"] == cid)


@check("clear_fields empties a note, and the result names what was cleared")
def _clear_note():
    with _temp_persona_dir():
        cid = _bill()
        out = CRM.write_contact(name="Bill Example", contact_id=cid, clear_fields=["notes"])
        assert _rec(cid).get("notes") == "", _rec(cid)
        assert "Cleared: notes." in out, out
        assert _rec(cid).get("employer") == "Acme Ltd", "an unnamed field was touched"


@check("an empty string still clears nothing (not reinterpreted)")
def _empty_string_noop():
    with _temp_persona_dir():
        cid = _bill()
        out = CRM.write_contact(name="Bill Example", contact_id=cid, notes="")
        assert _rec(cid).get("notes") == "Likes hiking.", _rec(cid)
        assert "Cleared" not in out, out


@check("one social handle is cleared without touching the rest of contact_info")
def _clear_social():
    with _temp_persona_dir():
        cid = _bill()
        out = CRM.write_contact(name="Bill Example", contact_id=cid,
                                clear_fields=["contact_info.social.work_email"])
        info = _rec(cid)["contact_info"]
        assert info.get("social") == {"linkedin": "b-ex"}, info
        assert info.get("phone") == "+44 7914 352 618", info
        assert "Cleared: contact_info.social.work_email." in out, out


@check("clearing an already-empty field says so instead of claiming a clear")
def _clear_already_empty():
    with _temp_persona_dir():
        cid = _bill()
        out = CRM.write_contact(name="Bill Example", contact_id=cid,
                                clear_fields=["spouse_name", "notes"])
        assert "Cleared: notes." in out and "Already empty, nothing cleared: spouse_name." in out, out


@check("unknown fields, the name, a create, and value+clear together are refused, nothing written")
def _clear_refusals():
    with _temp_persona_dir():
        cid = _bill()
        for kw in ({"clear_fields": ["favourite_colour"]}, {"clear_fields": ["name"]},
                   {"clear_fields": ["notes"], "notes": "New note"}):
            out = CRM.write_contact(name="Bill Example", contact_id=cid, **kw)
            assert out.startswith("Error: not saved"), (kw, out)
        assert _rec(cid).get("notes") == "Likes hiking.", _rec(cid)
        out = CRM.write_contact(name="Someone New", clear_fields=["notes"])
        assert out.startswith("Error"), out
        assert len(CRM._load_contacts()) == 1


@check("clearing an identity field asks as a rename does; approving it clears")
def _clear_identity_gated():
    with _temp_persona_dir():
        cid = _bill()
        out = CRM.write_contact(name="Bill Example", contact_id=cid, clear_fields=["nickname"])
        assert "PENDING_CONFIRMATION" in out, out
        assert "nickname: Billy → (cleared)" in json.loads(out)["description"]
        assert _rec(cid).get("nickname") == "Billy", "cleared before approval"
        token = json.loads(out)["confirm_token"]
        CF.approve(token)
        outcome = CF.execute(token)
        assert outcome.get("status") == "executed", outcome
        assert _rec(cid).get("nickname") == "", _rec(cid)


@check("clearing a checked (imported) phone asks as replacing it does; the mark goes with it")
def _clear_checked_gated():
    with _temp_persona_dir():
        out = CRM.write_contact(name="Bill Example", contact_info={"phone": "+44 7914 352 618"},
                                _bulk=True, _verified_source="google_contacts")
        cid = out.splitlines()[0]
        out = CRM.write_contact(name="Bill Example", contact_id=cid,
                                clear_fields=["contact_info.phone"])
        assert "PENDING_CONFIRMATION" in out, out
        assert _rec(cid)["contact_info"].get("phone") == "+44 7914 352 618"
        token = json.loads(out)["confirm_token"]
        CF.approve(token)
        assert CF.execute(token).get("status") == "executed"
        rec = _rec(cid)
        assert "phone" not in rec["contact_info"], rec
        assert "phone" not in (rec.get("verified_details") or {}), rec


@check("clear_fields is in the tool schema, so a model can reach it")
def _clear_in_schema():
    props = CRM.WRITE_CONTACT_SCHEMA["input_schema"]["properties"]
    assert props.get("clear_fields", {}).get("type") == "array", props.get("clear_fields")


if __name__ == "__main__":
    failed = [r for r in _results if not r[1]]
    for name, ok, msg in _results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"\n      {msg}" if msg else ""))
    print(f"\n{len(_results) - len(failed)}/{len(_results)} passed")
    sys.exit(1 if failed else 0)
