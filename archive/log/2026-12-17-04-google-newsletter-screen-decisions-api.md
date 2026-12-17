### 2026-12-17, fourth (Google's December newsletter screened: one phase 6 candidate, the Decisions API for the clinical check)

**Ask (Mike):** screen Google Cloud's December newsletter for anything that would *significantly*
improve the build. Not nice-to-haves, and turning up nothing was an acceptable answer.

**First pass (newsletter only, web denied).** Read against the Mark 3 plan and the cloud routing
file. One candidate: the **Gemini Decisions API** for phase 6's end-of-day clinical check (D50). It
scores up to 1,000 yes/no or rubric questions over one input in one pass and returns a probability
per question. That gives a recall threshold the labelled set can tune, which a model-written flag
(`MUST_SURFACE`, "UNVERIFIED on this model" in the routing file) cannot. **Rejected, with reasons:**
- Gemini 4 Hydrogen: already closed by the 12-14 replay (ties 3.8 Flash, costs 13% more).
- Gemini 4 Carbon: a coding model, and Claude Code builds.
- The Decisions API for the turn's `estimate` step or the Flash-Lite classifiers: `estimate` is code
  by design (D3), and those classifiers already cost fractions of a cent.
- AlloyDB Express: one SQLite database per user is settled. Postgres adds a network hop, a second
  data home and a standing cost, and it is Preview.
- A2UI 1.0: cards already exist in `static/index.html` and 2.5 builds on them, so a protocol adds a
  dependency for no new capability.
- Antigravity voice, Cloud Run, Dart agents: not tools or hosts this project uses.

**Mike: "As rec. Lift the web search restriction for this chat and research, then reinstate."**
`WebFetch`/`WebSearch` were removed from `deny` in `.claude/settings.json`, used, and put back. The
file ended byte-identical to its committed version, and the harness confirmed the deny took effect
again. A parallel window's archive commit (`afb2bd3`) saw the lift while it was live and left it
unstaged, correctly. Artifact stayed denied throughout. The queries were generic, with no project
content.

**What the research corrected in the first pass:**
- The model is now **`gemini-decision-2`** (12-15). It is faster (120–170 ms) at the same price, and
  its probabilities now span 0–1, so cutoffs must be re-set when moving off Decision 1.
- It is on Google Cloud in **Preview, under the Pre-GA Offerings Terms**, with no data-residency
  commitment. Whether the normal Cloud data-processing terms cover it is not stated.
- Derived audio and image tokens are cached for up to 24 h, and the project cache switch does not
  turn that off. Google: "To achieve zero data retention, don't use the Decisions API with
  multimodal inputs." So it is **text only** if adopted.
- No calibration metric is published. Google says to set thresholds on labelled traffic and to keep
  a human or second check on high-stakes actions.

**Recorded:** one paragraph in `archive/plans/mark3_plan_2026-12-14.md` phase 6, clinical detection,
marked a design input only, with these conditions and a re-check at spec time. Nothing deployed,
nothing built, no backlog item (Mike did not ask for one).

