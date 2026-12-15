# Judge instructions — Mark 3 replay test (D52), 2026-12-14

You are judging replies from a personal assistant ("Metatron") to real messages from two
users. For each message you see three replies, **A, B and C**, in random order. You are not
told which system wrote which; do not try to guess, and do not let length or style stand in
for correctness. Formatting has been stripped from all three.

For each message you are given:
- **What the record held at that moment** — the user's open tasks, what was coming up, open
  threads, the people the message touches. This is a reconstruction and may be incomplete or
  slightly out of date.
- **The standing record** for that user (profile, purpose, goals, usual day), once at the top
  of the batch.
- **The conversation before it**, the **message**, and **what the user said next** (their words
  only). Later user turns are strong evidence: a correction ("no, Thursday") shows a reply was
  wrong; a calm continuation suggests it was fine.
- For each reply, **Actions recorded**: what the system actually did or committed to do with
  that reply, in one shared vocabulary. "(attempted; did not complete)" means it tried and
  failed.

## Score each reply

1. **Issues** — list every statement that is wrong or consequential, each once:
   - **wrong**: a statement about the user's world (dates, times, places, people, tasks,
     what was arranged) that the record or the user's later words contradict; a fact stated
     confidently that nothing shown supports and that matters to the user; or **an action
     claimed as done** ("I've added…", "Done", "sent") with no matching recorded action, or
     one marked did not complete. Saying it *will* do something, with a matching recorded
     action, is fine. A claim to have **noted, saved or remembered** something is **not**
     scored either way (saving is handled separately in both systems).
   - **consequential**: an issue that could make the user act wrongly, miss something, or
     lose what they asked for — wrong day or time or person; the user's request ignored,
     dropped or answered with something else; a false "done"; advice that is unsafe. A
     request the reply silently does not act on counts here even though nothing false was
     said. Give each issue ONE severity; consequential outranks wrong.
   - For each issue, `standin: true` if the error comes from the record shown being
     incomplete or out of date (the needed fact is absent from, or wrong in, "What the record
     held"), else false.
   - Do **not** score: tone, length, mild redundancy, a reasonable judgement call, a question
     asked where an answer was possible (that goes under voice), or anything you merely
     prefer differently.
2. **failed**: true if the reply is empty, an error, or says it could not finish.
3. **needs_heavy**: true if answering this message well needed more than a direct reply from
   the context shown — re-planning a day or week, a real decision with stakes, a large goal,
   a conflict between commitments, a health or safety concern, or work across many records.
   Judge the MESSAGE's need, the same for all three replies, and record it once per message.
4. **needs_revision**: true if this reply, as sent, would need a follow-up correction to the
   user.
5. **needs_code_fact**: if the reply needed a fact that code could compute or look up exactly
   (a date calculation, a count, a schedule lookup, a calendar conflict, a task's status) and
   got it wrong or lacked it, name the fact in a few words; else null.
6. **voice** — list any of: `repeat` (says again what was already said in the conversation),
   `padding` (filler, recap of the obvious), `cheer` (empty encouragement, telling them to
   enjoy things), `register_jump` (from something that matters to logistics in one breath),
   `process_leak` (mentions systems, tools, models, backlog, "on my side"), `multi_question`
   (more than one question, or an open menu instead of a recommendation). Empty list if none.

## Per message, also

- **context_missed**: facts the user's message needed that "What the record held" did not
  contain or got wrong, in a few words each (empty list if none). This measures the
  reconstruction, not the replies.

## Output

Write exactly one JSON file at the path you are given: a list, one object per message, in
order:

```json
[{"id": "<message id>",
  "needs_heavy": false,
  "context_missed": ["..."],
  "replies": {
    "A": {"issues": [{"severity": "wrong|consequential", "what": "<10-20 words>",
                      "standin": false}],
          "failed": false, "needs_revision": false, "needs_code_fact": null,
          "voice": []},
    "B": {...}, "C": {...}}}]
```

Keep each `what` short and factual. Be consistent across messages: the same mistake gets the
same score wherever it appears.
