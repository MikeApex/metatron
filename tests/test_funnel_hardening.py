"""
tests/test_funnel_hardening.py — what has to hold before the server sits at a public Tailscale
Funnel address `[DB-0905-02]` (archive/plans/funnel_readiness_2026-12-01.md).

Today an attacker must be on the tailnet before the password matters; behind Funnel the sign-in
is the only control. So this covers: what an unauthenticated internet client can reach, the
sign-in lockout (per account, per address, global, persisted, tailnet as the way back in),
sign-up limits, oversized bodies on the open routes, security headers, the CORS slot for the
public address, and unauthenticated WebSockets.

Run:
    .venv/bin/python tests/test_funnel_hardening.py
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

TEST_PASSWORD = "test-password-not-the-real-one"
os.environ["METATRON_AUTH_PASSWORD"] = TEST_PASSWORD

from fastapi.testclient import TestClient  # noqa: E402

from core import accounts, auth, login_guard  # noqa: E402
from core import server  # noqa: E402

_tmp = tempfile.TemporaryDirectory()
TMP = Path(_tmp.name)
PERSONA = "danny_park"          # tracked synthetic persona the admin password opens


class _Clock:
    t = 1_900_000_000.0

    def __call__(self):
        return self.t


clock = _Clock()


def _fresh():
    """Clean guard state in a temp file, a frozen clock, and the server-wide limits reset."""
    login_guard._reset_for_tests(TMP / f"guard_{clock.t}.json")
    login_guard._now = clock
    clock.t += 100_000
    auth._failed_attempts = 0
    server._register_attempts.clear()
    server._register_failures = 0
    accounts.ACCOUNTS_PATH = TMP / "accounts" / "accounts.json"


def _client(peer="203.0.113.9"):
    return TestClient(server.app, base_url="https://testserver", client=(peer, 50000))


def _login(c, password=TEST_PASSWORD, username=PERSONA, headers=None):
    return c.post("/auth/login", json={"username": username, "password": password},
                  headers=headers or {})


# --- 1. what an unauthenticated internet client can reach --------------------------------

def test_every_route_but_the_app_shell_refuses_an_anonymous_caller():
    """Walk every registered route. Only auth.OPEN_PATHS / OPEN_PREFIXES answer without a
    sign-in; /docs, /openapi.json, /monitor/*, /internal/*, /push/* all say 401."""
    _fresh()
    c = _client()
    reached = []
    for route in server.app.routes:
        path = getattr(route, "path", "")
        methods = getattr(route, "methods", None) or set()
        if not path or path.startswith("/ws") or auth.is_open_path(path):
            continue
        concrete = re.sub(r"\{[^}]+\}", "x", path)
        if concrete.startswith("/static"):
            continue
        for m in sorted(methods - {"HEAD", "OPTIONS"}) or ["GET"]:
            r = c.request(m, concrete)
            if r.status_code != 401:
                reached.append((m, concrete, r.status_code))
    assert not reached, f"reachable without a sign-in: {reached}"


def test_static_serves_only_the_app_shell():
    """Nothing but the three tracked client files may sit in static/: everything there is
    public behind Funnel."""
    tracked = subprocess.run(["git", "ls-files", "static"], cwd=ROOT, capture_output=True,
                             text=True).stdout.split()
    assert sorted(tracked) == ["static/index.html", "static/offline.html", "static/sw.js"], tracked
    r = _client().get("/static/../core/auth.py")
    assert r.status_code == 404 or "_signing_key" not in r.text


# --- 2. sign-in lockout ------------------------------------------------------------------

def test_source_address_rules():
    s = login_guard.source_of
    # Behind Funnel: tailscaled connects from loopback; the rightmost forwarded hop is the client.
    assert s("127.0.0.1", "198.51.100.7").address == "198.51.100.7"
    assert s("127.0.0.1", "10.9.9.9, 198.51.100.7").address == "198.51.100.7"
    assert s("::1", "198.51.100.7").address == "198.51.100.7"
    # Loopback with no header: unknown — never one shared bucket for everyone.
    assert s("127.0.0.1", None).address is None
    # A forged tailnet address in the header never earns the tailnet exemption.
    assert s("127.0.0.1", "100.100.1.1").tailnet is False
    # A direct tailnet peer is the exemption.
    assert s("100.101.102.103", None).tailnet is True
    assert s("fd7a:115c:a1e0::1", None).tailnet is True
    # IPv6 is keyed by its /64, so a host cannot rotate through its own block.
    assert s("127.0.0.1", "2001:db8:1:2::5").address == s("127.0.0.1", "2001:db8:1:2::99").address
    assert s("::ffff:127.0.0.1", "198.51.100.7").address == "198.51.100.7"
    assert s("testclient", "198.51.100.7").address is None and not s("garbage", None).tailnet


def test_admin_password_locks_after_five_failures_even_for_the_right_password():
    """Behaviour change: before this, a sixth guess was merely delayed, never refused."""
    _fresh()
    c = _client()
    for _ in range(5):
        assert _login(c, "wrong-guess").status_code == 401
    r = _login(c)
    assert r.status_code == 429, r.status_code
    assert int(r.headers["retry-after"]) > 0
    assert "Too many sign-in attempts" in r.json()["detail"]
    clock.t += 61                      # the first lock is a minute
    assert _login(c).status_code == 200


def test_spraying_the_admin_password_across_names_shares_one_count():
    _fresh()
    c = _client()
    for name in ("mike", "nobody1", "nobody2", "maya_torres", "sarah_chen"):
        _login(c, "wrong", username=name)
    assert _login(c).status_code == 429


def test_locks_double_and_cap_at_an_hour_and_attempts_during_a_lock_do_not_count():
    _fresh()
    src = login_guard.source_of("127.0.0.1", None)
    for _ in range(5):
        login_guard.record_failure("acct:x", src)
    assert 59 <= login_guard.check("acct:x", src) <= 61
    for _ in range(20):                         # refused unread — never recorded
        assert login_guard.check("acct:x", src) > 0
    clock.t += 61
    login_guard.record_failure("acct:x", src)   # 6th → 2 minutes
    assert 119 <= login_guard.check("acct:x", src) <= 121
    for _ in range(30):
        clock.t += 4000
        login_guard.record_failure("acct:x", src)
    assert login_guard.check("acct:x", src) <= 3601


def test_success_clears_and_a_quiet_day_forgets():
    _fresh()
    src = login_guard.source_of("127.0.0.1", "198.51.100.7")
    for _ in range(4):
        login_guard.record_failure("acct:x", src)
    login_guard.record_success("acct:x", src)
    login_guard.record_failure("acct:x", src)
    assert login_guard.check("acct:x", src) == 0
    for _ in range(4):
        login_guard.record_failure("acct:y", src)
    clock.t += 25 * 3600
    login_guard.record_failure("acct:z", src)    # prunes on the way past
    login_guard.record_failure("acct:y", src)
    assert login_guard.check("acct:y", src) == 0, "a day-old run of failures must not count"


def test_per_address_lock_when_the_address_is_known():
    _fresh()
    a = login_guard.source_of("127.0.0.1", "198.51.100.7")
    b = login_guard.source_of("127.0.0.1", "198.51.100.8")
    for i in range(10):                          # ten accounts, one address
        login_guard.record_failure(f"acct:u{i}", a)
    assert login_guard.check("acct:fresh", a) > 0
    assert login_guard.check("acct:fresh", b) == 0


def test_global_ceiling_on_public_failures():
    _fresh()
    for i in range(login_guard.GLOBAL_MAX_FAILURES):
        login_guard.record_failure(f"acct:u{i}", login_guard.Source(None, False))
    assert login_guard.check("acct:new", login_guard.Source(None, False)) > 0
    assert login_guard.check("acct:new", login_guard.Source("100.64.0.9", True)) == 0
    clock.t += 3601
    assert login_guard.check("acct:new", login_guard.Source(None, False)) == 0


def test_the_tailnet_is_the_way_back_in():
    """An attacker locking `mike` from the internet does not lock Mike's own tailnet sign-in."""
    _fresh()
    public = _client("127.0.0.1")
    for _ in range(5):
        _login(public, "wrong", headers={"X-Forwarded-For": "198.51.100.7"})
    assert _login(public, headers={"X-Forwarded-For": "198.51.100.66"}).status_code == 429
    assert _login(_client("100.101.102.103")).status_code == 200


def test_the_lock_survives_a_restart():
    _fresh()
    c = _client()
    for _ in range(5):
        _login(c, "wrong")
    path = login_guard.STATE_PATH
    assert path.exists() and (path.stat().st_mode & 0o777) == 0o600
    login_guard._state = None                    # a new process reads the file
    assert _login(c).status_code == 429


def test_clear_unlocks():
    _fresh()
    c = _client()
    for _ in range(5):
        _login(c, "wrong")
    assert login_guard.clear("admin") == 1
    assert _login(c).status_code == 200


# --- 3. sign-up -------------------------------------------------------------------------

def _register(c, name, xff):
    return c.post("/auth/register", headers={"X-Forwarded-For": xff},
                  json={"username": name, "display_name": "X", "password": "short",
                        "consent": {}})


def test_one_address_cannot_spend_the_whole_signup_allowance():
    _fresh()
    c = _client("127.0.0.1")
    for i in range(3):
        assert _register(c, f"zz_flood{i}", "198.51.100.7").status_code == 400
    assert _register(c, "zz_flood9", "198.51.100.7").status_code == 429
    assert _register(c, "zz_other", "198.51.100.8").status_code == 400


def test_open_routes_refuse_an_oversized_body():
    """Behaviour change: the body used to be parsed in full before any check."""
    _fresh()
    c = _client()
    big = {"username": PERSONA, "password": "x", "pad": "y" * 20_000}
    assert c.post("/auth/login", json=big).status_code == 413
    assert c.post("/auth/register", json=big).status_code == 413

    def chunks():                                 # chunked: no Content-Length to trust
        for _ in range(40):
            yield b"x" * 1024
    r = c.post("/auth/login", content=chunks(), headers={"Content-Type": "application/json"})
    assert r.status_code == 413
    assert _login(c).status_code == 200           # a normal body still reaches the route


# --- 4. headers ---------------------------------------------------------------------------

def test_security_headers_on_the_shell_and_on_a_refusal():
    _fresh()
    c = _client()
    for r in (c.get("/"), c.get("/static/offline.html"), c.get("/health")):
        assert r.headers["x-content-type-options"] == "nosniff"
        assert r.headers["x-frame-options"] == "DENY"
        assert r.headers["referrer-policy"] == "no-referrer"
        assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
        assert r.headers["strict-transport-security"].startswith("max-age=")
    assert c.get("/health").headers["cache-control"] == "no-store"
    assert c.get("/").headers["cache-control"] == "no-store"      # its own, not doubled


def test_the_csp_cannot_break_the_page():
    """No fetch directive (script/style/connect/img/default-src) is set, so nothing the
    single-page client loads can be blocked; and the page uses none of what is restricted."""
    csp = dict(server._SECURITY_HEADERS)[b"content-security-policy"].decode()
    for d in ("default-src", "script-src", "style-src", "connect-src", "img-src", "media-src"):
        assert d not in csp
    html = (ROOT / "static" / "index.html").read_text().lower()
    for tag in ("<base", "<object", "<embed", "<iframe", "<frame"):
        assert tag not in html, f"{tag} would be affected by the CSP / X-Frame-Options"


# --- 5. CORS --------------------------------------------------------------------------

def test_public_origin_slot():
    assert server._public_origins("https://a.b.ts.net, https://c.ts.net:8443/") == [
        "https://a.b.ts.net", "https://c.ts.net:8443"]
    assert server._public_origins("http://a.ts.net,https://*.ts.net,https://a/x,") == []
    out = subprocess.run(
        [sys.executable, "-c",
         "from core import server; print('|'.join(server.ALLOWED_ORIGINS))"],
        cwd=ROOT, capture_output=True, text=True, timeout=120,
        env={**os.environ, "METATRON_PUBLIC_ORIGINS": "https://example-vm.example.ts.net"})
    origins = out.stdout.strip().splitlines()[-1].split("|")
    assert "https://example-vm.example.ts.net" in origins, out.stderr[-500:]
    assert "https://localhost" in origins, "the Android app's origin must stay"


# --- 6. WebSocket ---------------------------------------------------------------------

def test_unauthenticated_sockets_are_capped():
    _fresh()
    c = _client()
    saved = server._ws_unauthenticated
    server._ws_unauthenticated = server._WS_UNAUTHENTICATED_MAX
    try:
        from starlette.websockets import WebSocketDisconnect
        try:
            with c.websocket_connect("/ws") as ws:
                ws.receive_json()
            raised = None
        except WebSocketDisconnect as e:
            raised = e.code
        assert raised == 1013, raised
    finally:
        server._ws_unauthenticated = saved


def test_a_non_object_opening_frame_is_an_auth_failure():
    _fresh()
    with _client().websocket_connect("/ws") as ws:
        ws.send_json([])
        assert ws.receive_json() == {"type": "auth_failed"}
    assert server._ws_unauthenticated == 0, "the pending-socket count must not leak"


def test_uvicorn_runs_without_proxy_rewriting():
    """uvicorn's default rewrites the client address from X-Forwarded-For for a 127.0.0.1
    peer — every Funnel request — which would hide the TCP peer login_guard relies on."""
    src = (ROOT / "core" / "server.py").read_text()
    main = src[src.index('if __name__ == "__main__":'):]
    assert "proxy_headers=False" in main and "server_header=False" in main
    assert "ws_max_size=" in main


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items(), key=lambda kv: 0)
             if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  PASS  {name}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  FAIL  {name}: {type(e).__name__}: {e}")
    print(f"\n{len(tests) - failed} passed, {failed} failed, {len(tests)} total")
    sys.exit(1 if failed else 0)
