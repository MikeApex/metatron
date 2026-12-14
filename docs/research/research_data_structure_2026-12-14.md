# Topic 1 — Data structure precedent (Mark 3 literature research, 2026-12-14)

> Part of the [Mark 3 research depository](README.md). Evidence gathered by a Sonnet 5.5 reader;
> synthesis and design reading by Opus 5.5. A source marked **read** was fetched; **search only**
> rests on a search-engine summary and should be checked before it carries a decision.
> Bears on: decisions 1 and 18–22 of the Mark 3 design (the input journal, one database per user,
> provenance, core kinds and tags, the "no link, no row" gate, the user's own cuts).

## What the evidence says, and how strong it is

1. **Lists as views is standard practice.** Virtual views are always fresh and cost a recompute;
   materialised views are fast and go stale. Textbook-level, uncontested. Nothing was found on
   a kept list that mixes a stored query with hand curation.
2. **Event sourcing (an append-only log from which every store is rebuilt) has two known costs.**
   An interview study of 25 engineers (Overeem et al. 2021, read, not replicated) found that
   changing the record format over time is the most-cited difficulty, and that rebuilds get slow.
   Four of the 25 raised the conflict with deleting personal data. Practitioners answer it with
   crypto-shredding (encrypt per item, delete the key) or by keeping personal data out of the log.
   That evidence is blogs and forums, partly written by vendors.
3. **Extracted memory loses information.** LongMemEval shows about a 30% accuracy loss across
   long interactions. One preprint found that a single extraction pass cut QA accuracy from 74% to
   51%. The verbatim record holds answers that the extracted store drops. These are benchmarks,
   moderate strength.
4. **Entity resolution is a long-standing hard problem, and LLMs are now competitive at it.**
   Zero-shot GPT-4 roughly matches fine-tuned matchers on product and bibliographic benchmarks
   (Peeters & Bizer). It is prompt-sensitive, and nothing has been measured on personal contacts
   or mail. Human review of uncertain matches is standard practice. Common names are a known
   failure point.
5. **SKOS is the existing practice for synonymous labels.** Each concept takes one preferred label
   per language, any number of alternative labels, and hidden labels for misspellings. It is a W3C
   standard (read). It defines the model, not a workflow for reconciling labels.
6. **Tag agreement is low between people and converges only across many users.** Inter-tagger
   agreement runs 3–30%. Per-item tag proportions stabilise through imitation across many users.
   One person's vocabulary keeps growing. Synonym detection by co-occurrence needs many-user data.
   The evidence is observational, from several studies.
7. **People prefer folders to tags for their own material** (Bergman & Whittaker; search only).
8. **Personal knowledge graph research names the open problems:** filling the graph is limited by
   a fixed schema, provenance metadata can outgrow the data it describes, facts conflict, and
   admin tooling gets neglected (Skjæveland, Balog et al. 2024 survey, read).
9. **Wikidata's class hierarchy is inconsistent** (thousands of ordering conflicts). YAGO 4 dropped
   it in favour of schema.org's simpler taxonomy. No study compares a few core types plus tags
   against rich types.

## What it means for Mark 3

1. **Decision 18 (one SQLite database per user; a list is a named view, not a store): confirmed.**
   A per-user file also makes deleting a whole user trivial, which matters given finding 2.
2. **Decision 1 (every input journalled verbatim, append-only; every store rebuildable from it):
   confirmed in purpose, but it needs two changes.**
   1. **Journal the writes as well as the inputs.** Rebuilding by re-running a model's extraction
      will not reproduce the same rows. So "rebuildable" should mean replaying capture's recorded
      writes. Re-extracting from the verbatim inputs then becomes the separate, priced backfill
      that decision 21 already describes. Finding 3 is also why the verbatim journal is worth
      keeping alongside extracted facts.
   2. **Design per-item erasure in now.** A journal of every input is a store of personal data.
      "Forget that" and account deletion must reach it. Recommended: a redaction tombstone per
      journal entry, or a key per entry so deleting the key deletes the content, with rebuilds
      replaying the journal as redacted. Version the journal's record format from day one; that
      is the cheapest answer to the schema-change cost. **Pending expert review** (privacy
      engineering and data-protection law).
3. **Decision 19 (every fact records its source kind and when last confirmed): confirmed.** Keep
   provenance coarse — source kind, journal id, last-confirmed date — not full PROV graphs. The
   survey's warning that provenance outgrows data is the reason.
4. **Decision 20 (few core kinds; everything finer is a tag; synonymous tags reconciled from
   existing practice): the practice exists, but the workflow is open.**
   1. Adopt the SKOS shape for the tag table: concept id, one preferred label, alternative
      labels, hidden labels, and optionally a broader concept.
   2. Reconcile across users with one shared concept vocabulary maintained centrally (a Builder
      knowledge job), into which each user's words map as alternative labels.
   3. A model proposes merges and a person confirms them.
   4. Per finding 7, tags should be the system's bookkeeping, never something the user has to
      tend. A user's own tag is just an alternative label the user happened to coin.
   5. Two parts are **pending expert review** (information science / thesaurus practice): the
      cross-user vocabulary and the merge-confirmation step.
5. **Decision 21's gate ("no link, no row" — save only what links to something in a cut): open,
   with a caution.**
   1. The gate makes entity resolution decide whether any fact is saved at all.
   2. The PKG survey lists schema-limited population as a known weakness.
   3. Decision 22's own cuts (worldview, preferences, life story) give most remarks about the
      user's own life a target, which softens this.
   4. Recommended: have the replay test count the facts the gate would reject, so the loss is
      measured rather than assumed.
6. **Entity resolution as the hard part: confirmed.** The recommended pipeline:
   1. Code matches exact keys (email, phone).
   2. A model judges fuzzy candidates.
   3. The user confirms uncertain merges.
   4. Merges are reversible; this matches the standing archive-on-merge rule.
   5. Accuracy is measured on a labelled set drawn from real data before capture relies on it.
7. **"Making a list is a model call — keep it or rebuild on demand?": open.** Nothing in the
   literature settles it. Recommended: store the query plus the snapshot the user has seen,
   because model output varies and a list the user has looked at should not silently change.
   Rebuild when asked or when the cut's data changes.

## Questions to put to an expert

1. For a per-user store with an append-only journal, does a per-entry tombstone or crypto-shredding
   satisfy erasure duties, and what must a rebuild do with redacted entries? (privacy engineer)
2. How should a shared concept vocabulary be maintained when many users coin their own labels —
   who decides merges, and how are bad merges undone? (thesaurus / knowledge-organisation expert)
3. What accuracy should a contacts-mail-calendar entity matcher reach before its merges are
   automatic, and how large a labelled set proves it? (record-linkage expert)

## Reader's evidence notes (verbatim from the reader, 2026-12-14)

*The reader's own notes, kept whole so no detail is lost in synthesis. Where they and the sections above differ, the sections above are the considered reading; where a second-pass verification corrected a figure, the correction is noted above.*

### Key findings

1. **Event sourcing's hardest practical problem is schema evolution, and its documented conflict with erasure is real.** An interview study (25 engineers, 22 interviews, 19 systems analysed in depth) names system/schema evolution as the most-cited difficulty. Five tactics, with engineer counts: versioned events 2, weak schema 11, upcasting 12, in-place transformation 5, copy-and-transform 14. Drawbacks: upcasters accumulate and slow loading; in-place transformation breaks immutability and the audit trail; copy-and-transform is slow on large stores. Rebuilding projections was slow for 10 engineers. Privacy/GDPR deletion conflict was raised by 4, who separated personal data from events, anonymised it, or removed it. Strength: qualitative grounded-theory interview study, volunteer sample, the authors disclaim generalisation. Peer-reviewed (J. Systems & Software 2021). No replication found. Source: Overeem et al. 2021 (read, ar5iv version).

2. **Crypto-shredding and "keep personal data out of the log" are the practitioner answers to append-only vs deletion.** Strength: practitioner blogs and forum threads, some from vendors; whether they satisfy GDPR is a legal question the sources do not settle. Pseudonymisation costs replayability for rules that depend on the personal data. The boundary only holds if personal data never leaks into logs, analytics or search indexes. Search result only (dev.to, JAX London, nexocode, Axon forum). A journal of every user input, which is the design under review, is by construction a store of personal data, so this applies in full.

3. **Materialised views buy read speed at the cost of staleness and maintenance; virtual views are always fresh but recompute each time.** Incremental view maintenance works only for restricted query classes (select-project-join plus some aggregates). Strength: database theory and textbook-level consensus (Berkeley monograph; Olteanu 2024 overview). Not contested. Search result only. No evidence found about smart folders or smart playlists specifically (search budget ran out).

4. **LLM entity matching: zero-shot GPT-4 roughly matches fine-tuned small matchers on product and bibliographic benchmarks, but does not beat them everywhere.** F1 (GPT-4 zero-shot vs Ditto vs RoBERTa): WDC Products 89.6 / 84.9 / 77.5; Abt-Buy 95.8 / 91.3 / 91.2; Walmart-Amazon 89.7 / 86.4 / 87.0; Amazon-Google 76.4 / 80.1 / 79.3; DBLP-ACM 98.4 / 99.0 / 99.1; DBLP-Scholar 89.8 / 94.3 / 93.9. Also: no single best prompt, high variance across prompt wordings, test sets down-sampled to about 1,250 pairs, fine-tuning an LLM helped within-domain but hurt cross-domain generalisation for open models. Strength: benchmark, one group (Peeters and Bizer), figures read from v4 (2024). Caveat: these are product and bibliographic records, not personal contacts, email and calendar mentions; no personal-data benchmark was found. Source: arXiv 2310.11244 (read).

5. **Fellegi–Sunter is the classic framework and has known weaknesses that bear on person names.** The decision rule is optimal only for fixed error bounds and only if the parameter estimates are accurate. Conditional independence between fields is often violated. A 2026 preprint on a voter registry reports name agreement over-weighted for common names, and name-embedding models narrowed some disparities at the cost of more false matches. Strength: theory plus one preprint (provisional). Search result only. I did not find a study that benchmarks false-merge rates for person names across contacts, email and calendar.

6. **Human-in-the-loop is standard in entity resolution research, not an add-on.** Active learning (uncertainty sampling, committee-based), interactive deduplication (Sarawagi and Bhamidipaty 2002), risk-based selection (reported better than active learning at equal human budget, 2018 paper), and contradiction-driven review (2025). Uncertainty sampling by entropy alone can skew toward negatives and hurt recall. Strength: multiple papers, no single consensus method. Search result only. Consumer practice: Google Contacts offers merge suggestions the user confirms; Proton lets the user pick which addresses to keep (vendor docs, search result only). Evidence about how often users get merge suggestions wrong is missing.

7. **Collaborative tag streams converge in relative proportions, but this is a finding about crowds on shared items, not about one person's vocabulary.** Golder and Huberman: "remarkable stability in the relative proportions of tags within a given url", explained by imitation plus shared knowledge. Follow-ups: stability varies by system (Halpin-style semantic-stability work, arXiv 1311.1162); Kipp's four-year study of 63 documents found fluctuation with "islands of stability", and cites inter-indexer pairwise agreement of 3% to 30%. Strength: observational on Delicious-style systems, replicated in several systems, but the stability depends on tag suggestion and imitation. Read (abstract only) for Golder and Huberman; the rest search result only.

8. **Individual tag vocabularies keep growing slowly while the frequencies of tags already in use stabilise quickly.** Santos-Neto et al. (three tagging systems): vocabulary growth rate falls early, stabilises, and rises again for older users; relative tag frequency converges quickly in a user's lifetime. I could not find a study that measures one user's consistency on the same item across years. The PDF fetch failed; this is from a search snippet. Strength: observational, small body of work, search result only.

9. **Synonym detection among tags is feasible but task-dependent and unevaluated in a standard way.** Cattuto et al. (del.icio.us tags mapped to WordNet): cosine similarity was best for synonym discovery, different measures suit different tasks. Eynard et al.: performance depends on tag popularity, language, multi-word tags. A technical report argues the field lacks a formal evaluation methodology. Benz and Stumme: preprocess to group synonyms and count meanings before ontology learning. Strength: benchmark-style, several groups, contested on method. Search result only. All of it works from co-occurrence over many users and many items; per-user data would be thin.

10. **SKOS defines the reconciliation vocabulary, and the spec is the only source I read for it.** One prefLabel per language per concept; prefLabel, altLabel and hiddenLabel are pairwise disjoint; hiddenLabel is for search (for example misspellings) and is not shown. The spec says usage conventions for labels are out of scope, so it gives no workflow for who decides that two tags are one concept. Strength: W3C Recommendation (standard). Read (first 100,000 characters). I found no study of how SKOS or "tag gardening" operates in practice for personal or crowd tags (search budget ran out before I could try).

11. **Personal knowledge graph research names the open problems rather than reporting a working precedent.** Survey (Skjæveland, Balog et al.): population is mostly limited to a predetermined schema; few papers cover inserting extracted facts; synchronising back to private sources is hard; provenance and confidence metadata are needed and may exceed the data itself in size; inconsistent facts are poorly handled by standard OWL reasoning; owners lack technical expertise so data-management details must be hidden; admin interfaces are largely neglected. NEPOMUK synchronisation covered only resources shared in a closed group. Strength: survey and position paper; opinion-level for failure reasons (the survey does not claim why earlier systems failed). Read (survey, first 100,000 characters). Balog and Kenter 2019 itself: abstract and metadata only.

12. **Semantic desktop (gnowsis, NEPOMUK) evidence is thin and mostly from the builders.** Gnowsis papers report lessons from building and continuous evaluation; a long-term study followed users and re-tested two continuing users after 22 months; the project ended in 2008. Strength: small-n case studies by the builders, search result only. No adoption retrospective found. The Voit/Andrews/Slany paper "Why PIM technologies are not widespread" would be the direct source, but it returned 403.

13. **Users prefer folders to tags for personal material, and search is a last resort.** Bergman and Whittaker report a persistent folder preference, a later study found strong preference for folders over tags, and argue that methods that work for public information do not work as well for personal information. Almost 40% of email folders hold 2 or fewer items (Whittaker and Sidner 1996). Strength: observational studies, repeated by the same group; the book was not read. Search result only. This is evidence about people filing things by hand, which is not the case where a model assigns tags, so it bears less on the design than on any user-facing tag editing.

14. **LLM extraction of facts from conversation: gains on benchmarks are mostly vendor- or author-reported, and update/deletion handling is the weak spot.** LongMemEval (ICLR 2025, 500 questions, five abilities): commercial assistants and long-context LLMs lose about 30% accuracy on sustained interactions; session decomposition and fact-augmented key expansion help. Mem0 (arXiv 2504.19413): about 26% relative gain in LLM-judge score over OpenAI's memory, about 91% lower p95 latency and over 90% fewer tokens than full context; graph variant adds about 2%. Later Mem0 LoCoMo scores (91.6, 92.5) are vendor-reported and not comparable across versions. One extraction pass cut memory size from 157K to 12.79K tokens but dropped QA accuracy from 74.13% to 50.66% (ProMem preprint, search snippet). Benchmarks reward inclusion, not penalising use of obsolete facts (Memora), and no prior benchmark scored cascade, absence and deletion (MEME). Strength: benchmark plus preprints; mixed independence; the newest ones are unreviewed. Read: LongMemEval and Mem0 abstracts. Others search result only.

15. **PROV gives a generic vocabulary for provenance but nothing about confidence or "last confirmed".** PROV-O (W3C Recommendation, 30 April 2013): Entity, Activity, Agent; wasDerivedFrom; lightweight, adopt only the parts you need. Strength: standard. Search result only. The PKG survey says rich provenance (where, when, how, who holds it true) lets services prefer an explicit statement over an inferred one, which is the same distinction as "stated vs inferred". I found no evidence on how often users re-confirm facts or on decay of stored personal facts.

16. **Type systems: Wikidata's class hierarchy is unreliable as a schema; schema.org is adopted but its critiques were not found.** Wikidata: counts show thousands of classes with conflicting orders (for example 3,159 third-order classes also second-order; 6,379 classes with no fixed order; edits did not clearly improve some counts); 87.5% of 17,819 classes in multi-level taxonomies were flagged in an earlier study. YAGO 4 used schema.org's taxonomy over Wikidata instances and "abandoned nearly the entire class taxonomy of Wikidata". Schema.org: 31.3% of 10 billion sampled pages carry markup (Guha, Brickley, Macbeth 2016, snippet only; the full article fetch returned 403). Strength: Wikidata figures are observational counts from the dump (read, arXiv 2411.15550); schema.org adoption is the authors' own figure. I found no source on "few core types plus tags vs rich types" as such, so that question is unanswered by evidence.

### The reader's reading against the design (letters refer to the assumptions in its brief; superseded by "What it means for Mark 3")

**A. One SQLite database per user; a list is a named query built on demand; a kept list stores query plus curation.**
Supports: virtual views are the standard cheap, always-fresh option, and personal-scale data is small enough that recompute cost is unlikely to dominate (inference; no personal-scale benchmark found). Finding 3.
Caveat: a kept list that stores hand curation alongside a query is a hybrid; if the underlying entities are merged or split, curated members need re-pointing. No source addresses this. Silent.

**B. Few core kinds, finer ones as tags, user-added tags, reconciliation by existing practice.**
Partly supports: schema.org's and SKOS's existence shows the field's answer to synonymy is a label model (prefLabel, altLabel, hiddenLabel), not an invented scheme (finding 10). Folksonomy convergence (7) and slow individual vocabulary growth (8) suggest a single user's tag set stabilises.
Contradicts or complicates: convergence evidence is about many users on shared items; inter-tagger agreement was only 3% to 30% (7); synonym detection leans on co-occurrence across many users and tuned per tag type (9), which gives little signal inside one user's data; SKOS gives the data model but no workflow for deciding that two tags are one concept (10). Cross-user reconciliation therefore has no off-the-shelf evidence-based method found here. Tag-gardening practice and few-core-types-versus-rich-types are unanswered (searches ran out).

**C. Every fact records provenance (stated, inferred, imported, observed) and when last confirmed.**
Supports: PKG survey says provenance is needed, lets a service prefer an explicit over an inferred statement, and may exceed the data in size (11, 15). PROV supplies terms for source and derivation (15).
Silent: nothing found on "when last confirmed", staleness decay, or cost of storing per-fact metadata beyond the survey's remark.

**D. Append-only input journal; every store is a rebuildable view.**
Supports: rebuildability is the core benefit (1).
Contradicts or warns: schema evolution is the most cited difficulty (1); slow projection rebuilds (10 of 25 engineers); erasure conflicts with immutability, and the practical fixes are crypto-shredding or keeping personal data out of events (1, 2). A journal of every user input is all personal data. Another consequence: a rebuild that re-runs an LLM extraction will not reproduce earlier results unless extractions are themselves recorded as events (inference from the benchmark finding that no single prompt is stable, 4; not a sourced claim about event sourcing).

**E. Same person, place or event across sources is the hardest part.**
Supports: it is a long-standing research problem with a 1969 theoretical framework and many failure modes (5), common-name over-weighting (5), and the PKG survey lists entity linking and population as open (11). LLM matchers are competitive with fine-tuned ones on products and bibliographic data (4) but no personal-data benchmark was found, so the real accuracy for contact, email and calendar mentions is unmeasured here. Human confirmation loops are standard in the research literature (6).

**F. "No link, no row": save a fact only if it links to an entity in a known category; remarks stay in the journal.**
Silent to mixed. PKG survey: population is typically limited to a predetermined schema, so facts that do not fit are dropped or unsolved (11). This is the same trade as F makes, so there is precedent for the constraint but no evidence on how much information it loses. Extraction evidence (14): one-pass extraction lost a large share of QA accuracy, which suggests the cost of discarding is real but that finding is about summarisation, not about entity linking. The rule also makes E (entity resolution) a gate for saving any fact: a wrong or failed link either blocks or misfiles the fact.

**G. Building a list is a model call; stored vs rebuilt undecided.**
Silent on the model-call case. The view literature (3) assumes deterministic queries; a model-built list can give different results on repeat runs (prompt sensitivity, 4), which is an argument for storing the result at least when the user has seen or edited it. This is inference, not sourced.

### The reader's questions for an expert

1. Is crypto-shredding of a per-user journal key accepted as erasure under GDPR in practice, and what happens to derived stores that already hold the data?
2. What is the false-merge rate of an LLM matcher on personal data (contacts, email headers, calendar attendees, free-text mentions), and where should the confirm-before-merge threshold sit? Nobody has published this that I could find.
3. Is there an established workflow for cross-user tag reconciliation that preserves each user's own labels (for example a shared concept layer with per-user altLabels)?
4. How should re-running extraction from the journal be made reproducible when the extractor model changes (store extraction outputs as events, or accept drift)?
5. For a per-user store of this size, is any materialisation needed at all?

## Sources

| Citation | Link | Open access? | Read or search-only | Takeaway |
|---|---|---|---|---|
| Balog, Kenter. Personal Knowledge Graphs: A Research Agenda. ICTIR 2019 | https://research.google/pubs/personal-knowledge-graphs-a-research-agenda/ | abstract yes | search result only | Position paper; PKGs cover entities personal to the user, many not globally important |
| Skjæveland, Balog et al. An Ecosystem for Personal Knowledge Graphs: A Survey and Research Roadmap (AI Open 2024) | https://arxiv.org/html/2304.09572v2 | yes | read (first 100k characters) | Open problems: population, provenance, inconsistency, admin tooling; NEPOMUK sync limited |
| Sauermann et al. Semantic Desktop 2.0: The Gnowsis Experience (ISWC 2006); Sauermann PhD thesis 2009 | https://av.dfki.de/publications/semantic-desktop-2-0-the-gnowsis-experience/ | partly | search result only | Builder-reported lessons; project ended 2008 |
| Golder, Huberman. Usage patterns of collaborative tagging systems (J. Information Science 2006) | https://arxiv.org/abs/cs/0508082 | yes | read (abstract) | Stable relative tag proportions per URL, explained by imitation plus shared knowledge |
| Semantic Stability in Social Tagging Streams | https://arxiv.org/pdf/1311.1162 | yes | search result only | Stabilisation varies by system |
| Santos-Neto et al. Reuse, Temporal Dynamics, Interest Sharing, and Collaboration in Social Tagging Systems | https://arxiv.org/pdf/1301.6191 | yes | search result only (PDF fetch unreadable) | Individual vocabulary grows slowly; tag frequencies converge fast |
| Kipp. Four-year study of URL tagging on delicious (cited via search summary) | https://journals.lib.washington.edu/index.php/acro/article/view/12491/10990 | yes | search result only | Fluctuation with islands of stability; inter-tagger agreement 3% to 30% |
| Cattuto et al. Semantic Analysis of Tag Similarity Measures in Collaborative Tagging Systems | https://arxiv.org/abs/0805.2045 | yes | search result only | Cosine best for synonym discovery; measures are task-specific |
| Eynard, Dattolo et al. synonym detection in tagging (Software: Practice and Experience 2013) | https://sasweb.uniud.it/papers/2013-eynard-dattolo-spe.pdf | yes | search result only | Synonym detection quality depends on tag properties |
| W3C. SKOS Reference | https://www.w3.org/TR/skos-reference/ | yes | read (first 100k chars) | prefLabel/altLabel/hiddenLabel; disjointness; one prefLabel per language |
| W3C. PROV-O | https://w3.org/TR/prov-o/ | yes | search result only | Entity/Activity/Agent; lightweight, adopt parts |
| Peeters, Bizer. Entity Matching using Large Language Models | https://arxiv.org/html/2310.11244v4 | yes | read | Zero-shot GPT-4 competitive with Ditto and RoBERTa on products; prompt-sensitive |
| Fellegi, Sunter 1969 (via Cornell copy) and Winkler | https://cs.cornell.edu/~shmat/courses/cs6434/fellegi-sunter.pdf | yes | search result only | Optimal only under fixed error bounds and accurate estimates; independence assumption often violated |
| Name-agreement disparities in linkage, North Carolina voter registry (2026 preprint) | https://web3.arxiv.org/pdf/2601.07693 | yes | search result only | Common-name over-weighting; embeddings trade disparity for false matches; provisional |
| Heterogeneity in Entity Matching: A Survey and Experimental Analysis (2025) | https://arxiv.org/pdf/2508.08076 | yes | search result only | Section on active learning and interactive matching |
| Overeem, Spoor, Jansen, Hage. An empirical characterization of event sourced systems and their schema evolution (JSS 2021) | https://ar5iv.labs.arxiv.org/html/2104.01146 | yes | read (first 100k chars) | 25 engineers; schema evolution tactics and counts; privacy conflict |
| Event sourcing and GDPR practitioner pieces (dev.to; JAX London; nexocode; Axon forum) | https://dev.to/norbertrosenwinkel/you-cant-delete-an-event-gdpr-says-you-must-crypto-shredding-is-the-truce-26ak | yes | search result only | Crypto-shredding, separating PII; one is vendor-authored |
| Berkeley monograph on materialized views (FnTDB 2012); Olteanu 2024 | https://dsf.berkeley.edu/cs286/papers/mv-fntdb2012.pdf ; https://arxiv.org/pdf/2404.17679 | yes | search result only | Staleness vs maintenance cost; IVM limited to restricted query classes |
| Wu et al. (Class Order Disorder in Wikidata and First Fixes) | https://arxiv.org/html/2411.15550v1 | yes | read | Thousands of class-order conflicts; edits did not clearly fix |
| Guha, Brickley, Macbeth. Schema.org: Evolution of Structured Data on the Web (CACM 2016) | https://queue.acm.org/detail.cfm?id=2857276 | yes | search result only (403) | 31.3% of sampled pages carry markup |
| Mem0 (arXiv 2504.19413) | https://arxiv.org/abs/2504.19413 | yes | read (abstract) | +26% relative over OpenAI memory, large latency and token savings; vendor-authored |
| LongMemEval (ICLR 2025) | https://arxiv.org/abs/2410.10813 | yes | read (abstract) | About 30% accuracy loss across sustained interactions; key-expansion helps |
| Memory-benchmark preprints (Memora, MEME, MERIT, ProMem) | https://arxiv.org/pdf/2604.20006 ; https://arxiv.org/pdf/2601.04463 | yes | search result only | Updates and deletion are under-tested; single-pass extraction lost accuracy; unreviewed |
| Bergman, Whittaker. The Science of Managing Our Digital Stuff (MIT Press 2016) | https://muse.jhu.edu/book/48837 | no | search result only | Folders preferred over tags for personal material |



Sources wanted but not reachable: [sources_wanted_not_accessible_2026-12-14.md](sources_wanted_not_accessible_2026-12-14.md).


