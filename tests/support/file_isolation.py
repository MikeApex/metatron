"""
tests/support/file_isolation.py — each test file sees the shared state it would see alone.

WHY (plan 1.2, 2026-12-16). The files in tests/ were written to run one per process
(`python3 tests/test_x.py`), and about 125 of them do their work when imported: they point
`persona_data_dir` at a temp folder, replace `server.DB_PATH`, stub `run_pipeline_session`,
set `METATRON_PERSONA` — and never put any of it back, because the process was about to end.
Under one pytest process that is no longer true, and it is worse than "a test forgot to clean
up": pytest IMPORTS EVERY FILE before it runs any test. So file B's import-time checks ran
with file A's stubs still installed, and file A's own test functions ran last, with every
later file's stubs on top of its own. The 12-14 baseline measured 405 failures from this.

No edit to a single file can fix that ordering, so the collector — which already turns these
scripts into pytest items (tests/conftest.py § 3) — gives each file the isolation it was
written for, limited to exactly the shared state these files change:

  1. Around each file's IMPORT: the state of every project module (`core/`, `tools/`,
     `scripts/` — the module objects in sys.modules and their top-level attributes), plus
     os.environ and the working directory, is captured before and restored after. What the
     file changed is kept as that file's DELTA.
  2. Around that file's TEST FUNCTIONS, which run later: its delta is put back on, so its
     tests see their own stubs, and the state is restored when the file's last test ends.

What it does NOT cover, and what is therefore fixed in the file itself where it bit: state
changed in place (a dict or list mutated rather than replaced), class attributes, files on
disk, threads left running, and modules a file is the first to import (there is no clean
copy to return to — which is why every project module is imported once, up front, by
`preimport()`).
"""
from __future__ import annotations

import importlib
import os
import pkgutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_EXCLUDE_PARTS = ("/.venv/", "/site-packages/", "/tests/")


def _is_project(mod) -> bool:
    f = getattr(mod, "__file__", None)
    if not f:
        return False
    f = str(f)
    return f.startswith(str(ROOT) + os.sep) and not any(p in f for p in _EXCLUDE_PARTS)


def preimport() -> list[str]:
    """Import every module under core/ and tools/ once, so each has a clean copy to restore.

    A module that a test file is the first to import has no state from before that file to
    go back to. Importing them all first removes that case. Failures are returned, not
    raised: a module that cannot be imported without the environment a test sets up
    (core.server needs METATRON_AUTH_PASSWORD) is simply left to the first file that does.
    """
    failed = []
    if str(ROOT) not in sys.path:
        sys.path.append(str(ROOT))
    for pkg in ("core", "tools"):
        base = ROOT / pkg
        if not base.is_dir():
            continue
        for info in pkgutil.walk_packages([str(base)], prefix=f"{pkg}.",
                                          onerror=lambda name: failed.append(name)):
            if info.name in sys.modules:
                continue
            try:
                importlib.import_module(info.name)
            except BaseException as exc:  # noqa: BLE001 — SystemExit at import counts too
                failed.append(f"{info.name}: {type(exc).__name__}")
    return failed


class State:
    __slots__ = ("mods", "env", "cwd")

    def __init__(self):
        self.mods: dict[str, tuple[object, dict]] = {}
        for name, mod in list(sys.modules.items()):
            if mod is not None and _is_project(mod):
                self.mods[name] = (mod, dict(vars(mod)))
        self.env = dict(os.environ)
        try:
            self.cwd = os.getcwd()
        except OSError:          # the cwd was a temp dir someone deleted
            self.cwd = str(ROOT)


# Variables a LIBRARY sets for itself when it is first imported, and relies on for as long as
# it stays loaded — which is the rest of the process. Restoring them is not isolation, it is
# sabotage: the first full run under this module died in libomp ("already initialized",
# abort) inside faiss, because KMP_DUPLICATE_LIB_OK, set when torch and faiss were first
# loaded together, had been taken away again after that file's import.
_LIBRARY_ENV = ("KMP_", "OMP_", "MKL_", "TORCH", "PYTORCH_", "TOKENIZERS_", "HF_",
                "TRANSFORMERS_", "CUDA_", "TF_", "GRPC_", "OBJC_")


def _set_env(target: dict) -> None:
    for k in [k for k in os.environ if k not in target and not k.startswith(_LIBRARY_ENV)]:
        del os.environ[k]
    for k, v in target.items():
        if os.environ.get(k) != v and not k.startswith(_LIBRARY_ENV):
            os.environ[k] = v


def restore(state: State) -> None:
    """Put every project module, os.environ and the cwd back as they were in `state`."""
    for name, (mod, saved) in state.mods.items():
        if sys.modules.get(name) is not mod:
            sys.modules[name] = mod                 # a file reloaded or replaced it
        live = vars(mod)
        # Added since: removed — except a submodule, which stays bound to its package for as
        # long as it stays in sys.modules (`import core.build.tick` from a later file).
        for k in [k for k in live if k not in saved and not isinstance(live[k], type(sys))]:
            try:
                delattr(mod, k)
            except (AttributeError, TypeError):
                pass
        for k, v in saved.items():
            if live.get(k, _MISSING) is not v:
                try:
                    setattr(mod, k, v)
                except (AttributeError, TypeError):
                    pass
    _set_env(state.env)
    _chdir(state.cwd)


def _chdir(target: str) -> None:
    try:
        here = os.getcwd()
    except OSError:
        here = None
    if here != target and os.path.isdir(target):
        os.chdir(target)


_MISSING = object()


class Delta:
    """What one file changed: replaced/added module attributes, deleted ones, env, cwd."""
    __slots__ = ("sysmods", "set", "deleted", "env", "cwd")

    def __init__(self, before: State, after: State):
        self.sysmods: dict[str, object] = {}
        self.set: dict[str, dict] = {}
        self.deleted: dict[str, list] = {}
        for name, (mod, now) in after.mods.items():
            if name not in before.mods:
                continue                            # first imported by this file: kept as is
            bmod, was = before.mods[name]
            if bmod is not mod:
                self.sysmods[name] = mod
                continue
            changed = {k: v for k, v in now.items() if was.get(k, _MISSING) is not v}
            if changed:
                self.set[name] = changed
            gone = [k for k in was if k not in now]
            if gone:
                self.deleted[name] = gone
        self.env = after.env
        self.cwd = after.cwd

    def empty(self) -> bool:
        return not (self.sysmods or self.set or self.deleted)

    def apply(self) -> None:
        for name, mod in self.sysmods.items():
            sys.modules[name] = mod
        for name, attrs in self.set.items():
            mod = sys.modules.get(name)
            if mod is None:
                continue
            for k, v in attrs.items():
                try:
                    setattr(mod, k, v)
                except (AttributeError, TypeError):
                    pass
        for name, keys in self.deleted.items():
            mod = sys.modules.get(name)
            for k in keys:
                try:
                    delattr(mod, k)
                except (AttributeError, TypeError):
                    pass
        _set_env(self.env)
        _chdir(self.cwd)


# -- the switch the conftest drives ---------------------------------------------------------
_DELTAS: dict[str, Delta] = {}
_active: tuple[str, State] | None = None


def around_import(path, do_import):
    """Import one test file with the shared state restored afterwards; keep its delta."""
    before = State()
    try:
        return do_import()
    finally:
        after = State()
        _DELTAS[str(path)] = Delta(before, after)
        restore(before)


def enter(path) -> None:
    """Before a test in `path` runs: if it is a new file, swap in that file's delta."""
    global _active
    key = str(path)
    if _active is not None and _active[0] == key:
        return
    leave()
    base = State()
    _active = (key, base)
    delta = _DELTAS.get(key)
    if delta is not None:
        delta.apply()


def leave() -> None:
    """After a file's last test: restore what was there before its delta went on."""
    global _active
    if _active is not None:
        restore(_active[1])
        _active = None
