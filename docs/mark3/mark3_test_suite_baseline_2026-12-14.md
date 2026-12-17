# Test-suite baseline (plan 1.2, N15), 2026-12-14

> **Superseded 2026-12-16 by § 1.2 suite work at the end of this file:** one pytest process now
> passes, 2,876 passed, 0 failed. The command is `.venv/bin/python -m pytest`. The 12-14 text
> below is kept as the "before".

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

## 1.2 suite work, 2026-12-16

**The answer.** **One pytest process now passes: 2,876 passed, 0 failed, 2 skipped, 13
deselected, 1 xfailed, in about 5 minutes.** On 12-14, one process gave 405 failures. Today the
unchanged configuration no longer finishes at all: it **hangs for good** at about item 1,750
(`test_interview_mode.py`), with 174 failures before that point. Every one of those failures is
cleared, and none of them by a skip. The xfail is the one real behaviour failure below. The 13
deselected items are the live runners. **The suite still cannot spend, and now proves
it:** the guard reports every refusal by test, line and thread, and the final run refused
nothing. The one attempt the earlier runs made was found and stubbed (§ What it refused).

### The commands

```bash
cd ~/Desktop/multi-model-mcp
.venv/bin/python -m pytest                                  # THE suite: one process, ~5 min, cannot spend
METATRON_TEST_ISOLATION=0 .venv/bin/python -m pytest        # the same with per-file isolation off, to see leaks
.venv/bin/python -m pytest -m live tests/run_x.py           # a live runner. It still needs METATRON_ALLOW_NETWORK=1
                                                            #   and METATRON_LIVE=1, and most need arguments:
                                                            #   `python3 tests/run_x.py --persona ...` is the normal way in
```

The per-file loop from 12-14 is no longer needed. A plain `python3 tests/test_x.py` still works
as before for every file.

### What changed, by class

**1. The live runners are marked and deselected without being imported**
(`pytest.ini`, `tests/conftest.py` § 4).

- `python_files` now also matches `run_*.py`. Each of the 13 runners becomes one item marked
  `live`, which the default `-m "not live"` deselects and counts.
- The file is **never imported to do it.** Collection imports a file, and deselection comes
  after collection, so marking an ordinarily collected runner would already have run its top
  level.
- Selecting one takes three deliberate steps: `-m live`, the network guard's
  `METATRON_ALLOW_NETWORK=1`, and `live_gate`'s `METATRON_LIVE=1`.
- The old `--ignore-glob` is gone. It hid the runners instead of marking them.

**2. Two holes in the spend guard, closed** (`tests/conftest.py` § 1,
`tests/support/netguard/sitecustomize.py`).

- **Child processes had no socket guard,** and about 20 suites start a child Python. Every
  child now loads the same refusal at startup, through `PYTHONPATH`, and logs what it refuses
  to the parent's summary.
- **Application Default Credentials survived the credential blanking.** With
  `GOOGLE_APPLICATION_CREDENTIALS` blank, `google.auth` falls back to gcloud's ADC file, which
  exists on the Mac. `CLOUDSDK_CONFIG` now points at an empty directory for the run.
- **Each refusal now names its test, the code line and the thread.**

**3. Shared state leaking between files: the 405** (`tests/support/file_isolation.py`, wired in
`tests/conftest.py` § 3).

The probe measured it. **64 files change shared state when imported and 11 more when their tests
run,** and none of them put it back:

- module attributes (`persona_data_dir`, `server.DB_PATH`, `core.build.jobs.*`, stubbed model
  calls);
- `os.environ` (`METATRON_PERSONA` in 7 files, `METATRON_AUTH_PASSWORD`, `DEPLOYMENT_MODE`);
- whole modules replaced in `sys.modules`.

**Why it is fixed in the collector, not in 75 files.** Pytest imports **every** file before it
runs **any** test. So file B's import-time checks ran under file A's stubs, and file A's own
test functions ran last, under every later file's stubs. No edit inside one file fixes that
ordering, short of converting ~125 import-time scripts into fixtures. So the collector gives
each file what it was written for, its own process's state:

- each file's import is bracketed: project-module attributes, `sys.modules` entries for
  project modules, `os.environ` and the cwd are captured before and restored after;
- the file's changes are kept as its delta, and put back on around that file's own tests;
- every `core/` and `tools/` module is imported once up front, so each has a clean copy to
  return to. `core.server` cannot be, because it needs `METATRON_AUTH_PASSWORD`, and is left
  to the first file that imports it;
- variables a *library* sets for itself (`KMP_*`, `OMP_*`, `TORCH*` …) are never restored.
  The first run under this mechanism aborted inside faiss because `KMP_DUPLICATE_LIB_OK` had
  been taken away.

**What it carries, measured.** With every per-file fix below in place and only this mechanism
switched off (`METATRON_TEST_ISOLATION=0`), the run gives **406 failed, 2 errors, across 71
files**. That is the 12-14 figure. With it on, 0. So this mechanism clears the 405, and the
per-file fixes clear the 11 failures and the hang that remain once it is on.

**The trade-off.** A new file that leaks state is not caught, because under this mechanism its
leak breaks nothing. The leaks stay harmless only while the mechanism stays. The
`METATRON_TEST_ISOLATION=0` run is how to see them. It is a diagnostic, not a gate: the 406
known leaks would drown a new one.

**4. Leaks the collector cannot see, fixed in the file that leaks** (8 of the 11 failures left
after class 3):

| What broke | The leak | Fixed in |
|---|---|---|
| `test_confirmation_gate.py::test_expiry`, `test_capture_fidelity.py`'s slow-extractor check, 2 in `test_prefetch.py`, 2 in `test_recipient_context.py`: every check that needs real time to pass | `O.time.sleep = lambda s: None` replaced **the stdlib's** `time.sleep` for the whole process | `test_native_stream_limits.py` restores it after its checks |
| `test_one_model_copy.py` ×2: its stub model was never constructed | two files each put a stub `sentence_transformers` into `sys.modules` at import, and the later one won | `test_wisdom_relevance.py` restores the entry after its checks; `test_one_model_copy.py` installs its stub only for its own tests (`setup_module`) |

**5. A hang, now a failure with a deadline.** `test_interview_mode.py` read the websocket with
no timeout, so a missing message blocked the run forever. That is why the unchanged
configuration never finishes today. Its reads now give up after 15 s. `pytest.ini` also sets
`faulthandler_timeout = 600` with exit, so any future hang dumps every thread and ends the run.
The slowest test today takes 28 s.

**6. A test that read real data** (the other 3). `test_ws_corrected_reply_saved.py` reached the real
`data/conversations/metatron.db` through the socket's recent-attachments read
(`core/server.py:1003`). It only read, but it failed wherever that file is absent: a fresh
checkout, a worktree. It now uses a throwaway database.

**7. The four known failures.** Two were test problems and are fixed:

- `test_task_ledger_consult.py` now dates its events relative to today;
- `test_contact_dedup_gate.py` was written before Mike's 12-01 decision that **every** new
  contact asks first. It now approves the first card, then tests the near-match card. 22/22
  pass, and the rename checks that never ran now run. Its main now restores the three patched
  modules and `METATRON_PERSONA`.

The two behaviour failures are below. One turned out to be a test problem too.

Also fixed in passing: `test_persona_write_gate.py`'s standalone runner sat above its last
three tests, so `python3 tests/test_persona_write_gate.py` never ran them. That is why the
short-rule failure was only ever seen under pytest.

### The two behaviour failures

**1. The leak filter does not fire on a short phrase. It was the test that was wrong, and
the test is fixed.** The check is `test_instruction_leak_filter.py`, "a span below the n-gram
threshold does not fire".

- *How the filter counts.* It counts words the way it tokenises them, `[0-9a-z]+`
  (`core/orchestrator.py:2566`; shingles are built the same way at `:2162`). So "trade-off"
  and "long-term" are two words each.
- *How the test counted.* It cut its "nine-word" span with `str.split()`. After the 12-01 edits
  to `config/agents/synthesizer.md`, mid-file reads "…themselves. However: a conscious
  trade-off still carries a long-term". That is nine whitespace words and **eleven filter
  words**.
- *So the filter was right.* At eleven words it fired correctly at its threshold of 10
  (`_INSTRUCTION_NGRAM`, `:2111`). Nothing a user could see was wrong.
- *The fix.* The check now takes a real 10-word shingle from the file. The whole span must
  fire and its 9-word prefix must not, so the boundary is pinned on both sides.
- **No product change is proposed.** One observation: contractions and hyphens split, so a
  visible phrase of 7–9 words can be 10 filter words. That is applied the same way on both
  sides and is still verbatim reproduction. If it ever suppresses a good reply, the fix is to
  tokenise on `[0-9a-z]+(?:['’-][0-9a-z]+)*` in both places.

**2. Restating a rule: broader than the baseline said, and it includes genuine new
preferences being refused.** The test is
`test_persona_write_gate.py::test_the_floor_leaves_genuine_short_rules_alone`. It is now
`xfail(strict=True)`: it fails today, and the day it passes it becomes an error, which means
the marker is removed.

*Why the test fails.* `"user"`, `"users"`, `"thing"` and `"things"` are in `STOPWORDS`
(`core/rule_classes.py:131-132`). So "Do not tell the user to enjoy things." has **two**
content words, `{tell, enjoy}`, not the four the `similarity()` docstring claims (`:187-188`).
Only the test's first assert, `len(words) >= 3`, fails.

*What a user sees.* This was measured through the real write-path check `_existing_home()`
(`tools/persona.py:121-180`, bar `NEAR_DUPLICATE = 0.40` at `tools/rule_audit.py:51`) against
today's rule corpus. In that corpus a rule is the **whole bolded paragraph**, for example
`config/agents/synthesizer.md:101`, not the short sentence. `similarity()` divides the overlap
by the smaller set (`:195`), so a short user preference that happens to share two or three
common words with any long paragraph scores 0.5–1.0:

| The user says | Today | Should be |
|---|---|---|
| "Never tell me to enjoy something." | refused, citing **`goals_interviewer.md:296`** ("Stopping and finishing"). A 0.75 three-way tie on `never/tell/something`, broken by file order | refused, citing `synthesizer.md:101` |
| "Please never tell me to enjoy anything." | refused, citing **`logistics.md:259`** (0.60) | refused, citing `synthesizer.md:101` |
| "Stop telling me to enjoy things." | **written: a duplicate.** "telling" ≠ "tell", 0.33 | refused, citing `synthesizer.md:101` |
| "Don't tell me to enjoy things." | refused, citing `synthesizer.md:101` | same |
| "Call me by my first name." | **refused: "already in force" at `logistics.md:145`. Nothing written** | written |
| "Keep replies under three sentences." | **refused at `physical_health.md:96`. Nothing written** | written |

**The last two rows are the more serious defect.** A genuine new preference is lost, and the
user is told it already exists. The tool's own rule is *warn, never block*, unless the
instruction demonstrably exists.

*Proposed fix* (product code, `core/rule_classes.py` and `tools/persona.py:162-164`; not
applied, nothing outside `tests/` was edited):

1. **Compare against the rule's bolded lead sentence**, the rule itself, not the whole
   paragraph of rationale under it. Fall back to the full text where there is no bold lead
   (scheduler prompts).
2. **Drop polarity and filler words from `content_words()`:** what `NEGATIVE` matches
   (`never`, `stop`, `avoid`, `don't` …), plus `something`, `anything`, `please` and `me`.
   `contradicts()` already judges polarity on its own.
3. **Fold simple inflections** (`-ing`, `-ed`, `-s`), so "telling" meets "tell".
4. **Break ties on Jaccard, not file order.**
5. **Fix the docstring's "four content words".** Change this test's fixture to the corpus
   form, and add the table's rows as regression cases.

Measured in a scratch script against today's corpus, nothing edited. Fixes 1–4 make all six
rows above come out as "Should be". Of the controls, "Use metric units." stays written, and
"Don't ask me how I'm feeling every morning." becomes a 0.40 borderline refusal against
`config/templates/scheduler.yaml:34`, which may be a true match. **Before shipping:** re-run
`tools/rule_audit.py` against its 2026-08-03 duplicate set, because fix 1 changes every score
it relies on.

### What it refused, and what was stubbed because of it

Each full run made **exactly one** attempt to reach a model, and the guard refused it: Ollama,
from a background thread named `capture`, reported under `test_ritual_focus_gate.py`. The new
attribution traced it to `test_review_2026_11_05_orchestrator.py`'s failed-stream test. That
test runs a real pipeline turn, and the turn **starts the capture extractor on a background
thread** (`core/orchestrator.py:10774`, `tools/capture.py:828`; capture is `enabled: true` in
`config/modules/capture.yaml`). The thread outlived the test's `mock.patch` block and made a
real model call two files later.

- In the worktree, with no `.env`, routing is local, so the call went to Ollama.
- On the Mac checkout, with `DEPLOYMENT_MODE=cloud`, the same call would go to Vertex. There it
  meets blank credentials, hidden ADC and the guard, so **nothing was ever spent**. It was
  nonetheless a live meter left unstubbed.

That test, and `test_interview_mode.py` (whose interviewer turns start the same extractor), now
keep capture off. **After the fix the run refuses nothing, in-process or in a child.**

### Anything left

1. **`core.server` is not imported up front.** It refuses to import without
   `METATRON_AUTH_PASSWORD`, so the first file that imports it gets no clean copy to restore.
   No failure comes from this today. If one ever does, set a test password in the conftest
   before `preimport()`.
2. **What the isolation cannot see.** It cannot see state mutated in place, class attributes,
   the stdlib, third-party `sys.modules` entries, files on disk, or threads. Each of those bit
   at most once today and was fixed in its own file. A new suite that patches `time.sleep` or
   stubs a library module must put it back. **The guard summary is the check for threads:** a
   refusal reported "on thread" points at one.
3. **About 650 warnings** remain: deprecations (`datetime.utcnow`, FastAPI `on_event`) and the leak
   filter's intended `UserWarning`s. None is a failure, and the count is noise rather than
   signal until somebody triages it.
4. **The per-file loop was not re-run.** It is not needed now that one process passes. Every
   edited file was run alone, both as `python3 tests/x.py` and under pytest.
