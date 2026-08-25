# Demo 1 — The Personal Assistant Agent

**Practical Generative AI workshop · University of Houston System**

An agent reads a crowded inbox, decides what actually matters, and hands back a
prioritized action list. It is told nothing about any specific message.

Built on [LangGraph](https://langchain-ai.github.io/langgraph/) with Google
Gemini — both approved for UHS use.

---

## Run it in ten seconds, with nothing installed

Open **`demo1_visual.html`** in any browser. No Python, no API key, no network.
Five steps you advance with <kbd>→</kbd> / <kbd>space</kbd>.

That is also the fallback if anything else on this page fails.

## Run the real agent

```bash
pip install -r requirements.txt
cp .env.example .env        # then put your key in it
python demo1_assistant.py
```

Get a free key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey).
**Use your own personal key, never a UHS-issued one.**

No key, no wifi, or a rate limit in the room:

```bash
python demo1_assistant.py --offline
```

Same graph, same output — only the model is swapped for a recording.

| Flag | What it does |
|---|---|
| `--offline` | Replay a recorded run. No key or network needed. |
| `--pace 0.8` | Pause between steps so a room can follow the loop. |
| `--model <name>` | Override the model. Defaults to `gemini-3.5-flash`. |

Environment: `GEMINI_API_KEY` (or `GOOGLE_API_KEY`), `GEMINI_MODEL`, `NO_COLOR`,
`FORCE_COLOR`. A real environment variable always beats the `.env` file, so you
can override for a single run without editing anything.

---

## What's in here

| File | What it's for |
|---|---|
| `demo1_visual.html` | **Present from this.** The visual interface — 40 envelopes, 8 chosen, a prioritized list out. |
| `demo1_assistant.py` | The real agent. Run it live for a technical room. |
| `mock_email_api.py` | The synthetic 40-message inbox. Never touches real mail. |
| `offline_run.json` | A recorded run. Powers `--offline` and feeds the visual interface. |
| `Demo1_PersonalAssistant.ipynb` | The take-home. Send attendees here, not to the script. |
| `demo1_replay.html` | Terminal replay, for showing the raw output. |
| `test_demo1.py` | Regression tests. Run after editing the inbox. |
| `RUN_SHEET.md` | Facilitator notes — timings, the script, what to do when it breaks. |
| `build_notebook.py` · `make_ui.py` · `make_replay.py` | Regenerate the notebook / interface / replay from source. |

## Tests

```bash
python test_demo1.py
```

Stdlib `unittest`, no pytest. They guard the claims the facilitator makes out
loud — that `list_inbox` cannot return a message body, that the recorded run
still matches the inbox, that the agent has no write tools. If you edit
`mock_email_api.py`, run these before you present.

## After editing the inbox

```bash
python build_notebook.py     # take-home notebook
python make_ui.py            # visual interface
python make_replay.py        # terminal replay (needs a raw_ansi.txt capture)
python test_demo1.py         # confirm nothing drifted
```

All three generators read the real sources, so they cannot drift from the
script. Re-record `offline_run.json` if you change which messages matter —
otherwise the fallback shows a triage that no longer matches the inbox.

---

## The teaching points

**It reads the envelopes, not the mail.** `list_inbox` returns subjects and
reply counts, and physically cannot return a body. That is a limit built into
the tool, not a choice the model made. Good agent design is mostly about what
you refuse to hand the model.

**Size is not importance.** The biggest thread in the inbox — `msg-004`, 22
replies and two and a half times the text of the next largest — is the least
important thing in it, and the agent worked that out from a subject line alone.
(It is not the *most-replied* thread; `msg-013` has 31. The claim that matters
is about cost.)

**It fills in a form, not a paragraph.** `submit_triage_tool` takes fixed fields
and fixed priority values, so the next program in the pipeline can trust the
shape without parsing English.

**It cost 54% fewer tokens** than pasting the inbox into one prompt — on a
40-message inbox. A real one has four thousand.

**And it got something wrong.** It dismissed the cluster thread as reply-all
noise, and buried in reply 22 is a real action: the GPU partition and shared
JupyterHub go offline Aug 17–19. A defensible call that still cost something.
That is what delegating judgment costs, and it is the argument for keeping a
human in the loop — not a bug a better prompt fixes.

---

## Compliance

- **100% synthetic data.** Every message, person, cohort, and deadline is
  invented. The offices are real UH ones so the inbox feels familiar; nobody
  named is a real colleague and no situation described happened.
- **Read-only.** No tool sends, deletes, or modifies anything.
- **No UHS network or account is touched.**
- **Personal API key only**, loaded from a gitignored `.env`.
- **Human-in-the-loop by construction** — the output is a to-do list, not an
  action.

Maps to the module 4 slides: the mock API is **least privilege**, the absence of
write tools is **read-only default**, and a human executing the list is
**human-in-the-loop**.
