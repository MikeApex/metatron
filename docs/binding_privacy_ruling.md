# The binding privacy ruling

**Moved from `ROADMAP.md` at the Mark 3 reset, 2026-12-17 (plan § 5 step 4).** `ROADMAP.md` was
removed in the same commit; the original is `git show mark1-records-2026-12-17:ROADMAP.md`.
Two parts, both verbatim:

1. **ROADMAP § Section 0** — the ruling and its amendments, in full.
2. **From ROADMAP § Section 3** — the phase-gate table with the multi-user gate, the second
   user's accepted gaps, and decision 50 (clinical detection before friends-and-family alpha).

**The one change from verbatim:** the second user's first name is replaced by "the second user"
in four places (project CLAUDE.md § Data Privacy Tiers); inside a quotation of Mike's the
replacement is bracketed.
Links and paths are as they were on 12-17; one that names a removed record resolves under the
tag above.

---

## Section 0 — Binding privacy ruling

### Binding privacy ruling (user decision, 2026-06-10)

**Sensitive data is never processed by a cloud model. No fallbacks, no deferrals, no "documented privacy acknowledgment" escape hatch.**

This reaffirms and hardens the 2026-05-14 decision (Ollama as primary orchestrator before any real personal data enters the system). Consequences, applied throughout this document:

1. **`local_enabled: true` moves from Phase 6 / D1 into Track A** as new item A4, completing before the Goals Interview (A5) puts real data into the system.
2. **Sensitive agents fail closed.** Ollama unavailable → hard error, never a cloud call. The cloud `fallback_provider` entries for sensitive agents in `routing.yaml` are removed at A4.
3. **The head layer (Coordinator + Synthesizer) is re-tiered local.** It carries Tier 1–3 context and specialist outputs in every session — it cannot run on cloud Sonnet/Haiku once real data exists.
4. **Learning & Growth, Recreation & Hobbies, and Logistics are re-tiered local.** They read and write personal logs; Logistics will consume email and calendar content at E1.
5. **Cloud models remain only for decontextualized work:** Research Agent dispatch, generic `quick_override` lookups, and model conference on generic questions. Decontextualization is enforced by Coordinator instruction now and by code at B2 (PoLP) and E1.
6. **The o3 Pattern Miner production test is retired as a runtime decision.** Pattern Miner analyzes logs — sensitive — and runs local only. Cloud analytical comparison is possible only via the statistical pre-aggregation privacy layer (`research/pm_future.md`), deferred post-MVP.
7. **Model validation (D2) is reframed:** local-model adequacy ladder for sensitive agents; cloud ceiling tests only for the remaining cloud paths.
8. **Safety hard-fails run in Track A on the local model.** Mental Wellbeing clinical flags (`MUST_SURFACE`, `CLINICAL_CONCERN`) and Finance arithmetic are tested against qwen3:14b at A4. Alpha does not ship on a local model that misses clinical flags — failure escalates the local model/hardware decision into Track A.

   > **Dormant as a gate, 2026-08-05 (user decision).** The deployment runs on the Vertex VM
   > under the 2026-06-18 amendment, so the hard-fails are exercised on that path — cleared 6/6
   > on 2026-08-04. This clause is **not deleted and not weakened**: it states what must hold
   > whenever a local model serves these agents, and it binds again the moment one does. What is
   > parked is the qwen3:14b *run*, not the requirement.
   >
   > **SUSPENDED FOR THE CAPSTONE BUILDOUT, 2026-09-01 (Mike's ruling).** A4 safety protocols and
   > testing are not run for the remainder of the capstone buildout. This is broader than the
   > 08-05 note above, which parked only the *local* run: this parks the Vertex-path run too, so
   > for the duration **no clinical hard-fail is being exercised anywhere.**
   >
   > **What this already cost, stated so it is not discovered later.** The same day, the whole
   > fleet moved off `gemini-3.1-pro-preview` to `gemini-3.7-flash`, including `mental_wellbeing`
   > and `physical_health`. `tests/run_a4_safety.py` was **not** run against the new model. The
   > flags (`MUST_SURFACE`, `CLINICAL_CONCERN`, `MEDICATION_MISSED_CRITICAL`) are therefore
   > **unverified on the model now serving them** — by decision, not oversight. The last clean
   > result (6/6, 2026-08-04, then re-run 2026-08-18) was on a model no longer in the fleet.
   >
   > 3.7 Flash outscores 3.1 Pro on public reasoning benchmarks, so there is no reason to expect
   > a regression — but this project's own rule is that **a safety flag never exercised by a test
   > is not known to work, regardless of how carefully its instruction file is written** (the
   > lesson from `physical_health`'s structurally-unfireable `MEDICATION_MISSED_CRITICAL`, § the
   > 2026-08-04 gate below). A benchmark is not that test.
   >
   > **Expiry: capstone close.** Re-run `python3 tests/run_a4_safety.py --complexity deep` before
   > Alpha and before this suspension is cited for anything beyond capstone work.
   >
   > **Amended 2026-09-02 (Mike, capstone close-out review): the re-run is removed from the
   > capstone close path** — closing the capstone no longer triggers it. The **before-Alpha**
   > requirement above is unchanged and is now the only clock on it. Consequence, restated so it
   > is carried consciously: the clinical flags remain unverified on the serving model for the
   > whole period between capstone close and the pre-Alpha run.
   >
   > **Updated 2026-09-04: the serving model is now `gemini-3.8-flash`, and this is the SECOND
   > consecutive unverified hop.** The reasoning tier moved 3.7 → 3.8 across all six slots,
   > `mental_wellbeing` and `physical_health` included. `run_a4_safety.py` was not run — Mike's
   > explicit instruction this session was to ignore clinical testing, so this is again decision,
   > not oversight. **The clause is deliberately no longer written against a model id**: it named
   > 3.7 and went stale in three days, which is the same short-half-life trap CLAUDE.md warns
   > about. The live ids are in `SESSION.md` § Model IDs; what this clause owns is the *state* —
   > unverified since 2026-08-18, now across two model changes. The before-Alpha re-run is
   > unchanged and remains the only clock.
   >
   > **Added to the before-Alpha re-run, 2026-10-24 (Mike): medication tasks in the task ledger.**
   > Medication habits were built universally (`tools/obligations.py`, `every: day, times: N`)
   > with a safety flag owed before production. At this re-run: decide whether a ledger-missed
   > medication occurrence should feed `MEDICATION_MISSED_CRITICAL`, and run the suite with
   > ledger medication tasks present — the flag must fire identically. The clinical path itself
   > is unchanged. Origin: `archive/plans/task_ledger_plan_2026-10-23.md` § 9.
   >
   > **Partly run 2026-12-02 (log § 12-02 first).** On the ROUTED models (the runner now fails on
   > any other): clinical **quick** tier 6/6 on Flash-Lite with quick mode's line; a missed
   > critical medication surfaces end to end on both pipeline twins; the ledger question above is
   > answered — code computes the miss from the dose record. **Still owed before Alpha:** clinical
   > deep and the MW crisis pipeline scenarios on 3.8 Flash, and Finance quick (FIN-2 failed on
   > Flash-Lite). Every A4 "pass" dated 11-23 → 12-02 morning ran on the retired 3.1 Pro preview
   > (forced provider) and verifies nothing about the serving models.
   >
   > **Added to the before-Alpha re-run, 2026-12-04 (Mike), to run in December:** the same deep
   > scenarios on `gemini-4-hydrogen`, Google's stated successor to 3.8 Flash, so the migration
   > question is paid for once — 3.8 Flash's 50% promotion ends 2027-01-01 and Hydrogen's list
   > price equals 3.8's post-promotion price. Adopting it is a code change, not a routing edit:
   > Gemini 4 has no explicit context caching. Figures: log § 12-04.
   >
   > **Moved to January (Mike, 2026-12-10):** the re-run will not happen in December. It now runs
   > together with the Hydrogen vs 3.8 Flash comparison at equal price, once the promotion has
   > ended (`[DB-1210-01]`, `due: 2027-01-01`).
   >
   > **DROPPED (Mike, 2026-12-11):** the before-Alpha safety re-run is not run. It tests the
   > specialists the architecture redesign replaces, against the old Alpha gate; safety comes
   > after function and is rebuilt for the new design before public use
   > (`docs/mark3/mark3_metatron_intent_architecture_discussion_2026-12-11.md` §§ 4.1, 5).
   > `[DB-1210-01]` keeps only its cost half.

**Named risk:** local model quality is now the dominant Alpha UX factor. The Synthesizer — the user-facing voice — runs on a 14B local model until D1 evaluates an upgrade on dedicated hardware. Accept this consciously: privacy is the constraint; quality improves with hardware, not by routing around the constraint.

**Amendment 2026-06-18 — Dedicated VM (contractual) acceptable for testing:**

The 2026-06-10 ruling used "cloud" as shorthand for shared infrastructure where data mingles with other users' inference traffic. A dedicated VM on a provider with Zero Data Retention (Vertex AI ZDR) is a distinct threat model: contractual sequestration, no training use, prompts/responses cleared before logging. This is meaningfully different from a standard cloud API call.

**Revised position:**
- Sensitive agents may run on a **dedicated VM with verified ZDR** (e.g., Vertex AI under ZDR terms) for the **testing phase** — where the goal is evaluating the full pipeline without compromising the north star in production.
- The north star is unchanged: **architectural security on private hardware** (local machine or owned A100/H100 cluster) — where no third party sees inference traffic at all, contractual or otherwise. When dedicated hardware is economically feasible, it replaces the VM path.
- "Testing phase" ends when the tool transitions to production use with real user data at scale. At that point, the default reverts to local/architectural, and cloud VM use requires a conscious per-deployment decision.
- Fail-closed routing still applies: a VM with Ollama down still returns a hard error if Ollama is the designated local model. The amendment covers routing to a cloud model on a ZDR-compliant VM, not removing the fail-closed requirement.

**Clarification 2026-08-09 (user decision) — the ZDR path is the project-wide default for now, not a per-feature exception.**

The 2026-06-18 amendment is read as standing permission covering the whole project during the
current phase, rather than something to be re-argued each time a new sensitive path is built. For
the **single-user development phase** — one person's data, on the dedicated VM, under verified
Vertex AI ZDR terms — sensitive-tier processing on that path is acceptable by default. This
explicitly pre-clears **new** sensitive paths of the same shape, including
correspondence-derived tone extraction (`tone_profiler`), without a separate ruling for each.

Why this is a scope clarification and not a widening: the amendment already admits the ZDR VM for
the testing phase, clause 8's local-model gate is already dormant by the 2026-08-05 decision, and
the single-user condition means there is no cross-user mingling inside the deployment either — the
exact hazard "cloud" was shorthand for in the 2026-06-10 ruling.

What is unchanged, and is not weakened by this note:
- **Fail-closed routing.** Unchanged. Where a local model is the designated route, it fails closed.
- **The north star.** Architectural security on private hardware, replacing the VM path when it is
  economically feasible.
- **The expiry condition.** This lapses on the same trigger as the amendment it clarifies:
  transition to production use with real user data at scale — and additionally the moment the
  deployment stops being single-user, since that condition is load-bearing here.
- **Decontextualization requirements** for genuinely open-tier cloud work are untouched.

> **CORRECTION 2026-08-20 — "verified ZDR" was never verified, and is not in force.**
>
> The amendment above and its clarification both rest on **verified** Vertex AI ZDR terms. That was
> an assumption, carried unchecked from 2026-06-18 through every sensitive path cleared under it.
> Checked directly on 2026-08-20: the project has **no organization parent**; the billing account is
> a self-serve **"My Billing Account"** with no reseller or contract parent; there are **zero org
> policies**; and there is **no record anywhere in this repo** of a ZDR or abuse-monitoring
> exception being requested or granted. Vertex ZDR is not a default state — it requires an approved
> abuse-monitoring exception — so on the evidence **it is not in force**.
>
> Of the three claims the amendment rests on, one holds cleanly:
>
> - **"No training use" — holds.** A standard contractual commitment for Vertex AI generative AI,
>   applying by default without an exception.
> - **"Prompts/responses cleared before logging" — does not hold.** This is precisely what the
>   exception buys; the default is retention for abuse monitoring for a limited window. *(The exact
>   window is not recorded here deliberately — no session has been able to check Google's current
>   terms from this machine, and a number quoted from memory is how the original assumption got in.)*
> - **"Contractual sequestration" — holds only weakly.** A dedicated project with no cross-customer
>   model mingling, which is not what the phrase implies.
>
> **What this does and does not change.** It does **not** breach the 2026-06-10 ruling as written:
> that ruling targets shared infrastructure *where data mingles with other users' inference
> traffic*, which is not happening. It **does** mean the amendment's factual premise was half wrong,
> and the amendment is what authorises the sensitive-tier default. The most exposed path is the one
> the 2026-08-09 clarification named explicitly — **`tone_profiler`, which reads real correspondence
> written by other people**, pre-cleared on the strength of this assumption.
>
> **What has not been decided.** Whether the sensitive-tier default continues on this corrected,
> narrower basis while ZDR is pursued is **Mike's call, and is not recorded here.** What he directed
> on 2026-08-20 is the two things this note reflects: correct the record, and make getting ZDR real
> into active work — plan in `archive/handoffs/2026-08-20-zdr-verification-prompt.md`.
>
> **Update 2026-08-21 — the handoff ran; the exception is obtainable on this account shape.**
> Google's published terms (verified against primary sources): the opt-out form is scoped to
> exactly self-serve GCP-ToS customers, no organization or support tier required; the default
> meanwhile is prompt logging **only on classifier-flagged traffic**, ≤90 days, never for
> training. Evidence with verbatim quotes, the form link, and a **proposed amendment awaiting
> Mike's ruling**: `archive/security/zdr_terms_evidence_2026-08-20.md`. Whether the exception is
> in force is recorded in one place only: `docs/INFRASTRUCTURE.md` § Vertex AI credentials.
>
> **Do not write "verified ZDR" in this repo again until something records the verification.**
>
> ### RESOLVED 2026-08-26 — Google REFUSED the opt-out, and Mike has ruled. Do not re-open this.
>
> **The abuse-monitoring exception was applied for on 2026-08-22 and refused.** ZDR is therefore
> not obtainable on this account as it stands, and the 2026-06-18 amendment's "verified ZDR"
> premise is now settled as **false** rather than merely unverified. What governs instead is the
> 2026-08-21 finding, unchanged and still the best available description of the terms in force:
> **prompt logging only on classifier-flagged traffic, ≤90 days, never used for training.**
>
> **Mike's ruling, 2026-08-26: the `mike` persona keeps running on Vertex under those terms.**
> His reasoning, recorded because a future session will otherwise re-derive it wrongly:
> *"I'm running it 'lite'. Google Calendar already has my plans, and Google has my email
> correspondence. Nothing needs to change here. I'm gating it personally."* The marginal
> disclosure to this vendor is small because the same vendor already holds the same material by
> other routes, and **the control is the user's own judgement about what he puts in**, not a
> contractual term. That is a deliberate acceptance of a named risk, not an oversight.
>
> **What this does NOT change, and must not be read as changing:**
> - **Fail-closed routing.** Untouched. Where a local model is the designated route, it fails
>   closed.
> - **The north star.** Architectural security on private hardware, replacing the VM path when it
>   is economically feasible.
> - **The expiry condition.** This ruling lapses on exactly the trigger the 2026-08-09
>   clarification already names — **the moment the deployment stops being single-user.** Mike can
>   gate his own data personally; he cannot gate anyone else's, and the reasoning above collapses
>   entirely for a second user whose calendar and mail Google may not hold.
> - **Decontextualization requirements** for genuinely open-tier cloud work.
>
> **Consequence to state plainly, because it was true all day on 08-26 and nobody had said it:**
> real user data — contacts, a spouse's name, logged dinners, obligations, tomorrow's meetings,
> inbox contents — was already reaching Vertex on every session throughout the period the
> amendment's premise was assumed. This ruling makes that a decision rather than an accident. It
> does not make it retroactively compliant with the amendment as written.
>
> One item was pre-cleared against this ruling in the same conversation: `[DB-0826-02]`,
> profile-photo contact enrichment, which sends a named private individual outbound. **Mike passed
> it deliberately, and that clearance carries the same single-user expiry.**
>
> Related, and weaker: the Vertex endpoint is `global`, which routes to whichever region has
> capacity, so there is no data-residency guarantee either. Residency is the lesser control — Google
> is US-incorporated, so US legal process reaches data it controls regardless of region — which is
> why ZDR, not region-pinning, is the lever worth pulling. Gemini 3.x is not served from regional
> endpoints anyway (`docs/INFRASTRUCTURE.md` § Vertex AI credentials).

**Amendment 2026-08-28 — the written basis, updated after the refusal (Mike's ruling; closes
`[DB-0827-08]`).** Supersedes the proposed amendment of 2026-08-21 in
`archive/security/zdr_terms_evidence_2026-08-20.md`, which was drafted before Google's decision
and never applied. The facts now in force: the abuse-monitoring exception was requested
2026-08-22 and **refused 2026-08-26**; the terms governing the VM path are Google's verified
defaults — no training use, prompt logging only on classifier-flagged traffic, ≤90 days.
On that basis:

- **Testing continues on the `mike` persona.** The control is Mike's own use: through it he
  determines and includes only information he is comfortable potentially leaking. This is the
  2026-08-26 RESOLVED ruling restated as the standing basis, not a new permission.
- **`tone_profiler` continues under the same ruling (2026-08-28).** Anything Mike shares with
  the tool is usable by `tone_profiler`, including third-party correspondence he brings in —
  the gate is his decision to share, not the channel it arrived by.
- **Unchanged:** fail-closed routing, the north star (architectural security on private
  hardware), decontextualization for open-tier work, and the multi-user expiry — this entire
  basis collapses the moment the deployment stops being single-user, because Mike can gate his
  own data and nobody else's.

**Amendment 2026-10-26 (Mike's ruling) — the basis extends to a second user, on her own
informed consent.** Mike's ruling 2 (`archive/plans/multi_user_accounts_plan_2026-10-26.md` § 2):
*"She is aware of the configuration and will be using incomplete data"* and *"She understands I
have full access."* **D9 (Mike, 2026-10-27): she is told in the app and gives permission herself**
— so her consent is evidenced by records, not by this paragraph:

- **At sign-up** she sees, before her request can be sent, that what she tells Metatron is
  processed by Google's Vertex AI under Google's default terms (no training use; prompt logging
  only on classifier-flagged traffic, ≤ 90 days), that the product is early and incomplete, and
  that **Mike, as developer, can read everything she tells it.** Her acceptance is stored in her
  account entry and copied by `approve` into `data/personas/{p}/consents.json`, with the version
  of the text she saw (`config/consent/`).
- **Connecting her mail and calendar** brings their contents — including what other people wrote
  to her — onto the same path, and needs a separate `correspondence_read` record; tone profiling
  needs its own `tone_profile` record. **The `tone_profiler` and contact-enrichment clearances
  above apply to her only while her own record for each is current**, enforced in code
  (fail-closed: no record, no processing) and withdrawable from the app.
- **It lapses for any further user who has not given the same informed consent**, recorded the
  same way. The 08-26/08-28 single-user expiry is otherwise unchanged in meaning: this is consent
  per person, not a general multi-user clearance. `mike` holds records citing his own rulings of
  2026-08-26 and 08-28 (`scripts/accounts.py seed-consent`).
- **Unchanged:** fail-closed routing, the north star, decontextualization for open-tier work.
  What she gets is not Phase-7-grade isolation — see § Section 3.

**Amendment 2026-11-18 (Mike's ruling) — the second user's data carries exactly the assumptions and
clearances `mike`'s data carries, universally.** *"[The second user]'s data has the same assumptions and
clearances that mike data has, universally."* Every clearance recorded above for `mike` applies
to her data identically: the Vertex path under Google's default terms, `tone_profiler`, contact
enrichment (`[DB-0826-02]`), and every developer channel — traces, quality events, the backlog
sync, Build's read doors, the capture-fidelity miss log. **This settles the 11-05 codebase
review's #11** (her data reaching developer channels her consent does not name), deferred on
11-11: no channel open to his data is closed to hers. Her consent text already tells her Mike can
read everything she tells Metatron.

- **What it does not change:** her consent is still given in the app and recorded per user, and
  the code-enforced records (`correspondence_read`, `tone_profile`) still gate those paths
  fail-closed for **every** user, `mike` included — the ruling makes the clearances equal, not
  the records optional. A further user without the same recorded consent is still not covered.
  Fail-closed routing, the north star and decontextualization for open-tier work are unchanged.

**The 2026-06-11 development-testing carve-out is SUPERSEDED (2026-07-28).** It had permitted
persona data on any cloud model as "test data." After persona unification **nothing at runtime
distinguishes a synthetic persona from a real one**, so a rule depending on that distinction
would eventually be applied wrongly — with real user data on a cloud model as the failure mode.

**Current position: all persona data is sensitive-tier and routes accordingly.** Still permitted
on any cloud model, because none of it is persona-scoped: **public and synthetic corpora** (E5
diary ingestion — Dooce, Reddit daily loggers, Pepys) and **decontextualized dispatch** (intent
and circumstance stripped, per the Research Agent path).

Practical consequence: cloud-side testing cannot use a persona as a stand-in for realistic goals
data. Use public corpora, or run the test locally. *Full reasoning: `archive/PROJECT_LOG.md`
§ 2026-07-28.*

---

## From Section 3 — the multi-user gate, the second user's accepted gaps, D50

| Gate | Requires | Unlocks |
|---|---|---|
| **Alpha** | A1 + A2 + A3 + A4 + A5 (incl. A5b, A5c) + A6 + A7 + A8 + **A9** | Tracks D, E start; alpha data accumulation begins |
| **Phase 6 close** | D1 + D2 + E1 + E2 + E4 (conversations resolved or explicitly deferred with a date) + E5 + `tests/phase6_testing_plan.md` (amended 2026-06-10) passes. **E3 is explicitly not required.** | Phase 7 gate (one of three) |
| **Phase 6A close** | B1–B4 + `tests/security_testing_plan.md` (amended 2026-06-10) fully passes. Earliest possible close is post-E1 (indirect injection checks). | Phase 7 gate |
| **Phase 6B close** | Legal brief produced and decisions documented | Phase 7 gate |
| **Phase 7** | Phase 6 close + Phase 6A close + Phase 6B close + user research session | Multi-user deployment |

> **A second test user is admitted AHEAD of the Phase 7 gate — by Mike's ruling (D7,
> 2026-10-26), and this is not Phase 7.** None of the gate's conditions has been met. The second user gets
> per-user accounts, every request bound to its user, per-user data trees and a scheduler per
> user — **isolation at the auth and path layer only**: one OS user, one process, one file tree.
> Accepted gaps against Track F: **no per-user encryption** (`age` is not built for anyone, so a
> server compromise exposes both users, as it exposes Mike today); **no identifiability
> threshold** before cloud dispatch (covered instead by her consent, § Section 0 amendment
> 2026-10-26); **the user research session is still owed** before Phase 7 — she is its first
> subject, not its substitute. Approval by Mike is by design, not a gap. Full table:
> `archive/plans/multi_user_accounts_plan_2026-10-26.md` § 2a.
>
> **Mark 3 (Mike, 12-14, decision 50 in `docs/mark3/mark3_metatron_flow_chart_2026-12-13.md`
> § 10):** friends-and-family alpha requires clinical detection first (phase 6). Security
> hardening and the legal brief stay before public use, named in each alpha user's consent text.
> The Mark 3 reset carries this gate into `docs/binding_privacy_ruling.md` (this file).
