"""
tests/test_sign_out.py — signing out of the app actually signs you out (DB-1029-11).

Until this route existed the app had no sign-out: the session cookie is HttpOnly, so the
page could forget its own copy of the token but never the cookie, and tapping the name only
showed the sign-in screen over a sign-in that was still live.

Covers /auth/logout:
  - the cookie is cleared with the attributes it was set with (HttpOnly, Secure,
    SameSite=Lax, Path=/) — a deletion whose attributes differ can leave the browser
    holding the original;
  - a request after sign-out is unauthenticated;
  - signing out twice, or with no sign-in at all, is harmless;
  - the browser's push subscription is dropped only for the account that owns it — the
    route is open, so an endpoint alone never removes anyone's subscription.

    .venv/bin/python tests/test_sign_out.py
    .venv/bin/python -m pytest tests/test_sign_out.py -q
"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

TEST_PASSWORD = "test-password-not-the-real-one"
os.environ["METATRON_AUTH_PASSWORD"] = TEST_PASSWORD

from fastapi.testclient import TestClient  # noqa: E402

from core import auth  # noqa: E402
from core import push  # noqa: E402
from core.server import app  # noqa: E402

# https: the cookie is Secure, and over http the client would never send it back.
client = TestClient(app, base_url="https://testserver")

# A tracked synthetic persona with an identity file — the admin password opens it.
PERSONA = "danny_park"
OTHER = "other_persona"

_tmp = tempfile.TemporaryDirectory()
# Sign-in lockout state in this run's temp dir, never data/auth/ — a run's deliberate wrong
# passwords must not accumulate across runs into a real lock (core/login_guard.py).
from core import login_guard  # noqa: E402
login_guard._reset_for_tests(Path(_tmp.name) / "login_guard.json")
_SAVED_PUSH = (push._SUBSCRIPTIONS_FILE, push._LOCK_FILE)


def setup_module(module=None):
    """Push writes go to a temp file, never data/push_subscriptions.json."""
    push._SUBSCRIPTIONS_FILE = Path(_tmp.name) / "push_subscriptions.json"
    push._LOCK_FILE = Path(_tmp.name) / ".push.lock"


def teardown_module(module=None):
    push._SUBSCRIPTIONS_FILE, push._LOCK_FILE = _SAVED_PUSH


def _login():
    client.cookies.clear()
    r = client.post("/auth/login", json={"username": PERSONA, "password": TEST_PASSWORD})
    assert r.status_code == 200, r.text
    assert auth.COOKIE_NAME in client.cookies
    return r.json()["token"]


def _session_set_cookie(r) -> str:
    lines = [v for k, v in r.headers.multi_items()
             if k.lower() == "set-cookie" and v.startswith(auth.COOKIE_NAME + "=")]
    assert len(lines) == 1, f"expected one {auth.COOKIE_NAME} Set-Cookie, got {lines}"
    return lines[0]


def _attrs(set_cookie: str) -> dict:
    out = {}
    for part in set_cookie.split(";")[1:]:
        k, _, v = part.strip().partition("=")
        out[k.lower()] = v
    return out


# --- the cookie ------------------------------------------------------------

def test_sign_out_clears_cookie_with_the_attributes_it_was_set_with():
    client.cookies.clear()
    login = client.post("/auth/login", json={"username": PERSONA, "password": TEST_PASSWORD})
    set_attrs = _attrs(_session_set_cookie(login))
    r = client.post("/auth/logout")
    assert r.status_code == 200, r.text
    cleared = _session_set_cookie(r)
    attrs = _attrs(cleared)
    assert cleared.startswith(f'{auth.COOKIE_NAME}=""') or cleared.startswith(f"{auth.COOKIE_NAME}=;"), cleared
    assert attrs.get("max-age") == "0", cleared
    for flag in ("httponly", "secure"):
        assert flag in set_attrs and flag in attrs, f"{flag} differs: {set_attrs} vs {attrs}"
    for key in ("path", "samesite"):
        assert set_attrs.get(key, "").lower() == attrs.get(key, "").lower(), \
            f"{key} differs: {set_attrs} vs {attrs}"
    assert "domain" not in attrs and "domain" not in set_attrs


def test_request_after_sign_out_is_unauthenticated():
    _login()
    assert client.get("/health").status_code == 200      # the cookie alone signs it in
    assert client.post("/auth/logout").status_code == 200
    assert auth.COOKIE_NAME not in client.cookies
    assert client.get("/health").status_code == 401


def test_signing_out_twice_is_harmless():
    _login()
    assert client.post("/auth/logout").status_code == 200
    second = client.post("/auth/logout")
    assert second.status_code == 200
    assert second.json().get("status") == "signed_out"
    assert client.get("/health").status_code == 401


def test_sign_out_with_no_sign_in_at_all_succeeds():
    """A phone whose token already expired must still be able to clear what it holds."""
    client.cookies.clear()
    r = client.post("/auth/logout", json={})
    assert r.status_code == 200
    _session_set_cookie(r)


def test_sign_out_opens_nothing_else():
    """The one open route that clears a cookie grants nothing: the gate is unchanged."""
    client.cookies.clear()
    client.post("/auth/logout")
    assert client.get("/health").status_code == 401
    assert client.get("/monitor/file", params={"path": "x"}).status_code == 401


# --- the browser's push subscription ----------------------------------------

def _subs() -> list[dict]:
    return push._load_subscriptions()


def test_sign_out_drops_this_accounts_browser_subscription():
    setup_module()
    push._write_subscriptions([])
    push.save_subscription({"endpoint": "https://push.example/mine", "keys": {}}, PERSONA)
    push.save_subscription({"endpoint": "https://push.example/kept", "keys": {}}, PERSONA)
    token = _login()
    r = client.post("/auth/logout", headers={"Authorization": f"Bearer {token}"},
                    json={"push_endpoint": "https://push.example/mine"})
    assert r.status_code == 200
    assert [s["endpoint"] for s in _subs()] == ["https://push.example/kept"]


def test_sign_out_never_drops_another_accounts_subscription():
    setup_module()
    push._write_subscriptions([])
    push.save_subscription({"endpoint": "https://push.example/theirs", "keys": {}}, OTHER)
    token = _login()
    client.post("/auth/logout", headers={"Authorization": f"Bearer {token}"},
                json={"push_endpoint": "https://push.example/theirs"})
    assert [s["persona"] for s in _subs()] == [OTHER]


def test_sign_out_without_a_sign_in_never_drops_a_subscription():
    """The route is open; an endpoint is not proof of who owns it."""
    setup_module()
    push._write_subscriptions([])
    push.save_subscription({"endpoint": "https://push.example/mine", "keys": {}}, PERSONA)
    client.cookies.clear()
    r = client.post("/auth/logout", json={"push_endpoint": "https://push.example/mine"})
    assert r.status_code == 200
    assert len(_subs()) == 1


if __name__ == "__main__":
    setup_module()
    failures = []
    try:
        for name, fn in sorted(globals().items()):
            if name.startswith("test_") and callable(fn):
                try:
                    fn()
                    print(f"  PASS  {name}")
                except Exception as exc:
                    failures.append((name, exc))
                    print(f"  FAIL  {name}: {exc!r}")
    finally:
        teardown_module()
    print()
    if failures:
        print(f"{len(failures)} failed")
        sys.exit(1)
    print("all passed")
