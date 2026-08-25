#!/usr/bin/env python3
"""
Regression tests for Demo 1.

Run before a workshop, or after editing the inbox:

    python test_demo1.py

Plain unittest on purpose -- no pytest, so it runs on a bare machine with
nothing installed but the two runtime dependencies.

Most of these guard claims the facilitator says out loud on stage. If
`list_inbox` ever starts leaking message bodies, the whole "it read the
envelopes, not the mail" beat becomes false, and the room has no way to know.
A red test is cheaper than a wrong claim in front of thirty people.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import demo1_assistant as agent  # noqa: E402
from mock_email_api import (  # noqa: E402
    INBOX_SIZE,
    approx_tokens,
    fetch_thread,
    full_inbox_dump,
    inbox_table,
    list_inbox,
)


class TestEnvLoader(unittest.TestCase):
    """The .env parser. Hand-rolled, so it needs its own tests."""

    def _write(self, text: str) -> str:
        fd, path = tempfile.mkstemp(suffix=".env")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        self.addCleanup(os.unlink, path)
        return path

    def _clean(self, *names: str) -> None:
        for n in names:
            os.environ.pop(n, None)
            self.addCleanup(lambda k=n: os.environ.pop(k, None))

    def test_parses_plain_pairs(self):
        self._clean("T_PLAIN")
        agent.load_env_file(self._write("T_PLAIN=hello\n"))
        self.assertEqual(os.environ["T_PLAIN"], "hello")

    def test_skips_comments_and_blanks(self):
        self._clean("T_AFTER")
        path = self._write("# a comment\n\n   \nT_AFTER=1\n")
        self.assertEqual(agent.load_env_file(path), ["T_AFTER"])

    def test_strips_export_prefix(self):
        self._clean("T_EXPORTED")
        agent.load_env_file(self._write("export T_EXPORTED=yes\n"))
        self.assertEqual(os.environ["T_EXPORTED"], "yes")

    def test_strips_matched_quotes(self):
        self._clean("T_DQ", "T_SQ")
        agent.load_env_file(self._write('T_DQ="double"\nT_SQ=\'single\'\n'))
        self.assertEqual(os.environ["T_DQ"], "double")
        self.assertEqual(os.environ["T_SQ"], "single")

    def test_keeps_equals_inside_value(self):
        """API keys and URLs contain '='. Splitting on every '=' would corrupt them."""
        self._clean("T_URL")
        agent.load_env_file(self._write("T_URL=https://x.dev/a=b?c=d\n"))
        self.assertEqual(os.environ["T_URL"], "https://x.dev/a=b?c=d")

    def test_real_env_wins(self):
        """A real variable must beat the file, so one-off overrides work."""
        self._clean("T_PRECEDENCE")
        os.environ["T_PRECEDENCE"] = "from-shell"
        loaded = agent.load_env_file(self._write("T_PRECEDENCE=from-file\n"))
        self.assertEqual(os.environ["T_PRECEDENCE"], "from-shell")
        self.assertNotIn("T_PRECEDENCE", loaded)

    def test_missing_file_is_not_an_error(self):
        self.assertEqual(agent.load_env_file("/no/such/file.env"), [])

    def test_ignores_lines_without_equals(self):
        self._clean("T_OK")
        path = self._write("GARBAGE LINE\nT_OK=1\n")
        self.assertEqual(agent.load_env_file(path), ["T_OK"])


class TestModelResolution(unittest.TestCase):
    """Regression test for the --model flag.

    It used to be read into a module-level constant at import time, so the CLI
    flag was applied after the value had already been bound: --model silently
    did nothing and the banner advertised a model the run never used.
    """

    def setUp(self):
        self._saved = os.environ.pop("GEMINI_MODEL", None)

    def tearDown(self):
        os.environ.pop("GEMINI_MODEL", None)
        if self._saved is not None:
            os.environ["GEMINI_MODEL"] = self._saved

    def test_falls_back_to_free_tier_default(self):
        self.assertEqual(agent.resolve_model(), agent.FALLBACK_MODEL)

    def test_env_var_overrides_default(self):
        os.environ["GEMINI_MODEL"] = "gemini-from-env"
        self.assertEqual(agent.resolve_model(), "gemini-from-env")

    def test_cli_flag_overrides_env_var(self):
        os.environ["GEMINI_MODEL"] = "gemini-from-env"
        self.assertEqual(agent.resolve_model("gemini-from-cli"), "gemini-from-cli")

    def test_cli_flag_overrides_default(self):
        self.assertEqual(agent.resolve_model("gemini-from-cli"), "gemini-from-cli")


class TestInboxIntegrity(unittest.TestCase):
    """The synthetic inbox, and the claims made about it on stage."""

    def test_inbox_size_is_forty(self):
        self.assertEqual(INBOX_SIZE, 40)
        self.assertEqual(len(list_inbox()), 40)

    def test_message_ids_are_unique(self):
        ids = [m["id"] for m in list_inbox()]
        self.assertEqual(len(ids), len(set(ids)))

    def test_list_inbox_returns_no_bodies(self):
        """The demo's central claim: list_inbox cannot return a message body.

        Checked against real body text rather than a marker, so it stays honest
        if the body format changes.
        """
        table = inbox_table()
        for msg_id in ("msg-001", "msg-003", "msg-004"):
            body = fetch_thread(msg_id)
            # Take a distinctive sentence from deep in the body.
            lines = [ln for ln in body.split("\n") if len(ln) > 40][3:]
            self.assertTrue(lines, f"{msg_id} has no long body lines to test")
            for line in lines[:3]:
                self.assertNotIn(line.strip(), table,
                                 f"inbox_table() leaked body text from {msg_id}")

    def test_metadata_scan_is_far_cheaper_than_reading_everything(self):
        self.assertLess(approx_tokens(inbox_table()),
                        approx_tokens(full_inbox_dump()) / 3)

    def test_list_inbox_metadata_carries_no_body_field(self):
        """Belt and braces alongside the text check above: the metadata dicts
        must not even have a body key to leak."""
        for msg in list_inbox():
            self.assertNotIn("body", msg)

    def test_biggest_thread_is_the_one_the_agent_skips(self):
        """msg-004 must stay the *biggest* thread -- the most expensive thing
        in the inbox to read -- or the 'size is not importance' beat stops
        landing.

        Note it is deliberately NOT the one with the most replies: msg-013 has
        31 to msg-004's 22. The demo script used to call msg-004 "the longest
        thread in the inbox", which is false and visibly so, since msg-013's
        reply badge is on the same screen. The claim that holds is about cost.
        """
        by_size = max(list_inbox(), key=lambda m: m["chars"])
        self.assertEqual(by_size["id"], "msg-004")
        # And by a wide margin -- that margin is the whole teaching point.
        others = sorted((m["chars"] for m in list_inbox()), reverse=True)
        self.assertGreater(others[0], others[1] * 2)

    def test_most_replied_thread_is_not_the_biggest(self):
        """Guards the correction above. If someone re-tunes the inbox so the
        same message tops both, the copy needs revisiting again."""
        by_replies = max(list_inbox(), key=lambda m: m["thread_length"])
        by_size = max(list_inbox(), key=lambda m: m["chars"])
        self.assertNotEqual(by_replies["id"], by_size["id"])

    def test_unknown_id_returns_an_error_string_rather_than_raising(self):
        """Deliberate: a tool that raises kills the graph, while a tool that
        returns an error lets the model read it and recover."""
        result = fetch_thread("msg-999")
        self.assertIn("ERROR", result)
        self.assertIn("msg-999", result)


class TestOfflineRecording(unittest.TestCase):
    """The --offline fallback must stay in sync with the inbox."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(HERE, "offline_run.json"), encoding="utf-8") as f:
            cls.script = json.load(f)

    def test_recording_ends_by_submitting_a_triage(self):
        names = [tc["name"] for turn in self.script for tc in turn.get("tool_calls", [])]
        self.assertEqual(names[-1], "submit_triage_tool")

    def test_every_recorded_read_hits_a_real_message(self):
        """If the inbox is edited without re-recording, --offline shows a triage
        for messages that no longer exist. This is the test that catches it."""
        valid = {m["id"] for m in list_inbox()}
        for turn in self.script:
            for call in turn.get("tool_calls", []):
                if call["name"] == "read_thread_tool":
                    self.assertIn(call["args"]["message_id"], valid)

    def test_triage_covers_every_message_exactly_once(self):
        triage = self.script[-1]["tool_calls"][-1]["args"]
        acted = {item["message_id"] for item in triage["action_items"]}
        skipped = set(triage["skipped"])
        self.assertEqual(acted & skipped, set(), "a message is both acted on and skipped")
        self.assertEqual(acted | skipped, {m["id"] for m in list_inbox()})

    def test_priorities_use_the_declared_vocabulary(self):
        triage = self.script[-1]["tool_calls"][-1]["args"]
        allowed = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}
        for item in triage["action_items"]:
            self.assertIn(item["priority"], allowed)

    def test_offline_model_replays_turns_in_order(self):
        model = agent.OfflineModel(self.script)
        first = model.invoke([])
        self.assertEqual(first.tool_calls[0]["name"], "list_inbox_tool")
        for _ in range(len(self.script)):
            model.invoke([])
        self.assertEqual(model.invoke([]).content, "(end of recording)")


class TestCompliance(unittest.TestCase):
    """Claims from the run sheet's compliance checklist."""

    def test_agent_has_no_write_tools(self):
        names = {t.name for t in agent.TOOLS}
        self.assertEqual(names, {"list_inbox_tool", "read_thread_tool", "submit_triage_tool"})

    def test_mock_api_opens_no_sockets(self):
        with open(os.path.join(HERE, "mock_email_api.py"), encoding="utf-8") as f:
            source = f.read()
        for forbidden in ("import requests", "import socket", "import smtplib",
                          "urllib.request", "http.client"):
            self.assertNotIn(forbidden, source)

    def test_no_real_key_is_committed(self):
        """.env.example must never contain something that looks like a key.

        The repo is public; this is the last line of defence.
        """
        path = os.path.join(HERE, ".env.example")
        if not os.path.exists(path):
            self.skipTest(".env.example not present")
        with open(path, encoding="utf-8") as f:
            body = f.read()
        self.assertNotIn("AIza", body, "a real-looking Google API key is in .env.example")


if __name__ == "__main__":
    unittest.main(verbosity=2)
