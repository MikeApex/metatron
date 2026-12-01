"""
tests/_crm_new_contact.py — fixture setup for tests that CREATE contacts to then test something else.

Since 2026-12-01 (Mike: "show a card for new people to confirm spelling and details") every new
contact asks on a card before it is saved. Tests about updates, dedup evidence, placeholders and
provenance create their fixtures with write_contact; this approves exactly those creation cards,
the way a user would (tools.confirm.approve → execute), and returns what the save returned.

It does NOT touch a near-match card ("Similar existing contact(s)"), an update, or a call that
already carries a token — tests of the gates themselves still see PENDING_CONFIRMATION.
"""
import json


def auto_approve_new_contacts(CRM) -> None:
    import tempfile
    from pathlib import Path
    import tools.confirm as CF
    real = CRM.write_contact
    # Some suites run with no persona bound and point only the CRM at a temp dir. The card
    # needs a store: when no persona resolves, the confirmation store gets its own temp dir.
    _store = Path(tempfile.mkdtemp(prefix="crm_cards_"))
    _orig_dir = CF.persona_data_dir

    def _card_dir(persona=None):
        try:
            return _orig_dir(persona)
        except Exception:  # noqa: BLE001 — PersonaError in an unbound test
            return _store

    CF.persona_data_dir = _card_dir

    def write_contact(*a, **kw):
        out = real(*a, **kw)
        s = str(out)
        if (not kw.get("contact_id") and not kw.get("confirm_token")
                and "PENDING_CONFIRMATION" in s and "as a new contact?" in s
                and "Similar existing contact" not in s):
            token = json.loads(s)["confirm_token"]
            CF.approve(token)
            res = CF.execute(token)
            return res.get("result", s) if res.get("status") == "executed" else s
        return out

    write_contact.__wrapped__ = real
    CRM.write_contact = write_contact
