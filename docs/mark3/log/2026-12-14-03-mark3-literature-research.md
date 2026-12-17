### 2026-12-14 (Mark 3 literature research — 15 topics into `docs/research/`; five design assumptions changed by the evidence, the rest confirmed or left open for experts)

**Incoming state:** Mark 3 designed (log § 12-14 second, decisions 1–46 in
`docs/mark3/mark3_metatron_flow_chart_2026-12-13.md` § 10); the agent layer frozen until the plan;
next were the literature research and the intent review in parallel, then the plan. This session
ran `archive/handoffs/2026-12-14-mark3-literature-research-prompt.md` (Opus 5.5 leading, Sonnet 5.5
readers). The intent review ran in another window at the same time. No code, config or agent-file
changes; nothing deployed.

**What was built:** `docs/research/` — a README index, one file per topic (15), a one-page
`summary_for_mike_2026-12-14.md`, `sources_wanted_not_accessible_2026-12-14.md` and
`citation_check_2026-12-14.md`. It sits outside `archive/` so the reset leaves it in reach. Each
topic file carries the synthesis, the decision it confirms, changes or leaves open, expert
questions, the reader's verbatim notes and a sources table.

**How:**
1. Eleven Sonnet readers covered one or two topics each. Paired by overlap: 7+8, 9+14, 11+12,
   13+15. Fifteen readers was rejected as cost without gain.
2. Opus wrote every "what it means".
3. A second pass of three readers re-checked only what design changes rest on: the Google and
   Apple gates, disclosure over time, and fifteen search-only citations. A full second pass was
   rejected; the budget allowed it, but most topics' conclusions didn't hinge on unread sources.
4. Web lift checked first (the diff was exactly the two deny lines) and restored before
   `/archive` (`git checkout`; the deny list ends Artifact, WebFetch, WebSearch again).

**Believed true, turned out wrong or unsupported:**
1. **Mail headers as a cheap sign-up import tier** (decision 30). `gmail.metadata` is a
   restricted scope like full reads, so it needs an annual third-party assessment (≈$500–4,500,
   unverified price) or stays under a 100-user lifetime cap.
2. **Apple as a server track** (decision 29). There is no documented server route to contacts or
   calendar.
3. **"Openness to an AI is highest early"** (decision 29). No study shows it. Disclosure grows
   with trust, and withdrawal follows visible exposure of what's stored.
4. **"Never the same move twice"**. The one direct test found novelty no better than repetition.
5. **Matching technique to diagnosis.** No evidence it helps. PEARL's rule-based arm did no
   better than random; per-person learning won.
6. **A single-user ritual A/B test.** It would be underpowered and confounded.
7. **Satisfaction pairs as evidence of avoidance.** A single forecast gap is expected from bias.
8. **Citations.** The 0.1/1/10 s triple is Nielsen's synthesis, not Miller 1968's. Ned Block's
   Jaynes review located is 1977, not 1981.
9. **The search tool.** It caps each reader at about 20 searches, so many sources are search
   summaries — all marked.

**Recommended changes and the two calls for Mike** are in `docs/research/summary_for_mike_2026-12-14.md`:
1. Pool push outcomes across users (content-free statistics; touches the privacy rulings).
2. The annual Gmail assessment cost, which is fixed, not per user.

**Spend (from the token meter, `scripts/hook_session_tokens.py` totals):**
1. Main session: 1.58M weighted input-equivalent tokens, about $7.90 at Opus $5/MTok.
2. Fourteen readers: 3.33M weighted, about $10 at an assumed Sonnet $3/MTok; the hook records no
   Sonnet rate.
3. Web-search fees (about 260 searches) are on no meter.
4. Total about $18, against the $40–120 budget.

