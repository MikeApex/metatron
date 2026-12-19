### 2026-12-19 (Google's Gemini 4 caching notice: nothing live affected; flagged wherever a Gemini 4 model comes up)

**Ask (Mike):** review an email from Google on a caching change, then make sure it is picked up
at any mention of a Gemini 4 model for the project, tested with Sonnet.

**What the notice says.** From 2027-01-12, on Gemini 4 and newer only, ephemeral implicit caching
stores one-way prompt-prefix hashes, token counts and timestamps at rest (no prompt text; deleted
≤4 days after TTL; no residency promise on the `global` endpoint we call), and bills cache writes.
Opt-outs: the project-level `cacheConfig` `disableCache: true`, or per request
`cacheControl.mode: "OFF"`.

**Assessment.** Nothing live is affected: every routed model is 3.5 Flash-Lite or 3.8 Flash. The
project was most likely listed because of the 12-14 replay's Hydrogen/Neon/Carbon calls, and
labelled ephemeral because of the 10-23 `EPHEMERAL` setting (Mike's 09-25 ruling). It matters if
Mirror's heavy-call model (§ 19 call 3) or the 2.13 light re-pick lands on Gemini 4.
**The trap found:** the project-level opt-out is the email's first option, and it switches caching
off for every model, 3.8 Flash included, whose implicit hits (79% on the 12-16 VM probe) Mirror's
prompt order is built for. The per-request flag on Gemini 4 calls is the only safe refusal.
**Open, Mike's call before any Gemini 4 adoption:** whether the hashes cross the 09-25 line.
Recommendation: accept (a one-way hash of a long prefix is not content).

**Built (`b54dff3`, pushed; Mac-side harness, no deploy):**
- the facts' one home, a bullet in `.claude/rules/tests-and-spend.md` § Adopting or checking a model;
- a pointer on plan § 19 call 3;
- `scripts/hook_gemini4_caching.py`, a `UserPromptSubmit` hook matching "Gemini 4"+ and the tier
  names (capitalised "Carbon" only). **Retires** once Mike rules on the hashes and the heavy-model
  and 2.13 picks are made (the standing rule on new machinery). It reads user prompts only; a
  model's own mention is covered by the rule file on the routing-file path.

**Rejected:** a CLAUDE.md line (always-on cost for an area rule; the docs-and-logs placement test
sends it to the area); project-wide `disableCache` (above).

**Tested:** the matcher on 8 strings (4 fire, 4 silent, incl. "carbon footprint", "gemini 3.5");
then 4 headless Sonnet sessions in plan mode (~$0.60): Neon, Hydrogen-swap and bare "Carbon" all
raised the change unprompted; the 3.8 Flash control did not. The Hydrogen run hit its 6-turn cap
first and passed on a 15-turn re-run. It also fired on a cross-session message naming Gemini 4.

**Coordination:** before committing, all four open peers were asked; the CLAUDE.md/rules audit
chat (26) has planned trims of `tests-and-spend.md` and agreed to keep the bullet and section name,
updating the hook's text in the same change if either moves.

**Handoff carried (unchanged by this session):** phase 1; 1.2 and 1.6 merged, not deployed (Mike
deploys next); next sittings W4 and W13, prompts written; agent layer frozen until phase 4.

