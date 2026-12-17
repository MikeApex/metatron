"""
tests/conftest.py — makes the pytest suite unable to spend (plan 1.2, N15; Mark 3 handoff
2026-12-14, item 4).

The standing rule: a test that exercises a seam for real must stub every live meter it ends
in. This file is the backstop for the test that forgets.

WHY THE GUARD IS INSTALLED AT IMPORT, NOT ONLY IN A FIXTURE. About 125 files in tests/ run
their checks when the module is imported (a local `check(name)` decorator calls the function
immediately; `if __name__ == "__main__"` guards only the report), and 29 more run their whole
suite at module level. Pytest imports every file during COLLECTION, before any fixture
exists. So the socket guard below is installed the moment pytest imports this conftest,
which is before it imports any test module. The autouse fixture then re-asserts it around
every real `test_*` function, in case a test replaced the socket attributes and did not put
them back.

What is refused:
  1. Any socket connection to a non-loopback address (Vertex, Anthropic, OpenAI, Google
     Calendar/Gmail, FCM, the VM over Tailscale, Hugging Face, the open web).
  2. Loopback port 11434 too — Ollama. It costs no money, but no test may call a model.
  DNS lookups are NOT blocked: a lookup sends no request to a paid service, and four
  existing tests (`test_untrusted_and_fetch.py`, `test_fetch_rendered.py`) resolve a public
  name as part of an SSRF check. A connect after the lookup is still refused.

What covers subprocesses, which an in-process guard cannot see: the model and push
credentials are blanked in os.environ here, before any test module runs `load_dotenv(.env)`.
python-dotenv never overrides a variable that is already set, so the blank survives the
load and is inherited by every child process. HF_HUB_OFFLINE / TRANSFORMERS_OFFLINE stop the
embedder from fetching a model.

Markers: `live` marks a test that is meant to reach a real service; it is deselected by
default (pytest.ini) and would still be refused by this guard unless run with
METATRON_ALLOW_NETWORK=1, which nothing in the repository sets.
"""

from __future__ import annotations

import ipaddress
import os
import socket

import pytest

# -- 1. credentials blanked before anything loads .env -----------------------------------
_BLANKED = (
    "GOOGLE_CLOUD_PROJECT", "GOOGLE_APPLICATION_CREDENTIALS", "GEMINI_API_KEY",
    "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "FCM_CREDENTIALS", "FCM_PROJECT_ID",
    "VAPID_PRIVATE_KEY", "GOOGLE_PLACES_API_KEY",
)
_ALLOW = os.environ.get("METATRON_ALLOW_NETWORK") == "1"
if not _ALLOW:
    for _k in _BLANKED:
        os.environ[_k] = ""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    # (2026-12-16, plan 1.2) Two holes the blanks above leave open in CHILD processes:
    #  - Application Default Credentials. With GOOGLE_APPLICATION_CREDENTIALS blank,
    #    google.auth falls back to gcloud's ADC file, which exists on the development Mac.
    #    CLOUDSDK_CONFIG at an empty directory hides it.
    #  - No socket guard. tests/support/netguard/ holds a sitecustomize.py that every child
    #    Python imports at startup from PYTHONPATH; it refuses what the guard below refuses
    #    and logs each refusal to METATRON_NETGUARD_LOG, which the summary reports.
    import tempfile as _tempfile
    from pathlib import Path as _Path
    _guard_tmp = _Path(_tempfile.mkdtemp(prefix="metatron_netguard_"))
    (_guard_tmp / "gcloud").mkdir()
    os.environ["CLOUDSDK_CONFIG"] = str(_guard_tmp / "gcloud")
    os.environ["METATRON_NETGUARD_LOG"] = str(_guard_tmp / "child_refusals.log")
    _netguard_dir = str(_Path(__file__).resolve().parent / "support" / "netguard")
    os.environ["PYTHONPATH"] = os.pathsep.join(
        p for p in (_netguard_dir, os.environ.get("PYTHONPATH", "")) if p)


# -- 2. the socket guard -----------------------------------------------------------------
class NetworkRefused(ConnectionRefusedError):
    """Raised by the test-suite network guard (tests/conftest.py)."""


_REFUSED: list[str] = []
_real_connect = socket.socket.connect
_real_connect_ex = socket.socket.connect_ex
_real_create_connection = socket.create_connection
_OLLAMA_PORT = 11434


def _refusal(address) -> str | None:
    """Why this address is refused, or None if it is allowed."""
    if not isinstance(address, tuple) or len(address) < 2:
        return None                                   # AF_UNIX path: local
    host, port = address[0], address[1]
    try:
        ip = ipaddress.ip_address(host)
        loopback = ip.is_loopback
    except ValueError:
        loopback = host in ("localhost",)
    if not loopback:
        return f"non-loopback {host}:{port}"
    if port == _OLLAMA_PORT:
        return f"Ollama {host}:{port}"
    return None


_COLLECTING: list[str] = []      # the test file being imported, while it is


def _where() -> str:
    """Which test asked, so a refusal names its caller (plan 1.2, 2026-12-16)."""
    import threading
    import traceback
    current = os.environ.get("PYTEST_CURRENT_TEST")
    who = (current.rsplit(" (", 1)[0] if current
           else f"{_COLLECTING[-1]} (at import)" if _COLLECTING else "outside any test")
    # The innermost repository frame, and the thread: a background thread left running by an
    # earlier test is reported under whichever test happens to be running when it connects.
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    frames = [f for f in traceback.extract_stack()[:-3]
              if f.filename.startswith(here) and "conftest.py" not in f.filename]
    via = f", via {os.path.relpath(frames[-1].filename, here)}:{frames[-1].lineno}" if frames else ""
    thread = threading.current_thread().name
    return f"{who}{via}" + ("" if thread == "MainThread" else f", on thread {thread!r}")


def _guarded_connect(self, address):
    why = _refusal(address)
    if why:
        _REFUSED.append(f"{why} — by {_where()}")
        raise NetworkRefused(f"test-suite network guard refused {why} (tests/conftest.py)")
    return _real_connect(self, address)


def _guarded_connect_ex(self, address):
    why = _refusal(address)
    if why:
        _REFUSED.append(f"{why} — by {_where()}")
        raise NetworkRefused(f"test-suite network guard refused {why} (tests/conftest.py)")
    return _real_connect_ex(self, address)


def _guarded_create_connection(address, *args, **kwargs):
    why = _refusal(address)
    if why:
        _REFUSED.append(f"{why} — by {_where()}")
        raise NetworkRefused(f"test-suite network guard refused {why} (tests/conftest.py)")
    return _real_create_connection(address, *args, **kwargs)


def _install() -> None:
    socket.socket.connect = _guarded_connect
    socket.socket.connect_ex = _guarded_connect_ex
    socket.create_connection = _guarded_create_connection


if not _ALLOW:
    _install()                                        # before collection imports anything


@pytest.fixture(autouse=True)
def _no_network():
    """Re-assert the guard around every test function; restore it if a test left it off."""
    if not _ALLOW:
        _install()
    yield
    if not _ALLOW:
        _install()


def pytest_configure(config):
    config.addinivalue_line("markers", "live: reaches a real service; deselected by default")


# -- 3. the import-time suites ------------------------------------------------------------
# Most files here are standalone scripts: a `check(name)` decorator runs each check the
# moment the module is imported and appends (name, ok, detail) to a module-level list; the
# report is printed only under `__main__`. 29 files also end in a module-level `sys.exit()`,
# which pytest re-raises during collection and which ENDS THE WHOLE SESSION at the first
# such file. Without the collector below the suite cannot run, and with it but no harvest,
# ~125 files would report "0 tests" however many of their checks failed.
#
# So each test module is imported with `sys.exit` made to record its code and return (the
# call is the file's last statement in every case seen), and every check the module recorded
# becomes one pytest item that passes or fails with the check's own detail. No test file is
# changed. Real `test_*` functions are collected as usual alongside.

import sys as _sys

# Per-file isolation of shared state (2026-12-16, plan 1.2): tests/support/file_isolation.py
# says why. METATRON_TEST_ISOLATION=0 turns it off, to see the leaks it is hiding.
_ISOLATE = os.environ.get("METATRON_TEST_ISOLATION", "1") != "0"
if _ISOLATE:
    _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from support import file_isolation as _iso
    _PREIMPORT_FAILED = _iso.preimport()

# The host's daily spend file is the live meter on this machine; tests that exercise metering
# wrote into it (12-17 Fable review). Point the guard at a session temp folder, after the
# up-front import so every file's captured state carries it.
import tempfile as _tempfile
from pathlib import Path as _SpendPath
import core.spend_guard as _SG
_SG._STATE_DIR = _SpendPath(_tempfile.mkdtemp(prefix="metatron-test-spend-"))


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    if _ISOLATE:
        _iso.enter(item.path)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_teardown(item, nextitem):
    yield
    if _ISOLATE and (nextitem is None or nextitem.path != item.path):
        _iso.leave()


# A test function that records a failure in its module's failure list instead of asserting
# (`check(name, cond)` appending to `_failures`) cannot fail under pytest: the list becomes an
# exit code only in `main()`, which pytest never calls. 29 functions in six files passed this
# way, one of them the clinical-flag domain (12-17 Fable review). So a test FAILS if its
# module's failure list grew while it ran.
_FAILURE_LIST_ATTRS = ("FAILURES", "_failures", "failures", "_FAILURES")


@pytest.hookimpl(hookwrapper=True)
def pytest_pyfunc_call(pyfuncitem):
    mod = getattr(pyfuncitem, "module", None)
    lists = [(a, getattr(mod, a)) for a in _FAILURE_LIST_ATTRS
             if isinstance(getattr(mod, a, None), list)]
    before = [len(lst) for _, lst in lists]
    outcome = yield
    if outcome.excinfo is not None:
        return
    grown = [(a, lst[n:]) for (a, lst), n in zip(lists, before) if len(lst) > n]
    if grown:
        detail = "; ".join(f"{a}: {', '.join(map(str, new))[:500]}" for a, new in grown)
        outcome.force_exception(AssertionError(f"recorded failure(s) without asserting — {detail}"))


_RESULT_ATTRS = ("_results", "RESULTS", "results", "_RESULTS")


class _ModuleExit(Exception):
    pass


def _harvest(mod) -> list[tuple[str, bool, str]]:
    found: list[tuple[str, bool, str]] = []
    lists = [getattr(mod, a) for a in _RESULT_ATTRS if isinstance(getattr(mod, a, None), list)]
    for v in vars(mod).values():
        r = getattr(v, "results", None)
        if isinstance(r, list) and type(v).__name__ == "Suite":
            lists.append(r)
    for lst in lists:
        for i, t in enumerate(lst):
            if not isinstance(t, tuple):
                continue
            if len(t) >= 3 and isinstance(t[1], bool):
                found.append((str(t[0]), t[1], str(t[2])))
            elif len(t) == 2 and isinstance(t[0], bool):
                found.append((f"check {i + 1}: {str(t[1])[:60]}", t[0], str(t[1])))
            elif len(t) == 2 and isinstance(t[1], bool):
                found.append((str(t[0]), t[1], ""))
    return found


class _CheckItem(pytest.Item):
    def __init__(self, *, ok: bool, detail: str, **kw):
        super().__init__(**kw)
        self.ok, self.detail = ok, detail

    def runtest(self):
        if not self.ok:
            raise AssertionError(self.detail or "check failed")

    def repr_failure(self, excinfo, style=None):
        return str(excinfo.value)

    def reportinfo(self):
        return self.path, None, f"[import-time check] {self.name}"


class _ImportSuiteModule(pytest.Module):
    exit_code = None

    def _getobj(self):
        real_exit = _sys.exit
        _COLLECTING.append(self.path.name)

        def _record_exit(code=0):
            self.exit_code = code
        _sys.exit = _record_exit
        try:
            if _ISOLATE:
                return _iso.around_import(self.path, super()._getobj)
            return super()._getobj()
        except SystemExit as e:          # `raise SystemExit` rather than sys.exit()
            raise self.CollectError(f"module raised SystemExit({e.code}) at import")
        finally:
            _sys.exit = real_exit
            _COLLECTING.pop()

    def collect(self):
        items = list(super().collect())
        # An imported class whose name starts with "Test" (FastAPI's TestClient) is collected
        # as a test class with no tests; it must not count as the module having tests.
        items = [i for i in items
                 if not (isinstance(i, pytest.Class) and not list(i.collect()))]
        checks = _harvest(self.obj)
        source = self.path.read_text()
        has_main = '__name__ == "__main__"' in source or "__name__ == '__main__'" in source
        if not checks and not has_main:
            # Suites that run at import and keep only a list of failure strings.
            for attr in ("FAILURES", "_failures", "failures"):
                fl = getattr(self.obj, attr, None)
                if isinstance(fl, list) and all(isinstance(x, str) for x in fl):
                    checks = [("import-time suite (failure list)", not fl, "; ".join(fl)[:2000])]
                    break
        seen: dict[str, int] = {}
        for name, ok, detail in checks:
            n = seen[name] = seen.get(name, 0) + 1
            items.append(_CheckItem.from_parent(
                self, name=name if n == 1 else f"{name} #{n}", ok=ok, detail=detail))
        if not checks and self.exit_code is not None:
            ok = self.exit_code in (0, False)
            items.append(_CheckItem.from_parent(
                self, name="module exit code", ok=ok,
                detail=f"module exited {self.exit_code} at import; no check list found"))
        elif not items and self.exit_code is None and has_main:
            # 36 files run their checks only from `main()` under `__main__`: importing them
            # runs nothing, so pytest would see no test at all. Run the file as the script
            # it is, at test time, under the guard; its exit code is the result.
            items.append(_MainRunItem.from_parent(self, name="run as __main__"))
        return items


class _MainRunItem(pytest.Item):
    def runtest(self):
        import runpy
        argv = _sys.argv
        _sys.argv = [str(self.path)]
        try:
            runpy.run_path(str(self.path), run_name="__main__")
            code = 0
        except SystemExit as e:
            code = 0 if e.code in (None, 0, False) else e.code
        finally:
            _sys.argv = argv
        if code != 0:
            raise AssertionError(f"script exited {code}")

    def repr_failure(self, excinfo, style=None):
        return f"{excinfo.typename}: {excinfo.value}"

    def reportinfo(self):
        return self.path, None, "[run as __main__]"


def pytest_terminal_summary(terminalreporter):
    child: list[str] = []
    log = os.environ.get("METATRON_NETGUARD_LOG")
    if log and os.path.exists(log):
        with open(log) as f:
            child = [ln.strip() for ln in f if ln.strip()]
    if _REFUSED or child:
        terminalreporter.write_sep(
            "-", f"network guard refused {len(_REFUSED)} connection(s) in-process, "
                 f"{len(child)} in child processes")
        for why in sorted(set(_REFUSED)):
            terminalreporter.write_line(f"  {why}")
        for why in sorted(set(child)):
            terminalreporter.write_line(f"  (child) {why}")
    elif not _ALLOW:
        terminalreporter.write_sep("-", "network guard: no connection refused, in-process or "
                                        "in a child process")
    if _ISOLATE and _PREIMPORT_FAILED:
        terminalreporter.write_line(
            "file isolation: not imported up front (left to the first file that imports it): "
            + ", ".join(_PREIMPORT_FAILED))


def pytest_unconfigure(config):
    if not _ALLOW:                      # the empty gcloud dir and the child refusal log
        import shutil
        shutil.rmtree(_guard_tmp, ignore_errors=True)


# -- 4. live runners (2026-12-16, plan 1.2) -------------------------------------------------
# tests/run_*.py are the scripts that call live models (or a live calendar); 11 of the 13
# start with tests/support/live_gate.py. pytest.ini's python_files picks them up so they are
# COUNTED, and each becomes one item marked `live` that `-m "not live"` deselects. The file
# is never imported to do it: collecting a module here imports it, and deselection happens
# only after collection, so a run_*.py collected as an ordinary module would already have
# executed its top level. Running one through pytest takes three deliberate steps — `-m live`,
# METATRON_ALLOW_NETWORK=1 for the guard above, METATRON_LIVE=1 for live_gate — and most need
# arguments anyway (`python3 tests/run_x.py --persona ...` is their normal way in).
def _is_live_runner(path) -> bool:
    return path.name.startswith("run_") and path.suffix == ".py"


class _LiveRunnerFile(pytest.File):
    def collect(self):
        item = _MainRunItem.from_parent(self, name="run as __main__ (live)")
        item.add_marker(pytest.mark.live)
        yield item


def pytest_pycollect_makemodule(module_path, parent):
    if _is_live_runner(module_path):
        return _LiveRunnerFile.from_parent(parent, path=module_path)
    return _ImportSuiteModule.from_parent(parent, path=module_path)
