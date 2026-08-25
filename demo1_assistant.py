#!/usr/bin/env python3
"""
Demo 1 -- The Personal Assistant agent
Practical Generative AI workshop, University of Houston System

An agent reads a crowded inbox, decides what actually matters, and hands back a
prioritized action list. Built on LangGraph (open source) with Google Gemini as
the model -- both approved for UHS use.

    Live run:     python demo1_assistant.py
    No wifi:      python demo1_assistant.py --offline
    Slow it down: python demo1_assistant.py --offline --pace 1.2

The graph is identical in both modes. Offline swaps the model for a recording
and nothing else, which is itself worth saying out loud on stage.

COMPLIANCE: every email in mock_email_api.py is synthetic. This script never
connects to a mailbox, never authenticates against a UHS system, and never
sends anything. Use your own personal API key, never a UHS-issued one.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from typing import Annotated, Any, Sequence, TypedDict

from mock_email_api import (
    INBOX_SIZE,
    approx_tokens,
    fetch_thread,
    full_inbox_dump,
    inbox_table,
)

# ==========================================================================
# 0a. The .env file
#
#     Hand-rolled rather than pulling in python-dotenv, for two reasons: the
#     dependency list stays at two lines, and --offline keeps working on a
#     machine with nothing installed at all.
#
#     A real environment variable always wins over the file. That way
#     `GEMINI_MODEL=... python demo1_assistant.py` still overrides for one run
#     without anyone editing a file mid-demo.
# ==========================================================================


def load_env_file(path: str | None = None) -> list[str]:
    """Read KEY=VALUE lines from .env into os.environ. Returns keys it set.

    Understands blank lines, # comments, `export ` prefixes, and quoted values.
    Never overwrites a variable that is already set.
    """
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.exists(path):
        return []

    loaded = []
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[len("export "):].lstrip()
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip()
            # Strip one matched pair of surrounding quotes, if present.
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            if key and key not in os.environ:
                os.environ[key] = value
                loaded.append(key)
    return loaded


ENV_KEYS_LOADED = load_env_file()


# ==========================================================================
# 0. Terminal presentation helpers
#    A demo nobody can read from the back row is not a demo.
# ==========================================================================

# The output uses '·' and '—'. On Windows, Python picks the ANSI codepage
# (cp1252) for a redirected stdout, which cannot encode either -- they come out
# as '?' and the separators turn to mojibake the moment anyone pipes the demo
# to a file. Ask for UTF-8 explicitly; harmless everywhere else.
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError, OSError):
        pass  # Exotic stream. Not worth failing a demo over.

# Color when attached to a terminal. NO_COLOR turns it off; FORCE_COLOR turns
# it on even when redirected, which is how make_replay.py captures the ANSI
# codes on Windows, where there is no `script`/pty to fake a terminal with.
_COLOR = (
    os.environ.get("NO_COLOR") is None
    and (sys.stdout.isatty() or os.environ.get("FORCE_COLOR") not in (None, "", "0"))
)


def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _COLOR else text


BOLD = lambda t: _c("1", t)          # noqa: E731
DIM = lambda t: _c("2", t)           # noqa: E731
CYAN = lambda t: _c("36", t)         # noqa: E731
GREEN = lambda t: _c("32", t)        # noqa: E731
YELLOW = lambda t: _c("33", t)       # noqa: E731
RED = lambda t: _c("31", t)          # noqa: E731
MAGENTA = lambda t: _c("35", t)      # noqa: E731

PACE = 0.0  # seconds to pause between steps; --pace makes the loop watchable


def beat(mult: float = 1.0) -> None:
    if PACE:
        time.sleep(PACE * mult)


def rule(title: str = "") -> None:
    width = 74
    if title:
        pad = "-" * max(0, width - len(title) - 3)
        print(f"\n{DIM('--')} {BOLD(title)} {DIM(pad)}")
    else:
        print(DIM("-" * width))


# ==========================================================================
# 1. Tools -- the only things the agent can actually do
#
#    Note the asymmetry. list_inbox is cheap and returns no bodies.
#    read_thread is expensive and returns everything. The agent has to choose.
# ==========================================================================

from langchain_core.tools import tool  # noqa: E402

# Every character the agent pulls in, tallied as we go.
TOOL_CHARS: dict[str, int] = {"list_inbox": 0, "read_thread": 0}
THREADS_READ: list[str] = []


@tool
def list_inbox_tool() -> str:
    """List every message in the inbox as a compact table: id, sender, reply
    count, and subject line -- but NOT the message bodies. Call this first to see
    what is there before deciding what is worth reading in full."""
    payload = inbox_table()
    TOOL_CHARS["list_inbox"] += len(payload)
    return payload


@tool
def read_thread_tool(message_id: str) -> str:
    """Read the full text of one email thread, including every reply. This is
    expensive for long threads -- only call it for messages whose subject line
    suggests they need action. Pass the message id, e.g. 'msg-001'."""
    body = fetch_thread(message_id)
    TOOL_CHARS["read_thread"] += len(body)
    THREADS_READ.append(message_id)
    return body


# The shape of the answer, declared up front.
#
# This is the "structured output" idea from the slide, and it is not cosmetic.
# Describing every field explicitly is what lets the model emit JSON that the
# rest of the program can rely on.
#
# Written as a plain JSON Schema rather than a nested Pydantic model on purpose.
# Nested Pydantic models compile to a schema with a $defs section and internal
# $ref pointers, and Gemini's function-calling converter drops those -- you get
# an "array of unspecified object" and the model fills it with whatever it likes.
# Spelling the fields out inline is both safer and, for teaching, clearer: this
# dict is literally what the model is shown.

TRIAGE_SCHEMA = {
    "type": "object",
    "properties": {
        "action_items": {
            "type": "array",
            "description": "Everything needing action, highest priority first",
            "items": {
                "type": "object",
                "properties": {
                    "message_id": {"type": "string",
                                   "description": "Source message, e.g. 'msg-001'"},
                    "sender": {"type": "string", "description": "Who sent it, by name"},
                    "priority": {"type": "string",
                                 "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"]},
                    "deadline": {"type": "string",
                                 "description": "When it's due, in plain words, or 'none'"},
                    "action": {"type": "string",
                               "description": "One line, imperative. What the human must DO."},
                    "why": {"type": "string",
                            "description": "One short line: why this priority"},
                },
                "required": ["message_id", "sender", "priority", "deadline",
                             "action", "why"],
            },
        },
        "skipped": {
            "type": "array",
            "description": "Ids of messages needing no action at all",
            "items": {"type": "string"},
        },
        "note": {"type": "string",
                 "description": "One sentence for the human about the inbox overall"},
    },
    "required": ["action_items", "skipped", "note"],
}


@tool("submit_triage_tool", args_schema=TRIAGE_SCHEMA)
def submit_triage_tool(action_items: list, skipped: list, note: str) -> str:
    """Submit the finished triage. Call this exactly once, when you are done
    reading. Do not write the answer as prose -- it must come through this tool."""
    return "TRIAGE_ACCEPTED"


TOOLS = [list_inbox_tool, read_thread_tool, submit_triage_tool]
TOOLS_BY_NAME = {t.name: t for t in TOOLS}


# ==========================================================================
# 2. The prompt
# ==========================================================================

SYSTEM_PROMPT = """You are a triage assistant for a busy university faculty member.
Today is Friday, August 14, 2026.

Your job: find what genuinely requires this person's attention, and ignore the rest.

Work in this order:
1. Call list_inbox_tool once to see what is in the inbox.
2. Look at the metadata. Decide which messages plausibly need action. Marketing,
   newsletters, and no-action-needed notices do not.
3. Call read_thread_tool ONLY on the messages you judged worth reading. Reading
   everything is a failure -- a very long thread can be pure noise, and thread
   length is not the same as importance.
4. Call submit_triage_tool exactly once with your finished list.

Priority rules:
- CRITICAL = a hard deadline inside 72 hours, or someone's aid/status/health at risk.
- HIGH = a real deadline next week, or a person waiting on a reply from you.
- MEDIUM = matters, but no near deadline.
- LOW = do it eventually.

Each action must be something the human can actually do, written as an
instruction. "File the DSI 313 Section B roster before 5 PM" -- not "review the roster."
Be terse. This is a to-do list, not an essay."""


# ==========================================================================
# 3. The graph
#
#    Two working nodes and one conditional edge. Agent thinks, tools act,
#    control comes back to the agent. That is the ReAct loop from the appendix,
#    and it is genuinely all there is to it.
# ==========================================================================

from langchain_core.messages import (  # noqa: E402
    AIMessage,
    BaseMessage,
    SystemMessage,
    ToolMessage,
)
from langgraph.graph import END, START, StateGraph  # noqa: E402
from langgraph.graph.message import add_messages  # noqa: E402


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    triage: dict[str, Any] | None


STEP = {"n": 0}


def agent_node(state: AgentState) -> dict:
    """The thinking half of the loop: one model call, in or out of tools."""
    STEP["n"] += 1
    tag = MAGENTA("[step %d]" % STEP["n"])
    print(f"\n{tag} {BOLD('agent')} {DIM('-> thinking...')}")
    beat()

    response = MODEL.invoke(state["messages"])

    if getattr(response, "content", None):
        text = response.content
        if isinstance(text, list):  # some models return content blocks
            text = " ".join(str(b.get("text", "")) for b in text if isinstance(b, dict))
        text = str(text).strip()
        if text:
            print(DIM("           ") + CYAN(text[:400].replace("\n", "\n           ")))

    for tc in response.tool_calls:
        args = json.dumps(tc["args"])
        if len(args) > 120:
            args = args[:117] + "..."
        print(f"           {YELLOW('CALL')} {BOLD(tc['name'])}{DIM('(' + args + ')')}")
    beat()
    return {"messages": [response]}


def tool_node(state: AgentState) -> dict:
    """The acting half: run whatever the agent asked for, hand back the result."""
    out: list[ToolMessage] = []
    triage = None

    for tc in state["messages"][-1].tool_calls:
        result = TOOLS_BY_NAME[tc["name"]].invoke(tc["args"])

        if tc["name"] == "submit_triage_tool":
            triage = tc["args"]
            preview = f"{len(tc['args'].get('action_items', []))} action items"
        else:
            preview = f"{len(str(result)):,} chars returned"

        print(f"           {GREEN('OK  ')} {tc['name']} {DIM('-> ' + preview)}")
        out.append(
            ToolMessage(content=str(result), name=tc["name"], tool_call_id=tc["id"])
        )
        beat(0.6)

    return {"messages": out, "triage": triage} if triage else {"messages": out}


def should_continue(state: AgentState) -> str:
    """The branch after the agent thinks: did it ask for a tool, or is it done?"""
    if state.get("triage"):
        return "done"
    last = state["messages"][-1]
    return "act" if getattr(last, "tool_calls", None) else "done"


def after_tools(state: AgentState) -> str:
    """The branch after the tools run.

    Without this the loop would bounce back to the agent one last time after
    the triage was already submitted -- a wasted model call, and on stage, a
    confusing extra step on screen. Knowing when to stop is part of the design.
    """
    return "done" if state.get("triage") else "think"


def build_graph():
    g = StateGraph(AgentState)
    g.add_node("agent", agent_node)
    g.add_node("tools", tool_node)
    g.add_edge(START, "agent")
    g.add_conditional_edges("agent", should_continue, {"act": "tools", "done": END})
    g.add_conditional_edges("tools", after_tools, {"think": "agent", "done": END})
    return g.compile()


# ==========================================================================
# 4. The model -- live, or a recording
#
#    OfflineModel implements the one method the graph uses: .invoke(messages).
#    The graph cannot tell the difference, which is the point.
# ==========================================================================

MODEL: Any = None

FALLBACK_MODEL = "gemini-3.5-flash"


def resolve_model(cli_model: str | None = None) -> str:
    """Which model to run, in precedence order: --model, then GEMINI_MODEL
    (real env var or .env), then the free-tier default.

    Resolved on call, never at import. An earlier version cached this in a
    module-level constant, which meant --model was read after the constant had
    already been bound and the flag silently did nothing -- the banner would
    say one model while the run used another.
    """
    return cli_model or os.environ.get("GEMINI_MODEL") or FALLBACK_MODEL


def make_live_model(model: str | None = None):
    from langchain_google_genai import ChatGoogleGenerativeAI

    model = resolve_model(model)
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        here = os.path.dirname(os.path.abspath(__file__))
        print(RED("\nNo API key found."))
        print("  Put one in .env:  GEMINI_API_KEY=...   (aistudio.google.com/apikey)")
        print(f"                    {os.path.join(here, '.env')}")
        print("  Or export it:     export GEMINI_API_KEY='...'")
        print(f"  Or run offline:   python {os.path.basename(__file__)} --offline\n")
        sys.exit(1)

    llm = ChatGoogleGenerativeAI(
        model=model,
        temperature=0.2,      # triage should be boring and repeatable
        max_retries=2,
        google_api_key=key,
    )
    return llm.bind_tools(TOOLS)


class OfflineModel:
    """A recording of a real run, replayed turn by turn.

    Used when the wifi dies, the API key rate-limits, or you are presenting from
    a room with no network. Produces the same output the live agent produced.
    """

    def __init__(self, script: list[dict]):
        self.script = script
        self.turn = 0

    def invoke(self, messages, config=None):
        if self.turn >= len(self.script):
            return AIMessage(content="(end of recording)")
        turn = self.script[self.turn]
        self.turn += 1
        return AIMessage(
            content=turn.get("content", ""),
            tool_calls=[
                {"name": tc["name"], "args": tc["args"], "id": f"call_{self.turn}_{i}"}
                for i, tc in enumerate(turn.get("tool_calls", []))
            ],
        )


def load_offline_script() -> list[dict]:
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "offline_run.json"), encoding="utf-8") as f:
        return json.load(f)


# ==========================================================================
# 5. Rendering the result
# ==========================================================================

PRIORITY_STYLE = {
    "CRITICAL": (RED, "!!"),
    "HIGH": (YELLOW, "! "),
    "MEDIUM": (CYAN, "~ "),
    "LOW": (DIM, ". "),
}

# Things models say when they mean "no deadline". Not worth printing.
_NO_DEADLINE = {"", "none", "none stated", "n/a", "na", "no deadline", "-"}


def render(triage: dict) -> None:
    items = triage.get("action_items", [])
    skipped = triage.get("skipped", [])

    rule("YOUR MORNING, IN PRIORITY ORDER")
    print()
    for it in items:
        priority = str(it.get("priority", "?")).upper()
        style, mark = PRIORITY_STYLE.get(priority, (DIM, "  "))
        print(f"  {style(mark)} {style(priority.ljust(8))} "
              f"{BOLD(it.get('action', '(no action)'))}")

        meta = "%s  ·  %s" % (it.get("sender", "?"), it.get("message_id", "?"))
        deadline = str(it.get("deadline", "")).strip()
        if deadline.lower() not in _NO_DEADLINE:
            meta += f"  ·  due {deadline}"
        print(f"             {DIM(meta)}")
        if it.get("why"):
            print(f"             {DIM(it['why'])}")
        print()

    if skipped:
        shown = ", ".join(skipped[:6])
        more = f" (+{len(skipped) - 6} more)" if len(skipped) > 6 else ""
        print(f"  {DIM('Dismissed without opening: %d messages' % len(skipped))}")
        print(f"  {DIM(shown + more)}")
    if triage.get("note"):
        print(f"\n  {CYAN(triage['note'])}")


def render_token_math() -> None:
    """The teaching moment. Real numbers from the run that just happened."""
    naive = approx_tokens(full_inbox_dump())
    scan_tokens = TOOL_CHARS["list_inbox"] // 4
    read_tokens = TOOL_CHARS["read_thread"] // 4
    actual = scan_tokens + read_tokens
    saved = (1 - actual / naive) * 100 if naive else 0

    rule("WHAT IT COST")
    print()
    print("  Paste the whole inbox into one prompt   " + BOLD("%7d" % naive) + " tokens")
    print("  What this agent actually pulled in      " + BOLD(GREEN("%7d" % actual)) + " tokens")
    print(DIM("    - metadata scan (all %d messages)     %7d" % (INBOX_SIZE, scan_tokens)))
    print(DIM("    - full threads it chose to open       %7d" % read_tokens))
    print()
    opened = ", ".join(THREADS_READ) or "none"
    print("  " + GREEN(BOLD("%.0f%% fewer tokens" % saved))
          + " — and it opened " + BOLD(str(len(THREADS_READ)))
          + " of %d threads" % INBOX_SIZE)
    print("  " + DIM(opened))
    print()
    print(DIM("  The savings are not a trick. The agent read subject lines first and"))
    print(DIM("  decided what deserved a full read. That decision is the whole skill."))


# ==========================================================================
# 6. Main
# ==========================================================================

def main() -> None:
    global MODEL, PACE

    ap = argparse.ArgumentParser(description="Demo 1 -- Personal Assistant agent")
    ap.add_argument("--offline", action="store_true",
                    help="replay a recorded run; no API key or network needed")
    ap.add_argument("--pace", type=float, default=0.0, metavar="SEC",
                    help="pause between steps so the room can follow (try 0.8)")
    ap.add_argument("--model", default=None,
                    help=f"Gemini model (default {FALLBACK_MODEL}, or $GEMINI_MODEL)")
    args = ap.parse_args()

    PACE = args.pace
    model = resolve_model(args.model)

    mode = "RECORDED RUN" if args.offline else f"LIVE · {model}"
    print()
    print(BOLD("  THE PERSONAL ASSISTANT AGENT"))
    print(DIM(f"  LangGraph + Gemini · synthetic inbox · {mode}"))
    rule()
    print(DIM("  %d messages waiting. The agent has three tools and no instructions" % INBOX_SIZE))
    print(DIM("  about which emails matter. It has to work that out itself."))
    if ENV_KEYS_LOADED and not args.offline:
        print(DIM("  Loaded from .env: %s" % ", ".join(ENV_KEYS_LOADED)))

    MODEL = OfflineModel(load_offline_script()) if args.offline else make_live_model(model)
    graph = build_graph()

    rule("THE LOOP")
    state = graph.invoke(
        {"messages": [SystemMessage(content=SYSTEM_PROMPT),
                      ("user", "Triage my inbox. What do I need to deal with today?")],
         "triage": None},
        {"recursion_limit": 25},
    )

    triage = state.get("triage")
    if not triage:
        print(RED("\n  The agent stopped without submitting a triage."))
        print(DIM("  Run again, or use --offline. Models are not deterministic."))
        sys.exit(2)

    render(triage)
    render_token_math()
    print()


if __name__ == "__main__":
    main()
