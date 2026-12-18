---
paths:
  - "**/*.py"
---

# Python style

Moved from `CLAUDE.md` § Coding Conventions at the reset (2026-12-17, placement row P-T4): style
is loud and cheap at review, so it loads when Python is read rather than every session. The one
silent rule, the Python version the VM runs, stays in `CLAUDE.md`.

- No frameworks beyond what's needed (FastAPI for the server, FAISS for memory, the model SDKs).
- Flat, readable functions; no premature abstraction.
- Type hints on all public functions.
- Config files: Markdown for narrative content, YAML for structured settings, JSON for data records.
- Sensitive-data routing is enforced in Python tool code, never in prompts (`CLAUDE.md` § Data
  Privacy Tiers).
