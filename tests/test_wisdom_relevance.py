"""
tests/test_wisdom_relevance.py — semantic retrieval within a knowledge domain [DB-0815-13].

`read_wisdom` caps a read at READ_CAP (15). Newest-first, a domain past the cap silently stops
anyone reading its oldest facts — relationships held 23 entries and work 19 on the live VM on
2026-12-01. With a `query`, the cap now keeps the READ_CAP entries most relevant to it.

Asserts:
1. Past the cap, a relevant OLD entry is returned for a matching query — and is NOT returned by
   the same read without one (newest-first, unchanged).
2. A revised fact never appears twice: after `write_wisdom` rewrites a key, a query matching
   both wordings returns that key once, with the new value only.
3. Below the cap a query changes nothing — same entries, same newest-first order.
4. Fallback: when the model cannot be had (here: a METATRON_NO_LOCAL_MODELS process, where
   `_get_model()` raises), the read returns newest-first, logs a warning, and never raises.
5. One model, and no re-embedding: the model is constructed once across many reads, and a
   second read over an unchanged store embeds only the query.
6. The tool schema offers `query` to a model.

No real model: `sentence_transformers` is replaced in `sys.modules` by a bag-of-words stub
(the pattern of tests/test_one_model_copy.py), so "relevant" means "shares words" and the
result is deterministic. Store paths are redirected to a temp dir; no persona data is touched.

Run:
    .venv/bin/python tests/test_wisdom_relevance.py
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import sys
import tempfile
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np  # noqa: E402

DIM = 384


class _StubSentenceTransformer:
    """Bag-of-words unit vectors: texts sharing words score high. Counts construction and
    every text it is asked to encode."""
    constructed = 0
    encoded: list[str] = []

    def __init__(self, name: str) -> None:
        type(self).constructed += 1

    def encode(self, texts, convert_to_numpy=True, normalize_embeddings=True):
        type(self).encoded.extend(texts)
        out = np.zeros((len(texts), DIM), dtype="float32")
        for i, t in enumerate(texts):
            for w in re.findall(r"[a-z]+", t.lower()):
                out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % DIM] += 1.0
            n = np.linalg.norm(out[i])
            if n:
                out[i] /= n
        return out


_stub = types.ModuleType("sentence_transformers")
_stub.SentenceTransformer = _StubSentenceTransformer
_REAL_ST = sys.modules.get("sentence_transformers")   # put back at the end of the file
sys.modules["sentence_transformers"] = _stub

from core import memory  # noqa: E402
import tools.wisdom as WIS  # noqa: E402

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


class _temp_store:
    """Point tools/wisdom.py at a temp persona dir and start with a cold vector cache."""

    def __init__(self, entries: list[dict]):
        self.entries = entries

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self._orig = WIS.persona_data_dir
        WIS.persona_data_dir = lambda persona=None: root
        (root / "wisdom").mkdir(parents=True)
        (root / "wisdom" / "wisdom.json").write_text(json.dumps(self.entries))
        getattr(WIS, "_VECTOR_CACHE", {}).clear()
        return root

    def __exit__(self, *exc):
        WIS.persona_data_dir = self._orig
        getattr(WIS, "_VECTOR_CACHE", {}).clear()
        self._tmp.cleanup()


# Distinct filler words per entry, so the filler never shares a word with the queries.
_FILLER = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india",
           "juliet", "kilo", "lima", "mike", "november", "oscar", "papa", "quebec", "romeo",
           "sierra", "tango", "uniform", "victor"]

OLD_KEY = "sister_birthday"
OLD_VALUE = "Sister's birthday is 14 March; she collects fountain pens."
QUERY = "what should I get my sister for her birthday"


def _domain(n_newer: int, domain: str = "relationships") -> list[dict]:
    """One OLD relevant entry (added first, oldest date) plus `n_newer` newer filler entries."""
    entries = [{"key": OLD_KEY, "domain": domain, "provenance": "stated",
                "value": OLD_VALUE, "added": "2026-01-01"}]
    for i in range(n_newer):
        w = _FILLER[i]
        entries.append({"key": f"{w}_note", "domain": domain, "provenance": "observed",
                        "value": f"{w.title()} {w} {w} standing note.",
                        "added": f"2026-{(i // 28) + 2:02d}-{(i % 28) + 1:02d}"})
    # A different domain, to prove the domain filter still applies before ranking.
    entries.append({"key": "sister_birthday_cake", "domain": "food", "provenance": "stated",
                    "value": "Sister's birthday cake is always lemon.", "added": "2026-11-30"})
    return entries


def _keys(got) -> list[str]:
    return [e["key"] for e in got if e.get("key") != "_truncated"]


@check("past the cap, a matching query returns the relevant OLDEST entry; no query does not")
def _relevant_old_entry():
    with _temp_store(_domain(20)):                      # 21 in relationships > READ_CAP
        plain = WIS.read_wisdom(domains=["relationships"])
        assert OLD_KEY not in _keys(plain), "newest-first should have dropped the oldest entry"
        assert len(_keys(plain)) == WIS.READ_CAP

        got = WIS.read_wisdom(domains=["relationships"], query=QUERY)
        keys = _keys(got)
        assert keys[0] == OLD_KEY, f"relevant entry should rank first, got {keys[:3]}"
        assert len(keys) == WIS.READ_CAP, len(keys)
        assert all(e.get("domain") == "relationships" for e in got if e["key"] != "_truncated")
        assert got[-1]["key"] == "_truncated" and "most relevant" in got[-1]["value"]


@check("the newest entries always come too, so a vague turn cannot cost a recent fact")
def _newest_kept():
    with _temp_store(_domain(20)):
        newest = _keys(WIS.read_wisdom(domains=["relationships"]))[:WIS._KEEP_NEWEST]
        got = _keys(WIS.read_wisdom(domains=["relationships"], query=QUERY))
        assert all(k in got for k in newest), (newest, got)
        assert got[0] == OLD_KEY and len(got) == WIS.READ_CAP and len(set(got)) == len(got)


@check("a revised fact never appears twice — one entry, new value only")
def _revised_fact_once():
    with _temp_store(_domain(20)):
        WIS.read_wisdom(domains=["relationships"], query=QUERY)    # cache the old wording
        new_value = "Sister's birthday moved: celebrate 14 March; she now collects fountain pens and inks."
        WIS.write_wisdom(OLD_KEY, new_value, domain="relationships", provenance="stated")
        got = WIS.read_wisdom(domains=["relationships"], query=QUERY + " fountain pens")
        hits = [e for e in got if e.get("key") == OLD_KEY]
        assert len(hits) == 1, f"{OLD_KEY} appeared {len(hits)} times"
        assert hits[0]["value"] == new_value
        assert not any(e.get("value") == OLD_VALUE for e in got), "old wording still returned"


@check("below the cap a query changes nothing — same entries, same newest-first order")
def _below_cap_unchanged():
    with _temp_store(_domain(10)):                      # 11 <= READ_CAP
        plain = WIS.read_wisdom(domains=["relationships"])
        with_q = WIS.read_wisdom(domains=["relationships"], query=QUERY)
        assert plain == with_q
        assert _keys(plain)[-1] == OLD_KEY              # oldest last, as before


@check("model unavailable: newest-first, a logged warning, never raised")
def _fallback():
    records: list[logging.LogRecord] = []

    class _H(logging.Handler):
        def emit(self, record):
            records.append(record)

    h = _H()
    logging.getLogger("tools.wisdom").addHandler(h)
    prev = os.environ.get(memory.NO_LOCAL_MODELS_ENV)
    os.environ[memory.NO_LOCAL_MODELS_ENV] = "1"      # _get_model() now raises
    try:
        with _temp_store(_domain(20)):
            got = WIS.read_wisdom(domains=["relationships"], query=QUERY)
            del os.environ[memory.NO_LOCAL_MODELS_ENV]
            plain = WIS.read_wisdom(domains=["relationships"])
        assert got == plain, "fallback must be exactly the newest-first read"
        assert OLD_KEY not in _keys(got)
        assert any(r.levelno == logging.WARNING and "newest-first" in r.getMessage()
                   for r in records), "fallback was not logged"
    finally:
        logging.getLogger("tools.wisdom").removeHandler(h)
        if prev is None:
            os.environ.pop(memory.NO_LOCAL_MODELS_ENV, None)
        else:
            os.environ[memory.NO_LOCAL_MODELS_ENV] = prev


@check("one model per process; an unchanged store is not re-embedded")
def _one_model_no_reembed():
    with _temp_store(_domain(20)):
        WIS.read_wisdom(domains=["relationships"], query=QUERY)
        before = len(_StubSentenceTransformer.encoded)
        WIS.read_wisdom(domains=["relationships"], query="fountain pens")
        new = _StubSentenceTransformer.encoded[before:]
        assert new == ["fountain pens"], f"second read embedded {len(new)} texts: {new[:3]}"
    assert _StubSentenceTransformer.constructed == 1, _StubSentenceTransformer.constructed


@check("the tool schema offers `query`")
def _schema():
    props = WIS.READ_WISDOM_SCHEMA["input_schema"]["properties"]
    assert props.get("query", {}).get("type") == "string"
    assert "query" not in WIS.READ_WISDOM_SCHEMA["input_schema"]["required"]


# Every check above has run (they run at import). Under one pytest process the stub would
# otherwise stay in sys.modules for every later file — test_one_model_copy.py counted its own
# stub's constructions and found 0 (plan 1.2, 2026-12-16).
if _REAL_ST is None:
    sys.modules.pop("sentence_transformers", None)
else:
    sys.modules["sentence_transformers"] = _REAL_ST


if __name__ == "__main__":
    for name, ok, detail in _results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"\n      {detail}" if detail else ""))
    failed = sum(1 for _, ok, _ in _results if not ok)
    print(f"\n{len(_results) - failed}/{len(_results)} passed")
    sys.exit(1 if failed else 0)
