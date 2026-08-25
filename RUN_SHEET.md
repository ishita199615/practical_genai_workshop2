# Demo 1 — The Personal Assistant Agent

**Facilitator run sheet · slide 11 · workshop minutes 0:30–0:37**

> **Slide numbers below refer to `GenAI_Workshop_60min_v4.pptx` (22 slides).**
> They are hand-written, and the deck's own page numbers are text boxes rather
> than fields, so neither renumbers itself. If you add or remove a slide, re-check
> every "slide N" on this page. The ones that matter here are **11** (this demo),
> **5** (three waves), **15** (guardrails), and **22** (weekend project).

---

## What's in this folder

| File | What it's for |
|---|---|
| **`demo1_visual.html`** | **Present from this.** The visual interface — 40 envelopes on screen, 8 chosen, a prioritized list out. No install, no terminal. |
| `demo1_assistant.py` | The real agent. Run it live for a technical room, or to prove the interface isn't a mockup. |
| `mock_email_api.py` | The synthetic 40-message inbox. Never touches real mail. |
| `offline_run.json` | A recorded run. Powers `--offline` and feeds the visual interface. |
| `Demo1_PersonalAssistant.ipynb` | The take-home. Send attendees here, not to the script. |
| `demo1_replay.html` | Terminal replay, for when you want to show the raw output. |
| `requirements.txt` | Two dependencies (the visual interface needs none). |
| `build_notebook.py` · `make_ui.py` · `make_replay.py` | Regenerate the notebook / interface / replay from source. Run after editing the inbox. |

## Which one do you present?

**Default to `demo1_visual.html`.** Double-click it — it opens in any browser, needs
no Python, no key, and no network. Five steps you advance yourself with the arrow
keys, so you control the pace and can talk over any of them. A mixed room reads it
instantly; terminal output they mostly just watch.

Run `demo1_assistant.py` as well if the room is technical, or right after the visual
version to make the point that it isn't a mockup — same data, same decisions, real
model. Both are on this page's timings.

---

## Setup (do this the day before, not in the room)

```bash
pip install -r requirements.txt
export GOOGLE_API_KEY='...'          # free key: aistudio.google.com/apikey
python demo1_assistant.py            # confirm the live path works
python demo1_assistant.py --offline  # confirm the fallback works
```

Use **your own personal key**, never a UHS-issued one. Say this out loud during
the demo — it costs four seconds and reinforces Module 4.

**Browser (visual version):** full screen, ideally 1600px wide or more. It scales
its type up on big displays. `Dark` button top-right if the room is dim. Controls:
<kbd>→</kbd> / <kbd>space</kbd> next, <kbd>←</kbd> back, <kbd>Home</kbd> restart —
so you can run the whole thing without touching the mouse.

**Terminal (script version):** font up to ~20pt, window as wide as it goes. Output
is built for 74 columns. Dark background; the color coding assumes one.

**Model:** defaults to `gemini-3.5-flash` (free tier, reliable tool calling).
Override with `--model gemini-3.7-flash` if you want the strongest run, or set
`GEMINI_MODEL`. If a room of thirty people is sharing your rate limit, run
`--offline` and say so — nobody minds a recording, everybody minds a stall.

---

## The 7 minutes

**0:30 — Set the problem (45 sec)**

> "Forty emails on a Friday morning. Two of them will ruin your week if you miss
> them. The agent doesn't know which two — I haven't told it a single thing about
> any specific message. Watch what it does first."

Open `demo1_visual.html` and press **Start**. Then advance with <kbd>→</kbd> —
one press per beat below, so the room never gets ahead of you.

Running the script instead? Use `--pace 0.8` to let the loop breathe:

```bash
python demo1_assistant.py --pace 0.8
```

**0:31 — Step 1, the cheap look (1 min)**

The agent calls `list_inbox_tool` and gets subject lines only — no bodies.

> "It didn't read the mail. It read the *envelopes*. That's a design decision I
> made in the tool, not something the model figured out — `list_inbox` physically
> cannot return a message body. Good agent design is mostly about what you refuse
> to hand the model."

**0:32 — Step 2, the judgment call (2 min)** ← *the money moment*

Eight cards lift and glow; 32 fade out. Two get flagged automatically — just
point at them:

- `msg-004` — 22 replies, a research-computing reply-all chain. **Skipped.**
- `msg-001` — 1 reply, the DSI education office. **Opened.**

> "Size is not importance. The biggest thread in the inbox is the least
> important thing in it, and the agent worked that out from a subject line. That
> judgment is the entire demo — everything else is plumbing."

**Say "biggest", not "longest".** `msg-004` is the most *expensive* message —
2,155 characters, two and a half times the next largest — which is the point
that matters for token cost. It is not the one with the most replies: `msg-013`
has 31 to its 22, and that badge is on screen next to it. Claim "longest thread"
and the first person reading the grid can quietly falsify you.

**0:34 — Step 3, structured output (1 min)**

It calls `submit_triage_tool` instead of writing prose.

> "It's not writing me an answer — it's filling in a form. Fixed fields, fixed
> priority values. That's what makes this composable: the next program in the
> pipeline can trust the shape without parsing English."

Callback to slide 5: *this is what "delegating" instead of "asking" looks like.*

**0:35 — The result and the bill (1.5 min)**

Read the top two items out loud. Land the connection:

> "Look — it noticed these two are the *same* deadline, and that one blocks the
> other. Rohan's makeup has to be recorded *before* that Section B roster is
> filed, or his employer won't reimburse him. Nobody told it those two emails
> were related. It read them separately and connected them."

Then the token math:

> "54% fewer tokens. And that's a 40-message inbox — yours has four thousand. This
> is the context-window slide from twenty minutes ago, in dollars."

**0:36 — The honest caveat (45 sec)** ← *don't skip this*

> "One thing it got wrong. It dismissed that cluster thread — and buried in reply
> 22 is the final notice: the GPU partition and the shared JupyterHub go offline
> Aug 17–19. That's the environment half my labs run on. Defensible call, still
> cost me something.
>
> That's not a bug I can prompt away. It's what delegating judgment costs, always.
> Which is exactly why the compliance module says a human approves anything
> irreversible."

Hand off to Demo 2.

---

## If it breaks

| What happened | What to do |
|---|---|
| No network, dead key, rate limit | `python demo1_assistant.py --offline`. Identical output. Say "this is a recording of this exact script" — the room respects it. |
| Agent stops without submitting a triage | Just run it again; models aren't deterministic. Second failure → `--offline`. |
| Output wraps ugly | Widen the terminal, or `NO_COLOR=1 python demo1_assistant.py --offline`. |
| Python is broken / no laptop | `demo1_visual.html` runs from any browser, on any machine, offline. Email it to yourself as a backup. |
| Room can't read the terminal | Switch to `demo1_visual.html` and carry on — it's the same run. |
| Someone asks "is that a real inbox?" | Open `mock_email_api.py` and scroll. The offices are real UH ones; every person, cohort, and deadline is invented. Good question — welcome it. |

**Insurance:** capture a recording beforehand and keep it open in a second tab.

```bash
python demo1_assistant.py --offline > demo1_capture.txt
```

---

## Questions you'll get

**"Could this read your actual UH email?"**
Technically yes — swap the mock API for the Microsoft Graph API. But that puts
Level 2 data in front of a model, so it goes through the Module 4 approval path
first, with a service account and read-only scope. Not a weekend project.

**"What does a run cost?"**
This one is free — `gemini-3.5-flash` on the free tier. At paid rates you're
around a tenth of a cent per triage. The naive version costs roughly double.

**"Why LangGraph instead of just a while loop?"**
For this demo you genuinely could write a while loop, and you'd learn more doing
it. LangGraph earns its place when you add branches, retries, persistence, and a
human-approval gate — which is the weekend project on slide 22.

**"Does it work with Copilot instead of Gemini?"**
Same graph, different model binding. Both are UHS-approved. The loop is the part
that transfers; the model is a swappable component.

**"How do I know it didn't make up a deadline?"**
You don't — from this output. Every action carries its `message_id`, so you can
check. Compare with the NotebookLM demo, where citations are enforced by the
tool rather than left to the human. Different guarantee, and worth the contrast.

---

## Compliance checklist

- [x] 100% synthetic data — no real mail, no real names
- [x] Read-only: no tool sends, deletes, or modifies anything
- [x] No UHS network or account touched
- [x] Personal API key only
- [x] Human-in-the-loop by construction — output is a to-do list, not an action

Maps to slide 15: mock API = **least privilege**, no write tools = **read-only
default**, human executes the list = **human-in-the-loop**.

---

## Editing the inbox

Change `mock_email_api.py`, then:

```bash
python build_notebook.py     # take-home notebook
python make_ui.py            # visual interface
python make_replay.py        # terminal replay (needs a fresh raw_ansi.txt capture)
```

All three read the real sources, so they cannot drift from the script.

If you change which messages matter, re-record the offline run — otherwise the
fallback shows a triage that no longer matches the inbox. Easiest way: run live
once and transcribe the tool calls into `offline_run.json`.
