# Mark 3 plan 1.2 (first half, stage A) — owner accessors: the contract

Written 2026-12-17 by the stage-A worker, on base `48e3ac3`. The three call-site workers read this.
Inventory: `archive/plans/mark3_plan_reconcile_2026-12-14.md` § 3. Every site below was re-found
with grep in the stage-A tree; line numbers are as of this branch (before any rerouting).

## Rules common to every accessor

1. **`persona=None` means "the bound persona" and uses the owner's own path function** (the one
   tests already patch, e.g. `_logs_dir()`, `_goals_path()`). An explicit `persona` resolves with
   `persona_data_dir(persona)` / `persona_config_dir(persona)` *inside the owner module* — so the
   fail-closed persona resolution is the owner's, unchanged. Sites that today pass an explicit
   persona keep passing it.
2. **A missing file gives the empty value** named in the table. **A file that exists but cannot be
   read or parsed gives the same empty value, unless `strict=True`**, which raises the underlying
   `OSError` / `ValueError` (`yaml.YAMLError` for YAML). Use `strict=True` only at sites that
   today tell "nothing stored" from "stored and unreadable" (marked **strict** below).
3. **Wrong-type content** (a list where a mapping is expected): YAML readers and the `dict`
   readers return `{}`/`None`; the readers documented as "parsed JSON (any type)" return it as
   stored and the caller checks the type, as it does today.
4. **Test seam:** tests that patch `persona_data_dir` / `persona_config_dir` in the *caller's*
   module (e.g. `core.orchestrator.persona_data_dir`) will no longer redirect a routed read — the
   read now resolves in the owner's module. Patch it there (see
   `tests/test_store_owner_accessors.py`'s fixture). Known case: `tools/accountability.py` takes a
   `root=` argument as its test seam (`tests/test_accountability_gate.py`); the persona-keyed
   accessors cannot honour `root`, so its tests must patch `tools.logger.persona_data_dir` /
   `tools.diarist.persona_data_dir` instead — or leave those three sites (:277, :773, :785) for a
   follow-up and say so.
5. Private helpers are not the contract. `tools/store_files.py` is the shared implementation of
   the reads; callers never import it.

## The accessors, one row per store

| Store | Owner module | Accessor and signature | Missing file gives |
|---|---|---|---|
| `schedules.yaml` | `tools/schedule.py` | `read_schedules(persona=None, *, strict=False) -> dict` | `{}` |
| | | `schedules_mtime(persona=None) -> float` | `0.0` (also on any stat error) |
| | | `write_schedules(data: dict, persona=None) -> None` (mkdir, mode 600; `_save` now calls it) | — |
| `profile.yaml` | `tools/profile.py` | `load_profile_dict(persona=None, *, strict=False) -> dict` | `{}` |
| | | `profile_exists(persona=None) -> bool` | `False` |
| | | `replace_profile(data: dict, persona=None) -> Path` (safe_dump, mode 600; `_save` calls it) | — |
| `goals.yaml` | `tools/goals.py` | `load_goals(persona=None, *, strict=False) -> dict` | `{}` |
| | | `read_goals_text(persona=None) -> str` (raw, unstripped; `OSError` propagates) | `""` |
| | | `goals_exist(persona=None) -> bool` | `False` |
| | | `goals_version(persona=None) -> tuple[str, int]` (cache key: location, mtime ns) | raises `OSError` |
| `context.json` | `tools/context_tracker.py` | `read_tracker_file(persona=None, *, strict=False) -> dict \| None` (no `.lastgood` recovery — the file as stored) | `None` (also for non-object) |
| `logs/{day}.json` | `tools/logger.py` | `read_log_day(day: str, persona=None, *, strict=False) -> Any \| None` (parsed JSON as stored) | `None` |
| | | `read_log_text(day, persona=None, *, strict=False) -> str \| None` | `None` |
| | | `list_log_days(persona=None) -> list[str]` (ascending `YYYY-MM-DD`; non-date names such as `quality_events.json` excluded) | `[]` |
| | | `log_file_stamps(cutoff: date, persona=None) -> list[str]` (`logs/<name>:<size>:<mtime>`, files modified on/after cutoff, sorted) | `[]` |
| `journal/{day}.json` | `tools/diarist.py` | `read_journal_day(day: str, persona=None, *, strict=False) -> Any \| None` | `None` |
| | | `journal_file_stamps(cutoff, persona=None) -> list[str]` (`journal/<name>:...`) | `[]` |
| `archive/{category}.json` | `tools/data_objects.py` | `list_archive_categories(persona=None) -> list[str]` (sorted stems, `_`-prefixed included) | `[]` |
| | | `read_archive_rows(category, persona=None, *, strict=False) -> Any` (parsed JSON, normally a list) | `[]` |
| | | `write_archive_rows(category, rows, persona=None) -> None` (atomic `_write_json`, mode 600) | — |
| | | `registry_exists(persona=None) -> bool` (`data_objects.json`) | `False` |
| `archive/crm/*.json` | `tools/crm.py` | `read_merged_archive(persona=None) -> list[dict]` (sorted; skips `premerge_*`, unreadable, non-object, and records without `merged_into`) | `[]` |
| `crm/contacts.json` | `tools/crm.py` | `read_contacts_strict(persona=None) -> list[dict]` — **always strict**: unreadable, invalid or non-list raises `OSError`/`ValueError`; non-dict rows dropped | `[]` |
| `day_plan/plan_{day}.json` | `tools/day_plan.py` | `read_plan(day: date, persona=None) -> dict \| None` | `None` (also unreadable / non-object) |
| `day_plan/state.json` | `tools/day_plan.py` | `read_state(persona=None) -> dict` | `{}` |
| `day_plan/log.jsonl` | `tools/day_plan.py` | `read_log_lines(persona=None) -> list[str]` (raw, oldest first; caller parses) | `[]` (also unreadable) |
| `config/{agent}.json` | `tools/agent_config.py` | `read_agent_config_file(agent_name, persona=None, *, strict=False) -> Any \| None` | `None` |
| `aspirational_baseline.json` | `tools/baselines.py` | `read_aspirational(persona="", *, strict=False) -> dict` | `{}` (also non-object) |
| `conversations/{day}.jsonl` | `tools/conversations.py` | `read_conversation_day(day: str \| date, persona=None, *, strict=False) -> list[str] \| None` (raw `splitlines()`, caller parses) | `None` |

Names `read_profile` / `write_profile` already exist in `tools/profile.py` as the model-facing
tools, which is why the profile accessors are `load_profile_dict` / `replace_profile`.

## Which inventory site uses which accessor

`core/` and `tools/` (for the three call-site workers). `→` is the call to make; the note says
which default or error behaviour to keep.

**schedules.yaml**
- `core/orchestrator.py:384-387` → `read_schedules(persona)`; today any error is swallowed, so non-strict; the surrounding `try` stays.
- `tools/ranking_review.py:563-564` → `read_schedules(persona, strict=True)`; the existing `except Exception: return True` ("unreadable: assume one exists") must keep firing.

**profile.yaml** — all read-only, all default to nothing on missing/unreadable
- `core/orchestrator.py:214-220` → `load_profile_dict(persona)`; `if not profile: return manifest` replaces the exists+parse pair (an empty profile and a missing one already both leave `manifest` unchanged in effect — check the lines after :220 before assuming).
- `core/translate.py:157-161` → `load_profile_dict(persona)`; returns None when the result has no `output_language`.
- `core/connections.py:197` → `load_profile_dict(persona).get(...)`; falls back to UTC on `{}`. Not `_raw_yaml` (which stays for caldav/email).
- `tools/travel_watch.py:134-138`, `tools/capture.py:403-405` → `load_profile_dict(persona)`.
- `tools/ambient.py:31, 45-49` → `load_profile_dict()` (bound persona); `_profile_path` can go.

**goals.yaml**
- `core/orchestrator.py:740-742` (`_goals_section`, per turn, via :688 / :758) → `read_goals_text(persona)`; it takes a *path* today, so the signature changes to a persona; keep `.strip()`, the empty-file `""` and the raw-text fallback on a parse failure (it needs the text, not the dict).
- `core/interview.py:219-221`, `:324-325` → `load_goals(persona)`; both swallow every error.
- `tools/capture.py:378-380` → `load_goals(persona)`.
- `tools/obligations.py:2115-2125` (`_goal_index`) → `goals_version()` for the cache key (raises `OSError` → return `{}` as today) and `load_goals()` for the body.

**context.json**
- `core/orchestrator.py:1265, 1301-1303` → `read_tracker_file(persona)`; replaces `tracker_path.exists()` + `json.loads`; `None` skips the block. (It is not the `.lastgood` recovery; do not switch to `_read_raw`.)

**logs/{day}.json**
- `core/orchestrator.py:1347-1350` → `read_log_day(d, persona)` inside the existing loop; `None` skips. Its `try` keeps handling the rest.
- `tools/finance_totals.py:174-179` → `read_log_day(day, strict=True)` inside the existing `try`: `None` = no log (return None as now); `OSError`/`ValueError` → `_Unreadable` as now.
- `tools/obligations.py:5201-5208` → `read_log_day(day.isoformat())` per neighbour; `None` → `continue`; the outer `except` stays (a parse error returns None today, so use `strict=True`, not the default).
- `tools/pattern_miner.py:52-68` → `read_log_day(iso, persona or None)` per day (drop the `logs_dir.exists()` guard; `None` skips). Non-strict: it also skips unreadable files. Note it calls `entry.setdefault` — guard `isinstance(entry, dict)` only if it did not crash-and-skip before (today a non-dict raises `AttributeError`, uncaught; do not widen).
- `tools/baselines.py:402-413` → `list_log_days(persona)` then `read_log_day(...)`; it also skips unreadable. **Difference to tell the worker:** the glob today takes every `*.json` except `quality_events.json`; `list_log_days` takes only date-named files. No other file lives there.
- `tools/baselines.py:485-496` → `read_log_day(iso, persona)`; skip on `None`.
- `tools/calendar_reconcile.py:160-165` → `read_log_text(day, persona)`; append when not `None`.
- `tools/accountability.py:277-288` → `list_log_days(persona)` + `read_log_day(...)`; skip `None` and non-dict as now. **`root=` seam — see common rule 4.**
- `tools/accountability.py:785-788` → `read_log_day(stamp, persona)`; today unreadable → `{}`, so `or {}` then the existing `isinstance(..., dict)` check. **`root=` seam.**
- `tools/pattern_report.py:68-71` → `list_log_days(persona)`, parse the first/last (no more glob of `*.json` + `fromisoformat`).

**logs/ + journal/ (stat fingerprint)**
- `tools/context_tracker.py:1075-1086` → `stamps += log_file_stamps(cutoff)` (from `tools.logger`) then `journal_file_stamps(cutoff)` (from `tools.diarist`) — in that order, which is the order it is built today. Keep its outer `try/except` ("a fingerprint must never break a response"). Import both lazily (circularity).

**journal/{day}.json**
- `tools/accountability.py:773-776` → `read_journal_day(stamp, persona)`; unreadable → `{}` so `or {}`. **`root=` seam.**
- `tools/crm_sweep.py:411-414` → `read_journal_day(day, persona)`; `or {}`.

**archive/{category}.json** (diarist.write_archive and the places writer)
- `tools/diarist.py:334-341` → `read_archive_rows(category, strict=True)` (today a bad file raises and the write is refused — keep it raising; missing → `[]`); keep `archive_dir.mkdir`-free (the writer makes it).
- `tools/diarist.py:364-365` and `:373-374` (**W**) → `write_archive_rows(category, existing)`. **Behaviour note:** the write becomes atomic (temp file + rename) instead of in-place; content (indent 2) and mode 600 are identical.
- `tools/diarist.py:403-409` (`_read_archive_category`) → `read_archive_rows(category, strict=True)`; the `safe_category` check above it stays.
- `tools/saved_places.py:476-477` (**W**) → `DO.write_archive_rows(OBJ, rows)`; it already holds `DO._locked()`. Becomes atomic, as above.

**archive/crm/** and **crm/contacts.json**
- `tools/heard_names.py:329-336` → `CRM.read_merged_archive()`; the loop body keeps the `isinstance`/`merged_into` check harmlessly, or drops it.
- `tools/contact_resolution.py:141-148` → `CRM.read_merged_archive()`; keep the `rec.get("id")` test.
- `tools/lookup_guard.py:131-134` → `crm.read_contacts_strict()` inside its existing `try/except Exception → _Unreadable`; drop its own non-list check (the accessor raises `ValueError`).

**day_plan**
- `tools/saved_places.py:782`, `:1049`; `tools/obligations.py:4073` → `DP.read_plan(day, persona) or {}`.
- `tools/goal_network.py:453` → `D.read_log_lines(persona)` (drop its `except OSError`; `[]` gives the same empty result).
- `tools/ranking_review.py:421-423` → `_D().read_log_lines(persona)`; the surrounding `except Exception: pass` can stay.

**config/{agent}.json**
- `tools/finance_totals.py:131-135` → `read_agent_config_file("finance", strict=True)`: `None` → `(None, "none")`; `OSError`/`ValueError` → `(None, "unreadable")`.
- `tools/obligations.py:4704-4708` → `read_agent_config_file("physical_health", strict=True)`. **Hard-fail domain (medication):** missing → `([], "")`; unreadable → `(None, "it could not be parsed")` exactly as now — a missing profile must still read as none and an unreadable one as UNKNOWN, never swapped. Keep the existing `except Exception` and tests (`tests/test_medication*`).

**aspirational_baseline.json**
- `tools/goal_talk.py:939-941` → `read_aspirational(persona)`; the enclosing `try` stays.

**conversations/{day}.jsonl**
- `tools/day_plan.py:3223-3228` (`_rhythm_compute`; the inventory's :3162-3167 has drifted) → `read_conversation_day(d, persona)`; `None` → `continue`.
- `tools/calendar_reconcile.py:168-171` → `read_conversation_day(day, persona)`; non-strict (it ignores `OSError`).
- `tools/crm_sweep.py:390-393` → `read_conversation_day(day, persona, strict=True)` so its `OSError` warning still fires; `None` = no file.

## Scripts (Part 2) — what was routed

Routed in this branch (commit "Scripts stop touching store files directly"):
1. `scripts/migrate_health_notes.py` (:52-68 reads, :118 write) → `profile_exists`, `goals_exist`, `load_profile_dict(strict=True)`, `replace_profile`. The write is the same `safe_dump` + mode 600. Ran `--help` and the no-config path.
2. `scripts/seed_places.py:242, :257` (both **W**) → `DO.write_archive_rows("places", rows)` (was `DO._write_json(DO._archive_file(...))`; same atomic write).
3. `scripts/seed_data_objects.py:108-122` → `DO.list_archive_categories()` + `DO.read_archive_rows(cat, strict=True)`; the "unreadable — skipped" message is kept. Ran against a temp tree with a good, a reserved and a corrupt file.
4. `scripts/check_data_object_relevance.py:84-86` → `DO.registry_exists(name)` (the directory listing of `data/personas` stays — it enumerates personas, not a store).
5. `scripts/check_day_plan_step2.py:79-80, 84` → `DP.read_state(p)` and `DP.read_log_lines(p)` (parsed line by line as before). `push_log.jsonl` in the same script is not an inventory store and stays direct.
6. `scripts/check_personas.py:100` → `profile_exists(name)` for the `profile.yaml` line only.

### Left, with reason
- `scripts/accounts.py:112` (W, `profile.yaml`) and `:121-123` (W, `interview/state.json`): provisioning of a brand-new account, create-only, from a template *text* with comments that the profile owner's dict-based writer would discard; the interview state file's owner is `core/interview.py`, and creating the very first copy is not a load/save of an existing store. Revisit when Mark 3 defines "create a persona" as one database operation.
- `scripts/new_persona.sh:72-77` (W, `goals.yaml`) and `:81-87` (W, the config templates): shell, creating a fresh tree (`quarterly: []` etc., `cp` of templates). No Python owner to call from shell, and it is the same "create a persona" step as above.
- `scripts/check_personas.py:100-112` (the rest): the `REQUIRED` and `SETTINGS` loops check that every *config file* of the persona exists (markdown tiers, `scheduler.yaml`, `caldav.yaml`, ...), a layout lint rather than a read of store content. Only the `profile.yaml` presence check had an owner and was routed.

## Red — for a session with Mike (not edited here)

`core/scheduler.py`:
1. `:894-898` `_load_agent_schedules` → `read_schedules(persona, strict=True)` (it prints a warning on error and returns `{}`), then its own filter of `one_off`.
2. `:909-911` `_agent_schedules_mtime` → `schedules_mtime(persona)` (identical result: 0.0 on missing).
3. `:925-929` `_fire_due_one_offs` read → `read_schedules(persona)`; note it returns early on an unreadable file, which `{}` also does (no job is due).
4. **W `:969`** the same function's rewrite → `write_schedules(data, persona)`. Differences to approve: the accessor creates the directory and tolerates no `try` — the call stays inside the existing `try/except` that prints "ERROR removing fired one-offs".
5. `:157-167` `_minutes_since_last_user_message` read of `conversations/{day}.jsonl` → `read_conversation_day(day, persona, strict=True)` inside its `try`; **its contract is "None on any failure, callers do not gate"**, so an `OSError` must still reach the outer `except` and return None — do not use the non-strict default there.

## What the inventory got wrong or lacked

1. `tools/day_plan.py:3162-3167` (conversations) is really `_rhythm_compute` at :3223-3228; :3162 is the caller.
2. Several "bypass" sites already go through the owner's *private* helpers (`D._read_json`, `D._plan_path`, `D._log_path`, `crm._crm_path`, `DO._archive_file`, `baselines._aspirational_path`, `agent_config._agent_config_dir`). They are not file-level bypasses, but they use private names, so they are routed to the public accessors above to make the owner the only door.
3. `tools/accountability.py` takes `root=` as a test seam; the inventory does not say so (common rule 4).
4. `core/scheduler.py:205-228` reads and writes another store (`stamps`, a JSON file) not in the inventory; and `tools/calendar_reconcile.py:108` keeps a marker file in `logs/` (`.calendar_reconcile_seen`). Neither is a Tier A store; left alone.
5. `profile.yaml`: `tools/profile._load` raises `ValueError` on bad YAML; `load_profile_dict(strict=True)` raises `yaml.YAMLError`. No bypass site catches either specifically, and the owner's own `_load` is unchanged.

## Reconcile after the Fable review (2026-12-17)

`archive/plans/mark3_plan_2026-12-14.md` § 6 row 1.2; review by Fable 5.2, read-only, spawned
with the code, not the workers' reports. Fixed on `mark3-phase1-overnight`:

1. **A file holding JSON `null` read as "no file"** at three fail-closed sites — the contacts
   privacy guard, finance's day logs, the dose check's neighbour-day logs. `store_files.read_json_file`
   takes `null_is_error`; `read_contacts_strict` and strict `read_log_day` set it, so those files
   refuse again, as before routing. The medication profile's and the archive's own `null` results
   were already identical to before and are unchanged (a test now guards the profile's).
2. **Two sites the routing missed:** `tools/obligations.py` `_goal_index` (now `goals_version` +
   `load_goals(strict=True)`) and `_planned_today` (now `day_plan.read_plan`).
3. **A non-mapping `schedules.yaml`** made the weekly-review check offer a second review;
   `read_yaml_dict` takes `non_mapping_is_error`, set by strict `read_schedules`.
4. `tools/baselines.py` anchor scoring: the embedding call is back inside its `try`
   (OSError skips the day, as before). `scripts/check_data_object_relevance.py --all` skips a
   folder that is not a persona id, as before. Dead imports dropped from `tools/ambient.py`.

**Left, with reason — the accessor routing's open list:**
- `tools/accountability.py:277`, `:773`, `:785` still read `logs/` and `journal/` directly.
  The module resolves every path from a `root=` argument (its test seam, used by about 30 test
  calls) rather than through the persona layer, so routing three reads would leave it half on
  each. **Route the module whole in 1.2's second half**, with one shared test fixture; its
  journal read is replaced anyway in 2.9 (the accountability check reads the input journal, N7).
  Until then these read empty after the database move.
- The Red `core/scheduler.py` sites listed above, for a session with Mike.
- Accepted edge changes (wrong-type files that used to raise now read as empty; listed in the
  review, finding 6): no user-visible effect, kept.
