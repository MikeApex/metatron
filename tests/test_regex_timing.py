#!/usr/bin/env python3
"""
tests/test_regex_timing.py — every regex that reads model or other untrusted text, added or
changed in the 11-30 → 12-02 work, finishes a 200-character adversarial line in under 50 ms.

Why (12-02 review A1): `_HORIZON_LABEL_LINE_RE` had a `#+` inside a repeated group, so a line of
`#` with no HORIZON_ITEMS label after it could be split into heading markers 2^n ways — 26 `#`
took ~10 s and 40 never finished, on the request thread, for any specialist whose output carried
a HORIZON_ITEMS label at all. One such reply stalls the whole server. The fix is structural
(`#+(?!#)` takes the whole run); this file is the net for the next one: each pattern is run over
a set of adversarial shapes (runs of every marker it repeats, unterminated labels, separators
without a match) at 200 characters, plus the parsers built on them, against a 50 ms bound.

The old pattern is run too, at 21 `#` (≈0.3 s — 200 would not return), to show the bound fails
on it.

Run:  python tests/test_regex_timing.py
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import orchestrator as ORC  # noqa: E402
from tools import goal_questions as GQ  # noqa: E402
from tools import logistics_log as LL  # noqa: E402

BOUND_S = 0.050
N = 200

# (name, compiled pattern, how it is applied in the code)
PATTERNS = [
    ("_USER_CORRECTION_LINE", ORC._USER_CORRECTION_LINE, "search"),
    ("_HORIZON_ITEMS_RE", ORC._HORIZON_ITEMS_RE, "finditer"),
    ("_HORIZON_ANY_LABEL", ORC._HORIZON_ANY_LABEL, "search"),
    ("_HORIZON_LABEL_LINE_RE", ORC._HORIZON_LABEL_LINE_RE, "finditer"),
    ("_HORIZON_PLACEHOLDER_HEAD", ORC._HORIZON_PLACEHOLDER_HEAD, "match"),
    ("_HORIZON_TAIL_SEP", ORC._HORIZON_TAIL_SEP, "split"),
    ("_HORIZON_KEY_HEAD", ORC._HORIZON_KEY_HEAD, "finditer"),
    ("_NEXT_FIELD_RE", ORC._NEXT_FIELD_RE, "match"),
    ("_SPECIALISTS_LABEL_RE", ORC._SPECIALISTS_LABEL_RE, "finditer"),
    ("_PACKAGE_LABEL_RE", ORC._PACKAGE_LABEL_RE, "search"),
    ("_FENCE_OPENER_RE", ORC._FENCE_OPENER_RE, "fullmatch"),
    ("_PACKAGE_KEY_RE", ORC._PACKAGE_KEY_RE, "match"),
    ("goal_questions._NEW_GOAL_OPEN", GQ._NEW_GOAL_OPEN, "match"),
    ("logistics_log._ISO_START_RE", LL._ISO_START_RE, "fullmatch"),
]

# Shapes that make a backtracking engine work: long runs of each marker the patterns repeat or
# make optional, alternating marker/space runs, a label prefix that never completes, digits
# without their closing punctuation.
_UNITS = ["#", "# ", "*", "* ", "**", "-", "- ", ">", "> ", "1.", "1", "1)", " ", " \t", "`",
          "_", "• ", ".", "A_ ", "AB", ":", "[", "{", "\"", "none ", "0", "0-", "## 1. > "]
_TAILS = ["", "x", "!", "HORIZON", "HORIZON_ITEMS", "SPECIALISTS_TO_CALL", "NEW_GOAL",
          "RESOLVED_INTENT", "```"]


def _adversarial() -> list[str]:
    out = []
    for u in _UNITS:
        body = (u * (N // len(u) + 1))[:N]
        for t in _TAILS:
            out.append((body + t)[:N + len(t)])
    # the labels themselves, repeated and never closed
    for lab in ("HORIZON_ITEMS:", "SPECIALISTS_TO_CALL:", "**SPECIALISTS_TO_CALL**",
                "HORIZON_ITEMS:```", "\"SPECIALISTS_TO_CALL\": ["):
        out.append((lab * (N // len(lab) + 1))[:N])
    return out


def _apply(pattern: re.Pattern, how: str, s: str) -> None:
    r = getattr(pattern, how)(s)
    if how in ("finditer",):
        list(r)


def _worst(fn, inputs) -> tuple[float, str]:
    worst, which = 0.0, ""
    for s in inputs:
        t = time.perf_counter()
        fn(s)
        d = time.perf_counter() - t
        if d > worst:
            worst, which = d, s[:30]
    return worst, which


RESULTS: list[tuple[str, bool, str]] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((name, ok, detail))


def main() -> int:
    inputs = _adversarial()
    for name, pat, how in PATTERNS:
        worst, which = _worst(lambda s, p=pat, h=how: _apply(p, h, s), inputs)
        record(f"{name} ({how}) under {BOUND_S * 1000:.0f} ms on {len(inputs)} adversarial "
               f"{N}-char lines", worst < BOUND_S, f"worst {worst * 1000:.2f} ms on {which!r}")

    # The parsers built on them, over the same lines and over each line as a whole reply.
    parsers = [
        ("_specialists_field", ORC._specialists_field),
        ("_normalise_coord_package", ORC._normalise_coord_package),
        ("_is_horizon_placeholder", ORC._is_horizon_placeholder),
        ("_unmatched_horizon_labels", ORC._unmatched_horizon_labels),
        ("_clarification_needed", ORC._clarification_needed),
    ]
    lines = inputs + [f"HORIZON_ITEMS: {s}" for s in inputs] + \
        [f"SPECIALISTS_TO_CALL: {s}" for s in inputs] + [f"{s}\nHORIZON_ITEMS: none" for s in inputs]
    for name, fn in parsers:
        worst, which = _worst(fn, lines)
        record(f"{name} under {BOUND_S * 1000:.0f} ms on {len(lines)} adversarial inputs",
               worst < BOUND_S, f"worst {worst * 1000:.2f} ms on {which!r}")

    # The pre-fix pattern fails the bound — at 21 `#`, because 200 would not return.
    old = re.compile(
        r"^[ \t]*(?:(?:#+|>|[-*+•]|\d+[.)])[ \t]*)*(?:\*\*|`)?HORIZON_ITEMS(?:\*\*|`)?"
        r"[ \t]*:(?:\*\*|`)?[ \t]*(?P<value>[^\n]*)$", re.M)
    t = time.perf_counter()
    list(old.finditer("#" * 21))
    d = time.perf_counter() - t
    record("control: the pre-fix _HORIZON_LABEL_LINE_RE exceeds the bound on 21 '#'",
           d > BOUND_S, f"{d * 1000:.0f} ms")

    # The fixed pattern still reads every label shape it was built for.
    for text in ("## HORIZON_ITEMS: a gig", "3. HORIZON_ITEMS: a gig", "> - **HORIZON_ITEMS:** x",
                 "`HORIZON_ITEMS:` x", "HORIZON_ITEMS : x", "#### HORIZON_ITEMS: x",
                 "* ## HORIZON_ITEMS: x", "• HORIZON_ITEMS: x"):
        ok = bool(ORC._HORIZON_LABEL_LINE_RE.search(text))
        record(f"the fixed label pattern still reads {text!r}", ok)

    passed = 0
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f"  — {detail}" if detail else ""))
        passed += ok
    print(f"\n{passed}/{len(RESULTS)} passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
