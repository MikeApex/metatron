#!/usr/bin/env python3
"""
tests/test_spend_model_attribution.py — the spend meter prices a call at the model that was
actually called (2026-12-02).

Found on the 12-02 A4 pipeline run: the Coordinator, Synthesizer and cached specialists carried
`model: ""` on their trace records, and core/trace.record_turn_tokens prices a turn by that
field — "" falls through to spend_guard's `default` tier ($2.00 / $12.00 / $0.20 per 1M).
The cause was upstream of the meter: a caller that forces a provider without naming a model
(`tests/run_a4_safety.py --provider gemini`, every A4 run) skipped routing, so
`_run_single_agent` pushed the record with no model and the cached path fell back to
GEMINI_PRO_MODEL — the retired gemini-3.1-pro-preview — instead of the routed model. Covered:

  1. a forced-provider cached call runs on, caches under and is metered at the ROUTED model
     (Coordinator → 3.5 Flash-Lite, Synthesizer and Physical Health → 3.8 Flash), end to end
     through the real run_session_gemini_cached and native loop over a fake Vertex client;
  2. the streaming Synthesizer, forced to gemini, gets the routed model too;
  3. a provider path records the model it calls on a record that names none (native loop,
     compat loop), so the meter never guesses — and leaves a record that already names the
     same model in its `models/…` form untouched;
  4. a provider forced AWAY from routing (routing says ollama) keeps the provider's own default.

Fails on the old code: each section swaps `_routed_model_for` / `_note_model_called` for their
pre-fix behaviour inside the test and shows the assertion it would have failed.

No model is called: the Vertex client is a fake, spend_guard.record_tokens and
record_cache_storage are captured, DEPLOYMENT_MODE=cloud is set for the test only.

Run:  python tests/test_spend_model_attribution.py
"""
from __future__ import annotations

import contextlib
import os
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from support.stage3_fixtures import PERSONA, Script, collect_stream, patched, pipeline, sandbox  # noqa: E402

from core import orchestrator as ORC  # noqa: E402
from core import spend_guard as SG  # noqa: E402
from core import trace as TR  # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []


def check(name):
    def deco(fn):
        try:
            fn()
            RESULTS.append((name, True, ""))
        except Exception as exc:  # noqa: BLE001
            import traceback
            RESULTS.append((name, False, f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-1500:]}"))
        finally:
            TR.set_trace(None)
            TR._set_current_agent(None)
        return fn
    return deco


@contextlib.contextmanager
def env(**values):
    saved = {k: os.environ.get(k) for k in values}
    try:
        for k, v in values.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        yield
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


# The 12-02 streaming twin's Coordinator turn, from its trace.
USAGE = {"prompt_token_count": 9571, "candidates_token_count": 665,
         "thoughts_token_count": 1212, "cached_content_token_count": 8108}


class FakeVertex:
    """Just enough of google.genai.Client for the cached path: caches.create / update and
    models.generate_content, each recording the model it was asked for."""

    def __init__(self, fail: bool = False):
        self.generate_models: list[str] = []
        self.cache_models: list[str] = []
        self.fail = fail
        outer = self

        class _Caches:
            def create(self, model, config):
                outer.cache_models.append(model)
                return SimpleNamespace(name=f"cachedContents/{len(outer.cache_models)}",
                                       usage_metadata=SimpleNamespace(total_token_count=8200))

            def update(self, name, config):
                return SimpleNamespace(name=name, usage_metadata=SimpleNamespace(total_token_count=8200))

        class _Models:
            def generate_content(self, model, contents, config):
                outer.generate_models.append(model)
                if outer.fail:
                    raise RuntimeError("offline")
                from google.genai import types
                return SimpleNamespace(
                    usage_metadata=SimpleNamespace(**USAGE),
                    candidates=[SimpleNamespace(
                        content=types.Content(role="model", parts=[types.Part(text="ok")]),
                        finish_reason="STOP")])

        self.caches = _Caches()
        self.models = _Models()


@contextlib.contextmanager
def meter():
    """Captures every spend_guard call the code makes."""
    seen = {"tokens": [], "storage": []}
    with patched([(SG, "record_tokens", lambda model, i, o, tokens_cached=0:
                   seen["tokens"].append((model, i, o, tokens_cached))),
                  (SG, "record_cache_storage", lambda model, tokens, minutes:
                   seen["storage"].append((model, tokens, minutes)))]):
        yield seen


def _cached_call(agent: str, client: FakeVertex) -> dict:
    with sandbox(), env(DEPLOYMENT_MODE="cloud", GOOGLE_CLOUD_PROJECT="offline-test",
                        VERTEX_CACHE_DISABLED=None), meter() as seen, \
            patched([(ORC, "_get_vertex_native_client", lambda: client),
                     (ORC, "_vertex_cache_registry", {}),
                     (ORC, "load_recent_context", lambda *a, **k: ""),
                     (ORC, "load_config", lambda *a, **k: ""),
                     (ORC, "_data_object_manifest", lambda *a, **k: ""),
                     (ORC, "_physical_health_return", lambda result, persona: result),
                     (ORC, "_counters_return", lambda agent, result, persona: result)]):
        TR.start_request_trace("x", PERSONA)
        ORC._run_single_agent(agent, "Rough morning.", persona=PERSONA, provider="gemini")
        seen["record_model"] = [r.model for r in TR.get_trace().pipeline if r.agent == agent]
    return seen


def _cost(model: str) -> float:
    i, o, c = (USAGE["prompt_token_count"],
               USAGE["candidates_token_count"] + USAGE["thoughts_token_count"],
               USAGE["cached_content_token_count"])
    return SG.estimate_usd(model or "default", i, o, c)


ROUTED = {"coordinator": "gemini-3.5-flash-lite", "synthesizer": "gemini-3.8-flash",
          "physical_health": "gemini-3.8-flash"}


# --- 1. the cached path, forced provider ------------------------------------------------------

for _agent, _model in ROUTED.items():
    @check(f"1. {_agent}, provider forced to gemini: called, cached and metered at the routed "
           f"{_model}, not the default tier")
    def _(agent=_agent, model=_model):
        client = FakeVertex()
        seen = _cached_call(agent, client)
        assert client.generate_models == [model], client.generate_models
        assert client.cache_models == [model], client.cache_models
        assert [ORC._bare_model(m) for m in seen["record_model"]] == [model], seen["record_model"]
        assert [ORC._bare_model(t[0]) for t in seen["tokens"]] == [model], seen["tokens"]
        assert [s[0] for s in seen["storage"]] == [model], seen["storage"]
        assert _cost(seen["tokens"][0][0]) < _cost(""), (_cost(seen["tokens"][0][0]), _cost(""))


@check("1-old. on the old code the same call ran on gemini-3.1-pro-preview with an empty record "
       "model, metered at the default tier")
def _():
    client = FakeVertex()
    with patched([(ORC, "_routed_model_for", lambda *a, **k: (None, None)),
                  (ORC, "_note_model_called", lambda model: None)]):
        seen = _cached_call("coordinator", client)
    assert client.generate_models == ["gemini-3.1-pro-preview"], client.generate_models
    assert seen["record_model"] == [""] and seen["tokens"][0][0] == "", seen
    assert abs(_cost("") - _cost("gemini-3.1-pro-preview")) < 1e-12


@check("1b. the per-call gap on the 12-02 Coordinator turn: default-tier price vs Flash-Lite")
def _():
    default, routed = _cost(""), _cost("models/gemini-3.5-flash-lite")
    # 1,463 uncached in + 8,108 cached + 1,877 out. Default: $0.02707; Flash-Lite: $0.00537.
    assert round(default, 5) == 0.02707 and round(routed, 5) == 0.00537, (default, routed)


# --- 2. the streaming Synthesizer -------------------------------------------------------------

def _stream_model(old: bool = False) -> tuple[list, list]:
    got_models, rec_models = [], []

    def stream(system_prompt, augmented_input, tool_schemas, tool_handlers, model=None, **kw):
        got_models.append(model)
        rec_models.append(ORC._tr.get_current_agent().model)
        yield "Noted."
    swaps = [(ORC, "_routed_model_for", lambda *a, **k: (None, None))] if old else []
    with sandbox(), env(DEPLOYMENT_MODE="cloud"), patched(swaps), \
            pipeline(Script({}), extra=[(ORC, "run_session_gemini_cached_stream", stream)]):
        collect_stream(ORC.run_pipeline_session_stream("Hello.", persona=PERSONA,
                                                       provider="gemini"))
    return got_models, rec_models


@check("2. the streaming Synthesizer, provider forced to gemini, is handed the routed model and "
       "its record names it")
def _():
    got, recs = _stream_model()
    assert got == ["models/gemini-3.8-flash"] and recs == ["models/gemini-3.8-flash"], (got, recs)


@check("2-old. on the old code it was handed no model (the cached stream then used Pro preview)")
def _():
    got, recs = _stream_model(old=True)
    assert got == [None] and recs == [""], (got, recs)


# --- 3. every provider path records what it calls ------------------------------------------

def _with_record(model: str):
    TR.start_request_trace("x", PERSONA)
    return TR.push_agent("coordinator", "gemini", model)


@check("3a. the native loop puts the model it calls on a record that names none — even when the "
       "call then fails")
def _():
    rec = _with_record("")
    try:
        ORC._run_gemini_native_loop(FakeVertex(fail=True), "gemini-3.1-pro-preview", "sys",
                                    "hi", [], {})
    except RuntimeError:
        pass
    finally:
        TR.pop_agent(rec)
    assert rec.model == "gemini-3.1-pro-preview", rec.model


@check("3b. the compat loop (Vertex 'google/…' id) records the bare id the price table is keyed "
       "on; a record already naming the same model keeps its 'models/…' form")
def _():
    class _Fail:
        def __init__(self, *a, **k):
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

        @staticmethod
        def _create(**k):
            raise RuntimeError("offline")
    for start, want in (("", "gemini-3.8-flash"),
                        ("models/gemini-3.8-flash", "models/gemini-3.8-flash")):
        rec = _with_record(start)
        import core.router as R
        try:
            # The failure is logged to data/diagnostics by design — not from a test.
            with patched([(ORC.openai, "OpenAI", _Fail),
                          (R, "log_model_error", lambda *a, **k: None)]):
                ORC._openai_compat_loop("sys", "hi", [], {}, api_key="k", base_url="http://x",
                                        model="google/gemini-3.8-flash")
        except Exception:  # noqa: BLE001
            pass
        finally:
            TR.pop_agent(rec)
        assert rec.model == want, (start, rec.model)


@check("3c. a priced turn on such a record is metered at that model, not default")
def _():
    with meter() as seen:
        rec = _with_record("")
        ORC._note_model_called("gemini-3.5-flash-lite")
        TR.record_turn_tokens(rec, 1, 9571, 665, 1212, cached_tokens=8108)
        TR.pop_agent(rec)
    assert seen["tokens"][0][0] == "gemini-3.5-flash-lite", seen["tokens"]


@check("3-old. without the note the record stays empty and the turn is metered as ''")
def _():
    with meter() as seen, patched([(ORC, "_note_model_called", lambda model: None)]):
        rec = _with_record("")
        try:
            ORC._run_gemini_native_loop(FakeVertex(), "gemini-3.5-flash-lite", "sys", "hi", [], {})
        finally:
            TR.pop_agent(rec)
    assert seen["tokens"][0][0] == "", seen["tokens"]


# --- 4. a provider forced away from routing ---------------------------------------------------

@check("4. a provider routing does not send this agent to gets no routed model (its own default "
       "applies, as before); an unknown agent resolves to nothing, never raises")
def _():
    import core.router as R
    logged: list = []
    with env(DEPLOYMENT_MODE="cloud"), \
            patched([(R, "_log_routing_error", lambda *a, **k: logged.append(a))]):
        assert ORC._routed_model_for("coordinator", "ollama") == (None, None)
        assert ORC._routed_model_for("coordinator", "gemini")[0] == "models/gemini-3.5-flash-lite"
        assert ORC._routed_model_for("coordinator", "gemini", "quick")[0] \
            == "models/gemini-3.5-flash-lite"
        assert ORC._routed_model_for("no_such_agent_xyz", "gemini") == (None, None)
    assert logged, "the unknown agent went through resolve_model's own error path"


def main() -> int:
    passed = 0
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f"\n     {detail}" if detail else ""))
        passed += ok
    print(f"\n{passed}/{len(RESULTS)} passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
