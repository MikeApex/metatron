# Metatron — how the pieces behind Mirror interact (flow chart), 2026-12-13

**What this is.** The flow chart Mike asked for in the architecture discussion (handoff
`archive/handoffs/2026-12-11-architecture-ecosystem-discussion-prompt.md`, goals 1–3). It traces
every input through the code steps and judgement gates to every output, and names the steps the
Book will use. It is a design draft from a discussion, **not a plan**: nothing here is built or
authorised to build. The agreed starting point is
[metatron_intent_architecture_discussion_2026-12-11.md](metatron_intent_architecture_discussion_2026-12-11.md);
§ 9 below lists what the 12-13 discussion added to it.

**Reading the charts.** Mermaid; renders on GitHub, or in VS Code with a Mermaid preview extension.

| Shape | Means |
|---|---|
| rectangle | a code step |
| hexagon | a model call — judgement |
| diamond | a gate code decides |
| cylinder | a store |
| rounded | the user or the outside world — an input or an output |
| dashed line | held, reserved or later — not part of the first build |

**Terms** (aligned with Mike, 12-14 — § 12 has the unit in full):

| Term | What it is |
|---|---|
| **Runtime** | the subject-agnostic machinery in these charts — Mirror, Sibling, capture, intake, agenda builder, scheduler, executors |
| **Area** | a region of a life (health, money, relationships, work …) from the research; the map coverage is measured against; a tag on every record; what the dial is set by |
| **Cut** | a view of the database — universal (people, tasks, places …) or specialty ("scotches tried"); a named query |
| **Unit** (of capability) | one capability, built around a cut or a process, declared by a manifest of ten parts; the runtime loads it; it has no voice and no agenda |
| **Playbook** | a unit's method knowledge — sourced, reviewed, no user content; nested inside units, chosen by situation |
| **Toolbox / move** | every move Mirror can push with: the motivation unit's general moves plus moves other units declare for their subjects; Sibling's evidence step ranks them per user with the motivation unit's code |
| **Dial** | how hard the user wants to be pushed, per area — the user's setting, owned (like the push ledger) by the motivation unit |
| **Register** | the list of units with manifest, version and status (today's `config/build/registry.yaml`) |
| **Builder** | turns a gap into a new or repaired unit; Mike approves; never runs while a user waits |

---

## 1. The pieces, and who reads, writes and triggers what

```mermaid
flowchart LR
  subgraph INPUTS["Inputs"]
    direction TB
    UIN(["User<br/>typed, voice, attachment, tap, card answer"])
    OIN(["Outside<br/>mail, WhatsApp, calendar, phone signals, import"])
    TICK(["Clock<br/>scheduler tick"])
  end

  JRN[("Input journal<br/>every input, verbatim, in arrival order")]
  CAPT{{"Capture<br/>what the user said"}}
  INTK["Intake<br/>classify, extract, file"]
  REC[("The record<br/>by area and kind")]
  OQ[("Open questions")]
  SIB{{"Sibling<br/>observer, no voice"}}
  OBS[("Observations<br/>scored, with evidence")]
  LEDG[("Push ledger")]
  AGB["Agenda builder"]
  AGD[("Agenda<br/>ranked, each with a reason")]
  MH{{"Mirror, heavy<br/>decides and plans"}}
  PLAN[("Plan<br/>Mirror's standing notes")]
  ML{{"Mirror, light<br/>talks"}}
  CLK["Scheduler<br/>the clock"]
  EXE["Executors"]
  MSG(["Mirror message<br/>reply, opening, push"])
  ACT(["Action in the world"])
  RCP(["Receipt or approval card"])

  UIN --> JRN
  OIN --> JRN
  TICK --> CLK
  JRN --> CAPT --> REC
  JRN --> INTK --> REC
  JRN --> ML
  CAPT --> OQ
  REC --> SIB
  LEDG --> SIB
  SIB --> OBS
  SIB --> OQ
  REC --> AGB
  OBS --> AGB
  OQ --> AGB
  AGB --> AGD --> MH
  OBS --> MH
  MH --> PLAN
  PLAN --> ML
  PLAN --> CLK
  CLK --> ML
  ML --> MSG
  ML --> EXE
  MH --> EXE
  INTK --> EXE
  EXE --> ACT
  EXE --> RCP
  EXE --> REC
  EXE --> LEDG

  classDef code fill:#dfe7f2,stroke:#4a6fa5,color:#111
  classDef model fill:#f6e3c4,stroke:#b07a1e,color:#111
  classDef store fill:#e3eedc,stroke:#5b8a3c,color:#111
  classDef world fill:#eeeeee,stroke:#777,color:#111
  class INTK,AGB,CLK,EXE code
  class CAPT,SIB,MH,ML model
  class JRN,REC,OQ,OBS,LEDG,AGD,PLAN store
  class UIN,OIN,TICK,MSG,ACT,RCP world
```

| Piece | Job | Reads | Writes | Triggered by |
|---|---|---|---|---|
| **Input journal** | keeps every input verbatim, append-only; every other store can be rebuilt from it | — | itself | every input |
| **Capture** | the only saver of what the user says; proposes follow-up questions | the user's words, the record, the question sets | the record (through code writers), open questions, a "Noted:" line | every user message |
| **Intake** | every input that is not chat | the input | journal, then the record; agenda events; standing-policy actions | arrival, or a sweep |
| **Sibling** | counts, compares said with done, forms and scores theories, diagnoses and recommends moves, runs the measures | the record, the push ledger, the research playbook | observations, open questions, signals, measures | nightly, weekly, monthly, before a planned push |
| **Agenda builder** (code) | merges everything that could be raised and ranks it | the record, observations, open questions, day plan, research weights, the dial | the agenda | any record change |
| **Mirror, heavy** | turns the agenda into the plan; picks pushes and moves; revises openly | agenda, record, observations, Sibling's evidence, the conversation | the plan; intents; follow-up messages | morning, a flag, an agenda change, a push outcome, a deferral due |
| **Mirror, light** | the voice the user waits for | the plan, an agenda slice, recent turns, record pulls | replies and openings; intents; depth flags; deferrals | a message, or a planned opening |
| **Scheduler** (the clock) | sends planned openings and signals, runs sweeps and background jobs, applies quiet hours, pause and the dial | the plan, calendar, phone signals | openings, signals, sweep results | time |
| **Executors** | carry out intents and standing policies | intents, standing policies | the world; receipts; journal; push ledger | intents, their own schedules |

**One Mirror, two depths.** Heavy and light are one instruction file, one plan, one record and
one voice, called at the depth the moment needs — not two agents.

---

## 2. One conversational turn — before, during and after the call the user waits for

```mermaid
flowchart LR
  USR(["User sends a message"])
  OUT(["Reply"])

  subgraph WAIT["1 · The user waits for these: first words in about 1–2 s"]
    TRN["transcribe<br/>voice only"]
    RCV["receive"]
    JNL["journal"]
    EST{"estimate<br/>none, light or heavy"}
    ASM["assemble<br/>plan, agenda slice,<br/>recent turns, record pulls"]
    RPL{{"reply<br/>Mirror light call"}}
    CHK{"check<br/>narrow safety slot"}
    REL["release<br/>stream to the user"]
    HLD["hold<br/>planned holding line,<br/>tic guard by subject"]
  end

  subgraph PAR["2 · In parallel: nobody waits"]
    SCR{"screen<br/>clinical, code"}
    CAP{{"capture"}}
    APL["apply<br/>code writers"]
    FUP{{"follow_up<br/>next questions"}}
    RSN{{"reason<br/>Mirror heavy call"}}
  end

  subgraph AFTER["3 · After the reply"]
    CMT["commit<br/>validate intents"]
    EXC["execute"]
    RCT["receipt or card"]
    NTE["note<br/>Noted: line, correctable"]
    DEF["defer<br/>open item for the<br/>next heavy call"]
    RVS{{"revise<br/>said openly in a follow-up"}}
    CLN{{"clinical check<br/>background, now"}}
    EOD["clinical check<br/>end of day"]
    TRC["trace"]
  end

  REC[("Record")]
  OQ[("Open questions")]
  PLN[("Plan")]

  USR --> TRN --> RCV --> JNL --> EST --> ASM --> RPL --> CHK --> REL --> OUT
  ASM -.->|no first words by the deadline| HLD -.-> OUT
  JNL --> SCR
  JNL --> CAP
  CAP --> APL --> REC
  CAP --> FUP --> OQ
  EST -->|heavy| RSN
  RPL -->|flags depth| RSN
  SCR -->|explicit disclosure:<br/>crisis line added| REL
  SCR -->|other flag| CLN
  SCR -->|no flag| EOD
  RPL --> CMT --> EXC --> RCT
  RPL -->|defers openly| DEF
  APL --> NTE
  RSN --> PLN
  RSN -->|changes what was said| RVS
  REL --> TRC

  classDef code fill:#dfe7f2,stroke:#4a6fa5,color:#111
  classDef model fill:#f6e3c4,stroke:#b07a1e,color:#111
  classDef store fill:#e3eedc,stroke:#5b8a3c,color:#111
  classDef world fill:#eeeeee,stroke:#777,color:#111
  class TRN,RCV,JNL,EST,ASM,HLD,CHK,REL,APL,SCR,CMT,EXC,RCT,NTE,DEF,TRC,EOD code
  class RPL,CAP,FUP,RSN,RVS,CLN model
  class REC,OQ,PLN store
  class USR,OUT world
```

Notes:
1. **The light call commits by default.** It defers only when the stakes are high and the plan
   does not cover the subject; a deferral is said plainly and becomes an open item code tracks.
2. **The depth estimator errs heavy at first** — too light is caught by the light call's flag and
   by deferral; too heavy only costs money. Calibrated on the replay test.
3. **The clinical screen never holds the user.** Code may add a flag, never clear one. An explicit
   disclosure gets the crisis line in the same reply. The remaining risk — a subtle disclosure with
   no trigger words waits until the end-of-day check — is accepted and goes through the
   designated validation path (hard-fail domain).
4. **Capture runs in parallel**, no longer first with a cap. The replay test decides whether a
   capped wait returns for some turns.
5. **The safety slot is narrow.** Retraction after release is dropped; the failures it caught
   are designed out (actions as intents with code receipts; capture as the only saver).

---

## 3. Inputs that are not chat

```mermaid
flowchart TD
  MAIL(["Mail"])
  WA(["WhatsApp"])
  CAL(["Calendar change"])
  PHN(["Phone signal<br/>location, activity"])
  ATT(["Attachment"])
  IMP(["Account import, bulk"])
  TAP(["Tap or card answer"])

  JNL[("journal<br/>verbatim")]
  CLS{"classify<br/>what it is, who or what it is about"}
  EXT{{"extract<br/>light model, where code cannot"}}
  REC[("Record")]
  NEED{"needs the user?"}
  POL{"standing policy covers it?"}
  EXC["execute"]
  DONE(["Done today view<br/>journaled, reversible"])
  AGB["rank<br/>agenda builder"]
  URG{"worth interrupting now?<br/>rules in § 3a"}
  OPN{{"open<br/>Mirror light call writes it"}}
  GTE{"gate<br/>quiet hours, pause, dial"}
  PUSH(["Push or chat message"])
  LATER["waits for Mirror's next planned moment"]
  CMT["commit"]
  LEDG[("Push ledger")]
  CLK["Scheduler<br/>context for openings"]
  OQ[("Open questions<br/>new people, places, events")]
  SIB["Sibling<br/>evidence, nightly"]

  MAIL --> JNL
  WA --> JNL
  CAL --> JNL
  PHN --> JNL
  ATT --> JNL
  IMP --> JNL
  TAP --> JNL
  JNL --> CLS
  CLS --> EXT --> REC
  CLS --> REC
  CLS -->|tap or card answer| CMT --> EXC
  CLS -->|answers a push| LEDG
  CLS -->|phone signal| CLK
  CLS --> NEED
  NEED -->|no| POL
  POL -->|yes| EXC --> DONE
  POL -->|no| AGB
  NEED -->|yes| AGB
  AGB --> URG
  URG -->|yes| OPN --> GTE --> PUSH
  URG -->|no| LATER
  REC --> OQ
  REC --> SIB

  classDef code fill:#dfe7f2,stroke:#4a6fa5,color:#111
  classDef model fill:#f6e3c4,stroke:#b07a1e,color:#111
  classDef store fill:#e3eedc,stroke:#5b8a3c,color:#111
  classDef world fill:#eeeeee,stroke:#777,color:#111
  class CLS,NEED,POL,EXC,AGB,URG,GTE,LATER,CMT,CLK,SIB code
  class EXT,OPN model
  class JNL,REC,LEDG,OQ store
  class MAIL,WA,CAL,PHN,ATT,IMP,TAP,DONE,PUSH world
```

**Held — the journal is not yet verbatim for every input** (to settle in the data-object topic,
because the save point's replay depends on it): WhatsApp keeps no message text by clean-room
design; mail keeps headers only; attachments are kept 30 days; the calendar is an overwritten
snapshot rather than a series of changes; location is not kept raw; background location (data
objects phase 4) is held.

### 3a. Worth interrupting now? — code rules, to be use-tested

Agreed with Mike 12-13 as the starting rule set. Built from rules Metatron already has
(`config/modules/ranking.yaml`, `config/templates/intake.yaml`, quiet hours in `core/scheduler.py`).
Every value is a per-user starting point, tuned by use. Evaluated when an item arrives or changes and on every tick
for held items, so a held item climbs into an interruption as it nears its must-start. Raises and
protected-time questions go through the same rule and share its cap.

1. **Category** (existing): only action required, correspondence and invitations can interrupt;
   digest and silent categories never do; unclear waits.
2. **A starting grade and shape per category** (new), refined in the background by the task judge
   (existing): action required — major, deadline at the stated date or the implied-promise default
   (3 days quick, 7 effortful); invitation — major from someone close, otherwise minor, a cliff at
   the reply-by date or the event; correspondence — major from someone close, otherwise minor, a
   deadline only if it names a time; bill — major, deadline then building up 0.1 a day; a booking
   changed or cancelled within 48 h — major, a cliff at the booking time; confirmations,
   announcements, promotions and notifications — never.
3. **Is it a must before Mirror's next planned moment?** (existing "must", read in hours, new):
   must-start = due − time needed × (1 + the existing buffer), placed in the user's free blocks
   from today's day plan. Not a must by then → the agenda.
4. **Does its cost of delay beat the cost of breaking in now?** (the existing protected-time rule,
   applied to all time): a cliff counts double before its date (existing). Window costs: family 30,
   rest 18, exercise 12 (existing); ordinary time 10, a focus block 30, mid-conversation 0 — there it
   becomes the next thing raised, not a push (new). Each further break-in on the same kind of window
   costs base × k^1.5, fading with a 3.5-day half-life (existing).
5. **Daily cap** — at most 3 prompts a day started by Metatron (existing); past it, only a severe
   must interrupts, logged in the trace (new).
6. **Quiet hours hold everything** (existing). A severe must due inside them is sent just before
   they start if known by then; one arriving during them waits unless the user has turned on "wake
   me for severe", per user, off by default (new).
7. **Once, unless something changed** — at most 2 raises without news (existing).
8. **One interruption carries everything due** within the same 15 minutes, counted once (new).
9. **Clinical is outside these rules** and always gets through.

Per user: the override file, intake's per-user categories and learned senders, learned lateness,
day shape, protected windows, quiet hours (existing); a category the user keeps letting pass drops
one starting grade, learned the same cautious way as lateness (new). Per domain: the kind of cost,
the shape of delay, the medication lift, and starting-grade rules each area adds for its own items.
A model is involved only to read a due time or a sender's closeness out of a message when code
can't, and in the task judge's background grade.

---

## 4. The clock — what runs when nobody is talking

```mermaid
flowchart TD
  TCK(["tick"])
  DUE{"what is due?"}
  MPL{{"reason<br/>morning planning call, with the day planner's proposal"}}
  PLN[("Plan")]
  G1{"gate<br/>quiet hours, pause, dial, talked recently?"}
  OPN{{"open<br/>Mirror light call: planned wording, fresh facts"}}
  MSG(["Opening message"])
  RESCH["back to the plan<br/>next moment"]
  G2{"gate"}
  SIG["signal<br/>worded in the plan, no model call"]
  MSG2(["Push"])
  RSN{{"reason<br/>heavy call"}}
  SWP["sweep<br/>back burner, neglect clocks, contacts, deadlines"]
  REC[("Record")]
  AGB["rank<br/>agenda builder"]
  NGT["count<br/>Sibling, nightly"]
  EODC{{"clinical check<br/>end of day"}}
  THY{{"theorise, rederive<br/>Sibling, weekly and monthly"}}

  TCK --> DUE
  DUE -->|day boundary| MPL --> PLN
  DUE -->|planned opening| G1
  G1 -->|pass| OPN --> MSG
  G1 -->|blocked| RESCH
  DUE -->|routine signal| G2 --> SIG --> MSG2
  DUE -->|deferral due| RSN
  DUE -->|sweep| SWP --> REC --> AGB
  DUE -->|nightly| NGT
  DUE -->|nightly| EODC
  DUE -->|weekly, monthly| THY
  AGB -->|agenda changed enough| RSN
  RSN --> PLN

  classDef code fill:#dfe7f2,stroke:#4a6fa5,color:#111
  classDef model fill:#f6e3c4,stroke:#b07a1e,color:#111
  classDef store fill:#e3eedc,stroke:#5b8a3c,color:#111
  classDef world fill:#eeeeee,stroke:#777,color:#111
  class DUE,G1,G2,SIG,RESCH,SWP,AGB,NGT code
  class MPL,OPN,RSN,EODC,THY model
  class PLN,REC store
  class TCK,MSG,MSG2 world
```

**No fixed scheduled sessions.** The morning brief, evening close and 10:00 logistics pass
become openings Mirror schedules in its plan, within the user's dial and day shape. The one fixed
point is the morning planning call, which sends nothing by itself. **After implementation, A/B
test** keeping a ritual against openings only: alternating fortnights per user (two users allow
no control group), Sibling comparing reply rate, share of the planned day done, and mood.

---

## 5. Sibling's loop, and how pushes feed back

```mermaid
flowchart TD
  REC[("Record<br/>said, done, mood, sleep, satisfaction pairs, the user's words")]
  LEDG[("Push ledger<br/>each push: area, move, timing, outcome")]
  PB[("Research playbook<br/>diagnosis and techniques, sourced, pending expert review")]
  CNT["count<br/>nightly: said vs done, satisfaction, neglect, trends vs own normal, noise test, falsifier checks"]
  SIGS[("Signals")]
  THY{{"theorise<br/>weekly, model"}}
  NEW["candidate observation<br/>claim, type, evidence rows, what would prove it wrong"]
  SCO{"score<br/>confidence from the counts, capped by how much data"}
  OBS[("Observations<br/>method, goal, state")]
  RDV{{"rederive<br/>monthly, a different model, blind to old views"}}
  CMP{"compare"}
  AGB["rank<br/>agenda builder"]
  EVD["evidence<br/>before a planned push: history, pairs, last 3 days, diagnosis, ranked moves"]
  MH{{"Mirror heavy<br/>picks the move"}}
  PSH(["Push to the user"])
  OUTC["outcome<br/>did it, didn't, pushed back, the reason"]
  USR{"user takes the view on?"}
  GOAL[("Goal in the user's words<br/>now pushable")]
  REJ["kept with the reason<br/>returns only with new evidence"]
  MSR["measure<br/>gap closing, push fading, wellbeing"]

  REC --> CNT
  LEDG --> CNT
  CNT --> SIGS --> THY
  REC --> THY
  THY --> NEW --> SCO --> OBS
  REC --> RDV --> CMP
  OBS --> CMP
  CMP -->|disagree| SCO
  OBS --> AGB
  OBS --> EVD
  PB --> EVD
  LEDG --> EVD
  EVD --> MH --> PSH --> OUTC --> LEDG
  MH -->|raises a goal-type view| USR
  USR -->|yes| GOAL
  USR -->|no| REJ
  CNT --> MSR

  classDef code fill:#dfe7f2,stroke:#4a6fa5,color:#111
  classDef model fill:#f6e3c4,stroke:#b07a1e,color:#111
  classDef store fill:#e3eedc,stroke:#5b8a3c,color:#111
  classDef world fill:#eeeeee,stroke:#777,color:#111
  class CNT,NEW,SCO,CMP,AGB,EVD,OUTC,REJ,MSR code
  class THY,RDV,MH model
  class REC,LEDG,PB,SIGS,OBS,GOAL store
  class PSH,USR world
```

The rules this loop carries:
1. **Three observation types.** *Method* (what works on this user) — Mirror applies it without
   argument. *Goal* (what the user might want) — raised and argued, pushed only once the user takes
   it on. *State* (how the user is doing over weeks) — evidence for pushes and for slow drift.
2. **Sibling diagnoses and recommends; Mirror picks.** Why a behaviour isn't happening (capability,
   opportunity or motivation; avoidance or a real limit), then a few ranked moves from the
   playbook, weighted by the literature at first and by this user's push ledger as it grows.
   Mostly what has worked; sometimes an untried move — that is how "change the move" happens.
3. **Strong opinions, loosely held, by the numbers.** Confidence is computed by code from counts,
   never set by a model, and capped by how much data there is. Evidence against counts as much as
   evidence for. Every observation names what would prove it wrong, and code checks it nightly.
4. **Conclusions are reached.** A rival explanation is carried only while an observation is
   unsettled. Past a settled threshold it stands as a conclusion, rechecked when its
   prove-it-wrong condition fires or on a slow schedule — not re-argued.
5. **Fading follows opportunity, not the calendar.** An observation weakens when its situation
   comes round and does not bear it out. A long-tail observation (the annual tax return, a
   once-a-year visit) holds between occurrences; salience sets how long.
6. **Independence.** Mirror's words never count as evidence — only what the user said and did.
   A claim with no record rows behind it is rejected by code. Mirror cannot edit Sibling's notes;
   it records outcomes and may disagree on the record. Sibling never speaks to the user. Mirror's
   plan holds intentions only; every belief about the user lives in a scored observation.
7. **Today's observations carry forward**, re-scored against the record, not inherited at full
   confidence.
8. **Sibling runs the measures** — the gap closing, the push fading for the same behaviour,
   wellbeing — so it is the part that knows whether Metatron is working for this user.

---

## 6. Curiosity — what Metatron wants to know next

```mermaid
flowchart TD
  QS[("Question sets per kind<br/>person, place, event, feeling, memory, project, area; written blind, offline, in config")]
  SHR(["User shares something<br/>a fact, feeling, reflection, memory, a detail about a person, place or event"])
  CAP{{"capture<br/>saves it"}}
  REC[("Record")]
  FUP{{"follow_up<br/>the kind's set vs the record and the relationship's stage"}}
  THN["thin spots<br/>named often, little known, stale"]
  SIB["Sibling<br/>questions from patterns"]
  MIR["Mirror<br/>what it wished it knew; deferrals"]
  MAP["Area depth<br/>record vs each area's set, research-weighted"]
  OQ[("Open questions<br/>what, why, value, source, ask or observe, status")]
  RNK{"rank<br/>value and salience, less cost, within the dial"}
  WCH["watch<br/>intake or import instead of asking"]
  MH{{"Mirror heavy<br/>puts one or two in the plan"}}
  ML{{"Mirror light<br/>asks inside the user's own thread"}}
  ANS{"answered?"}
  DCL["stays declined"]
  VIEW(["Things I'd like to know<br/>a list the user can see and answer"])

  SHR --> CAP --> REC
  CAP --> FUP
  QS --> FUP
  REC --> THN
  QS --> THN
  QS --> MAP
  REC --> MAP
  FUP --> OQ
  THN --> OQ
  SIB --> OQ
  MIR --> OQ
  MAP --> OQ
  OQ --> RNK
  RNK -->|can be observed| WCH
  RNK --> MH --> ML --> ANS
  ANS -->|yes| CAP
  ANS -->|declined| DCL
  OQ -.->|after the core works| VIEW

  classDef code fill:#dfe7f2,stroke:#4a6fa5,color:#111
  classDef model fill:#f6e3c4,stroke:#b07a1e,color:#111
  classDef store fill:#e3eedc,stroke:#5b8a3c,color:#111
  classDef world fill:#eeeeee,stroke:#777,color:#111
  class THN,SIB,MIR,MAP,RNK,WCH,DCL code
  class CAP,FUP,MH,ML model
  class QS,REC,OQ store
  class SHR,ANS,VIEW world
```

Notes:
1. **The target is a copy of what the user knows**, not what a task needs. A contact left as a name
   and a number leaves out what would let Metatron manage the relationship. Measured on `mike`
   (VM backup, 2026-12-11): 41 contacts; relationship type 85%, notes 70%, occupation 9%, how they
   met 17%, important dates 2%; nothing structured for what is going on in their life or what
   matters to them.
2. **Two steps, as Build's Inquiry and Librarian already split it.** The question set for each kind
   is written without seeing any user's data, so it does not anchor on what is stored; the live
   step compares it with the record.
3. **The stage of the relationship shapes the question** — broad before deep, and something given
   back when something personal is asked. Research item.
4. **In-the-moment curiosity** — asking about what was just said — is the light call's own
   conversational behaviour and needs no machinery. The list is for curiosity that outlives the
   conversation and is ranked by value.
5. **"Amount of data shared" is never a target** (record § 4.4): questions rank by value to the
   user, not by coverage; a declined question stays declined.
6. **The areas come from research, gone into deeply** (Mike, 12-13): both what a good life holds
   and everything a life needs kept running — the admin, money, home and the whole contact
   network, business contacts and acquaintances included, not only family and friends.
   Metatron covers the less desirable areas so the user doesn't have to. Areas have no voice and
   no agenda of their own; only the agenda ranks across them.

---

## 7. Actions

```mermaid
flowchart TD
  INT(["Intent<br/>from Mirror, light or heavy"])
  POL(["Standing policy<br/>admin that doesn't need the user"])
  CMT{"commit<br/>well formed, within policy, not a duplicate"}
  FLT["fault record"]
  IRR{"irreversible, or against the user's wish now?"}
  CRD(["card<br/>approval card"])
  SAID["the user is told it did not happen"]
  EXC["execute<br/>day planner, project planner, mail, calendar, contacts, reminders, lookup"]
  WLD(["Action in the world"])
  RCT["receipt<br/>written by code from the executor's result"]
  USR(["User"])
  JNL[("Journal and record")]
  LEDG[("Push ledger")]
  DONE(["Done today view<br/>reversible"])

  INT --> CMT
  POL --> CMT
  CMT -->|fails| FLT
  CMT --> IRR
  IRR -->|yes| CRD
  CRD -->|approved| EXC
  CRD -->|lapses| SAID
  IRR -->|no| EXC
  EXC --> WLD
  EXC --> RCT --> USR
  EXC --> JNL
  EXC -->|was a push| LEDG
  EXC -->|standing policy| DONE
  EXC -->|fails| FLT

  classDef code fill:#dfe7f2,stroke:#4a6fa5,color:#111
  classDef store fill:#e3eedc,stroke:#5b8a3c,color:#111
  classDef world fill:#eeeeee,stroke:#777,color:#111
  class CMT,FLT,IRR,SAID,EXC,RCT code
  class JNL,LEDG store
  class INT,POL,CRD,WLD,USR,DONE world
```

Mirror has no save tools and claims no action: it emits intents; code carries them out and code
writes the receipt from what actually happened. Push, never block — anything irreversible that
goes against the user's wish in the moment waits for the user's tap.

---

## 8. Every input to every output

| Input | Route | Can reach |
|---|---|---|
| Typed message | the turn (§ 2) | reply; record via capture; open questions; actions (§ 7); later, observations (§ 5) |
| Voice | `transcribe`, then as typed | the same |
| Attachment | journal → `classify` → `extract` (§ 3) | record; an agenda item; a reply if sent in a conversation |
| Tap or card answer | journal → `commit` → `execute` | action; receipt; push ledger outcome |
| Mail | intake (§ 3) | done-today (standing policy); agenda → opening; record |
| WhatsApp | intake (§ 3) | the same as mail |
| Calendar change | intake (§ 3) | record; agenda; context for the clock |
| Phone signal | intake → the clock (§ 3, § 4) | context for openings; record |
| Account import | intake, in bulk | record; open questions shrink; Sibling seeded |
| Clock tick | the clock (§ 4) | openings; signals; sweeps; the plan; Sibling's runs; the end-of-day clinical check |

Every input also writes the journal and a trace, and any failed step writes a fault record.

**Model calls in the design** (estimates from the discussion at 2027 Gemini rates — the replay
test measures them before the design is committed):

| Call | When | User waits? | Rough cost |
|---|---|---|---|
| `reply` (light) | every message and every planned opening | yes | ~$0.009 a call (≈15k tokens, mostly cached) |
| `capture` + `follow_up` | every user message | no | ~$0.001–0.002 |
| `reason` (heavy) | when needed; the morning plan; replans | no | ~$0.035 a call |
| `extract` | non-chat inputs code cannot read | no | not yet estimated |
| clinical check | at once when flagged, otherwise end of day | no | not yet estimated |
| `theorise` / `rederive` | weekly / monthly | no | not yet estimated |

Mirror in total: about $0.50–0.70/day at 9 messages a day and about $0.80/day at 40, against
about $1.73/day median today.

---

## 9. The named steps — one vocabulary for the design and the Book

Each step is one trace event name. A real trace laid over these charts shows a step that should
have run and didn't, or a call the design doesn't know about.

| Step | Piece | Code or model | What it does | User waits? | Today |
|---|---|---|---|---|---|
| `transcribe` | arrival | speech model | voice to text | yes | exists |
| `receive` | arrival | code | accepts the input, resolves the user, gives it an id | yes | exists |
| `journal` | arrival | code | appends the input verbatim | yes | new (only chat and voice kept today) |
| `classify` | intake | code | what it is, what it is about, does it need the user | no | one path per channel |
| `extract` | intake | light model | facts code cannot read | no | intake extractor |
| `estimate` | turn | code | depth: none, light or heavy | yes (ms) | new |
| `assemble` | turn | code | the light call's context | yes | Coordinator and context loading |
| `reply` | turn | model, light | Mirror's answer, intents, flags | yes | Synthesizer, after Coordinator and specialists |
| `hold` | turn | code, Mirror's wording | holding line on a deadline; tic guard by subject | yes | new |
| `check` | turn | code | narrow safety slot | yes | post-reply checks and retraction |
| `release` | turn | code | streams the reply; adds the crisis line on an explicit flag | yes | exists |
| `screen` | clinical | code | clinical screen on every message | no | agent-based today |
| `capture` | capture | light model | what the user said | no | capture extractor, mostly in shadow |
| `apply` | capture | code | code writers save capture's results | no | partly |
| `note` | capture | code | the "Noted:" line | no | partly |
| `follow_up` | curiosity | light model | proposes next questions | no | new |
| `reason` | Mirror | model, heavy | plans, picks pushes and moves, closes deferrals | no | new |
| `revise` | Mirror | model, heavy | an open correction in a follow-up message | no | new |
| `defer` | Mirror | code | tracks an open deferral until a heavy call closes it | no | new |
| `commit` | actions | code | validates an intent | no | partly |
| `card` | actions | code | approval card for gated actions | no | exists |
| `execute` | actions | code, narrow model | an executor carries it out | no | exists |
| `receipt` | actions | code | confirmation from the executor's result | no | exists |
| `tick` | clock | code | the scheduler wakes | no | exists |
| `gate` | clock | code | quiet hours, pause, dial, talked recently | no | partly |
| `open` | clock | model, light | a planned opening | no | proactive nudges via the Synthesizer |
| `signal` | clock | code | a routine send worded in the plan | no | new as code-only |
| `sweep` | clock | code | back burner, neglect clocks, contacts, deadlines | no | exists |
| `rank` | agenda | code | builds the agenda | no | ranking and day plan, merging new |
| `count` | Sibling | code | nightly signals and falsifier checks | no | accountability, satisfaction gap |
| `theorise` | Sibling | model | weekly theories | no | Pattern Miner |
| `score` | Sibling | code | confidence from counts | no | new |
| `rederive` | Sibling | model, different | monthly blind re-derivation | no | new |
| `evidence` | Sibling | code | the pre-push pack: diagnosis, ranked moves | no | new |
| `measure` | Sibling | code | the primary measures | no | new |
| `clinical_check` | clinical | model | background check | no | Mental Wellbeing, to be rebuilt |
| `fault` | any | code | a failed step's record | no | exists in part |

**What the Book needs to lay a trace over this:**
1. **Key every trace by the journal id of the input that started it.** Background work (Sibling,
   a replan) carries the ids of the inputs it read, so any output can be followed back to what
   caused it. Today's trace (`core/trace.py`) is per request and organised by agent.
2. **Time every code step, not only model calls.** About 18 s of code time per turn is not in
   today's trace.
3. **Use the step names above as event names.**

---

## 10. What the 12-13 discussion added to the 12-11 record

Agreed with Mike on 2026-12-13; the plan, if one is written, merges these. In brief:

1. **The input journal** — every input verbatim, append-only; every store a view that can be
   rebuilt from it.
2. **Capture is the only saver**; Mirror has no save tools; a code "Noted:" line lets the user
   correct it.
3. **Actions as intents**, carried out by executors, with code receipts and approval cards.
4. **One Mirror at two depths** — light while the user waits, heavy when nobody is or in parallel;
   depth by need, set in milliseconds by code, biased heavy at first.
5. **The user waits only for** transcribe → receive → journal → estimate → assemble → reply.
6. **Clinical** — code screen on every message, crisis line in the same reply on explicit
   disclosure, an agent check at once on a flag and otherwise at end of day.
7. **Holding and open deferral** — planned holding lines, a subject-level tic guard; Mirror says
   "let me come back to you" and code holds it to that.
8. **Streaming kept, retraction dropped**; a narrow safety check only.
9. **The interview never ends**; the first-interview state and its progress line retire;
   curiosity (§ 6) replaces the form.
10. **The agenda and the plan are separate** — code proposes, Mirror decides. The agenda ranks
    against five layers: the constitution (as a limit), prime directive and mission, goals,
    wellbeing research adjusted to the user's profile, and Sibling's evidence about this user.
    Research counts most for a new user and gives way to the user's own evidence. Only what the
    user has taken on is pushed.
11. **Sibling** as in § 5 — its research toolbox is a deep-research item in its own right.
12. **No fixed sessions**; openings in the plan; the A/B test after implementation.
13. **Executors act alone only under standing policies** for admin that doesn't need the user,
    journaled, reversible, shown in one done-today view.
14. **Curiosity and the areas** as in § 6.
15. **The replay test** — a sample of last month's real messages through a light talker, measuring
    time to first words, wrong or consequential statements, how often depth, a revision or
    code-derived state was needed (about $1–2) — runs before the design is committed.
16. **Interrupting the user** — the code rules in § 3a, to be use-tested.
17. **Design stance** (Mike): design for the big picture — the user ending up more content — not for
    each piece passing a test against the intent or the constitution. Every rule and weight is a
    starting point tuned per user, by magnitude and by measured outcome; the measures judge whether
    the whole works.
18. **Data objects — the end state is one relational database per user** (SQLite; Mike, 12-14).
    The database is the master for everything; a list is a *cut* — a view collected from the core
    on demand — not a store. Universal cuts every user has (people/CRM, tasks and obligations,
    goals, places, calendar, health and medication, money, the day's shape) keep their own write
    rules and processes, so R27's protections survive (*"general procedure is default only if
    there's no specialty governance"* was about write rules, not storage). Type-list formats
    (films, books, foods …) come from today's templates; a specialty list ("scotches tried") is
    collected on request and saved as a standing cut once reused. A database beside the files is
    the route **only briefly** (Mike: otherwise "a middling fix"). Linking the same person, place or
    event across sources is the hard part whichever storage is chosen.
19. **Data objects — agreed 12-13:** every fact records where it came from (stated, inferred,
    imported, observed) and when last confirmed; "what happened" is a view built from the journal
    and executors, not a new store; the per-agent read rule retires — what remains is what the light
    call is given, assembled by relevance and area, plus the privacy limits (never a coordinate in
    a prompt); one home per kind of fact, the five queues of things waiting on the user feed the
    agenda, wisdom's patterns become observations, re-scored. The journal per channel: chat and
    voice verbatim; mail and calendar a pointer to the original plus what changed; attachments kept
    with no 30-day expiry; WhatsApp the extracted fact only, never the text (extraction is code, so
    replaying facts reproduces every write); location changes only; taps and phone signals verbatim.
20. **Data objects — agreed 12-14, pending confirmation by research:** all existing stores move
    into the database in one early step after the save point (each store's own module switches its
    load and save; the old agent layer keeps working through those modules until Mirror retires
    it); core kinds start few, and additions will come with use; everything finer is a tag, users
    can add their own; universal cuts as in 18; specialty lists collected on request. **Data
    hygiene is needed** — different words, by one user or several, for what is really one tag;
    research the existing practice rather than invent one. **Making a list is a model call**, and
    whether to keep it or rebuild it on demand is a decision to settle.
    **What counts as data** (Mike): by default, anything touching a universal cut belongs in; the
    transcripts can be mined later for what was passed over, but the gate must be clear, or the
    database is no better than querying the transcripts.
21. **The gate and the user's own thinking (12-14):** "no link, no row" — capture saves only what
    links to something in a cut; passing remarks stay in the journal. **User observations, brief or
    long, and riffs and reflections are data** (Mike: *"Metatron should be a tool to collect,
    collate, and develop a worldview"*). Backfilling from the journal is a priced job run when a new
    cut or kind is added, never per question. **The need for new cuts is reviewed regularly**,
    more so as the user base grows. A kept list stores its query (plus any hand curation), not a
    copy of the data. **Builder (Build, renamed in decision 23) means Build's intended use** (record § 2.6) — a
    user's need or an error becoming a new or repaired unit of capability for every user, with
    human QA — not today's machinery. **A place to develop and maintain preferences**, with
    comparison, so Mirror can recommend (Mike's idea; build timing open).
22. **The user's own cuts (12-14):** *worldview* (observations, opinions, riffs, reflections —
    collected, collated by theme, developed), *preferences* (item, occasion, what was liked,
    comparisons — **collected and prompted for**, not only noticed: Mike), and *life story*
    (memories, formative events, periods of life) replace the vague "the user themselves".
23. **Name (Mike, 12-14): Mark 3, also called Twin** — the two are interchangeable; filenames and
    records use *Mark 3*; Mark 2 is archived out of reach at the reset. **Build becomes Builder** in
    Mark 3 (Mike: "Build" doesn't stand out as a name), meaning its intended use (decision 21).
24. **Core elements, raised by Mike to stay noted (12-14):** Mirror and Sibling built to be
    accurate and efficient and to avoid bloat — token optimisation, with full capability kept, matters
    more as users scale; anticipation and proactivity built into the processes.
25. **After Twin is built (Mike, 12-14):** a general chat frames what is built next and **why**,
    reconciles the errors and backlog items still relevant — a full reset of error handling — and
    takes in Mike's aspirational feature list.
26. **Look-ahead is a part of every unit (Mike, 12-14):** what the unit knows is coming and how
    much warning each thing needs; the agenda builder ranks those items and the plan schedules them.
27. **An intent review of the old design discussions comes before the plan (Mike, 12-14)**, so Mark
    1's core intent isn't thrown out. Mike's own quotes are the strongest evidence of intent; his
    rulings were sometimes pragmatic design decisions rather than intent; every finding is judged
    against what Mark 3 can do. Output: one intent register — intent, where Mark 3 carries it, kept /
    changed on purpose / missing; only "changed" and "missing" go back to Mike. Its own session,
    with search agents doing the extraction.
28. **Builder's automation (Mike, 12-14):** detecting a missing unit, ranking candidates, drafting
    and running in shadow are automatic; every class goes live only with Mike's approval at first
    (A playbook · B cut, format, questions, look-ahead · C new code with write rules · D an executor
    acting in the world, a hard-fail domain, a new core kind, consent or privacy — draft only).
    Builder's write scope is enforced by code — its own unit's folder and register line only; every
    unit ships in shadow behind a switch and turns itself off on faults; a monthly spend cap and a
    cap on drafts in progress. Relaxing A and B to a second-model review is for the post-build chat.
29. **Intake and onboarding (Mike, 12-14 — "as rec" for now; general research and then Metatron
    user research will settle it):** import as much as possible (contacts, calendar history, mail
    headers by code; bodies by a light model; more sources later); imported facts rank below stated
    ones, with one correctable "here's what I picked up"; the first conversation opens from what
    the import found and the dial is set in the first session; a designed first month (a question
    budget that tapers, early wins flagged by units and ranked higher), retiring the first-interview
    mode and its hold; voice-first open prompts for users with little digital history; the one-off
    import cost is a named figure per user — Mike doubts it needs a cap ("the information is likely
    more valuable than the processing cost"). **Mike's priorities:** clearing items and a feeling
    of smoothness through useful proactive information and actions; keeping the novelty curve up
    with several "aha" moments — strongest of all, a habit or event the user has failed at before
    actually happening (working out, studying, a couples' date with a new baby); users must be on
    board before Metatron helps with deeper things. **A conversation from the first message, never
    an interview.** If early openness holds, uncovering big-picture truths early is the greatest
    long-term value, before users start curating what they tell Metatron. **Curiosity must not
    follow only the historical record** — "Who do you most miss that you've lost touch with?" is a
    novelty moment and good for the user. **Open:** whether Metatron syncs one way from the
    Google/Apple account and keeps a private layer, or users can ever write back to those accounts.
30. **Intake and onboarding, settled 12-14 (Mike, "all as rec"):** the import is **staged in tiers
    by value added and cost**, not done all at once — a fast pass at sign-up (contacts, calendar,
    recent mail headers) feeds the first conversation; deeper tiers follow once the user is on
    board, with their own consent, as background batch jobs, recent material weighted first, stale
    and sensitive facts kept but never raised unprompted. **No economic cap:** a named cost per
    user, and a threshold that pauses and asks as a guard against a runaway mailbox. **Sync: one
    way in with a private Metatron layer, plus approved write-back of plain facts the user stated**
    (a number, a birthday, an address), field by field, Builder class D — **for now; it merits
    reconsideration** (Mike: the value is the context, but when a user communicates through
    third-party software, that context isn't hard for the third party to surmise). In the first
    month the questions mix import-led ones with ones no data can answer ("Who do you most miss
    that you've lost touch with?", "What have you tried before that didn't stick?"), big-picture
    questions rank higher, and a **first-win project** in weeks 2–4 makes something the user failed
    at before actually happen, with Metatron handling the logistics that defeated them.
31. **Measures, provisional (Mike, 12-14):** three tiers — outcome (is the user's life better: the
    gap closing or knowingly revised, the push fading, wellbeing, smoothness — computed by Sibling
    per user against their own baseline), product health (activation, hard activation,
    habituation, engagement) and system health (cost per user per day, time to first words, wrong
    statements, capture accuracy, faults). **Product and system health can be optimised when
    necessary, and Mirror can be steered toward gathering and doing more, so long as it acts as a
    fiduciary.** How often, and in what form, a wellbeing check gives reliable feedback is a
    research question.
32. **Migration order (Mike, 12-14, "as rec"):** before building — intent review, plan, Fable's
    cold check; **0** the save point, taken the moment the input journal goes live (the journal is
    the first change); **1** foundations, invisible to users — the database move in one step, the
    Book keyed by journal id with code steps timed, the replay test; **2** the new runtime in
    shadow beside the Synthesizer, capture becoming the saver kind by kind after each labelling
    walkthrough; **3** Metatron's own messages cut over first (openings replace fixed sessions);
    **4** chat replies, the Coordinator and specialists retiring as their units go live; **5**
    Sibling and the push; **6** curiosity and onboarding, before friends-and-family alpha;
    **7** before public use. Each cut-over is per user — Mike first, the second user once stable.
    The replay test runs after 1 January on both candidate light models, which also settles the
    Hydrogen comparison (DB-1210-01). Research runs in parallel; phases 5 and 6 wait on theirs.
    **Clinical detection is not needed for the existing users and holds nothing up (Mike): it is
    built before public use.** Mental Wellbeing's flag retires with the other specialists.
33. **Builder moves up (Mike, 12-14):** class A (playbooks) from phase 1 — playbooks already have a
    home; units (classes B and C) from the end of phase 4, Mike approving every one; preferences is
    its first job, then the smaller units of phases 5–6; the core units (motivation, curiosity) are
    hand-built. The database-move window (minutes, writes stopped) can happen whenever; the plan
    checks whether the phone's pushes retry.
34. **No code is ever deleted — retired code is archived (Mike, 12-14).** The old agent layer is
    archived out of use after the cut-over, never deleted.
35. **A faster changeover, by testing rather than waiting (Mike, 12-14):** users try Mark 3 as
    early as possible through prepared sample chats — "if we need to abandon it, better to know
    sooner than later." This replaces the weeks of passive shadow in decision 32. **Agreed ("as
    rec"):** a Mark 3 test mode in the app against a copy of the user's data, from the moment the
    new runtime answers; prepared sample chats covering every kind of input (openings triggered on
    demand included), each with its pass condition, run as guided sessions; then a real cut-over
    per user straight away — openings and chat together, the switch back as the safety net,
    shadow kept only as background measurement. The replay test still runs first.
36. **Constitution changes are approved edit by edit, each shown as a diff (Mike, 12-14).** Drafts:
    `archive/plans/constitution_edits_mark3_2026-12-14.md`; Mike edits `config/constitution.md`
    himself.
37. **Constitution review, first pass (Mike, 12-14):** E1 (as "On commitment"), E2, E3 (redrafted),
    E4, E6a, E6b, E7, E8, E11 and E12 (with the "directly required" line) approved; **E5 withdrawn**
    — the cloud processing and use of instrumental behaviour are temporary exceptions both users
    consented to, and the constitution states the north star; E9 and E10 not yet reviewed. Status
    table and redline: `archive/plans/constitution_edits_mark3_2026-12-14.md`,
    `archive/plans/constitution_redline_mark3_2026-12-14.md`.
38. **Both CLAUDE.md files are reviewed against current best practice in the reset (Mike, 12-14)** —
    the models have changed a great deal since they were written — and each section is placed where
    it belongs: the global file, the project file, an area rule, or a command; shown to Mike as a
    redline per file. **Web access is lifted for that review (Mike, 12-14)**, scoped, as for the
    other research.
39. **E9 and E10 approved (Mike, 12-14)** — every constitution edit except the withdrawn E5 is now
    approved; Mike applies them. **Small fixes may commit themselves with agent QA (Mike, "as
    rec")** once all hold: class A or B, or a code fix inside one unit that changes no write rule
    and no model call; the fault reproduced by replay and the replayed input now passing; the full
    QA sweep passing; a second agent's review approving; and a track record first (say, the first
    ten such fixes approved by Mike unchanged). Deploying stays Mike's, with a list of what
    committed itself since the last deploy. Never in this lane: Mirror's instructions, the runtime,
    data ownership, class D, Red-tier files.
40. **Reset scope (Mike, 12-14, "as rec"):** the old records go out of reach by tagging the repo
    and then removing them from the working tree — git keeps everything under the tag, and one
    index file says how to retrieve any of it; carried forward: the binding rulings, the
    infrastructure traps, the deploy and persona rules, `docs/INFRASTRUCTURE.md`, the constitution,
    the Mark 3 records, the hooks as evaluated (edit briefing re-pointed to the new log and areas;
    subagent notice, commit guard, session tokens and worker gate kept; the agent-tool guard
    archived, replaced by a register and Builder-scope check), the length checks with Mirror's
    instruction ceiling added, the QA sweep rebuilt, adversarial and codebase review, `/fix`, and a
    slimmed `/archive`; the backlog is archived as a snapshot, a fresh single intake starts, and
    the post-build chat reconciles the snapshot; the reset runs right after the save point, before
    phase 1.
41. **Builder is split in three by kind of job (Mike, 12-14, "as rec"):** **repair** — `/fix`
    grown into an automated repair loop with the self-committing lane, from phase 2; **knowledge**
    — playbooks, toolbox moves and question sets from the research pipeline, reviewed by Mike;
    **new units** — Builder proper, as guided sessions (Mike with an Opus session) from the end of
    phase 4, automated one step at a time only as each proves itself by hand. One intake routes to
    all three. **Inquiry is given the structure, blind to the content:** a catalogue code generates
    on every run (the ten parts, the data kinds and cuts by name, what each executor can do, the
    observable streams, what code computes, the existing units), never the user's data; each
    question is tied to a part and to a way of answering that exists, and code rejects any that
    names something outside the catalogue or asks for a judgement. (Build's first fault: sealed off
    from the system yet asked to name parts of it, Inquiry invented one.)
42. **Builder starts fresh (Mike, 12-14):** a short lessons file is written from the old Build
    (harness traps, its failures, what worked); **no old code is brought over — Builder's code is
    drafted fresh first, then compared with the old code for places it could improve the draft**;
    the old Build (≈7,900 lines in 18 modules, 669 lines of agent prompts, ≈5,750 lines of tests)
    is archived, never deleted. **Claude Code's project memory:** notes that describe Mark 1 as
    current are archived outside the auto-loaded memory folder and the repo, not just marked
    superseded; the architecture note is updated to Mark 3; the preference notes are untouched by
    the reset.
43. **Confirmed (Mike, 12-14, "as rec"):** the fresh-draft rule covers replacing Build only — the
    working capabilities re-described as units keep their code; the Mark 1 memory notes (and the
    three already superseded) move to `~/.claude/projects/-Users-md-homefolder-Desktop-multi-model-mcp/memory_archive_mark1/`,
    their index lines dropped, the reset's index file pointing to them.
44. **The CLAUDE.md review aims for smaller files (Mike, 12-14, "as rec"):** an instruction a hook
    or code already enforces is cut to a one-line pointer; one whose loss would fail silently or
    irreversibly is kept or tested before removal; one whose loss would fail loudly and cheaply is
    removed (text archived) and reinstated if the failure recurs; product intent goes to the intent
    review; the uncertain middle gets an A/B test — short scenario prompts in headless Claude Code
    sessions on a copy of the project, with and without the instruction, on the model in use,
    judged by code where possible (≈10–15 instructions, ≈$10–40), rerun when the model changes. The
    global file gets a ceiling too. **Memory is sorted in that review** — the ≈20 preference notes
    already in a CLAUDE.md file archived, ≈10 lasting preferences promoted (mostly to commands, few
    to CLAUDE.md), ≈7 procedures to commands or rule files, 4 product-intent notes to the intent
    review, 1 superseded — and from then on stable corrections are promoted at each `/archive`.
45. **Timing and Mike's time (Mike, 12-14):** the approved constitution is applied **at step 0, the
    save point**, not before — Mark 1's live agents keep the text they were tuned on (finished text:
    `archive/plans/constitution_mark3_applied_2026-12-14.md`). The estimate to "operational" (about
    50–80 attended hours at Mike's 5½ h/week, ≈ March 2027) is too much of his time. **Agreed
    (Mike, "as rec"), with a phone notification when a worker finishes or needs him:** the plan
    designs it down to about 20–35 hours — every step labelled steered or unattended, unattended steps run as spun-off
    workers ending in a finished result reviewed first by a second model, decisions batched weekly,
    sample chats run by an agent playing scripted users with a final set by Mike, capture labels
    pre-labelled by a model and checked against Mike's blind sample. Deploys, approvals, Mirror's
    judgement and voice, ground truth and live use stay Mike's.
46. **The replay test is not tied to 1 January (Mike, 12-14: "an artificial deadline")** — it
    runs wherever it is most useful, sooner or later; candidate light models are priced at the
    2027 rates from counted tokens, so nothing waits on the price change. This amends decision 32.

**The cold check's reconcile (Mike, 12-14)** — Fable 5.2's 27 findings on the plan, judged in
`archive/plans/mark3_plan_reconcile_2026-12-14.md`. Mike's criteria: live users first, within
reason on build effort; his own hours do not bind.

47. **The save point keeps the users' transcripts; a revert re-enters facts by hand, not by
    replay (Mike: "So long as the user transcripts are saved we can cull out important facts and
    reinsert them into Mark 1 via CC").** A revert deploys the tag and restores the tarball. A
    Claude Code session then reads the input journal after the tag and re-enters what matters
    into Mark 1's stores, leaving out whatever the user deleted or withdrew. This amends 12-11
    § 4.10's "replayed through the original tools". That replay could not work at the tag: the
    approval tokens are random, every date would shift to the replay day, there is no dry mode,
    and three channels have nowhere to replay into. The journal keeps its D1 role and stays
    outside the database.
48. **Deletions and the copies (Mike, option c).** The consent texts are updated. A deletion
    removes the material from Metatron's working record and from all use. Dated safety copies
    made for the rebuild (the save-point copy, and the files kept from before the database move)
    may still hold it, offline and never used, and anything deleted is left out if a copy is ever
    restored. Both users accept the new texts before step 0. Rejected: scrubbing every copy on
    each deletion (recommended, not chosen), and a deletion ledger applied only at restore.
    WhatsApp's ruled 90-day expiry and delete-all reach the journal regardless.
49. **Mark 1 keeps the constitution it was tuned on until it retires (Mike, 12-14; amends
    decision 45's timing).** Mirror reads the applied text from its own protected copy from its
    first test answer. Mike copies it over `config/constitution.md` when Mark 1's agent layer is
    archived (phase 4). Why: applied at step 0, it would have told Mark 1 about a per-area dial
    it does not have. It would also have held the second user to the commitment principle before
    she is told of it.
50. **Clinical detection comes before friends-and-family alpha (Mike, 12-14; amends decision
    32).** It moves from phase 7 into phase 6. Security hardening and the legal brief stay
    before public use, named in each alpha user's consent text, as the second user's admission
    named hers. Decision 32's "not needed for the existing users" still holds for the two
    existing users.
51. **The gaps after cut-over are closed by moving work between phases (Mike: "preferably there
    are none").** Today's weekly Pattern Miner report feeds the agenda until Sibling replaces it.
    Mike's interview method (M3) becomes the Goals unit's playbook in phase 1, so Mirror runs
    large-goal talks from cut-over. Each unit's existing profile questions are written in
    phase 2, not phase 6. Today's per-turn protections are carried before cut-over (plan 2.4a).
    Mental Wellbeing's background flag still retires at cut-over under decision 32.
52. **The replay test has a bar (Mike, 12-14; amends decision 15).** Mirror light is judged
    blind against what Mark 1 actually replied to the same messages. It passes if its wrong or
    consequential statements are no more frequent than Mark 1's. Above 1.5×, after one revision,
    the answer is stop or redesign. Time to first words is flagged, never a stop.
53. **The wellbeing check is woven, with a monthly check-in by choice (Mike, 12-14).** WHO-5's
    items are asked one at a time inside openings, which reconciles research item 14 with R80's
    "never a survey". Mike: "some users might like the milestone of their monthly survey", so a
    user may take it as one monthly check-in instead.
54. **Mike's hours to operational are ≈ 37–42, not 20–35 (Mike: "Hours don't bind"; amends
    decision 45).** Most of the difference is labelling (a blind 50 per kind across ≈12 kinds),
    the per-turn protections review and the longer calendar. Operational is late April at the
    earliest, more likely May 2027.
55. **Operational first; the non-operational waits for proof of concept (Mike, 12-14, after
    Fable's re-review).** For the two existing users, safety and consent checks wait until a
    viable Mark 3 is built. So does anything else non-operational that blocks Mark 3's
    development, each item by Mike's accept. Mike: *"let's build the operational first, then
    save all the non operational for the end once we have 'proof of concept'. This isn't
    contradicting emphasis on non operational protocols, simply displacing them to the end since
    they're ancillary to the core function and slowing down development with no upside, since the
    tool isn't public."* The deferred items are listed with their accept in the re-review's
    reconcile, and they run after operational (phase 5's exit). **The waiver ends where "not
    public" ends:** it does not reach a new user, so decision 50's gate before alpha stands.

**The re-review's reconcile (Mike, 12-14, "all as rec")** — Fable 5.2's 25 new findings,
judged in `archive/plans/mark3_plan_rereview_reconcile_2026-12-14.md`:

56. **The two hard-fail checks users have today carry over at cut-over; the rest of clinical
    waits (D55 applied).** The crisis line, and the missed-critical-dose check, carry over.
    Within the dose check, the "dangerous to stop" mark is set by code from a list of medication
    classes, not by the retiring Physical Health instructions, and open dose watches move into
    Mirror's agenda. The other ten clinical behaviours wait until after operational. Most retire
    anyway under decision 32. Why carry these two: they work today, so dropping them would be a
    regression for a real person, not a deferral of something new, and they cost little.
57. **Re-consent is kept, with its gaps closed (amends 48).** The texts name copies by kind:
    safety copies, rotating backups and development copies. A revert applies every deletion
    recorded after the save point. Per-record deletion matching starts when 1.5 links records to
    their inputs.
58. **A revert comes from today's data when the database is intact (amends 47).** The tagged
    code runs on the reverse export of current data, which already holds both sides of each
    conversation and every deletion. The tarball plus Claude Code re-entry is the fallback only if
    the data is lost. Deferred under 55: the script that puts a tag and data back on the VM, and
    the re-entry drill.
59. **The capture bar (amends 54).** A kind passes at 3 or fewer wrong saves in a blind 50, and
    none to the wrong person or date. A kind with 4–5 wrong gets a second 50 and passes at 7 or
    fewer of the 100. A kind with too few examples goes live under watch, through the Noted line
    and a weekly sample of 10.
60. **Mike's own switch-back day replaces the sandbox drill.** It falls about a week after his
    cut-over and before the second user's. A drill could not make Mark 1's state days old, and
    needed a sandbox that does not exist.
61. **Repair and Builder spend is capped at $100 a month until operational**, checked before each
    attempt from the loop's own dated spend log.
62. **The restore check is re-run before the switch-back retires (Mike, 12-14, Fable's residual).**
    From phase 4 until the save point retires, the reverse-export revert is the only way back, and
    phase 1 checked it before Mark 3's kinds existed.
63. **A drug name the code cannot place counts as dangerous to stop until the user answers (Mike,
    12-14).** It is asked once. This errs toward protection, against today's fall to the ordinary
    tier.
64. **The blind 40 stopped after 11 items (Mike, 12-16; amends 52's W1).** No result from the rest
    could flip a decision: the replay's worst case is a ratio of about 0.51 against a bar of 1.0.
    Calibration moves to 2.13 (a small blind sample, yes/no; backlog filings shown; "logged"
    claims checked against real filings). Whether promised work was delivered is judged at
    phase 3, because 2.11 runs executors dry.
65. **A decision about Mike's hours is put to him when its work comes up (Mike, 12-16).** It is
    not settled in advance. The 12-16 review's pending items (C3–C19,
    `mark3_mike_time_review_verify_2026-12-16_fable-5-2.md`) are raised, with their analysis,
    before the walkthrough or step each one governs is written.
66. **The safety, medication and crisis-line items wait until after Mark 3's main development
    lands, past cut-over (Mike, 12-16; amends 56).** These are 2.4a's gaps and decisions (the map
    and its Fable check, 12-16). So from cut-over until they are built:
    - an indirect disclosure gets no crisis line; explicit words still do, through 2.4's code
      screen;
    - a newly missed dose of a medicine that is dangerous to stop does not open a watch;
    - doses reported in a message may still read as missed.
    Mike accepted this for both users: neither is affected before cut-over, and Mark 1's
    switch-back stays available throughout. It does not cover the leak filter or the reply-check
    question (2.4a decision 3); those stay with 2.2.
67. **Replies stream and are corrected openly when a check fails (Mike, 12-16; for now).** The
    leak filter and the false-claim checks run after a streamed reply. When one fails, a visible
    correction follows. One quick check before release catches a claim that something was done.
    Holding every reply until it is checked whole was rejected for now, because it gives up
    streaming's fast first words. **Revisit before production** (phase 7).

## 11. Research owed — topics collected for the research prompt

Written before this chat closes; Mike authorises external access. Each topic returns sources to a
depository and lists sources wanted but not accessible.
1. Talker–Reasoner (DeepMind 2024) and other two-speed agent designs.
2. Julian Jaynes's bicameral mind as a design model for Mirror — its scientific standing kept
   apart from its use as a model.
3. Response latency in conversation and with software (Miller 1968; Card et al. 1991; Nielsen 1993;
   Stivers et al. 2009; Gnewuch et al. 2018).
4. Record § 4.7: habituation, motivational interviewing, implementation intentions, the push
   toolbox, self-determination theory.
5. Life areas, in depth — what a good life holds (flourishing, PERMA, Ryff, WHOQOL, OECD and
   others) **and** everything a life needs kept running (admin, money, home, the whole contact
   network including business contacts and acquaintances, community).
6. How friendships deepen and what a good friend knows — social penetration, reciprocal
   self-disclosure, responding to good news, escalating questions.
7. Sibling's toolbox — diagnosing why a behaviour isn't happening (COM-B, the Behaviour Change
   Wheel), the technique taxonomy, matching technique to diagnosis, learning what works per person.
8. Anchoring and how judgement avoids it — updating on evidence, considering the opposite.
9. Single-person experiments (n-of-1), for the ritual A/B test and judging pushes.
10. Wellbeing measures and instruments, for the measures.
11. Data structure precedent — personal knowledge graphs, controlled vocabularies vs free tagging,
    preferred and alternative labels (SKOS), entity resolution, type systems (schema.org,
    Wikidata), lists as stored data vs views built on demand.
12. Learning a person's preferences — comparison-based ranking ("A over B"), preference
    elicitation, recommending for one person from a small history.
13. Ideal customer profiles — for the fresh ICP chat, not this one.
14. The Google and Apple data ecosystems, thoroughly — what each exposes and how (APIs, exports),
    the two tracks most users will arrive on, and the sync models (one way in with a private layer,
    or writing back).
15. Onboarding — activation, the novelty curve, early "aha" moments, first-month retention, and
    succeeding at something the person has failed at before.
16. How disclosure to an AI changes over time — is people's openness highest early, and when do
    they begin curating what they say?
17. Reliable self-report — how often, and in what form, people give dependable feedback on their
    wellbeing (frequency, length, single items vs instruments, fatigue).

---

## 12. Units of capability (aligned with Mike, 12-14)

The runtime is the same for every subject; units are what it loads. Mark 3's first units are
hand-built during the migration by re-describing what already works (people, tasks, places,
medication, the day plan, finance, then preferences) — that proves the shape. **Builder is the
shape's second user**: from the end of phase 4, as guided sessions at first, it produces new units
of the proven shape, with the hand-built units as its worked examples and its acceptance test
(decision 41; repair and knowledge are separate tools).

**The ten parts** — every unit has each, or says it doesn't need it:

| Part | What it holds |
|---|---|
| Data | its kinds, cut, write rules, list formats |
| Questions | what it wants to know; what it prompts for, and when |
| Playbook | method knowledge; nested playbooks chosen by situation (country, life stage) |
| Code | counts, checks, ranking, sweeps, starting grades; exact answers (money, doses, dates) |
| Gates | code and judgement checks, with their tests and failure direction |
| Actions | the executors and intents it adds |
| Mirror's card | a few lines — when it applies, what to consult, what it may do, what it never does |
| Sibling's part | what it counts; the observations it may form |
| Look-ahead | what it knows is coming and how much warning each thing needs |
| Tests and measures | proof it works; its trace step names |

**Rules:**
1. **Nothing outside a unit names a unit.** The runtime discovers units from the register;
   capture's tagging, card loading and question sets read manifests. Code can check this.
2. **Who writes each kind of data is a strict partition** — one owning unit per kind or field.
   Units are flat and overlap in use; they combine by reading each other's cuts and calling each
   other's code, never by writing each other's data. Areas must cover a whole life; overlap is fine.
3. **Playbooks are the only nesting.** A new unit only when it owns data needing its own write rules,
   or a process with its own gates or look-ahead; otherwise a playbook in an existing unit.
4. **A cross-unit opportunity belongs to the unit whose rule creates the value** — tax-loss
   harvesting is raised by taxes, reading investments' holdings, writing only taxes' data.
5. **Where no unit covers something, it degrades to generic handling, never failure** — capture
   saves it, the agenda ranks it, Mirror answers from general knowledge and the lookup tool, the
   project planner can research a method-only playbook on the spot. The gap surfaces through
   Mirror's deferrals and the monthly review as a Builder candidate.
6. **A dormant unit costs nothing** — taxes for an employee who doesn't file asks one question once.
7. **Depth without subagents:** capture tags each message to its units and the light call gets their
   cards; the heavy call gets the depth assembled by code (cut slice, observations, open questions,
   the matching playbook section); the plan declares tomorrow's needs; `consult` is Mirror's
   fallback lookup.
8. **A unit may use a model only as a narrow worker** — a judgement gate (the task judge, reading a
   due date), a producer of proposals (the day planner, a drafted email), or an acting executor on
   an approved intent (class D). Each call is declared in the manifest: job, trigger, model tier,
   the least input that does the job, output format and its check, failure direction, budget, a
   labelled test set with an accuracy bar, trace step. The runtime makes the call, so it lands on
   the meter and in the Book. It never speaks to the user, decides what is raised, writes outside its
   unit's rules, calls another unit's model, or runs on every message (except within capture). A
   gate that a plain rule matches month after month is replaced by the rule.
9. **Units replace the specialists' subject knowledge and procedures**, more finely divided; the
   specialists' voice and judgement went to Mirror, watching to Sibling, logging to capture, the
   every-message scan to the agenda builder, profile questions to curiosity.

**Agreed 12-14 (Mike, "as rec"):** depth assembled by code, `consult` as fallback, exact answers
computed by code, no second model; one motivation unit holding the toolbox, the push ledger and the
dial, with moves ranked per user; today's working capabilities re-described as units during
migration, not rebuilt; model calls inside units as narrow workers under rule 8; Builder classes
assigned by code from what a change touches.

**The motivation unit**, as the worked example of a process unit:

| Part | Motivation |
|---|---|
| Data | the push ledger (each push: area, behaviour, move, timing, outcome) and the dial per area |
| Questions | the dial at intake; what has worked or failed for them before; what they'd want pushed |
| Playbook | the toolbox — general moves (implementation intentions, commitment devices, temptation bundling, friction and defaults, fresh starts, social accountability, timing to readiness …), each with the diagnosis it fits, its evidence, how it is done, what counts as success, when it backfires |
| Code | ranking moves for this user from the ledger (mostly what worked, sometimes an untried move); never the same move twice running; the push-fading measure |
| Gates | push, never block; the dial (off means no push); evidence of a real limit stops a push |
| Actions | moves that arrange things through executors — protected time, a default, an accountability check-in |
| Mirror's card | when a push is planned: read the ranked moves, pick one, deliver it, record the outcome |
| Sibling's part | which moves work on this user, by area; avoidance or a real limit |
| Look-ahead | fresh-start dates (a Monday, a new month, a birthday); known hard times |
| Tests and measures | the gap closing; the same behaviour needing less push |

Other units add **subject moves** by declaring them in their own playbooks (sleep: a wind-down
routine; money: a cooling-off period before buying), and the motivation unit finds them through the
register (rule 1).

**Still to discuss**, in this order: the unit of capability (the push toolbox, the dial, depth on
a subject), intake and onboarding, measures, migration order, the constitution edits, reset scope.

**For a fresh chat, not a blocker (Mike, 12-14): our ICPs** (ideal customer profiles). Pre-alpha is
personal use; alpha or soft alpha is friends and family; beyond that the ICPs need research and
definition. **The ICP does not set design priorities** — the design is for the big picture — but it
may set the order of build-out.
