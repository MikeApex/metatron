# Test-suite baseline (plan 1.2, N15), 2026-12-14

**The answer.** The suite **cannot spend**. Run one file per process, which is how its files
were written, it gives **2,873 passed, 4 failed, 2 skipped, 0 errors**, across all 202
`tests/test_*.py` files, in 8 minutes. The 4 failures are real and listed below; nothing was
fixed. Run as one pytest process, it shows **405 failures, and almost all of them are artefacts.**
The files patch shared module state and never restore it, so one file breaks the next. Run
alone, 59 of the 61 files that failed in one process pass.

**Mike, 12-16 (as recommended): all four failures wait for phase 1.2's suite work,** which starts
from this baseline. Mark 1's live code is not patched for them now, including the leak filter.

## The command

```bash
cd ~/Desktop/multi-model-mcp
for f in tests/test_*.py; do .venv/bin/python -m pytest -q "$f"; done   # the baseline: one process per file
.venv/bin/python -m pytest                                                # one process: see "Why per file"
```

## What makes it unable to spend

`tests/conftest.py` (new) and `pytest.ini` (new); no test file was changed.

1. **A network guard, installed when the conftest is imported, before collection.** Collection
   matters because about 125 files run their checks when imported. It refuses every
   non-loopback connection: Vertex, Anthropic, OpenAI, Google Calendar and Gmail, FCM, the VM
   over Tailscale, Hugging Face, the web. It also refuses loopback port 11434, Ollama: free,
   but no test may call a model. DNS is left alone (four SSRF tests resolve a public name), but
   the connect after it is refused. An autouse fixture re-asserts the guard around every test.
   It was probed by hand: a raw socket, `create_connection`, `urllib` and Ollama were all refused.
2. **Credentials blanked** before any test module loads `.env`: `GOOGLE_CLOUD_PROJECT`,
   `GOOGLE_APPLICATION_CREDENTIALS`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`,
   `FCM_*`, `VAPID_PRIVATE_KEY` and `GOOGLE_PLACES_API_KEY`. `python-dotenv` never overrides a
   variable that is already set, so the blanks survive the load and pass to every **child
   process**, which the in-process guard cannot see. `HF_HUB_OFFLINE` and `TRANSFORMERS_OFFLINE`
   are set too.
3. **A `live` marker,** registered and deselected by default.
4. **`pytest.ini`:**
   - `testpaths = tests`;
   - `python_files = test_*.py`, because the default also matches `*_test.py`, which would
     collect `tests/run_calendar_live_test.py`, a live Google Calendar runner;
   - the 13 `tests/run_*.py` live runners are never collected;
   - collection errors are counted, not fatal.

**Escape hatch:** `METATRON_ALLOW_NETWORK=1` turns the guard and the blanking off. Nothing in
the repository sets it. **No connection was refused** in the one-process run, which imports
every file: no test reached for a live service.

## Why it needed a collector, not just config

The files are standalone scripts (`python3 tests/test_x.py`), and pytest could not run them as
they stood. Three shapes, each handled in `conftest.py` without touching a test:

| Shape | Files | What pytest did before | Now |
|---|---|---|---|
| Checks run at import, results in a module list (`_results`, `RESULTS`, a `Suite`) | ~125 | "0 tests", whatever failed | each recorded check is one pass/fail item |
| …and the file ends in a module-level `sys.exit()` | 29 | **ended the whole session** at the first one (`test_build_brief.py`, exit 3 after 19 s) | the exit is recorded; checks become items, or the exit code is one item |
| Checks run only from `main()` under `__main__` | 36 | nothing ran at all | one item runs the file as `__main__` under the guard; its exit code is the result |

Plus two small cases: suites that keep only a `FAILURES` list of strings, and FastAPI's
imported `TestClient`, which pytest mistook for a test class.

## Why per file is the baseline

One process ran **2,424 passed, 405 failed, 2 errors (collection errors), in 39 minutes.** That
run used the collector before its last two refinements, so the figures are indicative. The
cause is state leaking between files: module attributes replaced and never restored
(`persona_data_dir`, `server.DB_PATH`, `run_pipeline_session`), `METATRON_PERSONA` set with
`setdefault`, and temp folders deleted while another file still points at them. The 2 errors
are exactly that: a folder an earlier Build suite created and removed. **Plan 1.2's defined
suite should run per file** (or `pytest-forked`) **until the leaks are fixed.** Making one
process pass is a 1.2 job, not a baseline one.

## The four failures (fix nothing — baseline)

| What a user would notice | Test | One-line cause |
|---|---|---|
| A user who restates "don't tell me to enjoy things" may get a duplicate rule, not a match to the existing one | `test_persona_write_gate.py::test_the_floor_leaves_genuine_short_rules_alone` | the rule's content words are only `{enjoy, tell}`, two where the floor needs three, so the short rule loses its similarity match |
| A dated event whose date has now passed is read as a stale copy of a finished task | `test_task_ledger_consult.py` "a later dated event is not a stale copy of a finished task" | **a date that has gone off:** the fixture "Nov 3, 2026" was future when the test was written (10-24) and is past now. The test needs a relative date |
| A short phrase from an instruction file can trip the leak filter and replace a reply with the canned fallback | `test_instruction_leak_filter.py` (run as `__main__`), "a span below the n-gram threshold does not fire" | the filter fires on a span shorter than its own n-gram threshold |
| — (the test itself crashes; none of its later checks run) | `test_contact_dedup_gate.py` (run as `__main__`) | `IndexError` at `:159`: it expects two contacts on disk after an approved rename and finds one, so the gate's renamed-contact checks never ran |

**Skipped (2):** two Linux-only checks in `test_tts_worker.py`.

## Clean-up

`git status` was compared against a snapshot taken before the first run, after each run: **no
tracked file changed**, the fixture-persona files under `data/personas/danny_park/` included.
Tests did write untracked scratch persona folders under `data/personas/` (several `rmtree` them
first), which `.gitignore` covers. Nothing was restored because nothing needed restoring.

**Cost:** $0 of models (guarded). About 55 minutes of local CPU across the runs.
