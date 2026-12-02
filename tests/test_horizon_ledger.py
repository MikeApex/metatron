"""
tests/test_horizon_ledger.py — a horizon finding reaches the user once, and only once
([DB-0822-09]).

On 2026-09-02 `logistics` judged a Death Cab for Cutie ticket confirmation worth Mike's
attention, attached the coordination legs, and emitted it as HORIZON_ITEMS in a 536-token
package. The Synthesizer received 21,630 input tokens including that package and replied
with 177 words about something else. The item never reached him.

The fix delivers such findings structurally — which is only safe because of the ledger this
file tests. The three runs where specialist output survives in the traces:

    08-29 10:31   dental · Jimmy Carr · George School socials
    08-30 20:46   dental · Jimmy Carr
    09-02 11:37   Jimmy Carr · Death Cab · George School London

Jimmy Carr in all three. **Guaranteed delivery without the ledger would have told Mike about
the same comedy show every day until 13 September** — the [DB-0822-06] carried-state failure
through a new channel, and strictly worse than the silent drop it replaces. So the binding
assertion here is the dedupe across the *real* prose variants, which share no title string.

Standalone runner (no pytest dependency), matching the convention of the other
scripts in tests/.

Usage:
    python3 tests/test_horizon_ledger.py

Exits 0 if every check passes, 1 otherwise.
"""

import json
import shutil
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import tools.horizon as H  # noqa: E402
import tools.day_plan_config as C  # noqa: E402

# These checks are the horizon block's own delivery (uncapped). With `horizon_cap` on, new findings
# move into the day plan's Important line instead — tested in tests/test_goal_network_phase1.py.
C._OVERRIDE = {"flags": {"horizon_cap": False, "prep_tasks": False}}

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


# --- isolate the ledger from any real persona -------------------------------

_TMP = Path(tempfile.mkdtemp(prefix="horizon-test-"))
_LEDGER = _TMP / "ledger.json"
H._store_path = lambda persona=None: _LEDGER          # noqa: E305
H.resolve_persona = lambda persona=None: "test"       # noqa: E305


def reset():
    if _LEDGER.exists():
        _LEDGER.unlink()


def ledger() -> dict:
    return json.loads(_LEDGER.read_text()) if _LEDGER.exists() else {}


FUTURE = (date.today() + timedelta(days=20)).isoformat()
LATER = (date.today() + timedelta(days=40)).isoformat()

# Near enough that `_due_now` serves it — see NEAR_BY below.
NEAR_BY = (date.today() + timedelta(days=1)).isoformat()

# Both fixtures carry a near `precursor_by`, and that is deliberate. Since 2026-09-05 a
# finding more than `_NEAR_DAYS` out is HELD unless it is a deadline or has a precursor
# falling now (`_due_now`), so a bare far-dated event no longer reaches `context_block()` at
# all. These fixtures exist to exercise the LEDGER — dedupe, offers, discharge — which needs
# an item that actually serves. The gate itself is tested separately below, on bare items.
# `precursor_by` is not part of `item_key`, so identity and dedupe are unaffected by it.
DEATH_CAB = {"title": "Death Cab for Cutie at Troxy", "date": FUTURE,
             "venue": "Troxy, London", "kind": "event",
             "detail": "Mobile tickets confirmed via Ticketmaster",
             "precursor": "book return travel", "precursor_by": NEAR_BY}

# The same Jimmy Carr show as written by two different runs. No title string in common.
CARR_0829 = {"title": "Jimmy Carr Performance", "date": LATER,
             "venue": "The London Palladium", "kind": "event",
             "detail": "September 13th at 9:30 PM",
             "precursor": "book return travel", "precursor_by": NEAR_BY}
CARR_0902 = {"title": "Jimmy Carr: Laughs Funny", "date": LATER,
             "venue": "the london palladium, London", "kind": "event",
             "detail": "Tickets booked, reference 26224N-69S3AH8RKL",
             "precursor": "book return travel", "precursor_by": NEAR_BY}


# ---------------------------------------------------------------------------

@check("the real Jimmy Carr prose variants resolve to one finding")
def _():
    assert H.item_key(CARR_0829) == H.item_key(CARR_0902), (
        f"{H.item_key(CARR_0829)!r} != {H.item_key(CARR_0902)!r} — the same show would be "
        f"raised twice")


@check("filing the same show from three runs leaves one ledger entry")
def _():
    reset()
    assert H.record([CARR_0829])["new"] == 1
    assert H.record([CARR_0829])["new"] == 0
    assert H.record([CARR_0902])["new"] == 0
    assert len(ledger()) == 1, ledger()


@check("a re-file refreshes the wording but never the offer count")
def _():
    reset()
    H.record([CARR_0829])
    H.context_block()                      # charges one offer
    before = list(ledger().values())[0]
    assert before["offers"] == 1, before
    H.record([CARR_0902])                  # richer wording arrives on a later run
    after = list(ledger().values())[0]
    assert after["offers"] == 1, "re-filing reset the offer count"
    assert "26224N" in after["item"]["detail"], "the later, fuller wording was not kept"


@check("different events stay distinct")
def _():
    reset()
    H.record([DEATH_CAB, CARR_0829])
    assert len(ledger()) == 2, ledger()


@check("an undelivered finding appears in the block, with its detail")
def _():
    reset()
    H.record([DEATH_CAB])
    block = H.context_block()
    assert "Death Cab" in block, block
    assert "Troxy" in block, block
    assert "Ticketmaster" in block, block


@check("the block tells the model to place it, not to decide whether")
def _():
    reset()
    H.record([DEATH_CAB])
    block = H.context_block()
    assert "do not judge whether to mention them" in block, block
    assert "NOT yet been told" in block, block


def _age_offer_stamp():
    """Push every last-offer stamp outside the window, so the next block counts a new
    session. Cheaper and more deterministic than sleeping through _OFFER_WINDOW_SECONDS."""
    data = ledger()
    for row in data.values():
        row["last_offered_at"] = (datetime.now() - timedelta(hours=1)).isoformat(
            timespec="seconds")
    _LEDGER.write_text(json.dumps(data))


@check("nothing waiting costs nothing — no block, no tokens")
def _():
    reset()
    assert H.context_block() == "", "an empty ledger produced a block"


@check("a finding is written off after _MAX_OFFERS sessions, not carried forever")
def _():
    reset()
    H.record([DEATH_CAB])
    for _ in range(H._MAX_OFFERS):
        assert "Death Cab" in H.context_block()
        _age_offer_stamp()
    assert H.context_block() == "", (
        f"still offered after {H._MAX_OFFERS} sessions — this is the groundhog-day failure")


@check("the two head-layer reads of one session count as ONE offer")
def _():
    reset()
    H.record([DEATH_CAB])
    H.context_block()          # coordinator
    H.context_block()          # synthesizer, same exchange
    assert list(ledger().values())[0]["offers"] == 1, ledger()


@check("a second session counts a second offer, and then it stops being shown")
def _():
    reset()
    H.record([DEATH_CAB])
    H.context_block()
    _age_offer_stamp()
    assert "Death Cab" in H.context_block(), "dropped after only one offer"
    assert list(ledger().values())[0]["offers"] == 2
    _age_offer_stamp()
    assert H.context_block() == "", "a finding is being pressed a third time"


@check("the user engaging with a finding discharges it immediately")
def _():
    reset()
    H.record([DEATH_CAB])
    assert H.mark_engaged("tell me more about the Death Cab gig at Troxy") == 1
    assert list(ledger().values())[0]["delivered_at"]
    assert H.context_block() == "", "a discharged finding is still being offered"


@check("an unrelated user turn discharges nothing")
def _():
    reset()
    H.record([DEATH_CAB])
    assert H.mark_engaged("what's on my calendar tomorrow") == 0
    assert "Death Cab" in H.context_block()


@check("system text can never discharge a finding — no user words, no discharge")
def _():
    reset()
    H.record([DEATH_CAB])
    assert H.mark_engaged(None) == 0
    assert H.mark_engaged("") == 0
    assert "Death Cab" in H.context_block()


@check("a finding whose date has passed is dropped, never delivered late")
def _():
    reset()
    past = {"title": "Old gig", "date": (date.today() - timedelta(days=3)).isoformat(),
            "venue": "Somewhere", "kind": "event", "detail": "over"}
    H.record([past])
    assert H.context_block() == "", "a past event was offered to the user"


@check("a malformed item is rejected, not repaired into an invented date")
def _():
    reset()
    tally = H.record([
        {"title": "No date given", "date": "next Tuesday", "venue": "X"},   # unparseable
        {"date": FUTURE, "venue": "X"},                                     # no title
        "not a dict",
        {"title": "", "date": FUTURE},                                      # empty title
    ])
    assert tally["invalid"] == 4, tally
    assert ledger() == {}, ledger()


@check("an undated finding is still keyed and still delivered")
def _():
    reset()
    H.record([{"title": "Renew passport", "date": "", "venue": "",
               "kind": "deadline", "detail": "photos needed"}])
    assert "Renew passport" in H.context_block()


@check("soonest first — this week outranks October")
def _():
    reset()
    H.record([CARR_0829, DEATH_CAB])       # LATER, then FUTURE
    block = H.context_block()
    assert block.index("Death Cab") < block.index("Jimmy Carr"), block


@check("an unreadable ledger degrades to silence, never an exception")
def _():
    reset()
    _LEDGER.write_text("{ this is not json")
    assert H.context_block() == ""
    assert H.record([DEATH_CAB])["new"] == 1


# --- the tool, which is how findings actually arrive ------------------------

@check("the tool files a finding and says it is new")
def _():
    reset()
    out = H.record_horizon_item(title="Death Cab for Cutie at Troxy", date=FUTURE,
                                venue="Troxy, London", kind="event",
                                detail="Mobile tickets confirmed",
                                precursor="book return travel", precursor_by=NEAR_BY)
    assert "Filed" in out, out
    assert "not been told" in out, out
    assert "Death Cab" in H.context_block()


@check("filing the same finding twice says so, and does not duplicate it")
def _():
    reset()
    H.record_horizon_item(title="Jimmy Carr Performance", date=LATER,
                          venue="The London Palladium")
    out = H.record_horizon_item(title="Jimmy Carr: Laughs Funny", date=LATER,
                                venue="the london palladium, London")
    assert "Already on file" in out, out
    assert len(ledger()) == 1, ledger()


@check("a bad date is refused with a correction, never guessed at")
def _():
    reset()
    out = H.record_horizon_item(title="Something", date="next Tuesday")
    assert "Not filed" in out, out
    assert "YYYY-MM-DD" in out, out
    assert ledger() == {}, "an unparseable date reached the ledger"


@check("a past date is refused, and is not reported as an error")
def _():
    reset()
    gone = (date.today() - timedelta(days=2)).isoformat()
    out = H.record_horizon_item(title="Last week's gig", date=gone, venue="Troxy")
    assert "already passed" in out, out
    assert "not an error" in out, out


@check("title is the only required argument — an undated finding still files")
def _():
    reset()
    assert "Filed" in H.record_horizon_item(title="Renew passport")
    assert "Renew passport" in H.context_block()


@check("the schema tells the specialist NOT to pre-filter on what was already raised")
def _():
    # The whole hazard: an agent that skips a familiar-feeling item removes the only
    # chance the ledger has to decide. logistics.md says this too; the schema must, since
    # it is what the model sees at the moment of the call.
    desc = H.RECORD_HORIZON_ITEM_SCHEMA["description"]
    assert "never skip an item" in desc, desc
    assert "exactly once" in desc, desc


@check("the tool is registered, granted to logistics, and named in its agent file")
def _():
    orch = (ROOT / "core" / "orchestrator.py").read_text(encoding="utf-8")
    assert '"record_horizon_item": record_horizon_item,' in orch, "not in the handlers dict"
    assert "RECORD_HORIZON_ITEM_SCHEMA," in orch, "schema not registered"
    for routing in ("routing.yaml", "routing_cloud.yaml"):
        text = (ROOT / "config" / "modules" / routing).read_text(encoding="utf-8")
        logistics = [ln for ln in text.splitlines()
                     if "allowed_tools:" in ln and "get_regional_transit_info" in ln]
        assert logistics, f"{routing}: could not find the logistics grant line"
        assert "record_horizon_item" in logistics[0], f"{routing}: not granted to logistics"
    agent = (ROOT / "config" / "agents" / "logistics.md").read_text(encoding="utf-8")
    assert "record_horizon_item" in agent, (
        "granted but not named in logistics.md — a tool the agent is never told to call")


# --- pipeline wiring --------------------------------------------------------

@check("the real 09-02 output is parsed and stripped from what Synth reads")
def _():
    reset()
    import core.orchestrator as O
    out = {"logistics": (
        "ACTIONS TAKEN:\n  - Checked the inbox.\n\n"
        'HORIZON_ITEMS: [{"title": "Death Cab for Cutie", "date": "' + FUTURE + '", '
        '"venue": "Troxy, London", "kind": "event", "detail": "Mobile tickets confirmed"}]'
        "\n\nFLAGS:\n  - none")}
    cleaned = O._file_horizon_items(out, persona="test")
    assert "HORIZON_ITEMS" not in cleaned["logistics"], (
        "left in the specialist prose — the Synthesizer would see every finding twice, "
        "including the ones the ledger suppressed:\n" + cleaned["logistics"])
    assert "Checked the inbox" in cleaned["logistics"], "the rest of the output was lost"
    # The ledger, not the block: this real 09-02 item is a bare far-dated event, so `_due_now`
    # correctly holds it back from delivery. What this test is about is that it was PARSED and
    # FILED — holding is the gate's job and is asserted on its own below.
    assert any("Death Cab" in r["item"]["title"] for r in ledger().values()), ledger()


@check("a fenced HORIZON_ITEMS block parses too")
def _():
    reset()
    import core.orchestrator as O
    out = {"logistics": 'HORIZON_ITEMS: ```json\n[{"title": "Gig", "date": "' + FUTURE +
           '", "venue": "Troxy"}]\n```'}
    O._file_horizon_items(out, persona="test")
    assert any("Gig" in r["item"]["title"] for r in ledger().values()), ledger()


def _capture_events():
    """Stub the quality-event writer; returns the list each event lands in."""
    import tools.logger as LOG
    events: list = []
    real = LOG.write_quality_event
    LOG.write_quality_event = lambda **k: events.append(k) or "ok"
    return events, lambda: setattr(LOG, "write_quality_event", real)


_REC_OBJ = {"summary": "A gig is coming up.", "follow_up": "Tickets on sale Friday.",
            "flags": ["CONSULT_NEEDED: logistics"]}


@check("Stage 5 #11: a Recreation-shaped output (JSON object, then a HORIZON_ITEMS: line) is "
       "filed and stripped, and the JSON object is intact")
def _():
    reset()
    import core.orchestrator as O
    line = json.dumps([{"title": "Folk night at the Union Chapel", "date": FUTURE,
                        "venue": "Union Chapel", "kind": "event", "detail": "Tickets on sale",
                        "precursor": "tickets bought", "precursor_by": NEAR_BY}])
    out = {"recreation_hobbies": json.dumps(_REC_OBJ, indent=2) + "\nHORIZON_ITEMS: " + line}
    cleaned = O._file_horizon_items(out, persona="test")
    assert json.loads(cleaned["recreation_hobbies"]) == _REC_OBJ, cleaned
    assert any("Folk night" in r["item"]["title"] for r in ledger().values()), ledger()


@check("Stage 5 #11: the key form inside the object is filed and stripped, and the object still "
       "parses — key last, key first, key alone")
def _():
    import core.orchestrator as O
    items = [{"title": "Pottery open studio", "date": FUTURE, "venue": "", "kind": "event",
              "detail": "", "precursor": "", "precursor_by": ""}]
    shapes = [dict(_REC_OBJ, HORIZON_ITEMS=items), {"HORIZON_ITEMS": items, **_REC_OBJ},
              {"HORIZON_ITEMS": items}]
    for obj in shapes:
        for text in (json.dumps(obj), json.dumps(obj, indent=2)):
            reset()
            cleaned = O._file_horizon_items({"recreation_hobbies": text}, persona="test")
            parsed = json.loads(cleaned["recreation_hobbies"])
            assert "HORIZON_ITEMS" not in parsed, parsed
            assert parsed == {k: v for k, v in obj.items() if k != "HORIZON_ITEMS"}, parsed
            assert any("Pottery" in r["item"]["title"] for r in ledger().values()), ledger()


@check("Stage 5 review item 13: the key form is decoded exactly — a detail holding '[mobile]' "
       "is filed whole and the decoded span alone is stripped")
def _():
    import core.orchestrator as O
    reset()
    items = [{"title": "Choir concert", "date": FUTURE, "venue": "St Mark's", "kind": "event",
              "detail": "Tickets are in the app [mobile], row F", "precursor": "",
              "precursor_by": ""}]
    obj = dict(_REC_OBJ, HORIZON_ITEMS=items, after="kept [brackets] too")
    cleaned = O._file_horizon_items({"recreation_hobbies": json.dumps(obj)}, persona="test")
    parsed = json.loads(cleaned["recreation_hobbies"])
    assert parsed == dict(_REC_OBJ, after="kept [brackets] too"), parsed
    rec = [r["item"] for r in ledger().values() if "Choir" in r["item"]["title"]]
    assert rec and rec[0]["detail"] == "Tickets are in the app [mobile], row F", ledger()


@check("Stage 5 #11: a malformed array in either form writes one HORIZON_BLOCK_UNPARSED (agent, "
       "first 300 chars) and never raises")
def _():
    import core.orchestrator as O
    events, restore = _capture_events()
    try:
        reset()
        O._file_horizon_items({"recreation_hobbies": '{"a": 1}\nHORIZON_ITEMS: [{"title": Gig}]'},
                              persona="test")
        O._file_horizon_items({"recreation_hobbies": '{"a": 1, "HORIZON_ITEMS": [{title: "x"}]}'},
                              persona="test")
    finally:
        restore()
    assert [e["event_type"] for e in events] == ["HORIZON_BLOCK_UNPARSED"] * 2, events
    assert all(e["source_agent"] == "recreation_hobbies" for e in events), events
    assert '{"title": Gig}' in events[0]["detail"] and len(events[0]["detail"]) < 450, events
    assert ledger() == {} or not ledger(), ledger()


@check("prose HORIZON_ITEMS are not filed, never crash the turn — and write one "
       "HORIZON_BLOCK_UNPARSED (12-01: they vanished without a trace)")
def _():
    reset()
    import core.orchestrator as O
    events, restore = _capture_events()
    try:
        out = {"logistics": "HORIZON_ITEMS:\n  - Death Cab for Cutie at Troxy, Sept 26"}
        cleaned = O._file_horizon_items(out, persona="test")   # must not raise
        # Prose on the label's own line, and an unclosed fence, are the same loss.
        O._file_horizon_items({"logistics": "HORIZON_ITEMS: a gig on the 26th, worth a look"},
                              persona="test")
        O._file_horizon_items({"logistics": 'HORIZON_ITEMS: ```json\n[{"title": "Gig"}]'},
                              persona="test")
    finally:
        restore()
    assert isinstance(cleaned["logistics"], str)
    assert H.context_block() == "", "unparseable prose was filed as a finding"
    assert [e["event_type"] for e in events] == ["HORIZON_BLOCK_UNPARSED"] * 3, events
    assert all(e["source_agent"] == "logistics" for e in events), events
    # The raw text is the label's own line only — never the lines after it (12-01 review).
    assert "no JSON array" in events[0]["detail"], events
    assert "Death Cab" not in events[0]["detail"], events
    assert "a gig on the 26th, worth a look" in events[1]["detail"], events
    assert all(len(e["detail"]) < 450 for e in events), events


@check("'nothing found' HORIZON_ITEMS lines record nothing, in any wording or markup, and a "
       "prose mention of the label is not a label (12-01 review)")
def _():
    reset()
    import core.orchestrator as O
    events, restore = _capture_events()
    try:
        for text in ("HORIZON_ITEMS: none found this week", "HORIZON_ITEMS: No new items.",
                     "HORIZON_ITEMS: (none)", "HORIZON_ITEMS: N/A — nothing found",
                     "**HORIZON_ITEMS:** none", "- HORIZON_ITEMS: nil",
                     "  * **HORIZON_ITEMS:** [none]", "HORIZON_ITEMS: Nothing new.",
                     "HORIZON_ITEMS:\n- none",
                     "Summary: quiet week; no HORIZON_ITEMS: line needed.",
                     "I checked — no HORIZON_ITEMS: a concert was already flagged."):
            O._file_horizon_items({"logistics": text}, persona="test")
    finally:
        restore()
    assert events == [], [e["detail"] for e in events]


@check("a real finding that merely starts with none/no/nothing is recorded, not dropped as a "
       "placeholder (12-01 verification N1)")
def _():
    reset()
    import core.orchestrator as O
    events, restore = _capture_events()
    findings = ("HORIZON_ITEMS: No-claims bonus renewal due 2026-12-20",
                "HORIZON_ITEMS: No. 12 bus pass expires 2026-12-31",
                "HORIZON_ITEMS: nothing urgent, though the passport expires 2027-02-01",
                "HORIZON_ITEMS: none, but see below\nThe school trip deposit is due Friday.",
                "HORIZON_ITEMS: Nothing new except the boiler service in March",
                "HORIZON_ITEMS: no new items apart from the dentist recall",
                "HORIZON_ITEMS: None this week. However the car tax renewal letter came",
                "HORIZON_ITEMS: No events in the calendar; the gym membership auto-renews soon "
                "and costs more")
    try:
        for text in findings:
            O._file_horizon_items({"logistics": text}, persona="test")
    finally:
        restore()
    assert [e["event_type"] for e in events] == ["HORIZON_BLOCK_UNPARSED"] * len(findings), (
        [e["detail"] for e in events])
    assert "No-claims bonus" in events[0]["detail"], events[0]
    assert "passport" in events[2]["detail"] and "but see below" in events[3]["detail"], events
    # the label's own line only — the prose after it stays out of the record
    assert "school trip" not in events[3]["detail"], events[3]


@check("a placeholder's tail is a closed list (12-02 review A7): 'no, car MOT due in March', "
       "'None. Boiler service overdue', 'nothing new - tax return due end of January' are "
       "recorded; the pre-fix tail rule dropped all three")
def _():
    reset()
    import core.orchestrator as O
    findings = ("HORIZON_ITEMS: no, car MOT due in March",
                "HORIZON_ITEMS: None. Boiler service overdue",
                "HORIZON_ITEMS: nothing new - tax return due end of January")
    events, restore = _capture_events()
    try:
        for text in findings:
            O._file_horizon_items({"logistics": text}, persona="test")
        # and the closed list still records nothing, in combination
        for text in ("HORIZON_ITEMS: nothing new to report right now",
                     "HORIZON_ITEMS: None found today.", "HORIZON_ITEMS: none pending, none upcoming",
                     "HORIZON_ITEMS: N/A - nothing needed at the moment"):
            O._file_horizon_items({"logistics": text}, persona="test")
    finally:
        restore()
    assert len(events) == len(findings), [e["detail"] for e in events]
    for e, word in zip(events, ("MOT", "Boiler", "tax return")):
        assert word in e["detail"], e["detail"]

    # the pre-fix rule: a short tail with no digit and no contrast word was a placeholder
    def old_placeholder(value):
        m = O._HORIZON_PLACEHOLDER_HEAD.match(value or "")
        if not m:
            return False
        if m.group("word") is None:
            return True
        import re as _re
        tail = m.group("tail") or ""
        return (len(tail.strip()) <= 60 and not _re.search(r"\d", tail) and not _re.search(
            r"\b(?:but|though|although|except|however|apart\s+from|other\s+than)\b", tail, _re.I))
    assert all(old_placeholder(t.split(": ", 1)[1]) for t in findings)
    assert not any(O._is_horizon_placeholder(t.split(": ", 1)[1]) for t in findings)


@check("a HORIZON_ITEMS label as a heading, numbered item, quote, backticked or with a space "
       "before the colon is still a label; its parsable forms are parsed once (12-01 "
       "verification N2)")
def _():
    reset()
    import core.orchestrator as O
    events, restore = _capture_events()
    try:
        for text in ("## HORIZON_ITEMS: a gig on the 26th", "3. HORIZON_ITEMS: a gig on the 26th",
                     "> HORIZON_ITEMS: a gig on the 26th", "`HORIZON_ITEMS:` a gig on the 26th",
                     "HORIZON_ITEMS : a gig on the 26th", "**HORIZON_ITEMS**: a gig on the 26th",
                     "> - **HORIZON_ITEMS:** a gig on the 26th"):
            O._file_horizon_items({"logistics": text}, persona="test")
        n_prose = len(events)
        # the same markup around a placeholder records nothing
        for text in ("## HORIZON_ITEMS: none", "3. HORIZON_ITEMS: none found",
                     "> HORIZON_ITEMS: n/a", "`HORIZON_ITEMS:` none", "HORIZON_ITEMS : nil",
                     "## HORIZON_ITEMS: [n/a]", "**HORIZON_ITEMS**: [none]"):
            O._file_horizon_items({"logistics": text}, persona="test")
        n_after_placeholders = len(events)
    finally:
        restore()
    assert n_prose == 7 and n_after_placeholders == 7, [e["detail"] for e in events]
    assert all("no JSON array" in e["detail"] and "a gig on the 26th" in e["detail"]
               for e in events), events

    # Parsable forms under that markup are FILED, and not reported a second time as a label
    # with no array.
    arr = json.dumps([DEATH_CAB])
    for text in (f"## HORIZON_ITEMS: {arr}", f"3. HORIZON_ITEMS: {arr}",
                 f"> HORIZON_ITEMS: {arr}", f"`HORIZON_ITEMS:` {arr}",
                 f"HORIZON_ITEMS : {arr}", f"**HORIZON_ITEMS:** {arr}",
                 f"**HORIZON_ITEMS**: {arr}",
                 f"## HORIZON_ITEMS:\n```json\n{arr}\n```",
                 f"`HORIZON_ITEMS:`\n```json\n{arr}\n```",
                 json.dumps({"summary": "ok", "HORIZON_ITEMS": [DEATH_CAB]})):
        reset()
        events, restore = _capture_events()
        try:
            cleaned = O._file_horizon_items({"logistics": "Done.\n" + text}, persona="test")
        finally:
            restore()
        assert events == [], (text, [e["detail"] for e in events])
        assert len(ledger()) == 1, (text, ledger())
        assert "Death Cab" not in cleaned["logistics"], (text, cleaned)
    # A malformed array under heading markup is recorded once, as a decode failure.
    reset()
    events, restore = _capture_events()
    try:
        O._file_horizon_items({"logistics": '## HORIZON_ITEMS: [{"title": Gig}]'},
                              persona="test")
    finally:
        restore()
    assert len(events) == 1 and "not valid JSON" in events[0]["detail"], events


@check("an unparsed HORIZON_ITEMS label records its OWN line only — never the specialist text "
       "after it, clinical included — and bulleted/bold labels are still caught (12-01 review)")
def _():
    reset()
    import core.orchestrator as O
    events, restore = _capture_events()
    clinical = "CLINICAL_CONCERN: DEPRESSION — low mood 9 of the last 14 days"
    try:
        O._file_horizon_items({"mental_wellbeing": "Mood check done.\nHORIZON_ITEMS: a retreat "
                               "in March, worth booking\n" + clinical}, persona="test")
        O._file_horizon_items({"logistics": "**HORIZON_ITEMS:** the school fair on the 9th\n"
                               "Private note: " + clinical}, persona="test")
        O._file_horizon_items({"logistics": "- HORIZON_ITEMS: marathon sign-up closes soon"},
                              persona="test")
        O._file_horizon_items({"logistics": "HORIZON_ITEMS: " + "x" * 600}, persona="test")
    finally:
        restore()
    assert [e["event_type"] for e in events] == ["HORIZON_BLOCK_UNPARSED"] * 4, events
    assert "a retreat in March" in events[0]["detail"], events
    assert "school fair" in events[1]["detail"] and "marathon" in events[2]["detail"], events
    assert all("CLINICAL" not in e["detail"] and "low mood" not in e["detail"]
               and "Private note" not in e["detail"] for e in events), events
    assert len(events[3]["detail"].split("(first 300 chars): ", 1)[1]) <= 300, events[3]


@check("a placeholder HORIZON_ITEMS label (none / n/a / empty, or the next field) records "
       "nothing; a well-formed block records nothing")
def _():
    reset()
    import core.orchestrator as O
    events, restore = _capture_events()
    try:
        for text in ("HORIZON_ITEMS: none", "HORIZON_ITEMS: N/A.", "HORIZON_ITEMS:\n",
                     "HORIZON_ITEMS:\nWISDOM_PROPOSAL: []", "HORIZON_ITEMS: []",
                     "HORIZON_ITEMS: " + json.dumps([DEATH_CAB])):
            O._file_horizon_items({"logistics": text}, persona="test")
    finally:
        restore()
    assert events == [], events


@check("schema-invalid HORIZON_ITEMS write one HORIZON_BLOCK_UNPARSED naming the count; the "
       "valid ones are still filed (12-01: only a trace tally counted them)")
def _():
    reset()
    import core.orchestrator as O
    bad_date = dict(DEATH_CAB, title="Choir night", date="next Friday")
    no_title = dict(DEATH_CAB, title="")
    events, restore = _capture_events()
    try:
        O._file_horizon_items(
            {"logistics": "HORIZON_ITEMS: " + json.dumps([DEATH_CAB, bad_date, no_title])},
            persona="test")
    finally:
        restore()
    assert len(ledger()) == 1, ledger()
    assert [e["event_type"] for e in events] == ["HORIZON_BLOCK_UNPARSED"], events
    d = events[0]["detail"]
    assert "2 of 3 item(s) failing the schema" in d and "next Friday" in d, d
    assert "Death Cab" not in d, "a valid item is not part of the rejected list"


@check("a ledger write that raises writes one HORIZON_BLOCK_UNPARSED and never raises")
def _():
    reset()
    import core.orchestrator as O
    real = H.record

    def boom(items, persona=None):
        raise OSError("disk full")
    H.record = boom
    events, restore = _capture_events()
    try:
        cleaned = O._file_horizon_items(
            {"logistics": "Done.\nHORIZON_ITEMS: " + json.dumps([DEATH_CAB])}, persona="test")
    finally:
        restore()
        H.record = real
    assert cleaned["logistics"] == "Done.", cleaned
    assert [e["event_type"] for e in events] == ["HORIZON_BLOCK_UNPARSED"], events
    assert "could not be filed (OSError)" in events[0]["detail"], events


@check("a decode failure is recorded once — not again as a label with no array")
def _():
    reset()
    import core.orchestrator as O
    events, restore = _capture_events()
    try:
        O._file_horizon_items({"logistics": 'HORIZON_ITEMS: [{"title": Gig}]\nmore prose'},
                              persona="test")
    finally:
        restore()
    assert len(events) == 1 and "not valid JSON" in events[0]["detail"], events


@check("the block is built after the sign-off veto, at BOTH pipeline sites")
def _():
    # Building it before the veto charges an offer on a turn where the Synthesizer never
    # runs — the finding would burn a chance on a reply the user never got.
    # Sliced from the file rather than inspect.getsource, which truncates the streaming
    # generator at 30 of its ~200 lines and silently reports the wiring as absent.
    text = (ROOT / "core" / "orchestrator.py").read_text(encoding="utf-8")
    # The streaming path's body lives in `_run_pipeline_session_stream_inner`;
    # `run_pipeline_session_stream` is a thin wrapper around it.
    for name in ("run_pipeline_session", "_run_pipeline_session_stream_inner"):
        body = text.split(f"\ndef {name}(", 1)[1].split("\ndef ", 1)[0]
        # Prefix match: the call also carries `uncapped=` since M2 (goal-network phase 1).
        assert "_horizon_block(persona, session=kind" in body, (
            f"{name} never builds the block — or builds it without the session kind, which "
            f"is what switches on the evening review")
        assert body.index("_signoff_skip(") < body.index("_horizon_block(persona"), (
            f"{name} builds the horizon block before the sign-off veto — a finding would "
            f"be charged an offer on a turn where the Synthesizer never runs")
        assert "horizon_text" in body.split("synthesizer_input = ")[1][:600], (
            f"{name} builds the block but never passes it to the Synthesizer")


# ---------------------------------------------------------------------------
# The proximity gate (2026-09-05). Mike: "you're looking ahead too far in the future...
# only items with precursors, deadlines, or other reasons get highlighted deeply in
# advance." Before this, `context_block()` served everything undelivered at any distance
# and told the Synthesizer not to judge whether to mention it.
# ---------------------------------------------------------------------------

TOMORROW = (date.today() + timedelta(days=1)).isoformat()

def _bare(when: str, kind: str = "event", **extra) -> dict:
    """A finding with nothing to make it urgent — no precursor, plain kind."""
    return {"title": f"Thing on {when}", "date": when, "venue": f"Venue {when}",
            "kind": kind, "detail": "d", **extra}


@check("gate: today and tomorrow speak for themselves")
def _():
    reset()
    H.record([_bare(date.today().isoformat()), _bare(TOMORROW)])
    block = H.context_block()
    assert date.today().isoformat() in block, block
    assert TOMORROW in block, block


@check("gate: a distant event with nothing to do about it waits")
def _():
    reset()
    H.record([_bare(FUTURE)])
    assert H.context_block() == "", "a far-off event with no precursor was pushed anyway"


@check("gate: a deadline carries at any distance")
def _():
    reset()
    H.record([_bare(LATER, kind="deadline")])
    assert LATER in H.context_block(), "a deadline was held back"


@check("gate: a distant thing whose precursor falls now is raised now")
def _():
    reset()
    H.record([_bare(FUTURE, precursor="post the packet", precursor_by=TOMORROW)])
    assert FUTURE in H.context_block(), (
        "the mover's-claim shape — deadline weeks out, the action due tomorrow — was held")


@check("gate: a precursor still far off does not pull the item forward")
def _():
    reset()
    H.record([_bare(LATER, precursor="book travel", precursor_by=FUTURE)])
    assert H.context_block() == "", "a precursor 20 days out surfaced the item today"


@check("gate: an undated finding is never held — there is nothing to measure")
def _():
    reset()
    H.record([{"title": "Undated thing", "date": "", "venue": "", "kind": "event",
               "detail": "d"}])
    assert "Undated thing" in H.context_block()


@check("gate: a held finding keeps its offers — quieter, never lossier")
def _():
    reset()
    H.record([_bare(FUTURE)])
    for _ in range(H._MAX_OFFERS + 2):
        H.context_block()
        _age_offer_stamp()
    assert list(ledger().values())[0]["offers"] == 0, (
        "a finding was charged for an offer the user never saw — it would be written off "
        "before it ever came near enough to be said")


@check("gate: a bad precursor_by is refused at filing, not guessed at")
def _():
    reset()
    out = H.record_horizon_item(title="X", date=FUTURE, venue="V",
                                precursor="do a thing", precursor_by="next Tuesday")
    assert "Not filed" in out, out
    assert ledger() == {}, ledger()


# ---------------------------------------------------------------------------
# Prerequisites for the day (2026-10-30, replacing the 2026-09-05 evening review). Mike: "Only
# tonight, first thing tomorrow, the same major event threshold." A finding that needs something
# done first is re-read whether or not it was delivered; one that only happens is not.
# ---------------------------------------------------------------------------

def _prep(when: str, by: str = "", pre: str = "Pack the Red Book") -> dict:
    return _bare(when, kind="appointment", precursor=pre, precursor_by=by)


@check("prep: a prerequisite for tomorrow is re-read even after it has been delivered")
def _():
    reset()
    H.record([_prep(TOMORROW)])
    assert H.mark_engaged("tell me about the thing on " + TOMORROW) == 1
    assert H.context_block() == "", "precondition: it should be discharged for normal turns"
    items = H.prep_items(day=date.fromisoformat(TOMORROW))
    assert len(items) == 1 and "Pack the Red Book" in items[0], items


@check("prep: reading prerequisites charges nothing and delivers nothing")
def _():
    reset()
    H.record([_prep(TOMORROW)])
    before = json.dumps(ledger(), sort_keys=True)
    H.prep_items(day=date.fromisoformat(TOMORROW))
    H.prep_items(day=date.fromisoformat(TOMORROW))
    assert json.dumps(ledger(), sort_keys=True) == before, "prep_items wrote to the ledger"


@check("prep: a finding that only happens tomorrow is not re-read; 'none' is no precursor")
def _():
    reset()
    H.record([_bare(TOMORROW), _prep(TOMORROW, pre="none")])
    assert H.prep_items(day=date.fromisoformat(TOMORROW)) == []


@check("prep: a precursor due by the day counts at any event distance; a later one waits")
def _():
    reset()
    H.record([_prep(FUTURE, by=TOMORROW, pre="Post the form"),
              _prep(LATER, by=FUTURE, pre="Book the table")])
    items = H.prep_items(day=date.fromisoformat(TOMORROW))
    assert len(items) == 1 and "Post the form" in items[0] and FUTURE in items[0], items


@check("prep: the morning brief's day is today — tomorrow's prerequisite waits for the evening")
def _():
    reset()
    H.record([_prep(TOMORROW)])
    assert H.prep_items(day=date.today()) == []


@check("week: the coming seven days, delivered or not")
def _():
    reset()
    day3 = (date.today() + timedelta(days=3)).isoformat()
    H.record([_bare(day3)])
    assert H.mark_engaged("tell me about the thing on " + day3) == 1
    assert H.context_block() == "", "precondition: discharged for ordinary turns"
    assert day3 in H.week_block(), "the weekly review skipped an already-delivered item"


@check("week: a held finding inside the week is seen here — the gate's counterweight")
def _():
    reset()
    day5 = (date.today() + timedelta(days=5)).isoformat()
    H.record([_bare(day5)])
    assert H.context_block() == "", "precondition: the gate holds it on ordinary turns"
    assert day5 in H.week_block(), (
        "a Friday commitment is held by the gate AND absent from the weekly review — that "
        "combination loses it entirely, which is what makes quieting ordinary turns unsafe")


@check("week: stops at seven days")
def _():
    reset()
    H.record([_bare((date.today() + timedelta(days=6)).isoformat()),
              _bare((date.today() + timedelta(days=7)).isoformat())])
    block = H.week_block()
    assert (date.today() + timedelta(days=6)).isoformat() in block, block
    assert (date.today() + timedelta(days=7)).isoformat() not in block, "reached past the week"


@check("week: soonest first, and each line carries its date")
def _():
    reset()
    d2 = (date.today() + timedelta(days=2)).isoformat()
    d5 = (date.today() + timedelta(days=5)).isoformat()
    H.record([_bare(d5), _bare(d2)])
    block = H.week_block()
    assert block.index(d2) < block.index(d5), block


@check("week: reading it charges nothing and delivers nothing")
def _():
    reset()
    H.record([_bare((date.today() + timedelta(days=3)).isoformat())])
    before = json.dumps(ledger(), sort_keys=True)
    H.week_block()
    H.week_block()
    assert json.dumps(ledger(), sort_keys=True) == before, "the weekly review wrote to the ledger"


@check("week: an empty week costs nothing")
def _():
    reset()
    H.record([_bare(LATER)])
    assert H.week_block() == ""


@check("prep reaches the day plan at the evening close and morning brief only; no review block")
def _():
    text = (ROOT / "core" / "orchestrator.py").read_text(encoding="utf-8")
    body = text.split("\ndef _horizon_block(", 1)[1].split("\ndef ", 1)[0]
    assert "review_block" not in body, "the retired evening review is still wired"
    assert "carries_weekly_review(session, persona)" in body, (
        "the week block is not gated on the weekly-review setting")
    plan = text.split("\ndef _day_plan_block(", 1)[1].split("\ndef ", 1)[0]
    assert 'kind in ("evening_close", "morning_brief")' in plan and "prep_items" in plan, (
        "prerequisites are not gated to the two sessions — they would repeat on every turn")


@check("weekly: a dedicated weekly_review session carries the week")
def _():
    import core.orchestrator as O
    assert O.carries_weekly_review("weekly_review", persona="test")


@check("weekly: an ordinary turn and an unconfigured session carry nothing")
def _():
    import core.orchestrator as O
    assert not O.carries_weekly_review(None, persona="test")
    assert not O.carries_weekly_review("morning_brief", persona="test")


@check("weekly: it can ride an existing brief on its configured day, and only then")
def _():
    import core.orchestrator as O
    from datetime import datetime
    import tempfile, yaml as _yaml
    today = datetime.now().strftime("%A").lower()
    other = "monday" if today != "monday" else "tuesday"

    with tempfile.TemporaryDirectory() as tmp:
        cfg = Path(tmp) / "scheduler.yaml"
        real = O.persona_config_dir
        O.persona_config_dir = lambda persona=None: Path(tmp)  # noqa: E731
        try:
            cfg.write_text(_yaml.safe_dump(
                {"schedules": {"morning_brief": {"weekly_review_on": today}}}))
            assert O.carries_weekly_review("morning_brief"), (
                "a brief configured to carry the weekly review on today did not")

            cfg.write_text(_yaml.safe_dump(
                {"schedules": {"morning_brief": {"weekly_review_on": other}}}))
            assert not O.carries_weekly_review("morning_brief"), (
                "the weekly review fired on a day it was not configured for — it would "
                "run every morning instead of once a week")
        finally:
            O.persona_config_dir = real


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    shutil.rmtree(_TMP, ignore_errors=True)
    failed = 0
    for name, ok, detail in _results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}{'' if ok else '  — ' + detail}")
        failed += 0 if ok else 1
    print(f"\n{len(_results) - failed}/{len(_results)} passed")
    sys.exit(1 if failed else 0)
