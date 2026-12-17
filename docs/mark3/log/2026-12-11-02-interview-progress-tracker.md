### 2026-12-11, second (The first interview shows how far along it is — a % per area every fourth question)

**Incoming handoff:** § 12-11 first — agent layer frozen pending the Mirror/Sibling architecture discussion; `6b29a36` and `satisfaction_gap` undeployed; VM at `e0597ed`.

**The need (Mike):** the Goals Interviewer runs long with no sense of how far along it is; users need progress shown every few questions to stay engaged. **Met in code; not yet seen live.**

**What changed (`522d195`, not deployed — Mike is deploying):**
- `core/interview.py` `_progress_line()` adds a **Progress** line to the INTERVIEW COVERAGE block every turn: an overall % and a % per area, each with the number of *other* areas still open — so "71% through your day, 4 other areas to go" is copied, never computed by the model (D3: code owns anything a rule can count).
- Six areas, all read from what is saved: their day (share of day-shape sections set), the people around them (household, ≥1 contact, home address — a third each), goals (long and quarterly horizons — half each), the remembered good period, purpose (mission written), guiding star (prime directive written).
- Every `PROGRESS_EVERY = 4` completed turns, while `active` only, the line ends *Mark progress this turn*. Paused interviews and goal talks never get it.
- `goals_interviewer.md`: one paragraph — open with one line for the area just discussed, figures exactly as given, never on a heavy turn; the "never announce what's coming next" line now excepts it.
- `tests/test_interview_mode.py`: one test (overall/per-area figures, goals at 50% on one horizon, cadence, silence while paused). Suite 22/22.

**Decisions, and options rejected:**
- First version said progress in words only ("a couple of bigger questions still to come", no numbers). **Rejected by Mike** — he wanted a % tracker or a section-by-section one ("75% done with day shape, 4 more subjects to go"). Both are now given.
- Goals were binary at first (one goal = 100%). Fixed by grading by horizon. Rejected: capping at 50% until a second goal (arbitrary). Weekly and daily horizons excluded: they are planning horizons filled after the interview, and counting them would pin every new user at 50%.
- Cadence 4 is a guess; 3 felt chatty, 5 risked feeling absent.

**Believed true, turned out wrong:** this session read `SESSION.md` before § 12-11 first's freeze was committed (`96cda29`, mid-session), so the `goals_interviewer.md` edit was made and committed under the freeze unknowingly. It was Mike's direct request, so it stands as his exception; flagged to him at close. Lesson: in a long session with parallel windows, re-check `git log -3 -- SESSION.md` before an agent-file edit.

**Owed:** after deploy, five turns of a first interview on a test account, saving one quarterly goal — turn 5 opens with a progress line, goals show 50%, turns 1–4 show none.

