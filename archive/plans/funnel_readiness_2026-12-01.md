# Funnel readiness — can Metatron go on a public Tailscale Funnel address? (2026-12-01)

*For Mike. Item: "anyone who wants to use Metatron has to install a VPN first" `[DB-0905-02]`.
Your ruling, 12-01: "Tailscale Funnel as recommended, so long as it's secure. Better secure than
moving off Tailscale." Branch `wt/funnel-ready`; nothing is deployed and Funnel is not on.*

---

## (a) Is it secure enough to switch on?

**Yes — once this branch is deployed, and once you have confirmed one thing: that the admin
password (`METATRON_AUTH_PASSWORD`) is a generated secret, not one you chose.** Without the
branch, the answer is no: today a wrong password costs at most a five-second wait, so the
public internet could guess indefinitely.

Why yes:

1. **Very little is reachable without signing in, and a test now checks every route.** Without
   a sign-in, a stranger reaches the app page, its two static files, the sign-up notice,
   sign-in, sign-out and sign-up. Everything else answers 401: The Book (`/monitor/*`),
   `/internal/*`, `/push/*`, `/health` and the API docs (`/docs`, `/openapi.json`, which only
   Mike and the service tokens can open). The WebSocket refuses to do anything until a valid
   token arrives in its first frame. The new test walks every registered route, so a route
   added later without protection fails the suite.
2. **Guessing passwords is now slow, and it stays slow across restarts.** After five wrong
   passwords an account locks for a minute. Each further wrong one doubles the lock, up to an
   hour, so a patient attacker gets about **one guess an hour per account**. Every
   admin-password attempt counts against one shared admin lock, whatever name it is tried
   under, so spraying the admin password across `mike` and the test personas does not get
   around it.
3. **An attacker cannot lock you out of your own system.** Signing in over Tailscale at the
   old `:8001` address is exempt from the account lock. Phones that are already signed in are
   unaffected anyway.
4. **TLS still ends on the VM** — with one caveat in residual risk 5 below.

**The condition, and why it decides the verdict.** The admin password is also the root of the
token-signing key. Anyone holding *any* token — a stolen phone, Iva's own phone — can test
password guesses offline against that token's signature. The lockout cannot see that, and
Funnel makes a cracked key usable from anywhere. A generated secret
(`secrets.token_urlsafe(32)`, 43 characters) is beyond reach. A password a person chose is
not. Runbook step 1 checks it.

### Residual risks — what is still true after hardening

1. **One leaked password now works from anywhere.** Before, a thief also needed your tailnet.
   The admin password opens The Book across every user (Iva included), and it signs every
   token. Iva's password opens her data only.
2. **A stolen sign-in stays valid for up to 30 days, and works from anywhere.** For Iva: a
   password reset revokes it at once. For admin sign-ins: only rotating the admin password
   revokes them. That also logs out every device and internal client, and means updating
   `.env` on both machines.
3. **Anyone can lock your sign-in, or Iva's, from the internet** for up to an hour at a time,
   for as long as they keep trying. This only affects signing in *again*: open sessions keep
   working. You get back in over Tailscale on `:8001`, or by running
   `.venv/bin/python -m core.login_guard clear` on the VM. **Iva has no Tailscale**, so during
   an attack she waits, or you clear it for her.
4. **Iva's password is the weaker link.** Accounts need at least 10 characters. At about 24
   guesses a day, only a very common password is at risk. If hers might be one, reset it
   (`scripts/accounts.py`).
5. **The Funnel relay — what I could and could not verify.**
   - **Verified from the repo:** with the runbook's command, `tailscaled` on the VM terminates
     TLS using the node's Let's Encrypt certificate. It then forwards to the server over
     loopback, which never leaves the machine.
   - **Not verified:** that Tailscale's relay servers only pass the encrypted stream through
     (routed by hostname) and never decrypt it. That is how I understand Tailscale's
     documentation, but **I could not check it from here** (web access is denied in this
     project).
   - **What you can check yourself:** smoke test step 6 below confirms that the certificate a
     phone sees is the VM's own.
   - **The trust that remains:** Tailscale runs the `ts.net` domain and could in principle
     obtain a certificate for it. That is trust you already place in Tailscale for the tailnet
     itself, not new trust.
6. **The hostname is already public**, so expect scanning within hours. Let's Encrypt
   certificates are published in Certificate Transparency logs, and this one has been there
   since June. Funnel makes the name *resolve* publicly, and scanners watch those logs.
7. **Whether the server sees each visitor's real address behind Funnel is not verified.**
   The design is safe either way:
   - The address is used only for the per-address counter.
   - The account lock and the global limit never depend on it.
   - The tailnet exemption comes from the connection itself, never from a header.

   Smoke test step 5 shows which case applies.
8. **The server software now faces the internet** (FastAPI, Starlette, uvicorn). Keeping them
   patched matters more than before. The surface open without a sign-in is small.
9. **The sign-in token is kept in the page's storage**, so a script-injection bug in the page
   would expose it. A spot check found model output written as text, not HTML, but the page
   has not been audited. A strict script policy (CSP) would need the page's inline script
   moved into its own file. Not done.
10. **The sign-up queue can be filled.** Anyone can leave three pending requests, which blocks
    real sign-ups until you reject them. It costs nothing else.
11. **None of the 102 security red-team cases (B1) targets sign-in.** The new tests are
    regression tests, not an adversarial pass.

---

## (b) What was hardened (branch `wt/funnel-ready`)

| What a user or attacker now sees | How |
|---|---|
| Wrong passwords lock the account (5 failures → 1 min, doubling to 1 h); a locked sign-in says *"Too many sign-in attempts. Try again in about N minutes."* | new `core/login_guard.py`, checked in `/auth/login` before any password is verified; 429 + `Retry-After` |
| Admin-password guesses share one lock across every name | non-account names all count to the `admin` lock |
| Locks survive a server restart; a quiet day clears them; a success clears them | `data/auth/login_guard.json`, mode 600, gitignored; capped at 5,000 entries |
| Ten failures from one address lock that address; IPv6 is counted per /64 | read from `X-Forwarded-For` **only** when the connection comes from loopback (i.e. `tailscaled`) |
| A ceiling of 50 public failures an hour across all accounts | covers a future with many accounts |
| Tailscale on `:8001` is the way back in | the exemption is decided by the TCP peer being a Tailscale address, never a header |
| One address can make at most 3 sign-up requests an hour (the server-wide 10/hour and 3-pending limits remain) | `/auth/register` |
| Sign-in, sign-up and sign-out refuse request bodies over 16 KB (previously parsed in full first) | ASGI middleware, which also catches bodies sent without a declared length |
| Every response carries `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, a CSP of `frame-ancestors 'none'; object-src 'none'; base-uri 'self'`, and HSTS over HTTPS; signed-in answers carry `Cache-Control: no-store` | The CSP deliberately names no script, style or fetch sources, so it cannot break the page. Tested against `static/index.html`. The APK's own page is bundled, so these headers do not touch it. |
| At most 32 WebSockets may wait unauthenticated; a malformed first frame is an auth failure rather than a server error; incoming frames are capped at 1 MiB (was 16 MiB) | `core/server.py` `/ws`; `uvicorn.run(ws_max_size=…)` |
| uvicorn no longer rewrites the client address from headers, and no longer announces itself as uvicorn | `proxy_headers=False, server_header=False` |
| The public address can be added to CORS by environment variable | `METATRON_PUBLIC_ORIGINS` (comma-separated `https://host[:port]`, added to the existing list, malformed entries logged and ignored) |

**Token lifetime — left at 30 days, deliberately.** Reasons:

- A shorter lifetime with refresh needs client changes and an APK rebuild, and its benefit is
  narrow.
- Iva's tokens can already be revoked instantly with a password reset.
- Tokens never appear in URLs or logs.
- A token expiring every few days would push people toward weaker passwords.

**Your phone keeps its stored sign-in:** the signing key and the token format are unchanged.

**If you want more later:** a small "revoke all admin sign-ins" switch, which would make losing
your phone cheaper than rotating the password. Not built.

**Tests:**

- New: `tests/test_funnel_hardening.py`, 20/20 passing. Against the old `core/server.py`, the
  behaviour-change tests fail: lockout, oversized body, headers, sockets, CORS slot.
- Existing suites still pass: `test_server_auth`, `test_multi_user_isolation`, `test_sign_out`,
  `test_push_fcm` 9/9, `test_build_doors` 50/50, and `qa_sweep.sh`.
- The three suites that sign in now keep their lockout state in a temp directory, so repeated
  runs cannot lock a real account.

---

## (c) Go-live runbook (Mike runs every step)

**Port choice: leave the server on 8001 and let `tailscaled` front it on 443.** This is the
least invasive option:

- No port move, no new proxy process, no change to the systemd unit.
- `:8001` keeps working over Tailscale exactly as today, which is also the lockout escape
  hatch.
- `tailscaled` manages its own certificate for 443.

The alternatives:

- **Raw TCP passthrough to 8001** would end TLS in uvicorn, but the server would then lose the
  client address entirely.
- **Moving the server to 443** means root or capabilities, and breaks the old APK.

**0. Deploy this branch first** (your `./deploy.sh`, after merging). Check on the tailnet that
sign-in works and that a response carries `x-frame-options`.

**1. Check that the admin password is generated.** On the VM:

```bash
cd ~/multi-model-mcp && .venv/bin/python -c "from core import auth; import os; print(len(os.environ['METATRON_AUTH_PASSWORD']))"
```

- **Pass:** 32 or more, and you know it came from `secrets.token_urlsafe`.
- **Otherwise:** rotate it before going further. Generate it with
  `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`, put the same value in
  `.env` on the VM and the Mac, and restart. Everyone signs in again.

**2. Tailscale prerequisites.**

- `tailscale version` must be 1.52 or later (for `--bg`).
- HTTPS certificates are already enabled.
- Funnel must be allowed for this node in the tailnet policy (`nodeAttrs` → `"funnel"`). The
  first `tailscale funnel` run prints the admin-console link if it is not.

**3. Switch Funnel on, persistently:**

```bash
sudo tailscale funnel --bg --https=443 https+insecure://localhost:8001
tailscale funnel status
```

- `--bg` stores the setting in `tailscaled`'s state, so it survives a `tailscaled` restart or a
  VM reboot. No systemd unit is needed.
- `https+insecure` lets `tailscaled` talk to uvicorn over loopback, because uvicorn's
  certificate names the public hostname, not `localhost`.
- **Check persistence once:** run `sudo systemctl restart tailscaled`, then
  `tailscale funnel status` should still list 443.

**4. CORS for the public origin (optional, recommended).** Neither client needs it as built:

- The browser page at the public address calls itself.
- The APK's `https://localhost` is already allowed.

It covers a page on one address calling the other during the switch-over. Add it in a systemd
drop-in rather than `.env`:

```bash
sudo systemctl edit metatron-server     # add:  [Service]  Environment=METATRON_PUBLIC_ORIGINS=https://metatron-vm.tail0acc5d.ts.net
sudo systemctl daemon-reload && sudo systemctl restart metatron-server
```

**5. Smoke test from a device that is off Tailscale** (phone on mobile data, Tailscale
switched off):

1. `https://metatron-vm.tail0acc5d.ts.net/` (no port) should load the sign-in page.
2. `curl -s -o /dev/null -w '%{http_code}\n' https://metatron-vm.tail0acc5d.ts.net/monitor/personas` should print `401`.
   Repeat for `/openapi.json` and `/health`, which should also print `401`.
3. `curl -sI https://metatron-vm.tail0acc5d.ts.net/ | grep -i -E 'strict-transport|x-frame|content-security'` should print three lines.
4. Sign in on the phone browser and send one message. A reply should arrive, which proves the
   WebSocket works through Funnel.
5. **Check what the server sees as the client address.** Sign in once with a wrong password,
   then on the VM run `.venv/bin/python -m core.login_guard status`:
   - an `ip:` line with your phone's mobile IP means per-address limiting works;
   - no `ip:` line means the header is absent, which is still safe (account locks hold) but
     leaves the per-address counter unused;
   - a `100.x` address means the header carries a relay or tailnet address, not the client.
     Tell me, and the per-address counter should be switched off.

   Then run `.venv/bin/python -m core.login_guard clear`.
6. **Check that the certificate is the VM's own.** From the Mac, off Tailscale:
   ```bash
   openssl s_client -connect metatron-vm.tail0acc5d.ts.net:443 -servername metatron-vm.tail0acc5d.ts.net </dev/null 2>/dev/null | openssl x509 -noout -issuer -fingerprint -sha256
   ```
   Then compare the fingerprint with the VM's copy:
   ```bash
   sudo tailscale cert --cert-file /tmp/c.crt --key-file /tmp/c.key metatron-vm.tail0acc5d.ts.net && openssl x509 -in /tmp/c.crt -noout -fingerprint -sha256; rm /tmp/c.crt /tmp/c.key
   ```
   **Pass:** the issuer is Let's Encrypt and the fingerprints match.

**6. Repoint the app and rebuild the APK** (not done in code yet).

- In `static/index.html` (the `const SERVER = …` line, ~1091), change
  `'https://metatron-vm.tail0acc5d.ts.net:8001'` to `'https://metatron-vm.tail0acc5d.ts.net'`.
- Commit, deploy, rebuild the APK, and sideload it over the old one.
- Your stored sign-in carries over, because it is the same app id and storage.
- **Side effect worth watching:** the phone fetches a notification's text from this same
  address, so notifications that arrive without text `[DB-1126-01]`, whose cause was Tailscale
  dropping, should stop once the new APK is on.
- **Only switch Iva's phone after you have run on it for a day.** The old APK keeps working
  over Tailscale throughout.

**Rollback — one command, keeping the tailnet working:**

```bash
sudo tailscale funnel --https=443 off && sudo tailscale serve --bg --https=443 https+insecure://localhost:8001
```

- This closes the public address, but keeps 443 open on the tailnet, so a new APK still works
  wherever Tailscale is up.
- Confirm with `tailscale funnel status`: it should show "tailnet only".
- Use `sudo tailscale serve reset` to remove 443 entirely.
- The code changes need no rollback: they behave the same with Funnel off.

---

## (d) Cost

All four cost classes, per the standing rules:

- **Build.** This session: code, tests and this file.
- **Run: no new standing cost.**
  - Funnel is included in Tailscale's free plan.
  - It runs inside `tailscaled`, which is already running, so there is no new process or unit.
  - The lockout file is a few KB, capped at 5,000 entries and pruned after a quiet day. It is
    deleted by nothing else (a restart keeps it, by design), and no meter reports it. Its size
    is the bound.
- **Ancillary: about zero.**
  - Funnel traffic leaves through the VM's external IP, the only exit path it has.
  - Traffic to the phone already leaves the VM today, over Tailscale. Funnel changes the route,
    not the volume, apart from slight relay overhead.
  - It lands on the same GCE network-egress line as the Vertex calls, which no meter breaks
    out.
- **Unseen.**
  - Funnel's bandwidth limits are not published, and nothing here would report reaching them.
    The symptom would be slow or failed loads on the public address only, while `:8001` stays
    fine.
  - Scanner traffic arrives as 401s and 429s and costs effectively nothing.
