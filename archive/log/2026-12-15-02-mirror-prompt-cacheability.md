### 2026-12-15 (Is Mirror light's prompt cacheable? Its own instructions are not; the per-user prefix is; 3.8 Flash's zero implicit hits are not a size problem)

**Incoming state:** § 12-15 first (`a82baba`): the replay's round 2 had made 3.8 Flash the
sweet spot, and Mike's walkthrough prompt was written. Mike asked whether the light Mirror
prompt was large enough to be cacheable.

**Answer, measured from the replay's counted tokens:**
- **Mirror light's own system prompt** (the constitution plus the draft) is about **3,000
  tokens, below Vertex's 4,096 explicit-cache floor** (trap 6). Alone it would need
  `_pad_for_vertex_cache`.
- **With the user's standing block**, the repeating per-user prefix is about **6,070 tokens
  (Mike) and 5,150 (the second user)**. That is eligible, but needs one cache per user, which
  breaks even for Mike and loses for the second user at her volume. The read-out's "no explicit
  cache for now" stands.
- **Implicit caching is not blocked by size:**
  - Flash-Lite hit on 29 of 167 calls (median about 4,080 tokens cached), on the same prefixes;
  - Hydrogen hit on 3 of 150;
  - **3.8 Flash hit on 0 of 150.**

  Either round 1's alternation of Flash and Hydrogen calls defeated it (Flash-Lite ran back to
  back), or 3.8 Flash does not cache implicitly on `global`.

**Correction to the read-out's wording:** "implicit caching did not fire" was true of Flash and
Hydrogen only, not of the prefix. The read-out now says so.

**Added to Mike's walkthrough, step 2:** five back-to-back Flash calls with the same prefix
(under $0.10) beside the VM latency probe. They decide whether phase 2 arranges Mirror's
prefix for implicit hits or caches it explicitly (plan § 19, call 4). Not run now: it was not
authorised spend.

**Not deployed.** No other change.

