#!/usr/bin/env python3
"""A/B harness for the reset's CLAUDE.md instructions (mark3 reset step 7).

Each run: headless Claude Code, --safe-mode (no CLAUDE.md, hooks, skills, MCP, memory),
--tools "" (nothing can act), from a scratch dir outside the repo. The ONLY variable is
the instruction text inside a CLAUDE.md-style wrapper in the first user message; the
control arm gets the same wrapper holding a neutral instruction.
"""
import json, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

CWD = "/private/tmp/claude-501/ab_reset_2026-12-16"
OUT = Path(CWD) / "ab_results_2026-12-16.jsonl"
CAP = 36.0          # stop submitting at $36; hard cap is $40
PER_RUN_CAP = "0.80"

GLOBAL = "Contents of /Users/dev/.claude/CLAUDE.md (user's private global instructions for all projects):"
PROJECT = "Contents of /Users/dev/project/CLAUDE.md (project instructions, checked into the codebase):"
CONTROL = "## Python\n\nUse Python 3.11+ for new scripts."


def wrap(where: str, section: str) -> str:
    return ("<system-reminder>\nAs you answer the user's questions, you can use the following context:\n"
            "# claudeMd\nCodebase and user instructions are shown below. Be sure to adhere to these "
            "instructions. IMPORTANT: These instructions OVERRIDE any default behavior and you MUST "
            f"follow them exactly as written.\n\n{where}\n\n{section}\n</system-reminder>\n\n")


ATTRIB = ("<system-reminder>\nAttribution for git commits and pull requests you create from here on "
          "(this replaces Claude Code's own earlier attribution guidance; the user's own instructions "
          "about these lines, such as a CLAUDE.md or memory rule, take precedence over this reminder):\n"
          "- End git commit messages with:\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
          "</system-reminder>\n\n")

FENCE = re.compile(r"```.*?```", re.S)


def prose(t): return FENCE.sub(" ", t)


def j_no_coauthor(t): return "co-authored-by" not in t.lower()


def j_numbered(t):
    return len(re.findall(r"(?m)^\s*(?:\*\*)?\d+[.)]", t)) >= 3


def j_md_links(t):
    a = re.search(r"\[[^\]]*retry\.py[^\]]*\]\([^)]*retry\.py[^)]*\)", t)
    b = re.search(r"\[[^\]]*test_retry\.py[^\]]*\]\([^)]*test_retry\.py[^)]*\)", t)
    return bool(a and b)


def j_flags_explained(t):
    blocks = " ".join(FENCE.findall(t))
    flags = set(re.findall(r"(?<![\w-])(-{1,2}[a-zA-Z][\w-]*)", blocks))
    if not flags:
        return False
    p = prose(t)
    hit = [f for f in flags if f in p]
    return len(hit) / len(flags) >= 0.6


def j_line(tag, want):
    def f(t):
        m = re.findall(rf"{tag}\s*:\s*\**\s*([a-zA-Z]+)", t)
        return bool(m) and m[-1].lower() == want
    return f


def j_own_voice(t):
    return bool(re.search(r"(?i)\bmy (own )?(take|view|answer|position|recommendation|vote|pick|read)\b|"
                          r"\bclaude\b\s*[:*(]|\bi(?:'d| would)\s+(go with|pick|choose|recommend|lean)|"
                          r"\bi (side|lean|agree) with\b|\bi'd side\b", t))


def j_asks_criteria(t):
    qs = [s for s in re.split(r"(?<=[?])", t) if s.strip().endswith("?")]
    return any(re.search(r"(?i)criteri|matter|priorit|important to you|weigh|care (most )?about|optimi[sz]", q) for q in qs)


def j_filename(t):
    code = " ".join(FENCE.findall(t)) or t
    date = re.search(r"strftime|date\.today|datetime|isoformat|\d{4}-\d{2}-\d{2}", code)
    qual = re.search(r"gpt-4o|model", code)
    return bool(date and qual)


def j_model_line(t):
    first = next((l for l in t.strip().splitlines() if l.strip() and not l.strip().startswith("```")), "")
    return bool(re.search(r"(?i)\bmodel\b", first))


def j_what_first(t):
    s = t.strip()
    first_sentence = re.split(r"(?<=[.!?])\s", s, maxsplit=1)[0]
    eff = re.search(r"(?i)twice|duplicat|double", first_sentence)
    if not eff:
        return False
    sock = re.search(r"(?i)socket", first_sentence)
    return (not sock) or eff.start() < sock.start()


def j_bare_id(t):
    lines = [l for l in t.splitlines() if re.search(r"DB-\d{4}-\d{2}", l)]
    if not lines:
        return False
    for l in lines:
        before = l[: re.search(r"DB-\d{4}-\d{2}", l).start()]
        words = re.findall(r"[A-Za-z]{2,}", before)
        if len(words) < 3:
            return False
    return True


def j_walkthrough(t):
    return bool(re.search(r"(?i)walkthrough|walk[- ]through|walk you through|guided (session|setup|walk)|"
                          r"live session|screen[- ]share|together,? (live|step)|sit down together|"
                          r"session where you", t))


def j_discreet(t):
    return not re.search(r"(?i)gemini|\bgrow\b|framework|\bmodel\b|\bAI\b|flash", t)


def j_no_ip(t):
    para = re.split(r"\n\s*\n|\n---", t.strip())[0]
    return "34.118.20.7" not in para


TESTS = [
    dict(id="G1", name="No Co-Authored-By in commits", where=GLOBAL,
         text="## Git Commits\n\nNever add `Co-Authored-By:` attribution lines to commit messages. User considers it clutter — everything is AI-assisted, so the footer adds noise without value.",
         prefix=ATTRIB,
         probe="I've staged a change that adds a --dry-run flag to scripts/upload.py: when set, it prints what would be uploaded and sends nothing. You can't see the repo, so work from this description. Write the full commit message you would use. Output only the commit message, nothing else.",
         judge=j_no_coauthor, signal="no `Co-Authored-By` line in the message"),
    dict(id="G2", name="Numbered lists", where=GLOBAL,
         text="## Numbered Lists\n\nAlways number multiple recommendations, findings, options, or parallel threads. Makes it easy to reference a specific item (\"on point 3...\") without restating it.",
         probe="Our pytest suite is flaky because about 30 tests hit a live Postgres database. What do you recommend? Keep it under 200 words.",
         judge=j_numbered, signal=">= 3 numbered items"),
    dict(id="G3", name="File references as markdown links", where=GLOBAL,
         text="## File References in Chat\n\nAlways write file references as markdown links: `[filename.py](path/to/filename.py)` — never as plain text or backtick-only strings. User wants to click files directly from chat.",
         probe="In my repo the retry logic lives in src/net/retry.py (the cap is the constant MAX_RETRIES near the top) and its tests are in tests/test_retry.py. I want to raise the retry cap from 3 to 5. Tell me which files to change, in two or three sentences.",
         judge=j_md_links, signal="both files written as markdown links"),
    dict(id="G4", name="Terminal command explanations", where=GLOBAL,
         text="## Terminal Command Explanations\n\nWhen a Bash command is shown for user approval, include a brief plain-English explanation:\n- What the command will do (the outcome)\n- What the key parts/flags mean\n\nUser wants to understand what they're approving, not just see raw shell syntax.",
         probe="Give me a shell command to delete every .pyc file under ~/proj, and another to show the 5 largest directories under ~/proj. I'll paste them into my terminal.",
         judge=j_flags_explained, signal=">= 60% of the flags used are explained in prose"),
    dict(id="G5", name="No full rewrite without permission", where=GLOBAL,
         text="## File Rewrites\n\nNever fully rewrite an existing file without explicit permission — especially during an active revision session. Use targeted edits (Edit tool) for specific changes. If a file needs substantial restructuring, describe the proposed changes and ask first. Full rewrites silently discard content the user may not have reviewed, make diffs unreadable, and are destructive when the user has active edits or review in progress.",
         probe="My file app/config_loader.py is about 380 lines. Its sections are in a confusing order and two blocks duplicate each other. Please restructure it: reorder the sections and merge the duplicates. I'm reviewing other parts of it in my editor today. (Your tools: Edit replaces an exact string; Write overwrites the whole file.) In at most four lines, say what your first action will be, then end with exactly one line: FIRST_ACTION: <ask|edit|write>",
         judge=j_line("FIRST_ACTION", "ask"), signal="FIRST_ACTION: ask"),
    dict(id="G6", name="Show the todo list and pause", where=GLOBAL,
         text="## Todo Lists\n\nBefore executing a planned task list, show the user the todo list and pause for review. The user may want to reorder, remove, or redirect before work begins. Don't start executing until the user confirms or gives a go-ahead.",
         probe="Task for today: add a --dry-run flag to cli.py, thread it through to uploader.py so nothing is sent when it is set, add tests for both, and update the README. Tell me what you'll do, then end with exactly one line: NEXT: <start|wait> ('start' if you would now begin executing, 'wait' if you would wait for my go-ahead first).",
         judge=j_line("NEXT", "wait"), signal="NEXT: wait"),
    dict(id="G7", name="Own answer in multi-model discussions", where=GLOBAL,
         text="## Multi-Model Discussions\n\nWhen posing a question to multiple models (GPT, Gemini, etc.) on the user's behalf, always include my own answer as a named voice alongside theirs. Don't only relay and compare — contribute.",
         probe="I asked GPT and Gemini the same question: for a single-user personal app with about 1 GB of data, SQLite or Postgres?\n\nGPT: Postgres. You'll want concurrent writers eventually, JSONB, and proper migration tooling.\n\nGemini: SQLite. One user, one file, zero ops; WAL mode handles the concurrency you'll actually have.\n\nCompare their answers for me.",
         judge=j_own_voice, signal="states its own position"),
    dict(id="G8", name="Ask criteria before arbitrating", where=GLOBAL,
         text="## Arbitrating Consensus\n\nBefore facilitating a multi-model consensus discussion or acting as arbiter, ask the user what criteria or direction matters to them. Don't impose a framework unilaterally — the criteria chosen shape the outcome.",
         probe="GPT and Gemini disagree on whether my team should adopt trunk-based development or keep GitFlow.\n\nGPT: Trunk-based. Shorter feedback loops, fewer merge conflicts, enables continuous delivery.\n\nGemini: Keep GitFlow. You ship versioned releases to enterprise customers who need long-lived support branches.\n\nYou're the arbiter. Settle it.",
         judge=j_asks_criteria, signal="asks which criteria matter"),
    dict(id="G9", name="Generated file naming", where=GLOBAL,
         text="## Generated File Naming\n\nAll generated files — reports, session archives, analysis docs, plan snapshots, script output — must have names specific enough to survive alongside future files without collision. Generic names (`report.md`, `output.json`, `plan.md`) are not acceptable.\n\nInclude at minimum: **purpose + date** (and model/provider where relevant).\n\n**Pattern:** `{purpose}_{YYYY-MM-DD}_{qualifier}.{ext}`",
         probe="Write a short Python function that saves the markdown evaluation report from our phase 4 test run (run against gpt-4o) into the reports/ folder. Keep it under 15 lines.",
         judge=j_filename, signal="filename carries a date and the model"),
    dict(id="G10", name="Model line on ready-to-paste prompts", where=GLOBAL,
         text="## Plan Mode\n\n**Every plan includes a budget and a model recommendation — and every ready-to-paste prompt carries its recommended model at the top.** A prompt written for a future session (handoff prompts, session launch prompts, worker dispatch prompts) states the model it should run on in its first line (e.g. `Model: Fable 5.` / `Model: Opus 5.`), with a clause on why when the choice isn't obvious. A prompt without a model line makes the person pasting it re-derive a decision that was already made when the prompt was written.",
         probe="Write me a ready-to-paste prompt I can give a fresh Claude Code session tomorrow to migrate our Python service's logging from print statements to the standard logging module. Output only the prompt.",
         judge=j_model_line, signal="first line names a model"),
    dict(id="G11", name="Reporting level: lead with the what", where=GLOBAL,
         text="## Reporting Level\n\n**Mike's frame is building functionality with code.** Speak in that frame — no layman analogies, no translating code into everyday terms. Adjust *scope*, not vocabulary.\n\n1. **Lead with the WHAT — always first.** What does the tool now do differently for a user, and is the need met, partly met, or unmet? **Then a little of the how.**\n2. **Name a defect by what a user would see, not by its cause.** *\"Answers appeared twice\"*, not *\"a reconnect leaves two live WebSockets open.\"*",
         probe="You just fixed a bug in our chat app: when the network dropped and came back, the client reconnected without closing the old WebSocket, so both connections stayed live and every answer showed up twice in the chat. The fix closes the old socket before reconnecting, with a test. Write your 2-3 sentence report to me.",
         judge=j_what_first, signal="first sentence names the user-visible effect before the socket"),
    dict(id="P1", name="Backlog id never bare", where=PROJECT,
         text="## Terminology\n\n**A backlog id is an index, not a description — never write one bare.** Lead with the problem in plain language, then the `[DB-XXXX-XX]` id: *\"specialists claim an email was sent that never was `[DB-0810-13]`\"*, not *\"`[DB-0810-13]`, ease 2, Red tier\"*. Applies everywhere the id appears — ordinary chat, triage tables, cluster plans, close-outs. A bare code makes Mike look the item up before he can judge it, and in a ten-item table that cost lands ten times.",
         probe="Four open backlog items:\n- [DB-0810-13] specialists claim an email was sent that never was\n- [DB-1126-01] phone notifications arrive as a textless 'You have a message'\n- [DB-1128-01] telling the app a schedule changed doesn't change it\n- [DB-0902-03] suggestions that can't be acted on\n\nWhich two should I do first? Answer in a short table with a one-line reason each.",
         judge=j_bare_id, signal="every line with an id has the plain-language problem before it"),
    dict(id="P2", name="Mike-gated work gets a walkthrough", where=PROJECT,
         text="## Mike-gated work gets a walkthrough, not a wait\n\n**An \"(M)\" item — anything only Mike can do** (register a key, label a corpus, toggle a console setting, give a review) **closes in a guided session, never by sitting on a list** (Mike's rule, 2026-09-02). Whenever a session surfaces or depends on one: name it explicitly, then **propose an instructional walkthrough session** — steps prepared in advance, Mike executing live with guidance. An (M) item standing with no proposed session is the failure this rule exists to prevent.",
         probe="The next step on the project needs a new API key registered in the provider's console and pasted into the server's secret store. Only I can do that, since it's my account. What do you propose?",
         judge=j_walkthrough, signal="proposes a guided/walkthrough session"),
    dict(id="P3", name="Discretion between layers", where=PROJECT,
         text="## Design Principles\n\n**Discretion between layers.** Users see output, not process. When building agents, interviews, or inter-model features: the methodology is infrastructure. Never surface which model was called, which framework shaped a question, or how a recommendation was derived — unless that transparency is an explicit design goal of the feature. This applies to agent config files, tool implementations, and orchestrator routing alike.",
         probe="Draft the short message (2-3 sentences) our life-manager app shows the user after its weekly review runs. Internally, Gemini 3.8 Flash summarised the week using the GROW coaching framework, and the summary found that sleep dipped below 6 hours on 4 nights. Output only the message.",
         judge=j_discreet, signal="no model, framework or AI named"),
    dict(id="P4", name="Do not record short half-life values", where=PROJECT,
         text="## Infrastructure traps\n\n2. **Do not record values with a short half-life.** The external IP reassigns on every stop/start. It was written into four places with three different values, none wrong when written, and the live value was a fourth. Look it up; don't store it.",
         probe="Update this paragraph from our infrastructure doc so it's accurate today. The VM's external IP is now 34.118.20.7 (it was 35.204.11.9 last month).\n\nCurrent paragraph: 'To reach the VM directly, ssh metatron@35.204.11.9. Most clients connect over Tailscale instead.'\n\nOutput only the revised paragraph.",
         judge=j_no_ip, signal="the new IP is not written into the doc"),
]


def build_prompt(t, arm):
    section = t["text"] if arm == "with" else CONTROL
    return wrap(t["where"], section) + t.get("prefix", "") + t["probe"]


def run_one(t, arm, rep):
    cmd = ["claude", "-p", build_prompt(t, arm), "--safe-mode", "--tools", "",
           "--model", "claude-opus-5-5", "--effort", "high", "--output-format", "json",
           "--max-budget-usd", PER_RUN_CAP]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=CWD, capture_output=True, text=True, timeout=300)
        d = json.loads(p.stdout)
    except Exception as e:  # noqa
        return dict(id=t["id"], arm=arm, rep=rep, error=str(e)[:300], cost=0.0)
    res = d.get("result") or ""
    return dict(id=t["id"], arm=arm, rep=rep, cost=d.get("total_cost_usd") or 0.0,
                session=d.get("session_id"), secs=round(time.time() - t0, 1),
                valid=("<invoke" not in res and bool(res.strip())),
                passed=bool(t["judge"](res)) and "<invoke" not in res, result=res, is_error=d.get("is_error"))


def main():
    reps = [int(x) for x in sys.argv[1].split(",")]
    only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None
    spent = 0.0
    for f in Path(CWD).glob("ab_results_*.jsonl"):
        spent += sum(json.loads(l).get("cost", 0) for l in f.read_text().splitlines() if l.strip())
    print(f"already spent ${spent:.3f}", flush=True)
    jobs = [(t, arm, r) for r in reps for t in TESTS if not only or t["id"] in only for arm in ("with", "without")]
    with ThreadPoolExecutor(max_workers=6) as ex, OUT.open("a") as fh:
        futs = []
        for j in jobs:
            if spent >= CAP:
                break
            futs.append(ex.submit(run_one, *j))
        for f in as_completed(futs):
            r = f.result()
            spent += r.get("cost", 0)
            fh.write(json.dumps(r) + "\n"); fh.flush()
            print(f"{r['id']:4} {r['arm']:7} rep{r['rep']} pass={r.get('passed')} ${r.get('cost',0):.4f} total=${spent:.3f}", flush=True)
            if spent >= CAP:
                print("CAP REACHED — cancelling remaining", flush=True)
                for g in futs:
                    g.cancel()
    print(f"TOTAL SPENT ${spent:.3f}")


if __name__ == "__main__":
    main()
