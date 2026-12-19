#!/usr/bin/env python3
"""
UserPromptSubmit hook: flag Google's Gemini 4 caching change whenever a prompt mentions
a Gemini 4 (or newer) model.

Why a hook: the change binds only when someone proposes, prices or adopts a Gemini 4 model.
That can happen in any chat, long before a routing file is opened, and the routing rule file
is delivered only on that open. A keyword match costs nothing in every other session.

What it does: if the prompt names "Gemini 4" or later, or a Gemini 4 tier (Hydrogen, Neon,
Argon, or a capitalised "Carbon"), it adds one paragraph of context pointing at the rule's home,
`.claude/rules/tests-and-spend.md` § Adopting or checking a model. It never blocks.

Retirement (the standing rule on new machinery, `.claude/rules/deploy.md`): archive this hook
and its settings entry once Mike has ruled on the Gemini 4 prefix hashes and the model picks it
gates are made: the heavy-call model (Mark 3 plan § 19 call 3) and the light-model re-pick at
2.13. After that, the rule bullet alone carries it.

Limit: it sees only the user's prompt. A model's own mention mid-session, or a subagent's
brief, does not trigger it; the rule file covers the adoption path for those.
"""
from __future__ import annotations

import json
import re
import sys

_PATTERNS = (
    re.compile(r"\bgemini[\s_-]*(?:[4-9]|\d{2,})\b", re.IGNORECASE),
    re.compile(r"\b(?:hydrogen|neon|argon)\b", re.IGNORECASE),
    re.compile(r"\bCarbon\b"),  # capitalised only: "carbon" as an ordinary word is common
)

_CONTEXT = (
    "GEMINI 4 CACHING CHANGE (Google notice, effective 2027-01-12). This prompt mentions a "
    "Gemini 4-or-newer model. Before recommending, pricing or adopting one for this project, "
    "read `.claude/rules/tests-and-spend.md` § Adopting or checking a model, and say in your "
    "answer: on Gemini 4+ the project's ephemeral cache will (a) store one-way prompt-prefix "
    "hashes, token counts and timestamps at rest (no prompt text), which is Mike's privacy "
    "call to make before adoption, and (b) bill cache writes, which changes the price "
    "comparison. The only safe opt-out is per-request cacheControl.mode OFF on Gemini 4 "
    "calls. Never the project-wide disableCache switch: it also kills 3.8 Flash's implicit "
    "caching. Live models today are 3.5 Flash-Lite and 3.8 Flash, so nothing live is affected."
)


def mentions_gemini4(prompt: str) -> bool:
    return any(p.search(prompt) for p in _PATTERNS)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    prompt = payload.get("prompt") or ""
    if mentions_gemini4(prompt):
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": _CONTEXT,
        }}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
