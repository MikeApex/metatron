"""
core/login_guard.py — sign-in lockout that holds when the server is on the public internet.

Until the server was put behind a public Tailscale Funnel address `[DB-0905-02]`, an attacker
had to be on the tailnet before the password mattered. Behind Funnel the password is the only
control, so wrong guesses have to stop being cheap. `core/auth.py`'s `failure_delay()` alone
does not do that: it is one per-process counter, it caps at five seconds, and a restart resets
it.

**Three counters, checked before any password is verified:**

  - **per account** — every failed sign-in against one account (`acct:<name>`). Every attempt
    that is not an account — the admin password, under `mike`, a test persona or a made-up
    name — shares one bucket, `admin`, because they are all guesses at the same secret, and
    spraying it across names must not reset the count.
  - **per source address** — when the address can be trusted (below). IPv6 is keyed by its
    /64, since one host is routinely given a whole /64 to rotate through.
  - **one global ceiling** on public failures an hour — insurance for when there are enough
    accounts that per-account locks alone would allow a lot of guessing in total.

Five consecutive failures lock an account for a minute; each further failure doubles the lock,
up to an hour. So a patient attacker gets about one guess an hour per account. Attempts made
during a lock are refused unread and **do not count** — hammering a locked account must not
extend the lock forever for its owner. A success clears the account and the address; a quiet
day clears everything.

**Where the source address comes from.** Funnel reaches this server through `tailscaled` on
the VM, which connects from loopback and puts the real client in `X-Forwarded-For`. So:

  - peer is loopback + `X-Forwarded-For` present → the header's **rightmost** entry (the one the
    proxy wrote, whether it appends or overwrites). Used for the per-address counter only.
  - peer is loopback, no header → address unknown; no per-address counter (one shared bucket
    would lock everybody out together).
  - peer is a Tailscale address (100.64.0.0/10, fd7a:115c:a1e0::/48) → **a direct tailnet
    connection to port 8001**, which the public cannot make: the VM firewall admits no public
    ingress, and a TCP source address cannot be forged across the internet.

**The tailnet is the way back in.** A direct tailnet connection is exempt from the per-account
and global locks — it keeps a per-address one — so an attacker who locks Mike's account from
the internet locks only the public path. Mike signs in at the old `:8001` address over
Tailscale. **That exemption is never granted on a header**: if the proxy ever passed a forged
`X-Forwarded-For` through, the worst it could do is dodge the per-address counter, never the
account lock.

Persisted (`data/auth/login_guard.json`, mode 600) so a restart does not hand an attacker a
fresh set of guesses. Clearing it by hand, on the VM:

    .venv/bin/python -m core.login_guard status
    .venv/bin/python -m core.login_guard clear            # everything
    .venv/bin/python -m core.login_guard clear admin      # one key
"""

from __future__ import annotations

import ipaddress
import json
import logging
import os
import sys
import threading
import time
from pathlib import Path

logger = logging.getLogger(__name__)

STATE_PATH = Path(os.environ.get("METATRON_LOGIN_GUARD_PATH")
                  or Path(__file__).parent.parent / "data" / "auth" / "login_guard.json")

ACCOUNT_THRESHOLD = 5          # consecutive failures before an account locks
IP_THRESHOLD = 10              # … before an address locks
BASE_LOCK_SECONDS = 60
MAX_LOCK_SECONDS = 3600
FORGET_AFTER_SECONDS = 24 * 3600
GLOBAL_WINDOW_SECONDS = 3600
GLOBAL_MAX_FAILURES = 50       # public failures an hour, across every account
MAX_KEYS = 5000                # bounds the file however many addresses an attacker rotates

# Sign-up, per source address. In memory: the account store's MAX_PENDING already bounds what
# can wait at once, so this only stops one address using up the server-wide hourly allowance.
REGISTER_PER_ADDRESS = 3
REGISTER_WINDOW_SECONDS = 3600

ADMIN_KEY = "admin"
_TAILNET = (ipaddress.ip_network("100.64.0.0/10"), ipaddress.ip_network("fd7a:115c:a1e0::/48"))

_now = time.time               # tests replace this
_lock = threading.Lock()
_state: dict | None = None
_register_seen: dict[str, list[float]] = {}


class Source:
    """Where a request came from, as far as it can be trusted."""
    __slots__ = ("address", "tailnet")

    def __init__(self, address: str | None, tailnet: bool) -> None:
        self.address = address      # the per-address key's value, or None if unknown
        self.tailnet = tailnet      # a direct connection from the tailnet

    def __repr__(self) -> str:
        return f"Source(address={self.address!r}, tailnet={self.tailnet})"


def _parse(text: str | None):
    try:
        ip = ipaddress.ip_address((text or "").strip().strip("[]"))
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip


def _address_key(ip) -> str:
    if isinstance(ip, ipaddress.IPv6Address):
        return str(ipaddress.ip_network(f"{ip}/64", strict=False))
    return str(ip)


def source_of(peer: str | None, forwarded_for: str | None) -> Source:
    """
    The trustworthy source of a request: `peer` is the TCP peer address (never a header),
    `forwarded_for` the raw `X-Forwarded-For`. See the module docstring for the rules.
    """
    ip = _parse(peer)
    if ip is None:
        return Source(None, False)
    if ip.is_loopback:
        if forwarded_for:
            hop = _parse(forwarded_for.split(",")[-1])
            if hop is not None:
                return Source(_address_key(hop), False)
        return Source(None, False)
    return Source(_address_key(ip), any(ip in net for net in _TAILNET))


def account_key(account_name: str | None) -> str:
    """`acct:<name>` for an account; the shared admin bucket for anything else."""
    return f"acct:{account_name}" if account_name else ADMIN_KEY


# --- state -------------------------------------------------------------------------------

def _load() -> dict:
    global _state
    if _state is None:
        try:
            data = json.loads(STATE_PATH.read_text())
            if not isinstance(data, dict):
                raise ValueError("not an object")
        except FileNotFoundError:
            data = {}
        except (OSError, ValueError) as e:
            # Start clean rather than refuse every sign-in. Worst case is a fresh allowance of
            # guesses — the same as before this module existed.
            logger.error(f"[login_guard] state unreadable, starting clean: {e}")
            data = {}
        data.setdefault("keys", {})
        data.setdefault("global", [])
        _state = data
    return _state


def _save(data: dict) -> None:
    try:
        STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATE_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, sort_keys=True))
        os.chmod(tmp, 0o600)
        os.replace(tmp, STATE_PATH)
    except OSError as e:     # the in-memory state still holds for this process
        logger.warning(f"[login_guard] state not saved: {e}")


def _prune(data: dict, now: float) -> None:
    keys = data["keys"]
    for k in [k for k, v in keys.items()
              if v.get("locked_until", 0) <= now and now - v.get("last", 0) > FORGET_AFTER_SECONDS]:
        del keys[k]
    if len(keys) > MAX_KEYS:
        # Drop the oldest address entries first; never an account or the admin bucket.
        addresses = sorted((v.get("last", 0), k) for k, v in keys.items() if k.startswith("ip:"))
        for _, k in addresses[:len(keys) - MAX_KEYS]:
            del keys[k]
    data["global"] = [t for t in data["global"] if now - t < GLOBAL_WINDOW_SECONDS]


def _keys_for(acct_key: str, source: Source) -> list[tuple[str, int]]:
    """The counters this attempt is held against, each with its threshold."""
    keys = []
    if not source.tailnet:
        keys.append((acct_key, ACCOUNT_THRESHOLD))
    if source.address:
        keys.append((f"ip:{source.address}", IP_THRESHOLD))
    return keys


def check(acct_key: str, source: Source) -> int:
    """Seconds until this attempt may be tried, or 0 if it may be tried now."""
    with _lock:
        data = _load()
        now = _now()
        waits = [data["keys"].get(k, {}).get("locked_until", 0) - now
                 for k, _ in _keys_for(acct_key, source)]
        if not source.tailnet:
            recent = [t for t in data["global"] if now - t < GLOBAL_WINDOW_SECONDS]
            if len(recent) >= GLOBAL_MAX_FAILURES:
                waits.append(min(recent) + GLOBAL_WINDOW_SECONDS - now)
        wait = max(waits, default=0)
        return int(wait) + 1 if wait > 0 else 0


def record_failure(acct_key: str, source: Source) -> None:
    with _lock:
        data = _load()
        now = _now()
        _prune(data, now)
        for key, threshold in _keys_for(acct_key, source):
            entry = data["keys"].setdefault(key, {"fails": 0, "locked_until": 0, "last": 0})
            entry["fails"] += 1
            entry["last"] = now
            over = entry["fails"] - threshold
            if over >= 0:
                entry["locked_until"] = now + min(BASE_LOCK_SECONDS * 2 ** min(over, 16),
                                                  MAX_LOCK_SECONDS)
                logger.warning(f"[login_guard] {key} locked for "
                               f"{int(entry['locked_until'] - now)}s after "
                               f"{entry['fails']} failed sign-ins")
        if not source.tailnet:
            data["global"].append(now)
        _save(data)


def record_success(acct_key: str, source: Source) -> None:
    with _lock:
        data = _load()
        changed = False
        for key, _ in _keys_for(acct_key, source) + [(acct_key, 0)]:
            if data["keys"].pop(key, None) is not None:
                changed = True
        if changed:
            _save(data)


def allow_register(source: Source) -> bool:
    """False once this address has asked for REGISTER_PER_ADDRESS accounts in the window."""
    if not source.address:
        return True          # unknown address: the server-wide hourly limit still applies
    with _lock:
        now = _now()
        seen = [t for t in _register_seen.get(source.address, [])
                if now - t < REGISTER_WINDOW_SECONDS]
        if len(_register_seen) > MAX_KEYS:
            _register_seen.clear()
        if len(seen) >= REGISTER_PER_ADDRESS:
            _register_seen[source.address] = seen
            return False
        seen.append(now)
        _register_seen[source.address] = seen
        return True


def clear(key: str | None = None) -> int:
    """Remove one key's state, or all of it. Returns how many keys were removed."""
    with _lock:
        data = _load()
        if key is None:
            n = len(data["keys"])
            data["keys"].clear()
            data["global"].clear()
        else:
            n = 1 if data["keys"].pop(key, None) is not None else 0
        _save(data)
        return n


def _reset_for_tests(path: Path) -> None:
    global STATE_PATH, _state
    with _lock:
        STATE_PATH = path
        _state = None
        _register_seen.clear()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "clear":
        print(f"cleared {clear(sys.argv[2] if len(sys.argv) > 2 else None)} key(s)")
    elif cmd == "status":
        st = _load()
        now = _now()
        for k, v in sorted(st["keys"].items()):
            left = int(v.get("locked_until", 0) - now)
            print(f"{k:40} fails={v.get('fails')} "
                  f"{'locked ' + str(left) + 's' if left > 0 else 'open'}")
        print(f"public failures in the last hour: "
              f"{sum(1 for t in st['global'] if now - t < GLOBAL_WINDOW_SECONDS)}")
    else:
        print("usage: python -m core.login_guard [status | clear [key]]")
        sys.exit(2)
