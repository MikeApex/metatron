Model: Opus 5.5 — live checks on the deployed VM where each pass/fail needs judgement; no building.

# Post-deploy live test — instructions-to-code residue (deployed 2026-12-02, `e0597ed`)

Run `/metatron-code` first (SESSION.md, ROADMAP.md). Background, read only if needed:
`archive/log/2026-12-02-01-instructions-to-code-residue-and-the-pro-preview-gate.md`.

## What changed on the VM (what a user should now see)
1. Quick mode is ON: a routine specialist call marked quick carries `mode: quick` and skips its
   proactive scan. Never Logistics; never the code-added Physical Health / Mental Wellbeing
   dispatches on the morning brief and evening close.
2. Physical Health no longer works out a missed medication itself — code adds the flag after it
   returns.
3. The Coordinator can no longer silently route nothing: it has its own thinking budget, and a cut
   or one-JSON-object routing package is normalised or retried once (`ROUTING_PACKAGE_CUT` /
   `ROUTING_PACKAGE_MALFORMED` quality events).
4. Logs and the journal file under the user's day (timezone + `day_starts`), not the server's.
5. Logistics' day log records removed calendar events and sent invitations.
6. Paused check-ins stay quiet; new-goal questions are kept on the goal (`open_questions`).

## Rules for this session
- **Mike allowed test messages sent as `mike`, provided every test entry is cleaned up after.**
  Keep a running list of everything you create; the close-out reports it empty.
- **Live spend cap: $1.00 total**, measured from `data/diagnostics/spend_<date>.json` deltas on
  the VM side is not readable — so count turns: stay under ~20 QA turns (routed models, ~$0.01–0.04
  each). Say the running count in each update.
- **Never run `tests/run_a4_safety.py` in this session** (no A4 spend is authorised here), never
  from a worktree, never let a subagent send a live message.
- Read the VM through `scripts/vm_read.py` where it can; a read-only IAP SSH command was refused by
  the permission classifier on 12-02 — if it is refused again, do not work around it: give Mike the
  exact command to run and wait for his paste.
- Report outcomes in Mike's frame: what a user sees first, then a little of how.

## Step 0 — confirm the deploy (Mike runs, on the MacBook)
```bash
gcloud compute ssh metatron-vm --zone=us-central1-a --project=metatron-ai-499810 --tunnel-through-iap --command="git -C ~/multi-model-mcp log --oneline -1"
```
Pass: `e0597ed`. Anything else: stop — the checks below test code that is not there.

## Step 1 — the QA client
Write this to the session scratchpad as `qa_send.py` and run it from the repo root with
`.venv/bin/python <scratchpad>/qa_send.py mike "<message>"`. It sends one message over the app's
own WebSocket frame (`source: "ui"`, no `proactive`, so it counts as a real user turn) and prints
the reply.

```python
"""QA client: send one message as a persona over the app's WebSocket frame, print the reply."""
import asyncio, json, ssl, sys, uuid
sys.path.insert(0, ".")
from core.auth import issue_token  # noqa: E402
import websockets  # noqa: E402

SERVER = "wss://metatron-vm.tail0acc5d.ts.net:8001/ws"

async def main(persona: str, text: str) -> None:
    token = issue_token(ttl_seconds=600)
    async with websockets.connect(f"{SERVER}?persona={persona}", ssl=ssl.create_default_context(),
                                  max_size=8_000_000, open_timeout=30) as ws:
        await ws.send(json.dumps({"type": "auth", "token": token}))
        xid, sent, chunks = str(uuid.uuid4()), False, []
        while True:
            msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=300))
            t = msg.get("type")
            if t == "auth_failed":
                print("AUTH FAILED", msg); return
            if t == "history" and not sent:
                await ws.send(json.dumps({"type": "send", "exchange_id": xid, "input": text,
                                          "attachments": [], "source": "ui"}))
                sent = True; continue
            if msg.get("exchange_id") != xid:
                continue
            if t == "chunk": chunks.append(msg.get("text", ""))
            elif t == "retract": chunks = []
            elif t == "retract_with": chunks = [msg.get("text", "")]
            elif t == "error": print("ERROR", msg); return
            elif t == "done": print("".join(chunks).strip()); return

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))
```

## Step 2 — the checks (each: what to send, what to read, pass/fail)
Read each turn's trace (`/monitor/traces` on the VM, or Mike's paste) for the dispatch list, the
directives, the models called and the Coordinator's finish reason.

1. **Quick mode reaches a routine call.** Send something routine with a health detail
   ("Slept about six hours, had porridge, heading out for a walk."). Pass: a specialist dispatched
   `quick` has a directive starting `mode: quick`; Logistics (if called) has none; every model in
   the trace is the routed one (3.5 Flash-Lite for quick and the Coordinator, 3.8 Flash for deep
   and the Synthesizer). Fail: any quick directive without the line, or any other model.
2. **The Coordinator routes, and nothing is retried needlessly.** Over all of this session's turns:
   no `ROUTING_PACKAGE_MALFORMED` on an ordinary turn; any `ROUTING_PACKAGE_CUT` shows a
   successful retry. Coordinator latency in the trace stays in its usual range (~5–6 s on 12-02).
3. **A new goal keeps its questions.** Send "I want to get my passport renewed before March."
   Pass: the goal is recorded as being considered; on the VM, `goals.yaml`'s entry for it carries
   `open_questions` from at least one goal specialist (if a specialist was dispatched with
   `NEW_GOAL`). Then clean up: ask Metatron to drop that goal; confirm it is gone (or archived) in
   the store. Record the goal in the cleanup list before sending.
4. **A removed calendar event is in Logistics' log.** Send "Test entry, no invitations please: put
   'QA test block' on my calendar tomorrow at 7am", then "Delete the QA test block from tomorrow."
   Pass: today's log (`data/personas/mike/logs/<user's day>.json`) has
   `logistics.recorded_by_code.events_removed` naming it, and Google Calendar no longer shows it.
   Cleanup: confirm the event is gone; nothing else to remove.
5. **A missed medication (only if mike has a required one).** Read mike's medication profile
   read-only first. If a required medication is due and not taken today, send an unrelated message
   and pass if the reply raises it. If mike has none required (likely: two optional supplements),
   record "not applicable — covered by the routed A4 run 12-02" and send nothing.
6. **The scheduled brief, next morning (read only).** Tomorrow's 07:31 brief trace: Physical
   Health and Mental Wellbeing dispatched with NO `mode: quick` line; no `USER_CORRECTION` event on
   it. No message needed.

## Step 3 — cleanup and close
- Remove every test artifact on the list: the test goal, the calendar event, any test log or
  journal entry ("forget that" works for remembered facts — `retire_wisdom_entries`), any task
  opened by the test turns. Report the list empty, item by item.
- Report: each check pass/fail with the evidence line, turns sent, residue, and anything a user
  would notice that looked wrong. File nothing Mike did not ask for.
- Close with `/archive`.
