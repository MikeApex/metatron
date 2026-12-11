Model: Sonnet 5.5 — guided steps and read-only VM reads; no design judgement is needed.

# Close-out walkthrough — the checks only Mike can trigger (written 2026-12-11)

**Context.** The agent layer is frozen while the architecture is redesigned
(`archive/plans/metatron_intent_architecture_discussion_2026-12-11.md`; `SESSION.md`). Make no
edits to `config/agents/`, `config/modules/routing*.yaml`, the Synthesizer's injected modules or
Build. If a step fails in the agent layer, record it and do not fix it. A code-layer fix happens
only if Mike asks for one.

**How this runs.** Mike does each step live in the app. You prepare the step before he acts:
what to say, what you will read, and what a pass looks like. Then you read the VM, **read-only**,
and say pass or fail with the evidence. The session can stay open across the day: step 2 has to
happen at night.

```
gcloud compute ssh metatron-vm --zone=us-central1-a --project=metatron-ai-499810 --tunnel-through-iap --command 'cd ~/multi-model-mcp && <read-only command>'
```

Before preparing each step, read its backlog entry in `DEV_BACKLOG.md`. Each entry carries its
exact fields and its history.

## 1. The ranking live check — `[DB-1126-06]` checks 4–5 (daytime)

Over an ordinary day, Mike tells Metatron five real new tasks:
- one that turns on a public fact Metatron can look up;
- one where a real date sits behind the stated one;
- and he names one thing he loves doing.

**Read:**
- each new task was asked about at most once;
- `lookups.n` is at least 1;
- the real date is stored as `real_due`;
- the passion is stored as he said it (`profile.yaml` `passions`, `source: stated`);
- today's plan carries `shadow_behind` and `shadow_protected`.

**Ask Mike:** did anything nag, and does he agree with the passion tie?

**Then check 5:** re-count the open tasks with `costs_source: inferred` that serve a stated
passion. Zero closes it.

Detail: `archive/plans/ranking_values_plan_2026-11-23.md` § 11b.

## 2. The quiet-hours reminder card — `[DB-1029-18]` (between 22:00 and 07:00)

Mike asks: *"remind me at <a time inside quiet hours> to <something real>"*.

**Pass:**
1. An approval card appears.
2. The reply says he is interrupting his own quiet hours.
3. After he approves, the reminder fires at the asked time.

**Read:**
- `data/personas/mike/pending_confirmations.json` at the moment the card appears;
- then the scheduler journal (`journalctl -u "metatron*" --since <time>`) for the fire.

**Fail:** the reminder is written straight to `schedules.yaml` with no card, and fires at 07:00
instead. That is the 11-28 failure; record it.

## 3. Three in-app fixes (about five minutes)

1. Tell Metatron "Clipstone is the restaurant in Fitzrovia". It had resolved to the Mansfield
   village. **Read:** the saved place's position is in Fitzrovia.
2. Confirm the Pizza Express on Greenwich Church Street. **Read:** the place is marked confirmed.
3. Give the boys' school hours and bedtimes. **Read:** they land where the day planner reads
   `children_home`.

## Not in this session

The WhatsApp Phase 2 walkthrough and the goal walkthrough misses each have their own chat and
prompt (`SESSION.md` § Owed 1–2).

## Close

1. Every passed item moves to `archive/backlog_closed_2026-12.md` with its evidence, and is
   removed from `DEV_BACKLOG.md`.
2. A failed item stays open, retitled to what is left.
3. Update the "Owed" list in `SESSION.md`.
4. Run `/archive`.
