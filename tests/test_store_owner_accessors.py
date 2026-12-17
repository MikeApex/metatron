"""
Owner accessors added for Mark 3 plan 1.2 (stage A): each store's owner module exposes the
reads/writes other modules used to do on the file directly. Every test runs against a temp
tree; persona_data_dir / persona_config_dir are redirected in each owner module, so real persona
data is never touched. "bound" is the persona a call without a persona argument resolves to.
"""
import json
import os
import time
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml

from tools import (agent_config, baselines, conversations, context_tracker, crm, data_objects,
                   day_plan, diarist, goals, logger, profile, schedule)

MODULES = (agent_config, baselines, conversations, context_tracker, crm, data_objects, day_plan,
           diarist, logger, schedule, profile, goals)


@pytest.fixture()
def tree(tmp_path, monkeypatch):
    def data(p=None):
        return tmp_path / "data" / (p or "bound")

    def config(p=None):
        return tmp_path / "config" / (p or "bound")

    for m in MODULES:
        if hasattr(m, "persona_data_dir"):
            monkeypatch.setattr(m, "persona_data_dir", data)
        if hasattr(m, "persona_config_dir"):
            monkeypatch.setattr(m, "persona_config_dir", config)
    return type("T", (), {"data": staticmethod(data), "config": staticmethod(config)})


def put(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


# --- schedules ----------------------------------------------------------------------------

def test_schedules_missing_empty_and_bad(tree):
    assert schedule.read_schedules() == {}
    assert schedule.read_schedules("other", strict=True) == {}
    assert schedule.schedules_mtime() == 0.0
    p = put(tree.data() / "schedules.yaml", "a: [unclosed")
    assert schedule.read_schedules() == {}
    with pytest.raises(yaml.YAMLError):
        schedule.read_schedules(strict=True)
    p.write_text("- just\n- a list\n")
    assert schedule.read_schedules() == {}


def test_schedules_roundtrip_persona_and_mtime(tree):
    schedule.write_schedules({"job": {"session": "weekly_review"}}, "ann")
    assert schedule.read_schedules("ann") == {"job": {"session": "weekly_review"}}
    assert schedule.read_schedules() == {}                    # the bound persona is separate
    f = tree.data("ann") / "schedules.yaml"
    assert oct(os.stat(f).st_mode & 0o777) == "0o600"
    assert schedule.schedules_mtime("ann") == f.stat().st_mtime > 0
    schedule._save({"x": {}})                                   # the owner's own save still works
    assert schedule.read_schedules() == {"x": {}}


# --- profile ------------------------------------------------------------------------------

def test_profile_read_exists_write(tree):
    assert profile.load_profile_dict() == {} and profile.profile_exists("ann") is False
    path = profile.replace_profile({"name": "Ann", "location": {"timezone": "UTC"}}, "ann")
    assert path == tree.config("ann") / "profile.yaml" and profile.profile_exists("ann")
    assert profile.load_profile_dict("ann")["location"]["timezone"] == "UTC"
    put(path, "name: [broken")
    assert profile.load_profile_dict("ann") == {}
    with pytest.raises(yaml.YAMLError):
        profile.load_profile_dict("ann", strict=True)
    put(tree.config() / "profile.yaml", "")
    assert profile.load_profile_dict() == {} and profile.profile_exists()


# --- goals --------------------------------------------------------------------------------

def test_goals_accessors(tree):
    assert goals.load_goals() == {} and goals.read_goals_text("ann") == ""
    assert goals.goals_exist("ann") is False
    with pytest.raises(OSError):
        goals.goals_version("ann")
    path = put(tree.config("ann") / "goals.yaml", "quarterly:\n- id: q1\n")
    assert goals.load_goals("ann") == {"quarterly": [{"id": "q1"}]}
    assert goals.read_goals_text("ann") == "quarterly:\n- id: q1\n"
    assert goals.goals_exist("ann")
    assert goals.goals_version("ann") == (str(path), path.stat().st_mtime_ns)
    path.write_text("a: [x")
    assert goals.load_goals("ann") == {}
    with pytest.raises(yaml.YAMLError):
        goals.load_goals("ann", strict=True)


# --- context tracker ----------------------------------------------------------------------

def test_tracker_file(tree):
    assert context_tracker.read_tracker_file("ann") is None
    path = put(tree.data("ann") / "context.json", json.dumps({"last_session": "d"}))
    assert context_tracker.read_tracker_file("ann") == {"last_session": "d"}
    path.write_text("[1]")
    assert context_tracker.read_tracker_file("ann") is None
    path.write_text("{bad")
    assert context_tracker.read_tracker_file("ann") is None
    with pytest.raises(ValueError):
        context_tracker.read_tracker_file("ann", strict=True)


# --- logs ---------------------------------------------------------------------------------

def test_log_day_text_list_and_stamps(tree):
    logs = tree.data("ann") / "logs"
    assert logger.read_log_day("2026-12-01", "ann") is None and logger.list_log_days("ann") == []
    assert logger.read_log_text("2026-12-01", "ann") is None
    put(logs / "2026-12-02.json", '{"mood": 3}')
    put(logs / "2026-12-01.json", "{bad")
    put(logs / "quality_events.json", "{}")
    assert logger.read_log_day("2026-12-02", "ann") == {"mood": 3}
    assert logger.read_log_day("2026-12-01", "ann") is None
    with pytest.raises(ValueError):
        logger.read_log_day("2026-12-01", "ann", strict=True)
    assert logger.read_log_text("2026-12-02", "ann") == '{"mood": 3}'
    assert logger.list_log_days("ann") == ["2026-12-01", "2026-12-02"]
    assert logger.read_log_day("2026-12-02") is None              # bound persona has none
    stamps = logger.log_file_stamps(date.today() - timedelta(days=5), "ann")
    assert [s.split(":")[0] for s in stamps] == [
        "logs/2026-12-01.json", "logs/2026-12-02.json", "logs/quality_events.json"]
    old = time.time() - 40 * 86400
    os.utime(logs / "2026-12-01.json", (old, old))
    assert len(logger.log_file_stamps(date.today() - timedelta(days=5), "ann")) == 2
    assert logger.log_file_stamps(date.today(), "nobody") == []


# --- journal ------------------------------------------------------------------------------

def test_journal_day_and_stamps(tree):
    assert diarist.read_journal_day("2026-12-01", "ann") is None
    put(tree.data("ann") / "journal" / "2026-12-01.json", '{"entries": [{"text": "x"}]}')
    assert diarist.read_journal_day("2026-12-01", "ann") == {"entries": [{"text": "x"}]}
    put(tree.data("ann") / "journal" / "2026-12-02.json", "nope")
    assert diarist.read_journal_day("2026-12-02", "ann") is None
    with pytest.raises(ValueError):
        diarist.read_journal_day("2026-12-02", "ann", strict=True)
    got = diarist.journal_file_stamps(date.today() - timedelta(days=5), "ann")
    assert [s.split(":")[0] for s in got] == ["journal/2026-12-01.json", "journal/2026-12-02.json"]
    assert diarist.journal_file_stamps(date.today(), "nobody") == []


# --- conversations ------------------------------------------------------------------------

def test_conversation_day(tree):
    assert conversations.read_conversation_day("2026-12-01", "ann") is None
    put(tree.data("ann") / "conversations" / "2026-12-01.jsonl", '{"a":1}\n\n{"b":2}\n')
    assert conversations.read_conversation_day("2026-12-01", "ann") == ['{"a":1}', "", '{"b":2}']
    assert conversations.read_conversation_day(date(2026, 12, 1), "ann") is not None
    assert conversations.read_conversation_day("2026-12-01") is None


# --- aspirational baseline ----------------------------------------------------------------

def test_aspirational(tree):
    assert baselines.read_aspirational("ann") == {}
    path = put(tree.data("ann") / "aspirational_baseline.json", '{"good_week": "calm"}')
    assert baselines.read_aspirational("ann") == {"good_week": "calm"}
    path.write_text("[1]")
    assert baselines.read_aspirational("ann") == {}
    path.write_text("{bad")
    assert baselines.read_aspirational("ann") == {}
    with pytest.raises(ValueError):
        baselines.read_aspirational("ann", strict=True)
    assert baselines.read_aspirational() == {}


# --- agent config -------------------------------------------------------------------------

def test_agent_config_file(tree):
    assert agent_config.read_agent_config_file("finance", "ann") is None
    path = put(tree.data("ann") / "config" / "finance.json", '{"budget": 5}')
    assert agent_config.read_agent_config_file("finance", "ann") == {"budget": 5}
    path.write_text("{bad")
    assert agent_config.read_agent_config_file("finance", "ann") is None
    with pytest.raises(ValueError):
        agent_config.read_agent_config_file("finance", "ann", strict=True)
    assert agent_config.read_agent_config_file("finance") is None


# --- crm ----------------------------------------------------------------------------------

def test_contacts_strict(tree):
    assert crm.read_contacts_strict("ann") == []
    path = put(tree.data("ann") / "crm" / "contacts.json", '[{"id": "c1"}, "stray"]')
    assert crm.read_contacts_strict("ann") == [{"id": "c1"}]
    path.write_text('{"id": "c1"}')
    with pytest.raises(ValueError):
        crm.read_contacts_strict("ann")
    path.write_text("{bad")
    with pytest.raises(ValueError):
        crm.read_contacts_strict("ann")


def test_merged_archive(tree):
    folder = tree.data("ann") / "archive" / "crm"
    assert crm.read_merged_archive("ann") == []
    put(folder / "c2_x.json", '{"id": "c2", "merged_into": "c1"}')
    put(folder / "c1_x.json", '{"id": "c1", "merged_into": "c0"}')
    put(folder / "c3_x.json", '{"id": "c3"}')
    put(folder / "c4_x.json", "{bad")
    put(folder / "premerge_1_x.json", '{"id": "c9", "merged_into": "c1"}')
    put(folder / "c5_x.json", "[1]")
    assert [r["id"] for r in crm.read_merged_archive("ann")] == ["c1", "c2"]


# --- day plan -----------------------------------------------------------------------------

def test_day_plan_readers(tree):
    day = date(2026, 12, 1)
    folder = tree.data("ann") / "day_plan"
    assert day_plan.read_plan(day, "ann") is None and day_plan.read_state("ann") == {}
    assert day_plan.read_log_lines("ann") == []
    put(folder / "plan_2026-12-01.json", '{"blocks": []}')
    put(folder / "state.json", '{"handled": {}}')
    put(folder / "log.jsonl", '{"event": "a"}\n{"event": "b"}\n')
    assert day_plan.read_plan(day, "ann") == {"blocks": []}
    assert day_plan.read_state("ann") == {"handled": {}}
    assert day_plan.read_log_lines("ann") == ['{"event": "a"}', '{"event": "b"}']
    (folder / "plan_2026-12-01.json").write_text("[1]")
    assert day_plan.read_plan(day, "ann") is None
    (folder / "plan_2026-12-01.json").write_text("{bad")
    assert day_plan.read_plan(day, "ann") is None
    assert day_plan.read_plan(day) is None


# --- data objects: archive and registry ---------------------------------------------------

def test_archive_rows(tree):
    assert data_objects.list_archive_categories("ann") == []
    assert data_objects.read_archive_rows("books", "ann") == []
    data_objects.write_archive_rows("books", [{"title": "t"}], "ann")
    path = tree.data("ann") / "archive" / "books.json"
    assert oct(os.stat(path).st_mode & 0o777) == "0o600"
    assert json.loads(path.read_text()) == [{"title": "t"}]
    put(tree.data("ann") / "archive" / "_hidden.json", "[]")
    assert data_objects.list_archive_categories("ann") == ["_hidden", "books"]
    assert data_objects.read_archive_rows("books", "ann") == [{"title": "t"}]
    path.write_text("{bad")
    assert data_objects.read_archive_rows("books", "ann") == []
    with pytest.raises(ValueError):
        data_objects.read_archive_rows("books", "ann", strict=True)


def test_registry_exists(tree):
    assert data_objects.registry_exists("ann") is False
    put(tree.data("ann") / "data_objects.json", "[]")
    assert data_objects.registry_exists("ann") is True
    assert data_objects.registry_exists() is False


# 12-17 Fable review, findings 1 and 3: before routing, a store file holding JSON `null` was
# refused by these fail-closed readers, and a non-mapping schedules file read as unreadable.
# The routed accessors must keep that, or the privacy guard passes, finance totals a day without
# its log, the dose check reads "missed" for "unknown", and a second weekly review is offered.
def test_null_and_non_mapping_files_stay_unreadable_for_strict_readers(tree):
    put(tree.data("ann") / "crm" / "contacts.json", "null")
    with pytest.raises(ValueError):
        crm.read_contacts_strict("ann")
    put(tree.data("ann") / "logs" / "2026-12-03.json", "null")
    assert logger.read_log_day("2026-12-03", "ann") is None          # non-strict: as before
    with pytest.raises(ValueError):
        logger.read_log_day("2026-12-03", "ann", strict=True)
    put(tree.data() / "schedules.yaml", "- just\n- a list\n")
    assert schedule.read_schedules() == {}                            # non-strict: as before
    with pytest.raises(ValueError):
        schedule.read_schedules(strict=True)
    put(tree.data() / "schedules.yaml", "")
    assert schedule.read_schedules(strict=True) == {}                 # empty is not malformed


def test_medication_profile_null_still_reads_as_no_medications(tree):
    """The dose check's own `null` result is unchanged (review: checked correct) — guard it."""
    put(tree.data() / "config" / "physical_health.json", "null")
    assert agent_config.read_agent_config_file("physical_health", strict=True) is None
