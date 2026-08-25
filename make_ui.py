#!/usr/bin/env python3
"""
Builds demo1_visual.html -- the presentation interface for Demo 1.

The terminal replay shows what the agent printed. This shows what the agent
DID: 40 envelopes on screen, 8 of them chosen, 32 dimmed, a prioritized list
out the other end. For a mixed audience that is the difference between
"I see log output" and "oh, I get it."

Data comes from the real sources -- mock_email_api.py and offline_run.json --
so the interface cannot drift from the script that runs on stage.

    python make_ui.py
"""

import json
import os

from mock_email_api import approx_tokens, fetch_thread, full_inbox_dump, inbox_table, list_inbox

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- source data

messages = list_inbox()

with open(os.path.join(HERE, "offline_run.json"), encoding="utf-8") as f:
    run = json.load(f)

thoughts = [turn.get("content", "") for turn in run]

opened = [
    tc["args"]["message_id"]
    for turn in run
    for tc in turn.get("tool_calls", [])
    if tc["name"] == "read_thread_tool"
]

triage = next(
    tc["args"]
    for turn in run
    for tc in turn.get("tool_calls", [])
    if tc["name"] == "submit_triage_tool"
)

# Real token math, computed the same way the script computes it.
naive = approx_tokens(full_inbox_dump())
scan = approx_tokens(inbox_table())
read = sum(approx_tokens(fetch_thread(mid)) for mid in opened)
actual = scan + read
saved_pct = round((1 - actual / naive) * 100)

for m in messages:
    m["opened"] = m["id"] in opened
    m["tokens"] = approx_tokens(fetch_thread(m["id"]))

DATA = {
    "messages": [
        {
            "id": m["id"],
            "sender": m["sender_name"],
            "subject": m["subject"],
            "replies": m["thread_length"],
            "opened": m["opened"],
            "tokens": m["tokens"],
        }
        for m in messages
    ],
    "thoughts": thoughts,
    "opened": opened,
    "triage": triage,
    "cost": {
        "naive": naive, "scan": scan, "read": read,
        "actual": actual, "saved": saved_pct,
    },
}

# ------------------------------------------------------------------- the page
# Palette: dataviz reference instance. Categorical slots 1 (blue) and 2 (orange)
# for the two components of the agent's token bill; status palette for priority.
# Both validated with scripts/validate_palette.js against both surfaces:
#   light #fcfcfb -> all checks PASS   dark #1a1a19 -> all checks PASS

PAGE = r"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Demo 1 — The Personal Assistant Agent</title>
<style>
:root {
  color-scheme: light;
  --surface:      #fcfcfb;
  --plane:        #f4f4f1;
  --card:         #ffffff;
  --ink:          #0b0b0b;
  --ink-2:        #52514e;
  --muted:        #898781;
  --grid:         #e1e0d9;
  --axis:         #c3c2b7;
  --edge:         rgba(11,11,11,0.10);
  --series-1:     #2a78d6;
  --series-2:     #eb6834;
  --critical:     #d03b3b;
  --serious:      #ec835a;
  --warning:      #fab219;
  --good:         #0ca30c;
  --shadow:       0 1px 2px rgba(11,11,11,.06), 0 8px 24px rgba(11,11,11,.06);
  --shadow-lift:  0 2px 6px rgba(11,11,11,.10), 0 16px 40px rgba(11,11,11,.14);
}
html[data-theme="dark"] {
  color-scheme: dark;
  --surface: #1a1a19; --plane: #0d0d0d; --card: #212120;
  --ink: #ffffff; --ink-2: #c3c2b7; --muted: #898781;
  --grid: #2c2c2a; --axis: #383835; --edge: rgba(255,255,255,0.12);
  --series-1: #3987e5; --series-2: #d95926;
  --shadow: 0 1px 2px rgba(0,0,0,.4), 0 8px 24px rgba(0,0,0,.5);
  --shadow-lift: 0 2px 6px rgba(0,0,0,.5), 0 16px 40px rgba(0,0,0,.6);
}

* { box-sizing: border-box; }
html, body { height: 100%; }
body {
  margin: 0; background: var(--plane); color: var(--ink);
  font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
  font-size: 16px; line-height: 1.5;
  display: flex; flex-direction: column;
  -webkit-font-smoothing: antialiased;
}

/* ---------------------------------------------------------------- top bar */
.top {
  display: flex; align-items: center; gap: 20px;
  padding: 14px 28px; background: var(--surface);
  border-bottom: 1px solid var(--edge); flex: 0 0 auto;
}
.brand { font-weight: 640; font-size: 16px; letter-spacing: -.01em; white-space: nowrap; }
.brand span { color: var(--muted); font-weight: 420; }

/* stepper — makes the agent loop legible as a process */
.steps { display: flex; align-items: center; gap: 4px; margin-left: 8px; flex-wrap: wrap; }
.pip {
  display: flex; align-items: center; gap: 7px;
  padding: 5px 13px 5px 9px; border-radius: 999px;
  font-size: 13.5px; color: var(--muted); white-space: nowrap;
  background: transparent; border: 1px solid transparent;
  transition: color .25s, background .25s, border-color .25s;
}
.pip i {
  width: 20px; height: 20px; border-radius: 50%; flex: 0 0 auto;
  display: grid; place-items: center; font-style: normal;
  font-size: 11.5px; font-weight: 650;
  background: var(--grid); color: var(--muted);
  transition: background .25s, color .25s;
}
.pip.done { color: var(--ink-2); }
.pip.done i { background: var(--good); color: #fff; }
.pip.now {
  color: var(--ink); font-weight: 560;
  background: var(--card); border-color: var(--edge);
}
.pip.now i { background: var(--series-1); color: #fff; }
.pip s { width: 14px; height: 1px; background: var(--axis); display: block; }

.spacer { margin-left: auto; }
.iconbtn {
  background: transparent; border: 1px solid var(--edge); color: var(--ink-2);
  height: 34px; padding: 0 13px; border-radius: 8px; cursor: pointer;
  font-size: 13px; font-family: inherit; font-weight: 540;
  display: grid; place-items: center;
}
.iconbtn:hover { background: var(--plane); color: var(--ink); }

/* ------------------------------------------------------------------ stage */
.stage {
  flex: 1 1 auto; min-height: 0; display: grid;
  grid-template-columns: 1fr 340px; gap: 0;
}
.main {
  min-width: 0; min-height: 0; overflow-y: auto;
  padding: 22px 26px 30px; background: var(--plane);
}
.rail {
  border-left: 1px solid var(--edge); background: var(--surface);
  padding: 20px; overflow-y: auto; display: flex; flex-direction: column; gap: 16px;
}

.headline { margin: 0 0 3px; font-size: 21px; font-weight: 640; letter-spacing: -.015em; }
.sub { margin: 0 0 15px; color: var(--ink-2); font-size: 14.5px; max-width: 68ch; }
.sub b { color: var(--ink); font-weight: 600; }

/* --------------------------------------------------------- the inbox grid */
.grid {
  display: grid; gap: 8px;
  grid-template-columns: repeat(auto-fill, minmax(232px, 1fr));
}
.msg {
  position: relative; background: var(--card); border: 1px solid var(--edge);
  border-radius: 9px; padding: 9px 11px; min-height: 62px;
  box-shadow: var(--shadow); overflow: hidden;
  transition: opacity .45s, transform .45s, border-color .45s, box-shadow .45s, filter .45s;
}
.msg .from {
  font-size: 11.5px; color: var(--muted); font-weight: 560;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  padding-right: 34px;
}
.msg .subj {
  font-size: 12.8px; line-height: 1.34; margin-top: 3px; color: var(--ink);
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
  overflow: hidden;
}
.msg .n {
  position: absolute; top: 8px; right: 9px;
  font-size: 10.5px; font-weight: 650; color: var(--muted);
  background: var(--plane); border: 1px solid var(--edge);
  border-radius: 999px; padding: 1px 7px; font-variant-numeric: tabular-nums;
}
.msg.big .n { background: var(--series-2); border-color: transparent; color: #fff; }

/* the scan sweep */
.msg.scanning { border-color: var(--series-1); }
.msg.scanning::after {
  content: ""; position: absolute; inset: 0;
  background: var(--series-1); opacity: .10;
}
/* chosen vs skipped — the money moment */
.msg.chosen {
  border-color: var(--series-1); border-width: 2px; padding: 8px 10px;
  transform: translateY(-2px); box-shadow: var(--shadow-lift);
}
.msg.skipped { opacity: .26; filter: saturate(.35); transform: scale(.985); }
.msg.reading::after {
  content: ""; position: absolute; left: 0; bottom: 0; height: 3px;
  background: var(--series-2); width: 0; animation: fill .5s ease-out forwards;
}
@keyframes fill { to { width: 100%; } }
.msg.read { padding-bottom: 22px; }
.msg.read .tick {
  position: absolute; right: 9px; bottom: 6px;
  font-size: 11px; font-weight: 650; color: #fff;
  background: var(--series-2); border-radius: 999px; padding: 1px 7px;
  font-variant-numeric: tabular-nums;
}
.msg.read .tick::after { content: " tok"; font-weight: 500; opacity: .85; }

/* callout bubbles that name the judgment */
.msg .flag {
  position: absolute; inset: auto 0 0 0; padding: 5px 10px;
  font-size: 11.5px; font-weight: 600; color: #fff;
  background: var(--ink); opacity: 0; transform: translateY(100%);
  transition: opacity .4s, transform .4s;
}
.msg.flagged .flag { opacity: 1; transform: none; }
.msg.flagged.keep .flag { background: var(--series-1); }
.msg.flagged.drop .flag { background: var(--critical); }
.msg.flagged { opacity: 1 !important; filter: none !important; z-index: 2; }
.msg.flagged.drop { border-color: var(--critical); border-width: 2px; padding: 8px 10px; }

/* ------------------------------------------------------------ the results */
.items { display: flex; flex-direction: column; gap: 4px; max-width: 960px; }
.item {
  display: grid; grid-template-columns: 104px 1fr; gap: 13px;
  background: var(--card); border: 1px solid var(--edge); border-left-width: 4px;
  border-radius: 9px; padding: 7px 13px; box-shadow: var(--shadow);
  animation: rise .4s cubic-bezier(.2,.7,.3,1) backwards;
}
@keyframes rise { from { opacity: 0; transform: translateY(10px); } }
.item.CRITICAL { border-left-color: var(--critical); }
.item.HIGH     { border-left-color: var(--serious); }
.item.MEDIUM   { border-left-color: var(--warning); }
.item.LOW      { border-left-color: var(--axis); }
.tag {
  display: inline-flex; align-items: center; gap: 5px; align-self: start;
  font-size: 10.5px; font-weight: 720; letter-spacing: .05em;
  padding: 3px 8px; border-radius: 5px; color: #fff; white-space: nowrap;
}
.CRITICAL .tag { background: var(--critical); }
.HIGH     .tag { background: var(--serious); color: #3a1a08; }
.MEDIUM   .tag { background: var(--warning); color: #3a2a00; }
.LOW      .tag { background: var(--axis); color: var(--ink); }
.item .due { display: block; font-size: 11px; color: var(--ink-2); margin-top: 5px; line-height: 1.35; }
.item .act { font-size: 14px; font-weight: 580; line-height: 1.28; }
.item .why { font-size: 12.2px; color: var(--ink-2); margin-top: 2px; line-height: 1.35; }
.item .src { font-size: 11px; color: var(--muted); margin-top: 3px; }
.blocks {
  display: flex; align-items: center; gap: 8px; margin: 1px 0 1px 117px;
  font-size: 12px; font-weight: 560; color: var(--critical);
}
.blocks s { width: 22px; height: 1px; background: var(--critical); display: block; }
.note .drop { color: var(--muted); }
.dismissed {
  margin-top: 10px; padding: 9px 14px; border-radius: 9px;
  background: var(--card); border: 1px dashed var(--edge);
  font-size: 12.5px; color: var(--ink-2); max-width: 940px;
}
.note {
  margin-top: 7px; padding: 9px 14px; border-radius: 9px; max-width: 960px;
  background: var(--card); border: 1px solid var(--edge);
  border-left: 4px solid var(--series-1); font-size: 13px; color: var(--ink);
  line-height: 1.45;
}

/* ---------------------------------------------------------------- the bill */
.hero { display: flex; align-items: baseline; gap: 16px; margin: 6px 0 10px; flex-wrap: wrap; }
.hero b { font-size: 62px; font-weight: 660; letter-spacing: -.03em; line-height: 1; }
.hero span { font-size: 16.5px; color: var(--ink-2); max-width: 28ch; line-height: 1.4; }
.chart { max-width: 820px; margin-top: 22px; }
.legend { display: flex; gap: 18px; margin-bottom: 14px; font-size: 13px; color: var(--ink-2); }
.legend i { width: 11px; height: 11px; border-radius: 3px; display: inline-block; margin-right: 6px; }
.row { margin-bottom: 20px; }
.row .lab { font-size: 13.5px; color: var(--ink-2); margin-bottom: 7px; display: flex; justify-content: space-between; }
.row .lab b { color: var(--ink); font-weight: 620; font-variant-numeric: tabular-nums; }
.track { height: 22px; display: flex; gap: 2px; }
.seg { height: 100%; border-radius: 0 4px 4px 0; transition: width .9s cubic-bezier(.2,.7,.3,1); }
.seg:first-child { border-radius: 0; }
.seg.only { border-radius: 0 4px 4px 0; }
.baseline { height: 1px; background: var(--axis); max-width: 820px; margin-top: -1px; }
.ticks {
  display: flex; justify-content: space-between; max-width: 820px;
  font-size: 11.5px; color: var(--muted); margin-top: 6px;
  font-variant-numeric: tabular-nums;
}
table.tv { border-collapse: collapse; font-size: 13px; margin-top: 16px; }
table.tv th, table.tv td { text-align: left; padding: 5px 18px 5px 0; border-bottom: 1px solid var(--grid); }
table.tv td { font-variant-numeric: tabular-nums; color: var(--ink-2); }
table.tv th { color: var(--muted); font-weight: 560; }
details { margin-top: 14px; }
summary { cursor: pointer; font-size: 13px; color: var(--ink-2); }

.caveat {
  margin-top: 20px; max-width: 900px; padding: 16px 19px; border-radius: 10px;
  background: var(--card); border: 1px solid var(--edge);
  border-left: 4px solid var(--critical); box-shadow: var(--shadow);
}
.caveat h3 { margin: 0 0 7px; font-size: 15.5px; font-weight: 620; }
.caveat p { margin: 0 0 9px; font-size: 14px; color: var(--ink-2); }
.caveat p:last-child { margin: 0; }
.caveat q { color: var(--ink); font-style: normal; }

/* ------------------------------------------------------------------- rail */
.rail h4 {
  margin: 0; font-size: 11px; font-weight: 660; letter-spacing: .07em;
  text-transform: uppercase; color: var(--muted);
}
.think {
  background: var(--plane); border: 1px solid var(--edge); border-radius: 9px;
  padding: 13px 14px; font-size: 13.5px; line-height: 1.55; color: var(--ink);
  min-height: 96px;
}
.calls { display: flex; flex-direction: column; gap: 5px; }
.call {
  display: flex; align-items: center; gap: 8px; font-size: 12px;
  font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
  color: var(--ink-2); background: var(--plane);
  border: 1px solid var(--edge); border-radius: 7px; padding: 6px 10px;
  animation: rise .3s backwards;
}
.call em { font-style: normal; color: var(--good); font-weight: 700; }
.call b { color: var(--ink); font-weight: 600; }

.meter { border-top: 1px solid var(--edge); padding-top: 15px; }
.meter .big {
  font-size: 30px; font-weight: 650; letter-spacing: -.02em;
  line-height: 1.1; margin: 4px 0 2px;
}
.meter .of { font-size: 12.5px; color: var(--muted); }
.mtrack { height: 8px; background: var(--grid); border-radius: 999px; margin-top: 11px; overflow: hidden; display: flex; gap: 2px; }
.mtrack i { display: block; height: 100%; transition: width .7s ease-out; }
.rail .foot { margin-top: auto; font-size: 12px; color: var(--muted); line-height: 1.5; }

/* --------------------------------------------------------------- controls */
.bar {
  flex: 0 0 auto; display: flex; align-items: center; gap: 10px;
  padding: 12px 28px; background: var(--surface); border-top: 1px solid var(--edge);
}
button.btn {
  background: var(--card); color: var(--ink); border: 1px solid var(--edge);
  padding: 8px 17px; border-radius: 8px; cursor: pointer;
  font-size: 14px; font-family: inherit; font-weight: 540;
}
button.btn:hover:not(:disabled) { background: var(--plane); border-color: var(--axis); }
button.btn:disabled { opacity: .4; cursor: default; }
button.btn.primary { background: var(--series-1); border-color: var(--series-1); color: #fff; }
button.btn.primary:hover:not(:disabled) { filter: brightness(1.08); background: var(--series-1); }
.count { font-size: 13px; color: var(--muted); font-variant-numeric: tabular-nums; }
.kbd { margin-left: auto; font-size: 12.5px; color: var(--muted); }
.kbd kbd {
  font-family: inherit; background: var(--plane); border: 1px solid var(--edge);
  border-bottom-width: 2px; border-radius: 5px; padding: 1px 6px; font-size: 11.5px;
}
/* Projector sizes: let the finale actually fill the wall. Scoped to wide
   viewports so it can't disturb the tighter Report layout on a laptop. */
@media (min-width: 1700px) {
  .headline { font-size: 27px; }
  .sub { font-size: 16px; }
  .hero b { font-size: 92px; }
  .hero span { font-size: 20px; max-width: 30ch; }
  .chart, .baseline, .ticks { max-width: 1100px; }
  .caveat { max-width: 1100px; }
  .caveat h3 { font-size: 18px; }
  .caveat p { font-size: 15.5px; }
  .legend { font-size: 14.5px; }
  .items, .note { max-width: 1120px; }
  .item .act { font-size: 16px; }
  .item .why { font-size: 13.5px; }
  .item .src, .item .due { font-size: 12.5px; }
  .note { font-size: 14.5px; }
  .blocks { font-size: 13.5px; }
  .row .lab { font-size: 15px; }
  .track { height: 24px; }
}
@media (max-width: 1080px) {
  .stage { grid-template-columns: 1fr; }
  .rail { border-left: 0; border-top: 1px solid var(--edge); }
  .steps { display: none; }   /* the footer already says "Step 4 of 6" */
}
@media (prefers-reduced-motion: reduce) {
  * { animation-duration: .01ms !important; transition-duration: .01ms !important; }
}
</style>
</head>
<body>

<div class="top">
  <div class="brand">Demo 1 · The Personal Assistant Agent <span>— LangGraph + Gemini</span></div>
  <div class="steps" id="steps"></div>
  <div class="spacer"></div>
  <button class="iconbtn" id="theme" title="Switch light / dark">Dark</button>
</div>

<div class="stage">
  <div class="main" id="main"></div>
  <aside class="rail">
    <div>
      <h4>The agent is thinking</h4>
      <div class="think" id="think">Ready. Press Start.</div>
    </div>
    <div>
      <h4>Tools it called</h4>
      <div class="calls" id="calls"></div>
    </div>
    <div class="meter">
      <h4>Tokens spent</h4>
      <div class="big" id="tok">0</div>
      <div class="of">of <b id="tokmax">0</b> if it had read everything</div>
      <div class="mtrack"><i id="m1" style="width:0;background:var(--series-1)"></i><i id="m2" style="width:0;background:var(--series-2)"></i></div>
    </div>
    <div class="foot">
      Every message is synthetic. Nothing here touches a mailbox, and nothing is sent.
    </div>
  </aside>
</div>

<div class="bar">
  <button class="btn" id="prev">← Back</button>
  <button class="btn primary" id="next">Start</button>
  <button class="btn" id="restart">Restart</button>
  <span class="count" id="count"></span>
  <span class="kbd"><kbd>←</kbd> <kbd>→</kbd> to step · <kbd>space</kbd> to advance</span>
</div>

<script>
const D = __DATA__;
const STEP_NAMES = ['Scan', 'Choose', 'Read', 'Report', 'Cost'];
const main = document.getElementById('main');
const think = document.getElementById('think');
const calls = document.getElementById('calls');
const nf = n => n.toLocaleString('en-US');

let step = -1;
const MAX = 5;

/* ---------------------------------------------------------------- helpers */
function esc(s) {
  return String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
}

function inboxHTML() {
  return '<div class="grid" id="grid">' + D.messages.map(m => `
    <div class="msg${m.replies >= 20 ? ' big' : ''}" data-id="${m.id}">
      <div class="n">${m.replies}</div>
      <div class="from">${esc(m.sender)}</div>
      <div class="subj">${esc(m.subject)}</div>
      <div class="tick"></div>
      <div class="flag"></div>
    </div>`).join('') + '</div>';
}

function setCalls(list) {
  calls.innerHTML = list.map(c => `<div class="call"><em>✓</em><b>${c.name}</b>${c.arg ? ' ' + c.arg : ''}</div>`).join('');
}

function setMeter(n) {
  document.getElementById('tok').textContent = nf(n);
  document.getElementById('tokmax').textContent = nf(D.cost.naive);
  const s = Math.min(n, D.cost.scan), r = Math.max(0, n - D.cost.scan);
  document.getElementById('m1').style.width = (s / D.cost.naive * 100) + '%';
  document.getElementById('m2').style.width = (r / D.cost.naive * 100) + '%';
}

function stepper() {
  document.getElementById('steps').innerHTML = STEP_NAMES.map((s, i) => {
    const cls = step > i ? 'done' : (step === i ? 'now' : '');
    return `${i ? '<s></s>' : ''}<span class="pip ${cls}"><i>${step > i ? '✓' : i + 1}</i>${s}</span>`;
  }).join('');
}

/* ------------------------------------------------------------------ steps */
function render() {
  stepper();
  document.getElementById('prev').disabled = step <= -1;
  document.getElementById('next').disabled = step >= MAX;
  document.getElementById('next').textContent = step < 0 ? 'Start' : (step >= MAX ? 'Done' : 'Next →');
  document.getElementById('count').textContent = step < 0 ? '' : `Step ${step + 1} of ${MAX + 1}`;

  if (step === -1) {
    main.innerHTML = `<h2 class="headline">Friday morning. 40 unread.</h2>
      <p class="sub">Two of these will ruin the week if they're missed. The agent has
      <b>not been told anything</b> about any specific message — only that it should find
      what needs attention. Watch what it does first.</p>` + inboxHTML();
    think.textContent = 'Ready. Press Start.';
    setCalls([]); setMeter(0);
  }

  if (step === 0) {
    main.innerHTML = `<h2 class="headline">It reads the envelopes, not the mail.</h2>
      <p class="sub">One cheap call returns sender, subject, and reply count for all 40 —
      and <b>no message bodies</b>. That's a limit built into the tool, not a choice the
      model made. Good agent design is mostly about what you refuse to hand the model.</p>`
      + inboxHTML();
    think.textContent = D.thoughts[0];
    setCalls([{ name: 'list_inbox_tool', arg: '' }]);
    setMeter(D.cost.scan);
    const cards = [...document.querySelectorAll('.msg')];
    cards.forEach((c, i) => {
      setTimeout(() => {
        c.classList.add('scanning');
        setTimeout(() => c.classList.remove('scanning'), 380);
      }, i * 22);
    });
  }

  if (step === 1) {
    main.innerHTML = `<h2 class="headline">It opens 8. It ignores 32.</h2>
      <p class="sub">Look at the two flagged cards. The <b>biggest thread in the inbox</b>
      — 22 replies, two and a half times the text of the next largest — is thrown away.
      A one-reply notice is kept. Size is not importance, and the agent worked that out
      from a subject line alone.</p>` + inboxHTML();
    think.textContent = D.thoughts[1];
    setCalls([{ name: 'list_inbox_tool', arg: '' }]);
    setMeter(D.cost.scan);
    document.querySelectorAll('.msg').forEach(c => {
      const on = D.opened.includes(c.dataset.id);
      setTimeout(() => c.classList.add(on ? 'chosen' : 'skipped'), 60);
    });
    const flag = (id, cls, text) => {
      const el = document.querySelector(`.msg[data-id="${id}"]`);
      if (!el) return;
      el.querySelector('.flag').textContent = text;
      setTimeout(() => el.classList.add('flagged', cls), 700);
    };
    flag('msg-004', 'drop', '22 replies → skipped as noise');
    flag('msg-001', 'keep', '1 reply → opened');
  }

  if (step === 2) {
    main.innerHTML = `<h2 class="headline">Now it reads — only those eight.</h2>
      <p class="sub">Each full thread costs real tokens. Watch the meter on the right:
      even after reading all eight in full, the agent has spent
      <b>${nf(D.cost.actual)}</b> where the lazy version spends <b>${nf(D.cost.naive)}</b>.</p>`
      + inboxHTML();
    think.textContent = D.thoughts[1];
    setMeter(D.cost.scan);
    document.querySelectorAll('.msg').forEach(c => {
      if (!D.opened.includes(c.dataset.id)) c.classList.add('skipped');
    });
    const list = [{ name: 'list_inbox_tool', arg: '' }];
    D.opened.forEach((id, i) => {
      setTimeout(() => {
        const el = document.querySelector(`.msg[data-id="${id}"]`);
        const m = D.messages.find(x => x.id === id);
        if (el) {
          el.classList.add('chosen', 'reading');
          setTimeout(() => {
            el.classList.add('read');
            el.querySelector('.tick').textContent = '+' + nf(m.tokens);
          }, 480);
        }
        list.push({ name: 'read_thread_tool', arg: `<b>${id}</b>` });
        setCalls(list);
        setMeter(D.cost.scan + D.opened.slice(0, i + 1)
          .reduce((a, x) => a + D.messages.find(y => y.id === x).tokens, 0));
      }, 260 + i * 300);
    });
  }

  if (step === 3) {
    const T = D.triage;
    const NOD = ['', 'none', 'none stated', 'n/a', 'na', 'no deadline', '-'];
    const rows = T.action_items.map((it, i) => {
      const due = String(it.deadline || '').trim();
      const dueHTML = NOD.includes(due.toLowerCase()) ? '' : `<span class="due">due ${esc(due)}</span>`;
      const blocker = i === 1
        ? `<div class="blocks"><s></s>↓ blocked by the item above — do that one first</div>` : '';
      return `${blocker}<div class="item ${esc(it.priority)}" style="animation-delay:${i * 70}ms">
          <div><span class="tag">${esc(it.priority)}</span>${dueHTML}</div>
          <div>
            <div class="act">${esc(it.action)}</div>
            <div class="why">${esc(it.why)}</div>
            <div class="src">${esc(it.sender)} · ${esc(it.message_id)}</div>
          </div>
        </div>`;
    }).join('');
    main.innerHTML = `<h2 class="headline">One prioritized list, out the other end.</h2>
      <p class="sub">Not prose — a <b>fixed form with typed fields</b>, which is what makes
      the output something another program can trust.</p>
      <div class="items">${rows}</div>
      <div class="note"><b>It connected two emails nobody told it were related.</b>
        ${esc(T.note)}
        <span class="drop">Dismissed without ever opening: <b>${T.skipped.length} messages</b>.</span></div>`;
    think.textContent = D.thoughts[2];
    setMeter(D.cost.actual);
  }

  if (step === 4) {
    const c = D.cost, pct = v => (v / c.naive * 100) + '%';
    main.innerHTML = `<h2 class="headline">What it cost.</h2>
      <div class="hero"><b>${c.saved}%</b><span>fewer tokens than pasting the inbox
        into one prompt</span></div>
      <p class="sub">And this is a 40-message inbox. A real one has four thousand.
      This is the context-window idea from the fundamentals module, in dollars.</p>
      <div class="chart">
        <div class="legend">
          <span><i style="background:var(--series-1)"></i>Envelope scan (all 40)</span>
          <span><i style="background:var(--series-2)"></i>Full threads opened (8)</span>
          <span><i style="background:var(--axis)"></i>Read everything</span>
        </div>
        <div class="row">
          <div class="lab"><span>Paste the whole inbox into one prompt</span><b>${nf(c.naive)}</b></div>
          <div class="track"><i class="seg only" id="b0" style="width:0;background:var(--axis)"></i></div>
        </div>
        <div class="row">
          <div class="lab"><span>What this agent actually pulled in</span><b>${nf(c.actual)}</b></div>
          <div class="track">
            <i class="seg" id="b1" style="width:0;background:var(--series-1)"></i>
            <i class="seg" id="b2" style="width:0;background:var(--series-2)"></i>
          </div>
        </div>
        <div class="baseline"></div>
        <div class="ticks"><span>0</span><span>${nf(Math.round(c.naive / 2))}</span><span>${nf(c.naive)} tokens</span></div>
        <details><summary>Show the numbers as a table</summary>
          <table class="tv">
            <tr><th>Approach</th><th>Envelope scan</th><th>Threads read</th><th>Total</th></tr>
            <tr><td>Read everything</td><td>—</td><td>${nf(c.naive)}</td><td>${nf(c.naive)}</td></tr>
            <tr><td>This agent</td><td>${nf(c.scan)}</td><td>${nf(c.read)}</td><td>${nf(c.actual)}</td></tr>
          </table>
        </details>
      </div>
      <div class="caveat">
        <h3>And here's what it got wrong.</h3>
        <p>It threw away <b>msg-004</b> as reply-all noise — mostly right. But buried in
        reply 22 is a real action: the GPU partition and the shared JupyterHub go offline
        Aug 17–19, which is the environment the labs run on.</p>
        <p><q>That is not a bug a better prompt fixes. It is what delegating judgment costs,
        every time — and exactly why a human approves anything irreversible.</q></p>
      </div>`;
    think.textContent = D.thoughts[2];
    setMeter(c.actual);
    requestAnimationFrame(() => setTimeout(() => {
      document.getElementById('b0').style.width = '100%';
      document.getElementById('b1').style.width = pct(c.scan);
      document.getElementById('b2').style.width = pct(c.read);
    }, 60));
  }
}

/* --------------------------------------------------------------- controls */
const go = n => { step = Math.max(-1, Math.min(MAX, n)); render(); };
document.getElementById('next').onclick = () => go(step + 1);
document.getElementById('prev').onclick = () => go(step - 1);
document.getElementById('restart').onclick = () => go(-1);
document.getElementById('theme').onclick = () => {
  const r = document.documentElement;
  const dark = r.dataset.theme !== 'dark';
  r.dataset.theme = dark ? 'dark' : 'light';
  document.getElementById('theme').textContent = dark ? 'Light' : 'Dark';
};
addEventListener('keydown', e => {
  if (e.key === 'ArrowRight' || e.key === ' ') { e.preventDefault(); go(step + 1); }
  if (e.key === 'ArrowLeft') { e.preventDefault(); go(step - 1); }
  if (e.key === 'Home') go(-1);
});

render();
</script>
</body>
</html>
"""

out = os.path.join(HERE, "demo1_visual.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(PAGE.replace("__DATA__", json.dumps(DATA, ensure_ascii=False)))

print(f"wrote {out}")
print(f"  {len(DATA['messages'])} messages · {len(opened)} opened · "
      f"{len(triage['action_items'])} action items · {saved_pct}% saved")
