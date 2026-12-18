#!/usr/bin/env python3
"""
PostToolUse hook — report a file's size against its ceiling after `CLAUDE.md` or a
`.claude/rules/*.md` file changes: words and bold spans for the two CLAUDE.md files
(since 2026-12-18), lines for the rest.

**What this retires: `scripts/hook_agent_tools.py`** (Mark 3 reset, plan § 5 step 9,
2026-12-17). That hook carried two jobs: the agent-tool guard, archived at the reset
(the register check replaces it in phase 2, the Builder-scope check in phase 4), and
this ceiling report, which D40 keeps among the length checks. The report was split
out unchanged so the guard could leave the tree; the guard is under the tag
`mark1-records-2026-12-17` and in git history. `scripts/check_agent_tools.py` itself
still runs from `qa_sweep.sh` while Mark 1's agents run.

Why it fires on these files: they are the ones whose cost is paid by sessions that
never touch the area a given rule governs, and the documented effect of length is
reduced adherence — so a rule added here can make the surrounding rules less likely
to be followed. The question is therefore not "is this worth writing" but "does this
belong in the always-on tier", and it has to be asked at the moment of writing,
which is the only moment anyone is thinking about it.

The numbers are read from `CEILINGS` in `scripts/check_claude_md_claims.py`, never
copied: a second copy would drift and the stale one would keep being reported.

Never blocks and never fails the tool call: exits 0 no matter what.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _ceilings() -> dict:
    """The line ceilings, read from the script that owns them."""
    try:
        sys.path.insert(0, str(ROOT / "scripts"))
        from check_claude_md_claims import CEILINGS
        return dict(CEILINGS)
    except Exception:
        return {}


def _word_and_attention():
    """The two CLAUDE.md files' word and emphasis ceilings, and their measures (12-18).

    Returns (WORD_CEILINGS, ATTENTION_CEILINGS, word_count, attention_count), or
    empty tables if the owning script cannot be imported.
    """
    try:
        sys.path.insert(0, str(ROOT / "scripts"))
        from check_claude_md_claims import (ATTENTION_CEILINGS, WORD_CEILINGS,
                                            attention_count, word_count)
        return dict(WORD_CEILINGS), dict(ATTENTION_CEILINGS), word_count, attention_count
    except Exception:
        return {}, {}, None, None


def _against(n: int, unit: str, ceiling: int) -> str:
    over = n - ceiling
    return (f"{n} {unit} against a ceiling of {ceiling} — **{over} over**" if over > 0
            else f"{n} {unit} against a ceiling of {ceiling} ({ceiling - n} spare)")


def _has_paths_frontmatter(p: Path) -> bool:
    """True if a rule file declares `paths:` — i.e. it is path-triggered, not always-on."""
    try:
        head = p.read_text(errors="ignore").split("---")[1]
    except (OSError, IndexError):
        return False
    return any(ln.strip().startswith("paths:") for ln in head.splitlines())


def _regrowth_note(p: Path, parts: str) -> str:
    """Count-vs-ceiling and the routing question, after an always-on rule file changes.

    PostToolUse, so the count is the post-edit one.
    """
    is_root_claude = p.name == "CLAUDE.md"
    is_rule = "/.claude/rules/" in parts and p.suffix == ".md"
    ceilings = _ceilings()
    words_c, attn_c, word_count, attention_count = _word_and_attention()
    # Every registered key counts for matching; the value is looked up per table below.
    ceilings = {**ceilings, **{k: None for k in words_c if k not in ceilings}}
    # Any other file with a registered ceiling reports too (Fable review of reset step 9,
    # 2026-12-17): `config/agents/mirror.md` got a ceiling at the reset, and without this
    # an edit crossing it was silent here, while qa_sweep only warns, behind --verbose.
    _posix = p.resolve().as_posix() if p.is_absolute() else p.as_posix()
    has_ceiling = any(_posix == k or _posix.endswith("/" + k) for k in ceilings)
    if not (is_root_claude or is_rule or has_ceiling):
        return ""

    try:
        text = p.read_text(errors="ignore")
    except OSError:
        return ""
    lines = len(text.splitlines())

    # Matched by path suffix, longest key first, not by a path relative to ROOT: a
    # worktree lives under `.claude/worktrees/<name>/` inside the main tree, so the
    # relative path carried that prefix and every worktree edit was reported as
    # "no ceiling registered" (seen 2026-12-17, during the reset that split this out).
    posix = p.resolve().as_posix() if p.is_absolute() else p.as_posix()
    rel = next((k for k in sorted(ceilings, key=len, reverse=True)
                if posix == k or posix.endswith("/" + k)), "")
    ceiling = ceilings.get(rel) if rel else None
    if not rel:
        try:
            rel = p.resolve().relative_to(ROOT).as_posix()
        except ValueError:
            rel = p.name

    if rel in words_c and word_count:
        # The two CLAUDE.md files: words stand in for tokens, bold spans for competing
        # rules. A line count is not reported for them — joining lines met it while
        # the file grew (check_claude_md_claims.py § 4c).
        verdict = (_against(word_count(text), "words", words_c[rel]) + "; "
                   + _against(attention_count(text), "bold spans", attn_c[rel]) + ".")
    elif ceiling:
        verdict = _against(lines, "lines", ceiling) + "."
    else:
        verdict = (f"{lines} lines, no ceiling registered for this path — add one to "
                   f"CEILINGS in scripts/check_claude_md_claims.py in this commit.")

    # A rule file carrying `paths:` frontmatter is path-triggered, not always-on.
    # Saying otherwise would be a false claim in the one message written to stop
    # rules accumulating where they are not paid for.
    scoped = is_rule and _has_paths_frontmatter(p)
    if scoped:
        label = "PATH-SCOPED RULE FILE"
        cost = ("This file loads in full whenever a file in its area is read, so length "
                "here is paid by exactly the sessions doing the highest-stakes work in "
                "that area — a long rule file recreates the adherence problem it exists "
                "to solve.")
    elif not (is_root_claude or is_rule):
        label = "CEILINGED FILE"
        cost = ("A ceiling is registered for this file in CEILINGS "
                "(scripts/check_claude_md_claims.py); the reason is in the comment beside it.")
    else:
        label = "ALWAYS-ON FILE"
        cost = ("This file loads into every session, so what you just added is paid by "
                "sessions working on something else, and length reduces adherence to the "
                "rules already here.")

    return (
        f"{label} — {rel}: {verdict}\n"
        f"{cost} Before moving on: is this rule binding-everywhere, or area-specific — "
        "and if it is area-specific, which rule file is the area? "
        "Area-specific rules belong with their area (CLAUDE.md § The rules index); "
        "only what must survive /compact belongs in the always-on tier."
    )


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    ti = payload.get("tool_input") or {}
    tr = payload.get("tool_response") or {}
    file_path = ti.get("file_path") or (tr.get("filePath") if isinstance(tr, dict) else None)
    if not file_path:
        return 0

    p = Path(file_path)
    note = _regrowth_note(p, p.as_posix())
    if note:
        print(json.dumps({
            "systemMessage": note,
            "hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "additionalContext": note},
        }))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        raise SystemExit(0)
