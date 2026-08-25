# The Triage Loop — how Demo 1 works

Two files, one mechanism. [`demo1_assistant.py`](demo1_assistant.py) is the Python loop
that does the thinking. [`demo1_streamlit.py`](demo1_streamlit.py) is the page that shows
you each thought as it happens. This is the whole thing, in plain words.

## The big idea

There is no clever streaming code, no websocket, nothing magic. The backend is a tiny
loop with exactly two workers — one that **thinks** and one that **acts** — that hand off
to each other until the thinking-worker says "I'm done, here's the list." The frontend
doesn't poll it or refresh; it just asks the loop for its next step, and every time the
loop hands one back, the page adds one more card to the screen. That's the entire "live"
effect.

## The loop, as a diagram

```mermaid
flowchart TD
    subgraph BACKEND["demo1_assistant.py — the Python loop"]
        START([START]) --> AGENT["agent node<br/>one call to the model:<br/>MODEL.invoke(messages)"]
        AGENT --> Q1{"asked for<br/>a tool?"}
        Q1 -- "no (rare)" --> END1([END])
        Q1 -- yes --> TOOLS["tools node<br/>runs list_inbox_tool /<br/>read_thread_tool /<br/>submit_triage_tool"]
        TOOLS --> Q2{"was that<br/>submit_triage_tool?"}
        Q2 -- "no — loop back" --> AGENT
        Q2 -- yes --> END2([END])
    end

    subgraph FRONTEND["demo1_streamlit.py — what you see"]
        CARD1["'Step N — agent' card:<br/>thinking text + tool call"]
        CARD2["tool result card:<br/>e.g. list_inbox_tool → 3,845 chars"]
        CARD3["final render:<br/>priority list + token-cost metrics"]
    end

    AGENT -.shows up as.-> CARD1
    TOOLS -.shows up as.-> CARD2
    END2 -.shows up as.-> CARD3
```

Left: the LangGraph loop — two nodes, two decisions, one repeat. Right: what the
Streamlit page draws the instant each backend step produces it. The dotted arrows are
the only "connection" that exists — there's no separate sync step.

## Step by step, in plain words

1. **You click "Run triage."** Streamlit resets its counters, picks a model (Claude,
   Gemini, or the offline recording), and calls `graph.stream(inputs)`. That one call
   starts the whole loop and hands back a fresh snapshot of the conversation after
   *every single step* — not just at the end.

2. **The agent node thinks.** One call to the model with the conversation so far. It
   answers with either plain text, or a request to call a tool (`list_inbox_tool`,
   `read_thread_tool`, or `submit_triage_tool`). Streamlit sees this snapshot arrive and
   draws it as a new "Step N — agent" card.

3. **The tools node acts.** Whatever the agent asked for actually runs — reading the
   inbox table, opening one thread, or filing the finished triage — and the result goes
   back into the conversation. Streamlit draws this as a second card: which tool ran,
   and how much it returned.

4. **Back to the agent — and repeat.** The agent sees the tool's result and decides
   again: read another thread, or stop? A typical run loops through this three or four
   times, opening roughly 8 of the 40 messages before it's satisfied.

5. **It calls `submit_triage_tool` — loop ends.** The moment that specific tool is
   called, the graph exits straight to `END` instead of asking the model to think one
   more time. Streamlit notices the triage is present in the snapshot and switches from
   "one more card" to rendering the final priority list and the token math.

## How it knows when to stop

> [!NOTE]
> **Two small questions, asked over and over:**
>
> **After the agent node:** "did it just ask for a tool?" If yes, go run the tool. If
> no, it must be finished — go to `END`.
>
> **After the tools node:** "was that tool `submit_triage_tool`?" If yes, stop right
> there. If no (it just read an inbox listing or one thread), go back to the agent so it
> can decide what to do next.
>
> That's the entire control flow. No step count, no timer — the loop stops exactly when
> the model decides it has enough to submit, which is also why a run can take 3 tool
> calls one time and 9 the next.

## One more thing

Offline mode and live mode run this exact same graph — the only thing that changes is
what sits behind `MODEL.invoke()`: a real API call, or a recorded transcript replayed
turn by turn.
