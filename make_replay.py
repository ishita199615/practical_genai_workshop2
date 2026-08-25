#!/usr/bin/env python3
"""
Builds demo1_replay.html -- a browser replay of the real terminal run.

Two jobs:
  1. Let someone watch the demo without a Python environment (preview, share,
     or an absolute-last-resort fallback in the room).
  2. Preserve the pacing. A wall of text lands very differently from output
     that arrives step by step, and the pacing is most of the teaching.

Input is a real pty capture, so the colors are the ones the terminal actually
printed -- not a hand-rebuilt approximation.

    script -qc "python3 demo1_assistant.py --offline" /dev/null > raw_ansi.txt
    python make_replay.py
"""

import html
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))

# The 16-color palette, mapped to something readable on a dark background.
ANSI = {
    "1": "b",            # bold
    "2": "dim",
    "31": "red",
    "32": "green",
    "33": "yellow",
    "36": "cyan",
    "35": "magenta",
}

TOKEN = re.compile(r"\033\[([0-9;]*)m")


def ansi_to_html(line: str) -> str:
    """Convert one line of ANSI-coded text into nested spans."""
    out, open_spans, pos = [], 0, 0

    for m in TOKEN.finditer(line):
        out.append(html.escape(line[pos:m.start()]))
        pos = m.end()
        codes = [c for c in m.group(1).split(";") if c]

        if not codes or codes == ["0"]:
            out.append("</span>" * open_spans)
            open_spans = 0
            continue

        for c in codes:
            cls = ANSI.get(c)
            if cls:
                out.append(f'<span class="{cls}">')
                open_spans += 1

    out.append(html.escape(line[pos:]))
    out.append("</span>" * open_spans)
    return "".join(out)


def classify(plain: str) -> tuple[str, int]:
    """Return (css class, pause-after in ms) for one line.

    The pauses are where the pacing lives: a beat before the agent thinks, a
    longer one on the line that reveals what it chose to skip.
    """
    s = plain.strip()
    if s.startswith("[step"):
        return "step", 700
    if "CALL" in s:
        return "call", 180
    if s.startswith("OK"):
        return "ok", 90
    if s.startswith("--") and s.endswith("-"):
        return "rule", 500
    if not s:
        return "blank", 60
    return "line", 45


CAPTURE = os.path.join(HERE, "raw_ansi.txt")

if not os.path.exists(CAPTURE):
    import sys

    print("No raw_ansi.txt found -- this script rebuilds the replay from a real")
    print("terminal capture, so it needs one first.\n")
    print("  macOS / Linux:")
    print('    script -qc "python demo1_assistant.py --offline" /dev/null > raw_ansi.txt\n')
    print("  Windows (PowerShell) -- no pty, so force color on instead:")
    print("    $env:FORCE_COLOR=1")
    print("    python demo1_assistant.py --offline | Set-Content raw_ansi.txt -Encoding utf8\n")
    print("Then re-run:  python make_replay.py")
    print("\nThe checked-in demo1_replay.html is already current -- you only need")
    print("this if you have edited the inbox or the script's output.")
    sys.exit(1)

with open(CAPTURE, encoding="utf-8", errors="replace") as f:
    raw = f.read()

lines = []
for ln in raw.replace("\r\n", "\n").replace("\r", "").split("\n"):
    plain = TOKEN.sub("", ln)
    cls, pause = classify(plain)
    lines.append({"h": ansi_to_html(ln), "c": cls, "p": pause})

# Trim leading/trailing blanks
while lines and not TOKEN.sub("", lines[0]["h"]).strip():
    lines.pop(0)
while lines and not lines[-1]["h"].strip():
    lines.pop()

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Demo 1 — The Personal Assistant Agent</title>
<style>
  :root {
    --bg: #0d1117; --panel: #010409; --fg: #c9d1d9; --dim: #6e7681;
    --red: #ff7b72; --green: #3fb950; --yellow: #d29922;
    --cyan: #58a6ff; --magenta: #bc8cff; --edge: #21262d;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; background: var(--bg); color: var(--fg);
    font-family: ui-sans-serif, -apple-system, "Segoe UI", Roboto, sans-serif;
    display: flex; flex-direction: column; align-items: center;
    padding: 24px 16px 48px; min-height: 100vh;
  }
  header { max-width: 900px; width: 100%; margin-bottom: 16px; }
  h1 { font-size: 19px; margin: 0 0 4px; font-weight: 650; letter-spacing: -0.01em; }
  .sub { color: var(--dim); font-size: 13.5px; line-height: 1.5; }
  .term {
    width: 100%; max-width: 900px; background: var(--panel);
    border: 1px solid var(--edge); border-radius: 10px; overflow: hidden;
    box-shadow: 0 12px 40px rgba(0,0,0,.5);
  }
  .bar {
    display: flex; align-items: center; gap: 7px;
    padding: 10px 14px; border-bottom: 1px solid var(--edge); background: #0d1117;
  }
  .dot { width: 11px; height: 11px; border-radius: 50%; }
  .bar .t {
    margin-left: 8px; color: var(--dim); font-size: 12px;
    font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
  }
  pre {
    margin: 0; padding: 18px 20px 24px; overflow-x: auto;
    font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
    font-size: 12.5px; line-height: 1.62; white-space: pre; tab-size: 4;
    min-height: 460px; max-height: 68vh; overflow-y: auto;
  }
  .b { font-weight: 700; color: #f0f6fc; }
  .dim { color: var(--dim); }
  .red { color: var(--red); } .green { color: var(--green); }
  .yellow { color: var(--yellow); } .cyan { color: var(--cyan); }
  .magenta { color: var(--magenta); }
  .ln { display: block; animation: in .16s ease-out; }
  @keyframes in { from { opacity: 0; transform: translateY(2px); } to { opacity: 1; } }
  .cursor {
    display: inline-block; width: 8px; height: 14px; background: var(--green);
    vertical-align: -2px; animation: blink 1.1s steps(2) infinite;
  }
  @keyframes blink { 50% { opacity: 0; } }
  .controls {
    max-width: 900px; width: 100%; margin-top: 14px;
    display: flex; gap: 9px; align-items: center; flex-wrap: wrap;
  }
  button {
    background: #21262d; color: var(--fg); border: 1px solid #30363d;
    padding: 7px 15px; border-radius: 6px; cursor: pointer;
    font-size: 13px; font-family: inherit; font-weight: 500;
  }
  button:hover { background: #30363d; border-color: #8b949e; }
  button.primary { background: #238636; border-color: #2ea043; color: #fff; }
  button.primary:hover { background: #2ea043; }
  .hint { color: var(--dim); font-size: 12.5px; margin-left: auto; }
  footer {
    max-width: 900px; width: 100%; margin-top: 26px;
    color: var(--dim); font-size: 13px; line-height: 1.62;
    border-top: 1px solid var(--edge); padding-top: 18px;
  }
  footer b { color: var(--fg); font-weight: 600; }
  footer p { margin: 0 0 11px; }
</style>
</head>
<body>
<header>
  <h1>Demo 1 — The Personal Assistant Agent</h1>
  <div class="sub">
    LangGraph + Gemini · 40 synthetic emails · Practical Generative AI, UHS<br>
    A replay of a real <code>--offline</code> run. Nothing here touches a mailbox.
  </div>
</header>

<div class="term">
  <div class="bar">
    <span class="dot" style="background:#ff5f57"></span>
    <span class="dot" style="background:#febc2e"></span>
    <span class="dot" style="background:#28c840"></span>
    <span class="t">python demo1_assistant.py</span>
  </div>
  <pre id="out"></pre>
</div>

<div class="controls">
  <button class="primary" id="play">Replay</button>
  <button id="speed">Speed: 1×</button>
  <button id="skip">Skip to end</button>
  <span class="hint">40 messages in · 8 opened · one prioritized list out</span>
</div>

<footer>
  <p><b>Watch for the moment at step 2.</b> The agent opens 8 of 40 threads. It
  skips <code>msg-004</code> — 22 replies, the longest thread in the inbox — and
  opens <code>msg-001</code>, which has one. Length is not importance, and it
  worked that out from a subject line.</p>
  <p><b>Then read the note at the bottom.</b> It connected two unrelated emails:
  the learner's makeup assessment has to be recorded <i>before</i> the Section B
  roster is filed, or his employer won't reimburse him. Nobody told it those two
  messages were related.</p>
  <p><b>And the part it got wrong.</b> That skipped cluster thread does contain a
  real action buried in reply 22 — the GPU partition and the shared JupyterHub go
  offline Aug 17–19. A defensible call that still cost something. That is what
  delegating judgment costs, and it is the argument for keeping a human in the
  loop.</p>
</footer>

<script>
const LINES = __LINES__;
const out = document.getElementById('out');
const playBtn = document.getElementById('play');
const speedBtn = document.getElementById('speed');
const skipBtn = document.getElementById('skip');
const SPEEDS = [1, 2, 4, 0.5];
let si = 0, timer = null, idx = 0;

function cursor() {
  const c = document.createElement('span');
  c.className = 'cursor';
  c.id = 'cur';
  return c;
}

function reset() {
  clearTimeout(timer);
  out.textContent = '';
  idx = 0;
  out.appendChild(cursor());
}

function step() {
  if (idx >= LINES.length) {
    const c = document.getElementById('cur');
    if (c) c.remove();
    playBtn.textContent = 'Replay';
    return;
  }
  const L = LINES[idx++];
  const el = document.createElement('span');
  el.className = 'ln';
  el.innerHTML = L.h + '\\n';
  out.insertBefore(el, document.getElementById('cur'));
  out.scrollTop = out.scrollHeight;
  timer = setTimeout(step, L.p / SPEEDS[si]);
}

function play() {
  reset();
  playBtn.textContent = 'Running…';
  step();
}

function skip() {
  clearTimeout(timer);
  out.innerHTML = LINES.map(L => '<span class="ln">' + L.h + '\\n</span>').join('');
  out.scrollTop = 0;
  playBtn.textContent = 'Replay';
  idx = LINES.length;
}

playBtn.onclick = play;
skipBtn.onclick = skip;
speedBtn.onclick = () => {
  si = (si + 1) % SPEEDS.length;
  speedBtn.textContent = 'Speed: ' + SPEEDS[si] + '×';
};

play();
</script>
</body>
</html>
"""

page = PAGE.replace("__LINES__", json.dumps(lines))
out_path = os.path.join(HERE, "demo1_replay.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(page)

print(f"wrote {out_path} ({len(lines)} lines, {len(page):,} bytes)")
