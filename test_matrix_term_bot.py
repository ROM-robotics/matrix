"""Unit tests for matrix_term_bot (whitelist, shell, OpenCode !ai helpers & lifecycle).

Uses only stdlib unittest + a local fake opencode script (no network or model calls).
Run with `.venv/bin/python -m pytest -q` or `.venv/bin/python -m unittest -v`.
"""

from __future__ import annotations

import asyncio
import html
import json
import os
import stat
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import matrix_term_bot as mtb


class FakeClient:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, dict]] = []
        self.ignore_unverified: list[bool] = []

    async def room_send(
        self,
        room_id: str,
        message_type: str,
        content: dict,
        ignore_unverified_devices: bool = False,
    ):
        self.sent.append((room_id, message_type, content))
        self.ignore_unverified.append(ignore_unverified_devices)

    @property
    def bodies(self) -> list[str]:
        return [c["body"] for _, _, c in self.sent]


def make_event(
    body: str,
    sender: str = "@owner:server",
    ts: int = 2_000_000,
    room: str | None = None,
    event_id: str = "$evt",
):
    room_obj = SimpleNamespace(room_id=room or mtb.ALLOWED_ROOM_ID)
    ev = SimpleNamespace(
        sender=sender, body=body, server_timestamp=ts, event_id=event_id
    )
    return room_obj, ev


class FakeSas:
    def __init__(
        self,
        *,
        state: str = "started",
        transaction_id: str = "tx-1",
        device_id: str = "PHONE",
        user_id: str = "@owner:server",
    ) -> None:
        self.transaction_id = transaction_id
        self.state = SimpleNamespace(name=state)
        self.other_olm_device = SimpleNamespace(user_id=user_id, device_id=device_id)
        self.we_started_it = False
        self.canceled = False
        self.cancel_reason = ""
        self.verified = False
        self.sas_accepted = False
        self.chosen_key_agreement = None
        self.established_sas = None

    def get_emoji(self):
        return [("🐶", "Dog"), ("🐱", "Cat")]

    def get_decimals(self):
        return (1234, 5678, 9012)


class FakeVerifyClient(FakeClient):
    def __init__(self) -> None:
        super().__init__()
        self.key_verifications: dict[str, FakeSas] = {}
        self.accept_key_verification = AsyncMock(return_value=SimpleNamespace())
        self.confirm_short_auth_string = AsyncMock(return_value=SimpleNamespace())
        self.cancel_key_verification = AsyncMock(return_value=SimpleNamespace())
        self.to_device = AsyncMock(return_value=SimpleNamespace())
        self.start_key_verification = AsyncMock(return_value=SimpleNamespace())
        self.device_store = SimpleNamespace(active_user_devices=lambda _uid: [])
        self.add_to_device_callback = MagicMock()


FAKE_OPENCODE_PY = """#!/usr/bin/env python3
import json
import signal
import sys
import time

def emit(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\\n")
    sys.stdout.flush()

args = sys.argv[1:]
sid = "ses_fake123"
if "--session" in args:
    sid = args[args.index("--session") + 1]
prompt = args[args.index("--") + 1] if "--" in args else ""

if prompt.startswith("SLEEP_IGNORE_SIGINT"):
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    emit({"type": "text", "sessionID": sid, "part": {"text": "started"}})
    time.sleep(60)
elif prompt.startswith("SLEEP"):
    emit({"type": "text", "sessionID": sid, "part": {"text": "sleeping"}})
    time.sleep(60)
elif prompt.startswith("FAIL_UNLESS_STANDALONE"):
    if "--standalone" not in args:
        sys.stderr.write("Error: run could not resolve its server\\n")
        sys.stderr.flush()
        sys.exit(1)
    emit({"type": "text", "sessionID": sid, "part": {"text": "standalone ok"}})
elif prompt.startswith("BIG"):
    emit({"type": "text", "sessionID": sid, "part": {"text": "x" * 300000}})
elif prompt.startswith("SHOW_ARGS"):
    emit({"type": "text", "sessionID": sid, "part": {"text": json.dumps(args)}})
else:
    emit({"type": "step_start", "sessionID": sid, "part": {"type": "step-start"}})
    emit({"type": "tool_use", "sessionID": sid, "part": {"tool": "read", "state": {"status": "completed"}}})
    emit({"type": "tool_use", "sessionID": sid, "part": {"tool": "read", "state": {"status": "completed"}}})
    emit({"type": "text", "sessionID": sid, "part": {"text": "မင်္ဂလားပါ & <code>"}})
    sys.stderr.write("\\x1b[93m! permission requested: edit; auto-rejecting\\x1b[0m\\n")
    emit({"type": "step_finish", "sessionID": sid, "part": {"type": "step-finish"}})
sys.exit(0)
"""


class BaseAsyncTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        super().setUp()
        self._saved = {
            k: getattr(mtb, k)
            for k in (
                "HOMESERVER",
                "BOT_USER_ID",
                "ACCESS_TOKEN",
                "REFRESH_TOKEN",
                "TOKEN_STATE_PATH",
                "STORE_PATH",
                "ALLOWED_USER_ID",
                "ALLOWED_ROOM_ID",
                "CMD_TIMEOUT",
                "AI_TIMEOUT",
                "AI_MAX_OUTPUT",
                "AI_AUTO",
                "AI_MODEL_OVERRIDE",
                "AI_AGENT_OVERRIDE",
                "AI_STANDALONE",
                "CURRENT_CWD",
                "OPENCODE_BIN_ENV",
                "SAS_AUTO_VERIFY",
                "SAS_AUTO_CONFIRM_DELAY",
            )
        }
        mtb.HOMESERVER = "https://matrix.org"
        mtb.BOT_USER_ID = "@bot:server"
        mtb.ACCESS_TOKEN = "token"
        mtb.REFRESH_TOKEN = ""
        mtb.TOKEN_STATE_PATH = ""
        mtb.STORE_PATH = ""
        mtb.ALLOWED_USER_ID = "@owner:server"
        mtb.ALLOWED_ROOM_ID = "!room:server"
        mtb.CMD_TIMEOUT = 30
        mtb.AI_TIMEOUT = 30
        mtb.AI_MAX_OUTPUT = 30000
        mtb.AI_AUTO = False
        mtb.AI_MODEL_OVERRIDE = ""
        mtb.AI_AGENT_OVERRIDE = "build"
        mtb.AI_STANDALONE = True
        mtb.CURRENT_CWD = str(Path.home())
        mtb.OPENCODE_BIN_ENV = ""
        mtb.SAS_AUTO_VERIFY = False
        mtb.SAS_AUTO_CONFIRM_DELAY = 0.05

        mtb.AI_SESSIONS.clear()
        mtb.AI_SESSION_GEN.clear()
        mtb._AI_LOCK = None
        mtb._SHELL_LOCK = None
        mtb._AI_PROC = None
        mtb._AI_STOP_REQUESTED = False

        self._tmpdir = tempfile.TemporaryDirectory(prefix="mtb_test_")
        self.addCleanup(self._tmpdir.cleanup)

    def tearDown(self):
        for k, v in self._saved.items():
            setattr(mtb, k, v)
        mtb.AI_SESSIONS.clear()
        mtb.AI_SESSION_GEN.clear()
        mtb._AI_LOCK = None
        mtb._SHELL_LOCK = None
        mtb._AI_PROC = None
        mtb._AI_STOP_REQUESTED = False
        for task in list(mtb._VERIFY_TASKS):
            task.cancel()
        mtb._VERIFY_TASKS.clear()
        super().tearDown()

    def write_fake_opencode(self) -> str:
        path = Path(self._tmpdir.name) / "opencode"
        path.write_text(FAKE_OPENCODE_PY, encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        return str(path)


class ConfigAndFormattingTests(BaseAsyncTest):
    def test_validate_config_ok_and_missing(self):
        mtb.validate_config()
        with patch.object(mtb, "ACCESS_TOKEN", ""):
            with self.assertRaises(SystemExit):
                mtb.validate_config()
        for attr in ("CMD_TIMEOUT", "AI_TIMEOUT", "AI_MAX_OUTPUT"):
            with patch.object(mtb, attr, 0):
                with self.assertRaises(SystemExit):
                    mtb.validate_config()

    def test_prepare_store_path_permissions(self):
        store = Path(self._tmpdir.name) / "e2ee-store"
        with patch.object(mtb, "STORE_PATH", str(store)):
            got = mtb.prepare_store_path()
        self.assertEqual(got, str(store))
        self.assertTrue(store.is_dir())
        self.assertEqual(stat.S_IMODE(store.stat().st_mode), 0o700)

    def test_create_client_loads_e2ee_store(self):
        store = Path(self._tmpdir.name) / "e2ee-store"
        with patch.object(mtb, "STORE_PATH", str(store)):
            client = mtb.create_client()
        self.assertEqual(client.store_path, str(store))
        self.assertEqual(client.user_id, mtb.BOT_USER_ID)
        self.assertIsNotNone(client.olm)

    async def test_send_text_html_escape_and_chunking(self):
        client = FakeClient()
        text = "<b>&amp;" * 1500
        await mtb.send_text(client, "!room:server", text)
        self.assertGreater(len(client.sent), 1)
        joined = "".join(client.bodies)
        self.assertEqual(joined, text)
        self.assertTrue(all(client.ignore_unverified))
        for _, mtype, content in client.sent:
            self.assertEqual(mtype, "m.room.message")
            self.assertEqual(content["msgtype"], "m.text")
            part = content["body"]
            self.assertLessEqual(len(part), mtb.CHUNK_SIZE)
            self.assertEqual(
                content["formatted_body"], f"<pre><code>{html.escape(part)}</code></pre>"
            )
            self.assertNotIn("m.relates_to", content)

    async def test_send_text_reply_relation_on_every_chunk(self):
        client = FakeClient()
        await mtb.send_text(
            client, "!room:server", "x" * (mtb.CHUNK_SIZE + 10), reply_to_event_id="$req"
        )
        self.assertGreater(len(client.sent), 1)
        for _, _, content in client.sent:
            self.assertEqual(
                content["m.relates_to"], {"m.in_reply_to": {"event_id": "$req"}}
            )

    def test_build_ai_argv_no_flag_injection(self):
        argv = mtb.build_ai_argv(
            "/bin/oc", "--auto --model evil", session_id="ses_1",
            model="p/m", agent="plan", auto=False, standalone=True,
        )
        self.assertEqual(argv[:4], ["/bin/oc", "run", "--format", "json"])
        self.assertIn("--standalone", argv)
        self.assertIn("ses_1", argv)
        self.assertIn("p/m", argv)
        self.assertIn("plan", argv)
        self.assertNotIn("--auto", argv)
        self.assertEqual(argv[-2:], ["--", "--auto --model evil"])

        argv2 = mtb.build_ai_argv("/bin/oc", "hi", auto=True)
        self.assertIn("--auto", argv2)
        self.assertEqual(argv2[-1], "hi")

    def test_parser_partial_chunks_utf8_and_events(self):
        p = mtb.AiOutputParser()
        payload = (
            b"not json\n{bad json}\n"
            + json.dumps({"type": "text", "sessionID": "ses_u", "part": {"text": "မင်္ဂလားပါ"}, "t": 1}, ensure_ascii=False).encode("utf-8")
            + b"\n"
            + json.dumps({"type": "text", "sessionID": "ses_u", "part": {"text": " world "}, "t": 2}, ensure_ascii=False).encode("utf-8")
            + b"\n"
            + b'{"type":"tool_use","sessionID":"ses_u","part":{"tool":"edit"}}\n'
            + b'{"type":"tool_use","sessionID":"ses_u","part":{"tool":"edit"}}\n'
            + b'{"type":"error","sessionID":"ses_u","error":{"message":"boom"}}\n'
        )
        for i in range(0, len(payload), 7):
            p.feed(payload[i : i + 7])
        p.flush()
        self.assertEqual(p.session_id, "ses_u")
        self.assertEqual(p.texts, ["မင်္ဂလားပါ", " world "])
        self.assertEqual(p.tools, {"edit": 2})
        self.assertEqual(p.errors, ["boom"])

    def test_format_ai_output_variants(self):
        res = mtb.AiResult(
            texts=["hello"], tools={"shell": 2}, stderr="\x1b[91mwarn\x1b[0m\n", returncode=0
        )
        out = mtb.format_ai_output(res)
        self.assertIn("hello", out)
        self.assertNotIn("[tools]", out)
        self.assertNotIn("shellx2", out)
        self.assertIn("warn", out)
        self.assertNotIn("\x1b", out)

        self.assertTrue(mtb.format_ai_output(mtb.AiResult(returncode=2)).startswith("[exit 2]"))
        self.assertTrue(
            mtb.format_ai_output(mtb.AiResult(timed_out=True), timeout=42).startswith("[Timeout after 42s")
        )
        stopped = mtb.format_ai_output(mtb.AiResult(cancelled=True, elapsed=3.2))
        self.assertIn("Stopped by user after 3s", stopped)

        big = mtb.format_ai_output(mtb.AiResult(texts=["a" * 5000]), max_chars=1000)
        self.assertLessEqual(len(big), 1010)
        self.assertIn("[truncated", big)


class ShellAndFilterTests(BaseAsyncTest):
    async def test_whitelist_filters_and_prefixes(self):
        client = FakeClient()

        # Wrong sender, wrong room, bot itself, old event, plain text, !airport
        for body, sender, ts, room in [
            ("!cmd touch /tmp/should_not_exist_mtb", "@stranger:server", 2_000_000, None),
            ("!cmd echo bad", "@owner:server", 2_000_000, "!other:server"),
            ("!cmd echo bad", mtb.BOT_USER_ID, 2_000_000, None),
            ("!cmd echo old", "@owner:server", 999_999, None),
            ("hello bot", "@owner:server", 2_000_000, None),
            ("!airport open", "@owner:server", 2_000_000, None),
            ("!aihelp", "@owner:server", 2_000_000, None),
        ]:
            r, ev = make_event(body, sender=sender, ts=ts, room=room)
            await mtb.on_message(r, ev, client, 1_000_000)
        self.assertEqual(client.sent, [])

    async def test_cmd_runs_and_tracks_cwd_and_exit_code(self):
        client = FakeClient()
        subdir = Path(self._tmpdir.name) / "sub"
        subdir.mkdir()

        r, ev = make_event(f"!cmd cd {subdir} && echo hi")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertEqual(mtb.CURRENT_CWD, str(subdir))
        self.assertEqual(client.bodies[-1], "hi")

        r, ev = make_event("!cmd pwd")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertEqual(client.bodies[-1], str(subdir))

        r, ev = make_event("!cmd printf '<b>x</b>'; exit 3")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertEqual(client.bodies[-1], "[exit 3]\n<b>x</b>")
        last_formatted = client.sent[-1][2]["formatted_body"]
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", last_formatted)

    def test_shell_timeout_kills_grandchildren(self):
        marker = Path(self._tmpdir.name) / "survived.txt"
        cmd = f"(sleep 1.2; echo alive > {marker}) & echo partial; sleep 30"
        start = time.monotonic()
        rc, out, err, timed_out = mtb.run_shell_command(cmd, self._tmpdir.name, timeout=0.4)
        elapsed = time.monotonic() - start
        self.assertTrue(timed_out)
        self.assertLess(elapsed, 5.0, "Timeout did not return promptly")
        formatted, new_cwd = mtb._format_shell_output(rc, out, err, timed_out, 0)
        self.assertTrue(formatted.startswith("Timeout after"))
        self.assertIn("partial", formatted)
        self.assertIsNone(new_cwd)

        time.sleep(1.5)
        self.assertFalse(marker.exists(), "Background child survived process-group kill")


class AiParserSubprocessTests(BaseAsyncTest):
    async def test_run_ai_pass_with_fake_binary_and_big_line(self):
        bin_path = self.write_fake_opencode()
        res = await mtb.run_ai_pass(bin_path, "hello", self._tmpdir.name)
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.session_id, "ses_fake123")
        self.assertEqual(res.texts, ["မင်္ဂလားပါ & <code>"])
        self.assertEqual(res.tools, {"read": 2})

        res_big = await mtb.run_ai_pass(bin_path, "BIG", self._tmpdir.name)
        self.assertEqual(res_big.returncode, 0)
        self.assertEqual(len(res_big.texts[0]), 300000)

    async def test_run_ai_pass_timeout_kills_process(self):
        bin_path = self.write_fake_opencode()
        with patch.object(mtb, "AI_TIMEOUT", 1):
            start = time.monotonic()
            res = await mtb.run_ai_pass(bin_path, "SLEEP", self._tmpdir.name)
            elapsed = time.monotonic() - start
        self.assertTrue(res.timed_out)
        self.assertLess(elapsed, 12.0)

    async def test_terminate_ignoring_sigint_escalates_to_sigkill(self):
        bin_path = self.write_fake_opencode()
        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-c",
            "import signal, time; signal.signal(signal.SIGINT, signal.SIG_IGN); time.sleep(60)",
            start_new_session=True,
        )
        start = time.monotonic()
        await mtb.terminate_process_group(proc, grace=0.4)
        elapsed = time.monotonic() - start
        self.assertIsNotNone(proc.returncode)
        self.assertLess(elapsed, 5.0)
        self.assertIsNotNone(bin_path)

    async def test_execute_ai_prompt_falls_back_to_standalone(self):
        bin_path = self.write_fake_opencode()
        with patch.object(mtb, "AI_STANDALONE", False):
            res = await mtb.execute_ai_prompt(bin_path, "FAIL_UNLESS_STANDALONE", self._tmpdir.name)
        self.assertEqual(res.returncode, 0)
        self.assertEqual(res.texts, ["standalone ok"])
        self.assertEqual(mtb.AI_SESSIONS[self._tmpdir.name], "ses_fake123")

    async def test_run_ai_pass_missing_binary(self):
        res = await mtb.run_ai_pass(
            self._tmpdir.name + "/does-not-exist", "hi", self._tmpdir.name
        )
        self.assertEqual(res.returncode, 127)
        self.assertIn("Cannot start OpenCode binary", res.errors[0])


class AiCommandFlowTests(BaseAsyncTest):
    async def test_subcommands_and_prompt_session_continuity(self):
        client = FakeClient()
        fake_bin = self.write_fake_opencode()
        mtb.OPENCODE_BIN_ENV = fake_bin
        mtb.CURRENT_CWD = self._tmpdir.name

        # !ai with no args -> help
        r, ev = make_event("!ai")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertIn("OpenCode AI commands:", client.bodies[-1])
        self.assertEqual(
            client.sent[-1][2]["m.relates_to"],
            {"m.in_reply_to": {"event_id": ev.event_id}},
        )

        # !ai auto on
        r, ev = make_event("!ai auto on")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertTrue(mtb.AI_AUTO)

        # !ai model
        r, ev = make_event("!ai model opencode-go/kimi-k3.2-flash")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertEqual(mtb.AI_MODEL_OVERRIDE, "opencode-go/kimi-k3.2-flash")
        r, ev = make_event("!ai model default")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertEqual(mtb.AI_MODEL_OVERRIDE, "")

        # !ai agent
        r, ev = make_event("!ai agent plan")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertEqual(mtb.AI_AGENT_OVERRIDE, "plan")
        r, ev = make_event("!ai agent default")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertEqual(mtb.AI_AGENT_OVERRIDE, "build")

        # Prompt 1 (starts with '-' -> still prompt, not subcommand)
        with patch.object(mtb, "run_ai_pass", new_callable=unittest.mock.AsyncMock) as mock_pass:
            mock_pass.return_value = mtb.AiResult(session_id="ses_abc", texts=["Answer 1 <b>"])
            r, ev = make_event("!ai --help is this a flag?")
            await mtb.on_message(r, ev, client, 1_000_000)
            self.assertEqual(mock_pass.await_count, 1)
            kwargs1 = mock_pass.await_args.kwargs
            self.assertEqual(kwargs1["prompt"], "--help is this a flag?")
            self.assertEqual(kwargs1["session_id"], "")
            self.assertEqual(kwargs1["cwd"], self._tmpdir.name)
            # only the final answer, no running acknowledgement
            self.assertIn("Answer 1", client.bodies[-1])
            self.assertTrue(all("[opencode]" not in b for b in client.bodies))
            self.assertIn("&lt;b&gt;", client.sent[-1][2]["formatted_body"])
            self.assertEqual(
                client.sent[-1][2]["m.relates_to"],
                {"m.in_reply_to": {"event_id": ev.event_id}},
            )

        self.assertEqual(mtb.AI_SESSIONS[self._tmpdir.name], "ses_abc")

        # Prompt 2 continues same session
        with patch.object(mtb, "run_ai_pass", new_callable=unittest.mock.AsyncMock) as mock_pass2:
            mock_pass2.return_value = mtb.AiResult(session_id="ses_abc", texts=["Answer 2"])
            r, ev = make_event("!ai follow up question")
            await mtb.on_message(r, ev, client, 1_000_000)
            self.assertEqual(mock_pass2.await_args.kwargs["session_id"], "ses_abc")

        # !ai new resets session
        r, ev = make_event("!ai new")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertNotIn(self._tmpdir.name, mtb.AI_SESSIONS)

        # !ai cd
        other = str(Path(self._tmpdir.name))
        r, ev = make_event(f"!ai cd {other}")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertEqual(mtb.CURRENT_CWD, other)
        r, ev = make_event("!ai cd /definitely/missing/folder_mtb")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertIn("Directory not found", client.bodies[-1])

        # !ai status
        r, ev = make_event("!ai status")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertIn("Status: idle", client.bodies[-1])

    async def test_busy_rejection_and_stop(self):
        client = FakeClient()
        fake_bin = self.write_fake_opencode()
        mtb.OPENCODE_BIN_ENV = fake_bin
        mtb.CURRENT_CWD = self._tmpdir.name
        with patch.object(mtb, "AI_TIMEOUT", 30), patch.object(mtb, "AI_STOP_GRACE", 3.0):
            r, ev = make_event("!ai SLEEP please")
            task = asyncio.create_task(mtb.on_message(r, ev, client, 1_000_000))
            # wait for subprocess to start
            for _ in range(100):
                if mtb._AI_PROC is not None:
                    break
                await asyncio.sleep(0.05)
            self.assertIsNotNone(mtb._AI_PROC)

            # second prompt while busy is rejected
            r2, ev2 = make_event("!ai another prompt")
            await mtb.on_message(r2, ev2, client, 1_000_000)
            self.assertIn("already running", client.bodies[-1])

            # !ai status shows busy
            rs, evs = make_event("!ai status")
            await mtb.on_message(rs, evs, client, 1_000_000)
            self.assertIn("busy (running prompt)", client.bodies[-1])

            # !ai stop cancels running prompt
            rst, evst = make_event("!ai stop")
            await mtb.on_message(rst, evst, client, 1_000_000)
            self.assertIn("Stop requested", client.bodies[-1])

            await asyncio.wait_for(task, timeout=10)
            self.assertIn("Stopped by user", client.bodies[-1])
            self.assertIn("sleeping", client.bodies[-1])

        # stop when idle
        client2 = FakeClient()
        r3, ev3 = make_event("!ai stop")
        await mtb.on_message(r3, ev3, client2, 1_000_000)
        self.assertIn("No OpenCode prompt is currently running", client2.bodies[-1])


class EndToEndFakeBinaryFlowTest(BaseAsyncTest):
    async def test_real_fake_subprocess_prompt_and_html_escape(self):
        client = FakeClient()
        mtb.OPENCODE_BIN_ENV = self.write_fake_opencode()
        mtb.CURRENT_CWD = self._tmpdir.name
        r, ev = make_event("!ai Say hello in Burmese")
        await mtb.on_message(r, ev, client, 1_000_000)
        reply = client.bodies[-1]
        self.assertIn("မင်္ဂလားပါ & <code>", reply)
        self.assertNotIn("[tools]", reply)
        self.assertNotIn("readx2", reply)
        self.assertTrue(all("[opencode]" not in b for b in client.bodies))
        self.assertIn("auto-rejecting", reply)
        self.assertIn(html.escape("မင်္ဂလားပါ & <code>"), client.sent[-1][2]["formatted_body"])
        self.assertEqual(mtb.AI_SESSIONS[mtb.CURRENT_CWD], "ses_fake123")


class VerificationSasTests(BaseAsyncTest):
    async def test_verify_help_and_no_active_status(self):
        client = FakeVerifyClient()
        await mtb.handle_verify_command("help", "!room:server", client)
        self.assertIn("E2EE device verification (SAS) commands:", client.bodies[-1])

        await mtb.handle_verify_command("", "!room:server", client)
        self.assertIn("No active device verification", client.bodies[-1])

        await mtb.handle_verify_command("accept", "!room:server", client)
        self.assertIn("No active device verification", client.bodies[-1])

    async def test_verify_status_accept_confirm_reject_flow(self):
        client = FakeVerifyClient()
        sas = FakeSas()
        client.key_verifications["tx-1"] = sas

        await mtb.handle_verify_command("status", "!room:server", client)
        body = client.bodies[-1]
        self.assertIn("Verification with @owner:server (PHONE) — state: started", body)
        self.assertIn("transaction_id: tx-1", body)
        self.assertIn("!verify accept", body)

        await mtb.handle_verify_command("accept", "!room:server", client)
        client.accept_key_verification.assert_awaited_once_with("tx-1")
        self.assertIn("Verification accepted", client.bodies[-1])

        # Duplicate accept is ignored once the accept was already sent.
        sas.chosen_key_agreement = "curve25519-hkdf-sha256"
        await mtb.handle_verify_command("accept", "!room:server", client)
        self.assertEqual(client.accept_key_verification.await_count, 1)
        self.assertIn("No pending verification request to accept", client.bodies[-1])

        # Confirm before the SAS key is established is refused.
        await mtb.handle_verify_command("confirm", "!room:server", client)
        self.assertIn("SAS is not ready yet", client.bodies[-1])
        client.confirm_short_auth_string.assert_not_awaited()

        sas.established_sas = object()
        sas.state = SimpleNamespace(name="key_received")
        await mtb.handle_verify_command("confirm", "!room:server", client)
        client.confirm_short_auth_string.assert_awaited_once_with("tx-1")
        self.assertIn("SAS confirmed on bot side", client.bodies[-1])

        # Duplicate confirm does not resend the MAC.
        sas.sas_accepted = True
        await mtb.handle_verify_command("confirm", "!room:server", client)
        self.assertEqual(client.confirm_short_auth_string.await_count, 1)
        self.assertIn("Already confirmed on bot side", client.bodies[-1])

        # Status now shows the SAS emoji and decimal values.
        await mtb.handle_verify_command("status", "!room:server", client)
        body = client.bodies[-1]
        self.assertIn("🐶 Dog 🐱 Cat", body)
        self.assertIn("1234 5678 9012", body)
        self.assertIn("!verify confirm", body)

        await mtb.handle_verify_command("reject", "!room:server", client)
        client.cancel_key_verification.assert_awaited_once_with("tx-1", reject=True)
        self.assertIn("rejected (SAS mismatch)", client.bodies[-1])

        sas.canceled = True
        await mtb.handle_verify_command("status", "!room:server", client)
        self.assertIn("No active device verification", client.bodies[-1])

    async def test_verify_command_handles_error_response(self):
        from nio import ErrorResponse

        client = FakeVerifyClient()
        client.key_verifications["tx-1"] = FakeSas()
        client.accept_key_verification = AsyncMock(
            return_value=ErrorResponse("forbidden", "M_FORBIDDEN")
        )
        await mtb.handle_verify_command("accept", "!room:server", client)
        self.assertIn("Verification accept failed", client.bodies[-1])

    async def test_verification_callbacks_start_key_mac_cancel(self):
        client = FakeVerifyClient()
        sas = FakeSas()
        client.key_verifications["tx-1"] = sas

        start = SimpleNamespace(
            sender="@owner:server", from_device="PHONE", transaction_id="tx-1"
        )
        await mtb.on_verification_start(client, start)
        body = client.bodies[-1]
        self.assertIn("Verification requested by @owner:server (PHONE)", body)
        self.assertIn("!verify accept", body)

        stranger = SimpleNamespace(
            sender="@stranger:server", from_device="EVIL", transaction_id="tx-evil"
        )
        await mtb.on_verification_start(client, stranger)
        client.cancel_key_verification.assert_awaited_once_with("tx-evil")

        key_event = SimpleNamespace(sender="@owner:server", transaction_id="tx-1")
        sas.state = SimpleNamespace(name="key_received")
        sas.established_sas = object()
        await mtb.on_verification_key(client, key_event)
        body = client.bodies[-1]
        self.assertIn("Compare the SAS", body)
        self.assertIn("Emoji: 🐶 Dog 🐱 Cat", body)
        self.assertIn("Decimal: 1234 5678 9012", body)
        self.assertIn("!verify confirm", body)

        sas.state = SimpleNamespace(name="mac_received")
        sas.verified = True
        mac_event = SimpleNamespace(sender="@owner:server", transaction_id="tx-1")
        await mtb.on_verification_mac(client, mac_event)
        self.assertIn("Verified: @owner:server (PHONE) is now a trusted device", client.bodies[-1])

        cancel_event = SimpleNamespace(
            sender="@owner:server",
            transaction_id="tx-1",
            code="m.user",
            reason="Canceled by user",
        )
        await mtb.on_verification_cancel(client, cancel_event)
        self.assertIn("Verification canceled (m.user): Canceled by user", client.bodies[-1])

        # Non-allowed sender events are ignored (no room messages).
        count = len(client.sent)
        await mtb.on_verification_key(
            client, SimpleNamespace(sender="@stranger:server", transaction_id="tx-1")
        )
        await mtb.on_verification_mac(
            client, SimpleNamespace(sender="@stranger:server", transaction_id="tx-1")
        )
        await mtb.on_verification_cancel(client, stranger)
        self.assertEqual(len(client.sent), count)

    async def test_on_message_routes_verify_command(self):
        client = FakeVerifyClient()
        r, ev = make_event("!verify help")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertIn("E2EE device verification (SAS) commands:", client.bodies[-1])

        before = len(client.sent)
        r, ev = make_event("!verifyx ignored")
        await mtb.on_message(r, ev, client, 1_000_000)
        self.assertEqual(len(client.sent), before)

    async def test_verification_auto_accept_and_auto_confirm(self):
        client = FakeVerifyClient()
        sas = FakeSas()
        client.key_verifications["tx-1"] = sas
        with patch.object(mtb, "SAS_AUTO_VERIFY", True):
            start = SimpleNamespace(
                sender="@owner:server", from_device="PHONE", transaction_id="tx-1"
            )
            await mtb.on_verification_start(client, start)
            client.accept_key_verification.assert_awaited_once_with("tx-1")
            self.assertIn("auto-accepted", client.bodies[-1])

            sas.established_sas = object()
            sas.state = SimpleNamespace(name="key_received")
            await mtb.on_verification_key(
                client, SimpleNamespace(sender="@owner:server", transaction_id="tx-1")
            )
            self.assertIn("auto-confirm", client.bodies[-1])
            for _ in range(50):
                if client.confirm_short_auth_string.await_count:
                    break
                await asyncio.sleep(0.02)
            client.confirm_short_auth_string.assert_awaited_once_with("tx-1")
            await asyncio.sleep(0.02)
            self.assertTrue(
                any("SAS confirmed on bot side" in body for body in client.bodies)
            )

    async def test_verify_start_requests_allowed_user_devices(self):
        client = FakeVerifyClient()
        client.device_store = SimpleNamespace(
            active_user_devices=lambda _uid: [SimpleNamespace(device_id="PHONE")]
        )
        await mtb.handle_verify_command("start", "!room:server", client)
        client.start_key_verification.assert_awaited_once()
        body = client.bodies[-1]
        self.assertIn("Verification started for device(s): PHONE", body)
        self.assertIn("Element", body)

        client2 = FakeVerifyClient()
        await mtb.handle_verify_command("start", "!room:server", client2)
        client2.start_key_verification.assert_not_awaited()
        self.assertIn("No devices found", client2.bodies[-1])

    async def test_verification_request_flow_sends_ready(self):
        client = FakeVerifyClient()
        request = SimpleNamespace(
            sender="@owner:server",
            type="m.key.verification.request",
            source={
                "content": {
                    "from_device": "PHONE",
                    "methods": ["m.sas.v1"],
                    "transaction_id": "tx-req",
                }
            },
        )
        await mtb.on_verification_request(client, request)
        sent_message = client.to_device.await_args.args[0]
        self.assertEqual(sent_message.type, "m.key.verification.ready")
        self.assertEqual(sent_message.recipient, "@owner:server")
        self.assertEqual(sent_message.recipient_device, "PHONE")
        self.assertEqual(
            sent_message.content,
            {
                "from_device": mtb.DEVICE_ID,
                "methods": ["m.sas.v1"],
                "transaction_id": "tx-req",
            },
        )
        self.assertIn("Verification request from @owner:server (PHONE)", client.bodies[-1])

        # Requests without m.sas.v1 or from strangers are ignored.
        client2 = FakeVerifyClient()
        unsupported = SimpleNamespace(
            sender="@owner:server",
            type="m.key.verification.request",
            source={"content": {"from_device": "PHONE", "methods": ["m.qr"], "transaction_id": "tx2"}},
        )
        await mtb.on_verification_request(client2, unsupported)
        stranger = SimpleNamespace(
            sender="@stranger:server",
            type="m.key.verification.request",
            source=request.source,
        )
        await mtb.on_verification_request(client2, stranger)
        client2.to_device.assert_not_awaited()
        self.assertEqual(client2.sent, [])

    async def test_register_verification_callbacks(self):
        from nio import (
            KeyVerificationCancel,
            KeyVerificationKey,
            KeyVerificationMac,
            KeyVerificationStart,
            UnknownToDeviceEvent,
        )

        client = FakeVerifyClient()
        client.olm = object()
        mtb.register_verification_callbacks(client)
        args = client.add_to_device_callback.call_args.args
        self.assertTrue(callable(args[0]))
        self.assertEqual(
            args[1],
            (
                KeyVerificationStart,
                KeyVerificationKey,
                KeyVerificationMac,
                KeyVerificationCancel,
                UnknownToDeviceEvent,
            ),
        )

        client2 = FakeVerifyClient()
        client2.olm = None
        mtb.register_verification_callbacks(client2)
        client2.add_to_device_callback.assert_not_called()


class FakeRefreshResponse:
    def __init__(self, status: int, payload: dict) -> None:
        self.status = status
        self._payload = payload
        self.released = False

    async def json(self, *args, **kwargs):
        return self._payload

    def release(self) -> None:
        self.released = True


class FakeRefreshClient:
    def __init__(self, responses) -> None:
        self.responses = list(responses)
        self.calls: list[tuple[str, str, dict]] = []
        self.access_token = ""

    async def send(
        self, method: str, path: str, data=None, headers=None, **kwargs
    ):
        payload = json.loads(data) if isinstance(data, str) else data
        self.calls.append((method, path, payload))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class TokenRefreshTests(BaseAsyncTest):
    def make_manager(
        self,
        client,
        *,
        access="env-access",
        refresh="env-refresh",
        state_path=None,
        user_id=None,
        device_id=None,
    ):
        return mtb.TokenManager(
            client,
            user_id=user_id or mtb.BOT_USER_ID,
            device_id=device_id or "DEVICE",
            access_token=access,
            refresh_token=refresh,
            state_path=state_path or (Path(self._tmpdir.name) / "token.json"),
        )

    async def test_initialize_refreshes_and_persists_rotated_token(self):
        state = Path(self._tmpdir.name) / "state" / "token.json"
        response = FakeRefreshResponse(
            200,
            {
                "access_token": "access-2",
                "refresh_token": "refresh-2",
                "expires_in_ms": 600_000,
            },
        )
        client = FakeRefreshClient([response])
        manager = self.make_manager(client, state_path=state)
        await manager.initialize()

        self.assertEqual(client.access_token, "access-2")
        self.assertEqual(manager.access_token, "access-2")
        self.assertEqual(manager.refresh_token, "refresh-2")
        self.assertEqual(
            client.calls,
            [
                (
                    "POST",
                    "/_matrix/client/v3/refresh",
                    {"refresh_token": "env-refresh"},
                )
            ],
        )
        self.assertTrue(response.released)
        self.assertEqual(stat.S_IMODE(state.stat().st_mode), 0o600)
        text = state.read_text(encoding="utf-8")
        saved = json.loads(text)
        self.assertEqual(saved["access_token"], "access-2")
        self.assertEqual(saved["refresh_token"], "refresh-2")
        self.assertEqual(saved["user_id"], mtb.BOT_USER_ID)
        self.assertEqual(saved["device_id"], "DEVICE")
        self.assertNotIn("env-refresh", text)

        # Restarting with the same bootstrap token reuses the cached state
        # instead of replaying the already-rotated env refresh token.
        client2 = FakeRefreshClient([])
        manager2 = self.make_manager(
            client2, access="old-access", state_path=state
        )
        await manager2.initialize()
        self.assertEqual(client2.calls, [])
        self.assertEqual(manager2.access_token, "access-2")
        self.assertEqual(manager2.refresh_token, "refresh-2")
        self.assertEqual(client2.access_token, "access-2")

    async def test_refresh_uses_latest_rotated_refresh_token(self):
        client = FakeRefreshClient(
            [
                FakeRefreshResponse(
                    200,
                    {
                        "access_token": "access-2",
                        "refresh_token": "refresh-2",
                        "expires_in_ms": 60_000,
                    },
                ),
                FakeRefreshResponse(
                    200,
                    {
                        "access_token": "access-3",
                        "refresh_token": "refresh-3",
                        "expires_in_ms": 60_000,
                    },
                ),
            ]
        )
        manager = self.make_manager(
            client, access="access-1", refresh="refresh-1"
        )
        await manager.refresh()
        await manager.refresh()
        self.assertEqual(
            [call[2]["refresh_token"] for call in client.calls],
            ["refresh-1", "refresh-2"],
        )
        self.assertEqual(manager.access_token, "access-3")
        self.assertEqual(manager.refresh_token, "refresh-3")

    async def test_refresh_failure_raises_and_keeps_previous_tokens(self):
        state = Path(self._tmpdir.name) / "token.json"
        client = FakeRefreshClient(
            [
                FakeRefreshResponse(
                    401,
                    {"errcode": "M_UNKNOWN_TOKEN", "error": "Token is not active"},
                )
            ]
        )
        manager = self.make_manager(
            client, access="access-1", refresh="refresh-1", state_path=state
        )
        with self.assertRaises(mtb.TokenRefreshError) as ctx:
            await manager.refresh()
        self.assertIn("M_UNKNOWN_TOKEN", str(ctx.exception))
        self.assertEqual(manager.access_token, "access-1")
        self.assertEqual(manager.refresh_token, "refresh-1")
        self.assertFalse(state.exists())

    async def test_initialize_falls_back_to_existing_access_token(self):
        client = FakeRefreshClient(
            [
                FakeRefreshResponse(
                    500, {"errcode": "M_UNKNOWN", "error": "boom"}
                )
            ]
        )
        manager = self.make_manager(
            client, access="legacy-access", refresh="bad-refresh"
        )
        await manager.initialize()
        self.assertEqual(client.access_token, "legacy-access")
        self.assertEqual(manager.refresh_token, "bad-refresh")

    async def test_new_bootstrap_refresh_token_resets_cached_state(self):
        state = Path(self._tmpdir.name) / "token.json"
        first_client = FakeRefreshClient(
            [
                FakeRefreshResponse(
                    200,
                    {
                        "access_token": "a1",
                        "refresh_token": "r1",
                        "expires_in_ms": 600_000,
                    },
                )
            ]
        )
        first = self.make_manager(
            first_client, access="x", refresh="boot-1", state_path=state
        )
        await first.initialize()

        second_client = FakeRefreshClient(
            [
                FakeRefreshResponse(
                    200,
                    {
                        "access_token": "a2",
                        "refresh_token": "r2",
                        "expires_in_ms": 600_000,
                    },
                )
            ]
        )
        second = self.make_manager(
            second_client, access="x", refresh="boot-2", state_path=state
        )
        await second.initialize()
        self.assertEqual(
            second_client.calls[0][2], {"refresh_token": "boot-2"}
        )
        self.assertEqual(second.access_token, "a2")
        self.assertEqual(second.refresh_token, "r2")

    async def test_state_for_other_device_is_ignored(self):
        state = Path(self._tmpdir.name) / "token.json"
        state.write_text(
            json.dumps(
                {
                    "user_id": mtb.BOT_USER_ID,
                    "device_id": "OTHER",
                    "access_token": "stale-access",
                    "refresh_token": "stale-refresh",
                    "expires_at": time.time() + 9999,
                }
            ),
            encoding="utf-8",
        )
        client = FakeRefreshClient(
            [
                FakeRefreshResponse(
                    200,
                    {
                        "access_token": "fresh-access",
                        "refresh_token": "fresh-refresh",
                        "expires_in_ms": 60_000,
                    },
                )
            ]
        )
        manager = self.make_manager(
            client, access="env-access", refresh="env-refresh", state_path=state
        )
        await manager.initialize()
        self.assertEqual(
            client.calls[0][2], {"refresh_token": "env-refresh"}
        )
        self.assertEqual(manager.access_token, "fresh-access")

    async def test_handle_unknown_token_skips_if_token_already_changed(self):
        client = FakeRefreshClient([])
        manager = self.make_manager(client, access="new-token")
        self.assertTrue(await manager.handle_unknown_token("old-token"))
        self.assertEqual(client.calls, [])

    async def test_run_refresh_loop_refreshes_and_stops(self):
        client = FakeRefreshClient(
            [
                FakeRefreshResponse(
                    200,
                    {
                        "access_token": "loop-access",
                        "refresh_token": "loop-refresh",
                        "expires_in_ms": 60_000,
                    },
                )
            ]
        )
        manager = self.make_manager(client)
        with patch.object(
            manager, "_next_refresh_delay", side_effect=[0.0, 60.0]
        ):
            task = asyncio.create_task(manager.run_refresh_loop())
            await asyncio.sleep(0.05)
            manager.stop()
            await asyncio.wait_for(task, timeout=1.0)
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(manager.access_token, "loop-access")
        self.assertEqual(client.access_token, "loop-access")

    def test_validate_config_accepts_refresh_token_without_access_token(self):
        with patch.object(mtb, "ACCESS_TOKEN", ""), patch.object(
            mtb, "REFRESH_TOKEN", "refresh-token"
        ):
            mtb.validate_config()
        with patch.object(mtb, "ACCESS_TOKEN", ""), patch.object(
            mtb, "REFRESH_TOKEN", ""
        ):
            with self.assertRaises(SystemExit):
                mtb.validate_config()


if __name__ == "__main__":
    unittest.main()
