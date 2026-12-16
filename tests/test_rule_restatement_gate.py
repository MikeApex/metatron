"""
tests/test_rule_restatement_gate.py — the persona write gate judges a short preference
against what a rule *states*, not against the whole paragraph under it (2026-12-16).

The defect, measured on the 2026-12-16 corpus (plan 1.2, `archive/plans/
mark3_test_suite_baseline_2026-12-14.md` § behaviour failure 2): `_existing_home()` scored a
short preference with `similarity()` against whole rule paragraphs. The overlap coefficient
divides by the smaller set, so a preference of three or four words that shared two common
words with any long paragraph cleared the 0.40 bar:

  | The user says                            | Before                                        | Now      |
  |------------------------------------------|-----------------------------------------------|----------|
  | "Call me by my first name."              | refused as "already in force", nothing written | written  |
  | "Keep replies under three sentences."    | refused as "already in force", nothing written | written  |
  | "Never tell me to enjoy something."      | refused, citing "Stopping and finishing"      | refused, citing the enjoy rule |
  | "Please never tell me to enjoy anything."| refused, citing a calendar-invitation rule    | refused, citing the enjoy rule |
  | "Stop telling me to enjoy things."       | written: a duplicate                          | refused, citing the enjoy rule |
  | "Don't tell me to enjoy things."         | refused, citing the enjoy rule                | same     |

Section 1 reproduces those rows against a fixture corpus holding the real paragraphs that
were cited (verbatim, 2026-12-16), so it does not move when an agent file is edited.
Section 2 runs the same rows against the live corpus, matching the cited rule by its lead
sentence rather than a line number. Section 3 checks that the daily audit, which still uses
`similarity()` over whole paragraphs, catches the 2026-08-03 duplicate set as before.

Run:  .venv/bin/python -m pytest -q tests/test_rule_restatement_gate.py
      python3 tests/test_rule_restatement_gate.py
"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

os.environ.setdefault("METATRON_AUTH_PASSWORD", "test-password-not-the-real-one")

import core.persona as PERSONA  # noqa: E402
import core.rule_classes as RC  # noqa: E402
import tools.persona as PS  # noqa: E402
from tools.rule_audit import NEAR_DUPLICATE  # noqa: E402

_SEED = "# test_restatement\n\n## Identity\n\n- Lives somewhere.\n"

# ---------------------------------------------------------------------------
# The paragraphs the 12-16 measurement cited, verbatim from that day's corpus.
# ---------------------------------------------------------------------------

_ENJOY = (
    '**Do not tell the user to enjoy things.** "Enjoy the museum", "have a great time", '
    '"hope it goes well" — this is filler that costs a sentence and says nothing. It is the '
    "same reflex as commendation and validation: agreeable noise in place of usefulness. End "
    "on something substantive or end early.")
_RAISE_ONCE = (
    "**Raise a thing once.** An open item that you have already surfaced, and the user has "
    "heard, is not raised again in later exchanges — not as a reminder, not as a footer, not "
    "folded into an unrelated answer. Bring it back only when something changes: the deadline "
    "moves, it becomes urgent, or the user opens the subject themselves. An item that recurs "
    "untouched across a day is noise, and it trains the user to stop reading.")
_COMMITMENTS = (
    "**One-off commitments are tracked, not remembered.** A thing the user has undertaken to "
    "do that stays open until done — a form to return, a call owed, a payment to make — goes "
    "in with `open_task` (`kind: deadline`) rather than being carried in prose that the next "
    "session will not see. Something that is someone else's move first — a callback, a "
    "delivery, a reply — is `kind: waiting` with `waiting_on`, and `expect_from` (the address, "
    "domain or name the update should come from) when you know it: an arriving message from "
    "them then offers to close it. When it came from your intake queue, pass that row's id as "
    "`source_id`; when you also put it on the calendar, pass the entry's `calendar_uid`. Mark "
    "it done with `update_task` when the conversation shows it is, quoting what the user said. "
    "When the user wants a task out of sight until a later day without changing its date "
    "(\"don't show me this until Monday\"), use `defer` with that day as `new_due` and their "
    "words as `evidence`; `reschedule` is only for when the date itself moves. A refused "
    "re-file means the ledger already has it — never reword it to get past the guard. Whether "
    "an open one is worth raising is the Synthesizer's call, not yours, and the ledger already "
    "puts it in front of the Synthesizer — do not also file it as a horizon item.")
_INVITATION = (
    "  **An invitation goes by email; it does not appear on the calendar event.** The "
    "recipient gets a real invitation they can accept, but the user's own Google Calendar will "
    "show no guest and no sign that anything was sent — Google's CalDAV interface stores "
    "attendee data and ignores it (measured 2026-09-07: the property round-trips, no guest "
    "appears, no invitation is sent by Google). So **never tell the user to check their "
    "calendar to confirm an invitation went out** — it will look like a failure when it "
    "succeeded. Confirm from what the tool returned, and if they ask why the event shows no "
    "guest, say plainly that invitations are sent by email and the calendar does not track "
    "them.")
_STOPPING = (
    "**Stopping and finishing.** If the user wants to stop for now, call `pause_interview()` "
    "and let them know they can pick it up whenever they like — everything said so far is "
    "kept. In the same reply, say in one sentence what finishing gives them — check-ins and a "
    "plan built around their actual life — and that check-ins start meanwhile from what they "
    "have said so far. Once; never argue them out of stopping. When the coverage checklist has "
    "been addressed (or consciously set aside) and they agree this first draft is done, call "
    "`finish_interview()`. It will not finish while something is still awaiting their "
    "confirmation; if it says so, tell them what needs their tap.")
_FIGURES = (
    "**Report figures, not verdicts.** The Synthesizer can only compare across days what "
    "reaches it comparable. Collapsing a 45-minute run at RPE 7 to \"logged\" leaves sleep as "
    "the only rankable number in its whole picture, which is how one ordinary night ends up "
    "explaining an entire day. The figures are already in the schema below — pass them "
    "through, and keep `ENERGY` to the three declared words so two days can be set against "
    "each other.")
_MORNING_PROMPT = (
    "Good morning. Open with whatever is most time-sensitive today — a commitment, an overdue "
    "follow-up, or an unresolved thread from recent context. Name it specifically rather than "
    "asking a general question. If genuinely nothing is outstanding, keep it to one line and "
    "ask what is on.")

# File names chosen so the WRONG homes sort first: before the fix, file order broke the tie.
_CORPUS = {
    "goals_interviewer.md": [_STOPPING],
    "logistics.md": [_COMMITMENTS, _INVITATION],
    "physical_health.md": [_FIGURES],
    "synthesizer.md": [_RAISE_ONCE, _ENJOY],
}

_GENUINE = ["Call me by my first name.", "Keep replies under three sentences."]
_ENJOY_VARIANTS = [
    "Never tell me to enjoy something.",
    "Please never tell me to enjoy anything.",
    "Stop telling me to enjoy things.",
    "Don't tell me to enjoy things.",
]


class _fixture:
    """`tools.persona` writing to a temp persona file, `core.rule_classes` reading a temp corpus.

    `corpus=None` leaves `RC.ROOT` alone, so the live corpus is read (section 2).
    """

    def __init__(self, corpus: dict | None = _CORPUS, template: str | None = _MORNING_PROMPT):
        self._corpus = corpus
        self._template = template

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = Path(self._tmp.name)
        self.persona_file = self.path / "test_restatement.md"
        self.persona_file.write_text(_SEED)
        self._orig = (PS.persona_md, RC.ROOT, PERSONA.persona_config_dir)
        PS.persona_md = lambda persona=None: self.persona_file
        PERSONA.persona_config_dir = lambda persona=None: self.path / "config"
        if self._corpus is not None:
            root = self.path / "root"
            agents = root / "config" / "agents"
            agents.mkdir(parents=True)
            for name, paras in self._corpus.items():
                (agents / name).write_text("# Agent\n\n" + "\n\n".join(paras) + "\n")
            templates = root / "config" / "templates"
            templates.mkdir(parents=True)
            lines = [f"# padding line {i}" for i in range(1, 34)]
            if self._template:
                lines.append(f'    prompt: "{self._template}"')
            (templates / "scheduler.yaml").write_text("\n".join(lines) + "\n")
            RC.ROOT = root
        return self

    def __exit__(self, *exc):
        PS.persona_md, RC.ROOT, PERSONA.persona_config_dir = self._orig
        self._tmp.cleanup()

    def write(self, preference: str) -> str:
        return PS.write_persona(section="Interaction Preferences", content=f"- {preference}",
                                source="user_stated")

    def text(self) -> str:
        return self.persona_file.read_text()


def _refused_citing(result: str, source: str, lead: str) -> None:
    assert isinstance(result, str) and result.startswith("Error: not written."), result
    assert f"{source}:" in result, f"wrong home cited, wanted {source}: {result}"
    assert lead in result, f"the cited rule is not {lead!r}: {result}"


# ---------------------------------------------------------------------------
# 1. The 12-16 table, against the real paragraphs in a fixture corpus
# ---------------------------------------------------------------------------

def test_a_genuine_short_preference_is_written():
    for pref in _GENUINE:
        with _fixture() as fx:
            result = fx.write(pref)
            assert isinstance(result, str) and "Persona updated" in result, (pref, result)
            assert pref in fx.text(), (pref, fx.text())


def test_every_enjoy_variant_is_refused_citing_the_enjoy_rule():
    for pref in _ENJOY_VARIANTS:
        with _fixture() as fx:
            result = fx.write(pref)
            _refused_citing(result, "config/agents/synthesizer.md",
                            "Do not tell the user to enjoy things.")
            assert fx.text() == _SEED, f"a refused write changed the file: {pref}"


def test_the_rule_verbatim_is_refused_citing_itself():
    with _fixture() as fx:
        _refused_citing(fx.write("Do not tell the user to enjoy things."),
                        "config/agents/synthesizer.md", "Do not tell the user to enjoy things.")
    with _fixture() as fx:
        _refused_citing(fx.write("Report figures, not verdicts."),
                        "config/agents/physical_health.md", "Report figures, not verdicts.")


def test_the_2026_08_18_duplicate_is_still_refused_at_the_template():
    # The incident the gate was built for: a restatement of the morning template prompt.
    pref = ("Open sessions with the most time-sensitive commitment, overdue follow-up, or "
            "unresolved thread, naming it specifically rather than asking a general question.")
    with _fixture() as fx:
        result = fx.write(pref)
        _refused_citing(result, "config/templates/scheduler.yaml", "Good morning.")
        assert "config/templates/scheduler.yaml:34 " in result, result
        best = RC.best_restated_rule(pref, RC.shared_rules(None))
        assert best[2].startswith("Open with whatever is most time-sensitive"), best[2]


def test_a_matched_sentence_past_the_quoted_opening_is_quoted_too():
    # The refusal quotes the rule's first 180 characters; a later sentence is appended.
    tail = ("Good morning. " + "Padding sentence number one here. " * 6
            + "Always open with the weather forecast for the day.")
    with _fixture(template=tail) as fx:
        result = fx.write("Always open with the weather forecast for the day.")
        _refused_citing(result, "config/templates/scheduler.yaml", "Good morning.")
        assert '… "Always open with the weather forecast' in result, result


def test_a_preference_one_sentence_of_a_prompt_does_not_cover_is_written():
    # Measured 12-16: against the whole prompt this scored 0.40 on {ask, morning}, and would
    # have been refused once polarity words were dropped. Sentence by sentence it stays under.
    with _fixture() as fx:
        result = fx.write("Don't ask me how I'm feeling every morning.")
        assert "Persona updated" in result, result


def test_the_opposite_preference_is_never_told_it_is_already_in_force():
    # Polarity words are dropped from the comparison, so polarity is judged on its own: a
    # preference that negates the rule is a personal override, not a restatement.
    with _fixture() as fx:
        result = fx.write("Tell me to enjoy things.")
        assert "Persona updated" in result, result
        assert "already in force" not in result, result


def test_inflections_fold_and_polarity_and_filler_drop():
    words = RC.restatement_words
    assert words("Stop telling me to enjoy things.") == words("Do not tell the user to enjoy things.")
    assert words("Please never tell me to enjoy anything.") == words("Don't tell me to enjoy something.")
    assert words("naming it") == words("name it") == words("names")


def test_a_tie_goes_to_the_closer_statement_not_the_first_file():
    # Both leads contain all four words, so both score 1.0; the one nearer in length wins,
    # although its file sorts second.
    corpus = {
        "a_first.md": ["**Never tell them to enjoy the museum visit, the gift shop, the café "
                       "or the gardens.** Padding so the paragraph is long enough to be read "
                       "as a rule by the bold-rule reader."],
        "b_second.md": ["**Never tell anyone to enjoy a museum visit.** Padding so the "
                        "paragraph is long enough to be read as a rule by the reader."],
    }
    with _fixture(corpus=corpus, template=None) as fx:
        best = RC.best_restated_rule("Never tell me to enjoy museum visits.",
                                     RC.shared_rules(None))
        assert best is not None and best[0] == 1.0, best
        assert best[1].source.endswith("b_second.md"), best[1].source
        _refused_citing(fx.write("Never tell me to enjoy museum visits."),
                        "config/agents/b_second.md", "Never tell anyone to enjoy a museum visit.")


def test_a_rule_with_no_bold_lead_is_split_into_sentences():
    rule = RC.Rule(_MORNING_PROMPT, "config/templates/scheduler.yaml", "scheduler", 34)
    assert RC.rule_statements(rule)[0] == "Good morning."
    assert len(RC.rule_statements(rule)) == 4, RC.rule_statements(rule)
    bold = RC.Rule(_ENJOY, "config/agents/synthesizer.md", "agent", 101)
    assert RC.rule_statements(bold) == ["Do not tell the user to enjoy things."]


# ---------------------------------------------------------------------------
# 1b. The Sonnet review of b8c5aa2 (2026-12-16) — each finding it confirmed
# ---------------------------------------------------------------------------

_HEADINGS = {
    # Heading-style bold leads, verbatim from the live corpus that day.
    "synthesizer_day_plan.md": ["**The morning brief:** now, next, and whatever under "
                                "Important matters today. Invite pushback."],
    "finance.md": ["**Work & Vocation owns:** employment income, salary negotiation, career "
                   "earnings trajectory."],
    "goals_interviewer.md": ["**Shape of the day** — what a typical weekday and weekend look "
                             "like, start to finish."],
}


def test_a_one_word_preference_is_never_refused_against_a_heading():
    # Finding 1: "Be brief." was refused at "The morning brief:" (Jaccard 0.5 on {brief}).
    corpus = dict(_CORPUS, **{"synthesizer_day_plan.md": _HEADINGS["synthesizer_day_plan.md"],
                              "finance.md": _HEADINGS["finance.md"]})
    corpus["goals_interviewer.md"] = _CORPUS["goals_interviewer.md"] + _HEADINGS["goals_interviewer.md"]
    for pref in ("Be brief.", "Please be brief.", "Day.", "Work."):
        with _fixture(corpus=corpus) as fx:
            result = fx.write(pref)
            assert "Persona updated" in result, (pref, result)


def test_a_heading_bold_lead_states_nothing():
    rule = RC.Rule(_HEADINGS["synthesizer_day_plan.md"][0], "x.md", "agent", 7)
    assert RC.rule_statements(rule) == []


def test_a_curly_apostrophe_reads_as_a_straight_one():
    # Finding 2: an iPhone keyboard types "Don’t"; it read as positive and was saved.
    with _fixture() as fx:
        _refused_citing(fx.write("Don’t tell me to enjoy things."),
                        "config/agents/synthesizer.md", "Do not tell the user to enjoy things.")
        assert fx.text() == _SEED


def test_negators_the_audit_regex_lacks_still_mark_a_restatement():
    # Finding 3a: these read as positive, so the enjoy rule was skipped and a duplicate saved.
    for pref in ("Nobody should tell me to enjoy things.",
                 "I don't want to be told to enjoy things.",
                 "Cease telling me to enjoy things.",
                 "Enough with telling me to enjoy things."):
        with _fixture() as fx:
            _refused_citing(fx.write(pref), "config/agents/synthesizer.md",
                            "Do not tell the user to enjoy things.")


def test_a_contrastive_tail_does_not_negate_the_rule():
    # Finding 3b: ", not every time" marked the whole rule negated, so the plain
    # restatement was skipped. Rule verbatim from config/agents/synthesizer.md:99.
    explain = ("**Explain a recommendation the first time, not every time.** When you first "
               "make a call, give the reason. If the same call comes up again, make it without "
               "the reasoning.")
    corpus = dict(_CORPUS, **{"synthesizer.md": _CORPUS["synthesizer.md"] + [explain]})
    with _fixture(corpus=corpus) as fx:
        _refused_citing(fx.write("Explain a recommendation the first time."),
                        "config/agents/synthesizer.md", "Explain a recommendation the first time")
    # ... while a leading negation is still read, even after a comma.
    with _fixture() as fx:
        _refused_citing(fx.write("Please, never tell me to enjoy anything."),
                        "config/agents/synthesizer.md", "Do not tell the user to enjoy things.")
    assert RC._negated("Report figures, not verdicts.") is False
    assert RC._negated("Make sure I get enough sleep.") is False


# ---------------------------------------------------------------------------
# 1c. The re-review of 7767693 (2026-12-16) — items 7-12
# ---------------------------------------------------------------------------

_PATTERN_PROMPT = ("Run a full pattern analysis for this week, the past 30 days, and the past "
                   "90 days.")
_EXPLAIN = ("**Explain a recommendation the first time, not every time.** When you first make "
            "a call, give the reason. If the same call comes up again, make it without the "
            "reasoning.")
_SURFACING = ("**Surfacing opportunities.** Logistics has a distinct form of intelligence: it "
              "sees where needs from different domains can be satisfied together — by "
              "proximity, timing, shared infrastructure, or context.")


def test_two_shared_words_of_five_are_not_a_restatement():
    # Item 7: refused at the pattern-analysis prompt on {day, run}, 0.40.
    with _fixture(template=_PATTERN_PROMPT) as fx:
        assert "Persona updated" in fx.write("Plan my day around the school run."), fx.text()
    # Item 9: refused at the explain rule on {explain, first}, 0.67.
    corpus = dict(_CORPUS, **{"synthesizer.md": _CORPUS["synthesizer.md"] + [_EXPLAIN]})
    with _fixture(corpus=corpus) as fx:
        assert "Persona updated" in fx.write("Explain your reasoning first.")
    # ... while the rule itself, restated, is still refused.
    with _fixture(corpus=corpus) as fx:
        _refused_citing(fx.write("Explain a recommendation the first time."),
                        "config/agents/synthesizer.md", "Explain a recommendation the first time")


def test_a_specific_question_is_not_the_rule_against_a_general_one():
    # Item 8: refused at the morning prompt, 0.50, on {ask, question}.
    with _fixture() as fx:
        assert "Persona updated" in fx.write("Ask me a specific question each morning.")


def test_a_gerund_heading_ending_in_a_full_stop_states_nothing():
    # Item 10: "Surfacing opportunities." is a heading, so "Surface opportunities weekly."
    # was refused against a topic name.
    corpus = dict(_CORPUS, **{"logistics.md": _CORPUS["logistics.md"] + [_SURFACING]})
    with _fixture(corpus=corpus) as fx:
        assert "Persona updated" in fx.write("Surface opportunities weekly.")
    heads = [RC._is_heading(h) for h in ("Surfacing opportunities.", "The evening close.",
                                         "Financial category", "The morning brief:")]
    assert all(heads), heads
    # Short imperatives stay statements.
    stays = [RC._is_heading(h) for h in ("Soften early flags.", "Keep it tight.",
                                         "Never mention it.", "Bring it up.",
                                         "Report figures, not verdicts.")]
    assert not any(stays), stays


def test_what_a_rule_is_against_is_not_what_it_states():
    # Item 11: "Ask general questions" was refused at 1.0 against "Name it specifically
    # rather than asking a general question" — the rule that forbids it.
    with _fixture() as fx:
        result = fx.write("Ask general questions.")
        assert "Persona updated" in result, result
    assert RC._gist("Name it specifically rather than asking a general question.") == \
        "Name it specifically."
    # The same for a comma tail: the opposite of "Report figures, not verdicts." is written.
    with _fixture() as fx:
        assert "Persona updated" in fx.write("Report verdicts, not figures.")


def test_a_question_asking_for_it_is_not_a_negation():
    # Item 12: "Won't you tell me to enjoy things?" asks for it; it was refused at 1.0.
    assert RC._negated("Won't you tell me to enjoy things?") is False
    assert RC._negated("Can't you tell me to enjoy things?") is False
    assert RC._negated("Won't tell me to enjoy things.") is True
    with _fixture() as fx:
        assert "Persona updated" in fx.write("Won't you tell me to enjoy things?")


def test_the_audit_polarity_regex_is_untouched():
    # The gate's wider negator list must not relabel the daily audit's findings.
    assert not RC.NEGATIVE.search("Nobody should tell me to enjoy things.")


# ---------------------------------------------------------------------------
# 2. The same rows against the live corpus — what a user sees today
# ---------------------------------------------------------------------------

def test_live_genuine_short_preferences_are_not_refused():
    shared = RC.shared_rules(None)
    for pref in _GENUINE + ["Use metric units.", "Use British spelling."]:
        best = RC.best_restated_rule(pref, shared)
        assert best is None or best[0] < NEAR_DUPLICATE, (
            pref, best and f"{best[1].source}:{best[1].line} {best[0]:.2f} {best[2]!r}")
    with _fixture(corpus=None) as fx:
        for pref in _GENUINE:
            assert "Persona updated" in fx.write(pref), pref


def test_live_no_single_common_word_is_refused():
    # The review found 50 of the 150 commonest statement words, typed alone, refused.
    import collections
    import re
    shared = RC.shared_rules(None)
    raw = collections.Counter()
    for r in shared:
        m = RC._BOLD_LEAD.match(r.text.strip())
        for st in ([m.group(1)] if m else RC._SENTENCE_END.split(r.text)):
            raw.update(w for w in re.findall(r"[a-z']{3,}", st.lower()) if w not in RC.STOPWORDS)
    refused = [w for w, _ in raw.most_common(150)
               if (b := RC.best_restated_rule(w.capitalize() + ".", shared))
               and b[0] >= NEAR_DUPLICATE]
    assert refused == [], refused
    for pref in ("Be brief.", "Please be brief."):
        best = RC.best_restated_rule(pref, shared)
        assert best is None or best[0] < NEAR_DUPLICATE, (pref, best)


def test_live_every_short_real_rule_retyped_with_please_is_refused():
    # The re-review's sample, taken whole: every statement of eight words or fewer with at
    # least two content words (81 on 2026-12-16), re-typed as "Please …", is still caught.
    shared = RC.shared_rules(None)
    stmts = [st for r in shared for st in RC.rule_statements(r)
             if len(st.split()) <= 8 and len(RC.restatement_words(RC._gist(st))) >= 2]
    assert len(stmts) >= 40, len(stmts)
    missed = [st for st in stmts
              if not ((b := RC.best_restated_rule("Please " + st[0].lower() + st[1:], shared))
                      and b[0] >= NEAR_DUPLICATE)]
    assert missed == [], missed


def test_live_re_review_items_are_written():
    shared = RC.shared_rules(None)
    for pref in ("Plan my day around the school run.", "Ask me a specific question each morning.",
                 "Explain your reasoning first.", "Surface opportunities weekly.",
                 "Ask general questions.", "Won't you tell me to enjoy things?"):
        best = RC.best_restated_rule(pref, shared)
        assert best is None or best[0] < NEAR_DUPLICATE, (
            pref, f"{best[1].source}:{best[1].line} {best[0]:.2f} {best[2]!r}")


def test_live_enjoy_variants_cite_the_enjoy_rule():
    shared = RC.shared_rules(None)
    for pref in _ENJOY_VARIANTS + ["Don’t tell me to enjoy things.",
                                   "Nobody should tell me to enjoy things.",
                                   "I don't want to be told to enjoy things."]:
        best = RC.best_restated_rule(pref, shared)
        assert best is not None and best[0] >= NEAR_DUPLICATE, (pref, best)
        assert best[2] == "Do not tell the user to enjoy things.", (
            pref, f"{best[1].source}:{best[1].line} {best[2]!r}")


# ---------------------------------------------------------------------------
# 3. The daily audit still catches the 2026-08-03 duplicate set
# ---------------------------------------------------------------------------

# The fixture the 08-03 session validated the audit against (archive/transcripts, that day),
# with the user's name replaced.
_DEDUP_0803 = """# Fixture

## Interaction Preferences

- No commendation or validation for things shared. Drop affirmations, compliments, and filler ("great question", "that's really interesting", "I love that") entirely.
- When following up, build into something new or ask a question that permits deeper knowledge of the user. Do not summarise or confirm what was just said.
- Never tell the user to "enjoy" things (e.g., "Enjoy the museum", "Enjoy your evening"). Drop all such conversational sign-offs entirely.
- Stop repetitive reminders for pending tasks. Once a task (like a calendar configuration) is surfaced, wait for the user to initiate it.
- Do not over-emphasize minor health or sleep disruptions.
- Only trigger scheduled check-ins if there is no active dialogue; otherwise, fold them naturally into the existing conversation.
- Keep check-ins extremely brief. If the user is not responding, send a short check-in rather than 100-150 words of pending tasks.
"""


def test_the_audit_still_flags_the_2026_08_03_duplicates():
    import tools.rule_audit as RA
    with tempfile.TemporaryDirectory() as d:
        fx = Path(d) / "fixture.md"
        fx.write_text(_DEDUP_0803)
        orig = RA._persona_rules
        RA._persona_rules = lambda persona: RC.read_bullets(
            fx, "persona", section="Interaction Preferences")
        try:
            findings = RA.find_conflicts("audit_fixture")
        finally:
            RA._persona_rules = orig
    texts = [f["a"].text for f in findings]
    for start in ("Never tell the user", "Stop repetitive reminders",
                  "Do not over-emphasize", "Keep check-ins extremely brief"):
        assert any(t.startswith(start) for t in texts), (start, texts)
    # The persona-owned follow-up style is still suppressed.
    assert not any(t.startswith("When following up") for t in texts), texts


if __name__ == "__main__":
    failures = []
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"  PASS  {name}")
            except Exception as exc:
                failures.append(name)
                print(f"  FAIL  {name}: {type(exc).__name__}: {exc}")
    print()
    print(f"{len(failures)} failed" if failures else "all passed")
    sys.exit(1 if failures else 0)
