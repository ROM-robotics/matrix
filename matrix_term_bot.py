#!/usr/bin/env python3
"""Matrix terminal bot.

Listens in a single whitelisted Matrix room for messages from a single
whitelisted user:
- ``!cmd <shell command>`` runs locally and posts stdout/stderr back.
- ``!ai <prompt>`` runs OpenCode non-interactively (``opencode run --format json``),
  keeps a per-directory session, and posts the assistant reply back to the room.
"""

from __future__ import annotations

import asyncio
import hashlib
import html
import json
import logging
import os
import re
import signal
import subprocess
import time
from datetime import timedelta
from pathlib import Path

from nio import (
    AsyncClient,
    ErrorResponse,
    KeyVerificationCancel,
    KeyVerificationKey,
    KeyVerificationMac,
    KeyVerificationStart,
    KeysUploadError,
    RoomMessageText,
    ToDeviceError,
    ToDeviceMessage,
    UnknownToDeviceEvent,
)

# Give the interactive SAS handshake a longer window than nio's 1 minute default.
try:
    from nio.crypto.sas import Sas as _NioSas

    _NioSas._max_event_timeout = timedelta(minutes=10)
    _NioSas._max_age = timedelta(minutes=15)
except Exception:
    pass

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
LOGGER = logging.getLogger("matrix-term-bot")

HOMESERVER = os.getenv("MATRIX_HOMESERVER", "https://matrix.org")
BOT_USER_ID = os.getenv("MATRIX_BOT_USER_ID", "")
DEVICE_ID = os.getenv("MATRIX_DEVICE_ID", "LINUX_PC_BOT")
ACCESS_TOKEN = os.getenv("MATRIX_ACCESS_TOKEN", "")
REFRESH_TOKEN = os.getenv("MATRIX_REFRESH_TOKEN", "").strip()
TOKEN_STATE_PATH = os.getenv("MATRIX_TOKEN_STATE_PATH", "").strip()
STORE_PATH = os.getenv("MATRIX_STORE_PATH", "").strip()
DEFAULT_STORE_PATH = str(Path.home() / ".local/share/matrix-term-bot/store")
DEFAULT_TOKEN_STATE_PATH = str(
    Path.home() / ".local/share/matrix-term-bot/token.json"
)

ALLOWED_USER_ID = os.getenv("MATRIX_ALLOWED_USER", "")
ALLOWED_ROOM_ID = os.getenv("MATRIX_ALLOWED_ROOM", "")
CMD_PREFIX = "!cmd "
AI_CMD = "!ai"
VERIFY_CMD = "!verify"
CHUNK_SIZE = 3500
ECHO_COMMAND = os.getenv("CMD_ECHO", "0").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
CWD_MARKER = "__MATRIX_TERM_BOT_CWD__"

_default_workdir = os.getenv("MATRIX_WORKDIR") or str(Path.home())
CURRENT_CWD = _default_workdir if os.path.isdir(_default_workdir) else os.getcwd()


def _int_env(name: str, default: str, unit: str = "seconds") -> int:
    raw = os.getenv(name, default)
    try:
        return int(raw)
    except ValueError:
        raise SystemExit(f"{name} must be an integer number of {unit}")


CMD_TIMEOUT = _int_env("CMD_TIMEOUT", "30")
AI_TIMEOUT = _int_env("OPENCODE_TIMEOUT", "600")
AI_MAX_OUTPUT = _int_env("OPENCODE_MAX_OUTPUT", "30000", unit="characters")
AI_MODEL_ENV = os.getenv("OPENCODE_MODEL", "").strip()
AI_AGENT = os.getenv("OPENCODE_AGENT", "build").strip() or "build"
AI_AUTO_ENV = os.getenv("OPENCODE_AUTO", "0").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
AI_STANDALONE = os.getenv("OPENCODE_STANDALONE", "1").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
OPENCODE_BIN_ENV = os.getenv("OPENCODE_BIN", "").strip()
AI_STOP_GRACE = 8.0
SAS_AUTO_VERIFY = os.getenv("SAS_AUTO_VERIFY", "0").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
SAS_AUTO_CONFIRM_DELAY = float(os.getenv("SAS_AUTO_CONFIRM_DELAY", "5"))

ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)")

SERVER_RETRY_HINTS = (
    "could not resolve its server",
    "econnrefused",
    "connection refused",
    "unable to connect",
    "fetch failed",
)

AI_HELP_TEXT = (
    "OpenCode AI commands:\n"
    "!ai <prompt>            send prompt (continues session in current folder)\n"
    "!ai new                 start a fresh session on next prompt\n"
    "!ai stop                stop the running prompt\n"
    "!ai status              show folder, session, model, auto-approve status\n"
    "!ai cd <folder>         change working folder (also used by !cmd)\n"
    "!ai auto [on|off]       toggle or set auto-approve (--auto) for edits/shell\n"
    "!ai model [name|default] show or set model (e.g. opencode-go/kimi-k3.2-flash)\n"
    "!ai agent [name|default] show or set agent (build or plan)\n"
    "!ai help                show this help\n"
    "Note: auto-approve OFF means opencode run rejects permission prompts\n"
    "(edits/shell may be skipped). Turn on with !ai auto on."
)

VERIFY_HELP_TEXT = (
    "E2EE device verification (SAS) commands:\n"
    "!verify                 show current verification status\n"
    "!verify start [device_id]  bot starts verification with your device(s)\n"
    "!verify accept          accept a pending verification request from you\n"
    "!verify confirm         confirm the SAS emoji/decimal matches\n"
    "!verify reject          reject (mismatch) and cancel verification\n"
    "!verify cancel          cancel the current verification\n"
    "Flow: !verify start (accept in Element) or Element → Verify session,\n"
    "then compare the emoji/decimal shown here with Element and confirm."
)

# Mutable runtime state (kept in memory; per-directory sessions avoid mixing projects)
AI_SESSIONS: dict[str, str] = {}
AI_SESSION_GEN: dict[str, int] = {}
AI_AUTO = AI_AUTO_ENV
AI_MODEL_OVERRIDE = AI_MODEL_ENV
AI_AGENT_OVERRIDE = AI_AGENT

_AI_LOCK: asyncio.Lock | None = None
_SHELL_LOCK: asyncio.Lock | None = None
_AI_PROC: asyncio.subprocess.Process | None = None
_AI_STOP_REQUESTED = False
_VERIFY_TASKS: set[asyncio.Task] = set()


def _get_lock(name: str) -> asyncio.Lock:
    global _AI_LOCK, _SHELL_LOCK
    lock = _AI_LOCK if name == "ai" else _SHELL_LOCK
    if lock is None:
        lock = asyncio.Lock()
        if name == "ai":
            _AI_LOCK = lock
        else:
            _SHELL_LOCK = lock
    return lock


def validate_config() -> None:
    required = {
        "MATRIX_HOMESERVER": HOMESERVER,
        "MATRIX_BOT_USER_ID": BOT_USER_ID,
        "MATRIX_ALLOWED_USER": ALLOWED_USER_ID,
        "MATRIX_ALLOWED_ROOM": ALLOWED_ROOM_ID,
    }
    missing = [name for name, value in required.items() if not value]
    if not ACCESS_TOKEN and not REFRESH_TOKEN:
        missing.append("MATRIX_ACCESS_TOKEN or MATRIX_REFRESH_TOKEN")
    if missing:
        raise SystemExit(
            "Missing required environment variables: " + ", ".join(missing)
        )
    if CMD_TIMEOUT <= 0:
        raise SystemExit("CMD_TIMEOUT must be greater than 0")
    if AI_TIMEOUT <= 0:
        raise SystemExit("OPENCODE_TIMEOUT must be greater than 0")
    if AI_MAX_OUTPUT <= 0:
        raise SystemExit("OPENCODE_MAX_OUTPUT must be greater than 0")


class TokenRefreshError(Exception):
    """Raised when a Matrix refresh-token request fails."""


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class TokenManager:
    """Keep a Matrix access token fresh via the refresh-token flow.

    The initial refresh token comes from ``MATRIX_REFRESH_TOKEN``. Because
    Matrix refresh tokens may rotate on every refresh, the latest pair is
    persisted atomically to an owner-only state file so restarts do not reuse
    an already-consumed refresh token. Secrets are never logged.
    """

    def __init__(
        self,
        client,
        *,
        user_id: str,
        device_id: str,
        access_token: str,
        refresh_token: str,
        state_path: str | os.PathLike[str] | None = None,
    ) -> None:
        self.client = client
        self.user_id = user_id
        self.device_id = device_id
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.state_path = Path(
            os.path.expanduser(str(state_path or DEFAULT_TOKEN_STATE_PATH))
        )
        self.expires_at: float | None = None
        self.token_lifetime: float | None = None
        self._seed_hash = _token_hash(refresh_token) if refresh_token else ""
        self._lock = asyncio.Lock()
        self._stop_event = asyncio.Event()
        self._last_refresh = 0.0
        self._retry_not_before = 0.0

    @property
    def enabled(self) -> bool:
        return bool(self.refresh_token)

    def stop(self) -> None:
        self._stop_event.set()

    def _load_state(self) -> dict:
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except Exception as exc:
            LOGGER.warning(
                "Could not read token state file %s: %s", self.state_path, exc
            )
            return {}
        if not isinstance(data, dict):
            return {}
        if (
            data.get("user_id") != self.user_id
            or data.get("device_id") != self.device_id
        ):
            LOGGER.warning(
                "Ignoring token state for a different user/device: %s",
                self.state_path,
            )
            return {}
        return data

    async def initialize(self) -> None:
        if not self.refresh_token:
            return

        env_refresh = self.refresh_token
        state = self._load_state()
        if state:
            state_seed = str(state.get("seed_hash") or "")
            if state_seed and _token_hash(env_refresh) != state_seed:
                LOGGER.info(
                    "MATRIX_REFRESH_TOKEN changed; resetting cached token state"
                )
                state = {}
            else:
                state_refresh = str(state.get("refresh_token") or "")
                if state_refresh:
                    self.refresh_token = state_refresh
                state_access = str(state.get("access_token") or "")
                if state_access:
                    self.access_token = state_access
                exp = state.get("expires_at")
                if isinstance(exp, (int, float)):
                    self.expires_at = float(exp)
                lifetime = state.get("lifetime")
                if isinstance(lifetime, (int, float)):
                    self.token_lifetime = float(lifetime)

        if (
            self.access_token
            and self.expires_at is not None
            and self.expires_at > time.time() + 5
        ):
            self.client.access_token = self.access_token
            return

        try:
            await self.refresh()
        except TokenRefreshError as exc:
            if not self.access_token:
                raise SystemExit(f"Token refresh failed: {exc}")
            LOGGER.warning(
                "Initial token refresh failed (%s); trying existing access token",
                exc,
            )
            self.client.access_token = self.access_token

    async def _request_refresh(self, refresh_token: str) -> dict:
        if not hasattr(self.client, "send"):
            raise TokenRefreshError("client does not support refresh requests")
        try:
            response = await self.client.send(
                "POST",
                "/_matrix/client/v3/refresh",
                data=json.dumps({"refresh_token": refresh_token}),
                headers={"Content-Type": "application/json"},
            )
        except Exception as exc:
            raise TokenRefreshError(f"request failed: {exc}") from exc

        try:
            status = int(getattr(response, "status", 0) or 0)
            try:
                data = await response.json(content_type=None)
            except TypeError:
                data = await response.json()
        except Exception as exc:
            raise TokenRefreshError(f"invalid response: {exc}") from exc
        finally:
            release = getattr(response, "release", None)
            if callable(release):
                release()

        if status != 200 or not isinstance(data, dict) or not data.get("access_token"):
            errcode = data.get("errcode", "?") if isinstance(data, dict) else "?"
            error = data.get("error", "") if isinstance(data, dict) else ""
            raise TokenRefreshError(f"HTTP {status}: {errcode} {error}".strip())
        return data

    def _save_state(self) -> None:
        if not self.refresh_token:
            return
        payload = {
            "user_id": self.user_id,
            "device_id": self.device_id,
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "expires_at": self.expires_at,
            "lifetime": self.token_lifetime,
            "seed_hash": self._seed_hash,
            "updated_at": time.time(),
        }
        tmp = self.state_path.with_name(self.state_path.name + ".tmp")
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(payload, fh)
                    fh.write("\n")
                    fh.flush()
                    os.fsync(fh.fileno())
            except Exception:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.state_path)
            os.chmod(self.state_path, 0o600)
        except Exception as exc:
            LOGGER.error(
                "Could not save token state file %s: %s; "
                "a rotated refresh token will be lost on restart",
                self.state_path,
                exc,
            )

    async def _refresh_locked(self, failed_token: str | None = None) -> bool:
        if failed_token is not None and self.access_token != failed_token:
            return True
        if not self.refresh_token:
            return False
        data = await self._request_refresh(self.refresh_token)
        new_access = str(data.get("access_token") or "")
        if not new_access:
            raise TokenRefreshError("refresh response did not include access_token")
        self.access_token = new_access
        self.refresh_token = str(data.get("refresh_token") or self.refresh_token)
        expires_in_ms = data.get("expires_in_ms")
        if isinstance(expires_in_ms, (int, float)) and expires_in_ms > 0:
            self.token_lifetime = float(expires_in_ms) / 1000.0
            self.expires_at = time.time() + self.token_lifetime
        else:
            self.token_lifetime = None
            self.expires_at = None
        self._last_refresh = time.monotonic()
        self._retry_not_before = 0.0
        self.client.access_token = self.access_token
        self._save_state()
        if self.expires_at is not None:
            LOGGER.info(
                "Matrix access token refreshed (expires in %ds)",
                int(max(0.0, self.expires_at - time.time())),
            )
        else:
            LOGGER.info("Matrix access token refreshed")
        return True

    async def refresh(self, *, failed_token: str | None = None) -> bool:
        async with self._lock:
            return await self._refresh_locked(failed_token=failed_token)

    async def handle_unknown_token(self, failed_token: str | None = None) -> bool:
        if not self.refresh_token:
            return False
        try:
            return await self.refresh(failed_token=failed_token)
        except TokenRefreshError as exc:
            LOGGER.warning("Access token refresh after M_UNKNOWN_TOKEN failed: %s", exc)
            self._retry_not_before = time.monotonic() + 60.0
            return False

    def _next_refresh_delay(self) -> float:
        now_mono = time.monotonic()
        if self._retry_not_before > now_mono:
            return max(1.0, self._retry_not_before - now_mono)
        if self.expires_at is None:
            return 3600.0
        remaining = self.expires_at - time.time()
        lifetime = self.token_lifetime or max(remaining, 1.0)
        skew = min(60.0, max(5.0, lifetime * 0.2))
        return max(5.0, remaining - skew)

    async def run_refresh_loop(self) -> None:
        if not self.enabled:
            return
        while not self._stop_event.is_set():
            delay = self._next_refresh_delay()
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=delay)
                break
            except asyncio.TimeoutError:
                pass
            try:
                await self.refresh()
            except asyncio.CancelledError:
                raise
            except TokenRefreshError as exc:
                LOGGER.warning("Matrix access token refresh failed: %s", exc)
                self._retry_not_before = time.monotonic() + 60.0
            except Exception as exc:
                LOGGER.warning("Unexpected token refresh error: %s", exc)
                self._retry_not_before = time.monotonic() + 60.0


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text or "")


def resolve_opencode_bin() -> str:
    """Find the OpenCode CLI binary (prefer ~/.opencode/bin/opencode over Rune's GUI)."""
    if OPENCODE_BIN_ENV:
        return os.path.expanduser(OPENCODE_BIN_ENV)
    preferred = Path.home() / ".opencode" / "bin" / "opencode"
    if preferred.is_file() and os.access(preferred, os.X_OK):
        return str(preferred)
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        if not directory:
            continue
        candidate = Path(directory) / "opencode"
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return "opencode"


def build_ai_argv(
    opencode_bin: str,
    prompt: str,
    session_id: str = "",
    model: str = "",
    agent: str = "",
    auto: bool = False,
    standalone: bool = False,
) -> list[str]:
    """Build argv without a shell; '--' prevents flag injection from prompt text."""
    argv = [opencode_bin, "run", "--format", "json"]
    if standalone:
        argv.append("--standalone")
    if session_id:
        argv.extend(["--session", session_id])
    if model:
        argv.extend(["--model", model])
    if agent:
        argv.extend(["--agent", agent])
    if auto:
        argv.append("--auto")
    argv.extend(["--", prompt])
    return argv


class AiOutputParser:
    """Incremental NDJSON parser for `opencode run --format json` stdout."""

    def __init__(self) -> None:
        self._buf = bytearray()
        self.session_id = ""
        self.texts: list[str] = []
        self.tools: dict[str, int] = {}
        self.errors: list[str] = []

    def feed(self, data: bytes) -> None:
        self._buf.extend(data)
        while True:
            idx = self._buf.find(b"\n")
            if idx < 0:
                break
            raw_line = bytes(self._buf[:idx])
            del self._buf[: idx + 1]
            self._handle_line(raw_line.decode("utf-8", errors="replace"))

    def flush(self) -> None:
        if self._buf:
            self._handle_line(bytes(self._buf).decode("utf-8", errors="replace"))
            self._buf.clear()

    def _handle_line(self, line: str) -> None:
        line = line.strip()
        if not line.startswith("{"):
            return
        try:
            obj = json.loads(line)
        except ValueError:
            return
        if not isinstance(obj, dict):
            return

        sid = obj.get("sessionID")
        if isinstance(sid, str) and sid and not self.session_id:
            self.session_id = sid

        etype = obj.get("type")
        part = obj.get("part")
        if not isinstance(part, dict):
            part = {}

        if etype == "text":
            text = part.get("text")
            if isinstance(text, str) and text.strip():
                self.texts.append(text)
        elif etype == "tool_use":
            tool = part.get("tool") or "tool"
            tool = str(tool)
            self.tools[tool] = self.tools.get(tool, 0) + 1
        elif etype == "error":
            err = obj.get("error")
            if isinstance(err, dict):
                msg = err.get("message") or json.dumps(err, ensure_ascii=False)
            else:
                msg = str(err or "Unknown OpenCode error")
            self.errors.append(str(msg))


class AiResult:
    def __init__(
        self,
        session_id: str = "",
        texts: list[str] | None = None,
        tools: dict[str, int] | None = None,
        errors: list[str] | None = None,
        stderr: str = "",
        returncode: int = 0,
        timed_out: bool = False,
        cancelled: bool = False,
        elapsed: float = 0.0,
    ) -> None:
        self.session_id = session_id
        self.texts = texts if texts is not None else []
        self.tools = tools if tools is not None else {}
        self.errors = errors if errors is not None else []
        self.stderr = stderr
        self.returncode = returncode
        self.timed_out = timed_out
        self.cancelled = cancelled
        self.elapsed = elapsed


def format_ai_output(
    result: AiResult,
    max_chars: int | None = None,
    timeout: int | None = None,
) -> str:
    max_chars = AI_MAX_OUTPUT if max_chars is None else max_chars
    timeout = AI_TIMEOUT if timeout is None else timeout

    header = ""
    if result.cancelled:
        header = f"[Stopped by user after {result.elapsed:.0f}s]"
    elif result.timed_out:
        header = f"[Timeout after {timeout}s - OpenCode stopped]"
    elif result.returncode != 0:
        header = f"[exit {result.returncode}]"

    sections: list[str] = []
    if header:
        sections.append(header)

    body = "\n\n".join(t.strip() for t in result.texts if t and t.strip()).strip()
    if body:
        sections.append(body)

    extra_errors = []
    for err in result.errors:
        err = (err or "").strip()
        if err and err not in extra_errors and err not in body:
            extra_errors.append(err)
    if extra_errors:
        sections.append("\n".join(extra_errors))

    stderr_lines = [
        line for line in strip_ansi(result.stderr).splitlines() if line.strip()
    ]
    if stderr_lines:
        tail = "\n".join(stderr_lines[-6:])[-1500:]
        sections.append(f"[stderr]\n{tail}")

    text = "\n\n".join(s for s in sections if s).strip() or "(Done - no output)"

    if max_chars > 500 and len(text) > max_chars:
        head_len = int(max_chars * 0.75)
        tail_len = max_chars - head_len - 40
        omitted = len(text) - head_len - tail_len
        text = (
            text[:head_len]
            + f"\n\n...[truncated {omitted} chars]...\n\n"
            + text[-tail_len:]
        )
    return text


def run_shell_command(
    cmd: str, cwd: str, timeout: int
) -> tuple[int | None, str, str, bool]:
    """Run shell command in its own process group; kill group on timeout.

    Returns (returncode, stdout, stderr, timed_out). Runs in a worker thread.
    """
    script = (
        f"{cmd}\n"
        "__matrix_bot_rc=$?\n"
        f"printf '%s%s\\n' '{CWD_MARKER}' \"$PWD\"\n"
        "exit $__matrix_bot_rc\n"
    )
    proc = subprocess.Popen(
        script,
        shell=True,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    timed_out = False
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        stdout, stderr = proc.communicate()
    return proc.returncode, stdout or "", stderr or "", timed_out


def _format_shell_output(
    rc: int | None, stdout: str, stderr: str, timed_out: bool, timeout: int
) -> tuple[str, str | None]:
    """Return (output, new_cwd_or_None)."""
    new_cwd = None
    kept_lines = []
    for line in stdout.splitlines():
        if line.startswith(CWD_MARKER):
            new_cwd = line[len(CWD_MARKER) :]
        else:
            kept_lines.append(line)
    clean_stdout = "\n".join(kept_lines)
    partial = (clean_stdout + stderr).strip()

    if timed_out:
        output = f"Timeout after {timeout}s"
        if partial:
            output += f"\nPartial output:\n{partial}"
        return output, None

    output = partial or "(Done - no output)"
    if rc:
        output = f"[exit {rc}]\n{output}"
    if new_cwd and os.path.isdir(new_cwd):
        return output, new_cwd
    return output, None


async def terminate_process_group(
    proc: asyncio.subprocess.Process, grace: float = AI_STOP_GRACE
) -> None:
    """SIGINT the process group (lets opencode interrupt server session), then SIGKILL."""
    if proc.returncode is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGINT)
    except (ProcessLookupError, PermissionError):
        try:
            proc.send_signal(signal.SIGINT)
        except (ProcessLookupError, PermissionError):
            return

    try:
        await asyncio.wait_for(proc.wait(), timeout=grace)
        return
    except asyncio.TimeoutError:
        pass

    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        try:
            proc.kill()
        except ProcessLookupError:
            return
    try:
        await asyncio.wait_for(proc.wait(), timeout=5)
    except asyncio.TimeoutError:
        LOGGER.warning("Process %s did not exit after SIGKILL", proc.pid)


async def _drain_tasks(tasks: list[asyncio.Task], timeout: float = 5.0) -> None:
    if not tasks:
        return
    _, pending = await asyncio.wait(tasks, timeout=timeout)
    for task in pending:
        task.cancel()
    if pending:
        await asyncio.gather(*pending, return_exceptions=True)


async def run_ai_pass(
    opencode_bin: str,
    prompt: str,
    cwd: str,
    session_id: str = "",
    model: str = "",
    agent: str = "",
    auto: bool = False,
    standalone: bool = False,
) -> AiResult:
    global _AI_PROC, _AI_STOP_REQUESTED

    argv = build_ai_argv(
        opencode_bin=opencode_bin,
        prompt=prompt,
        session_id=session_id,
        model=model,
        agent=agent,
        auto=auto,
        standalone=standalone,
    )
    start = time.monotonic()
    _AI_STOP_REQUESTED = False
    try:
        proc = await asyncio.create_subprocess_exec(
            *argv,
            cwd=cwd,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            start_new_session=True,
        )
    except OSError as exc:
        return AiResult(
            returncode=127,
            errors=[f"Cannot start OpenCode binary ({opencode_bin}): {exc}"],
            elapsed=time.monotonic() - start,
        )

    _AI_PROC = proc
    parser = AiOutputParser()
    stderr_buf = bytearray()

    async def read_stdout() -> None:
        assert proc.stdout is not None
        while True:
            chunk = await proc.stdout.read(65536)
            if not chunk:
                break
            parser.feed(chunk)
        parser.flush()

    async def read_stderr() -> None:
        assert proc.stderr is not None
        while True:
            chunk = await proc.stderr.read(16384)
            if not chunk:
                break
            stderr_buf.extend(chunk)
            if len(stderr_buf) > 32768:
                del stderr_buf[: len(stderr_buf) - 32768]

    t_out = asyncio.create_task(read_stdout())
    t_err = asyncio.create_task(read_stderr())
    tasks = [t_out, t_err]
    timed_out = False

    try:
        try:
            await asyncio.wait_for(asyncio.shield(proc.wait()), timeout=AI_TIMEOUT)
        except asyncio.TimeoutError:
            timed_out = True
            await terminate_process_group(proc)
        await _drain_tasks(tasks)
        rc = proc.returncode if proc.returncode is not None else await proc.wait()
        return AiResult(
            session_id=parser.session_id or session_id,
            texts=parser.texts,
            tools=parser.tools,
            errors=parser.errors,
            stderr=bytes(stderr_buf).decode("utf-8", errors="replace"),
            returncode=rc if rc is not None else -1,
            timed_out=timed_out,
            cancelled=_AI_STOP_REQUESTED and not timed_out,
            elapsed=time.monotonic() - start,
        )
    finally:
        await _drain_tasks(tasks, timeout=1.0)
        if proc.returncode is None:
            await terminate_process_group(proc, grace=2.0)
        if _AI_PROC is proc:
            _AI_PROC = None


async def execute_ai_prompt(
    opencode_bin: str, prompt: str, cwd: str
) -> AiResult:
    session_id = AI_SESSIONS.get(cwd, "")
    gen = AI_SESSION_GEN.get(cwd, 0)

    result = await run_ai_pass(
        opencode_bin=opencode_bin,
        prompt=prompt,
        cwd=cwd,
        session_id=session_id,
        model=AI_MODEL_OVERRIDE,
        agent=AI_AGENT_OVERRIDE,
        auto=AI_AUTO,
        standalone=AI_STANDALONE,
    )

    # If shared background service is not running, retry once in --standalone mode.
    if (
        not AI_STANDALONE
        and result.returncode != 0
        and not result.texts
        and not result.cancelled
        and not result.timed_out
    ):
        combined = (result.stderr + "\n" + "\n".join(result.errors)).lower()
        if any(hint in combined for hint in SERVER_RETRY_HINTS):
            LOGGER.info("OpenCode shared server unavailable; retrying with --standalone")
            result = await run_ai_pass(
                opencode_bin=opencode_bin,
                prompt=prompt,
                cwd=cwd,
                session_id=session_id,
                model=AI_MODEL_OVERRIDE,
                agent=AI_AGENT_OVERRIDE,
                auto=AI_AUTO,
                standalone=True,
            )

    if result.session_id and not result.cancelled:
        if AI_SESSION_GEN.get(cwd, 0) == gen:
            AI_SESSIONS[cwd] = result.session_id
    return result


async def stop_active_ai() -> bool:
    global _AI_STOP_REQUESTED
    proc = _AI_PROC
    if proc is None or proc.returncode is not None:
        return False
    _AI_STOP_REQUESTED = True
    await terminate_process_group(proc)
    return True


def _resolve_dir(path: str, base: str) -> str:
    expanded = os.path.expanduser(path.strip().strip('"').strip("'"))
    if not os.path.isabs(expanded):
        expanded = os.path.join(base, expanded)
    return os.path.normpath(expanded)


async def handle_ai_command(
    arg: str,
    room_id: str,
    client: AsyncClient,
    reply_to_event_id: str | None = None,
) -> None:
    global CURRENT_CWD, AI_AUTO, AI_MODEL_OVERRIDE, AI_AGENT_OVERRIDE

    low = arg.lower()
    cwd = CURRENT_CWD if os.path.isdir(CURRENT_CWD) else str(Path.home())

    async def send_ai_reply(text: str) -> None:
        # Reply to the user's !ai event so clients can identify and translate AI replies.
        await send_text(
            client,
            room_id,
            text,
            reply_to_event_id=reply_to_event_id,
        )

    if not arg or low in {"help", "-h", "--help"}:
        await send_ai_reply(f"{AI_HELP_TEXT}\n\nCurrent folder: {cwd}")
        return

    if low == "status":
        lock = _get_lock("ai")
        state = "busy (running prompt)" if lock.locked() else "idle"
        session_id = AI_SESSIONS.get(cwd, "(none - next prompt starts new)")
        await send_ai_reply(
            "\n".join(
                [
                    f"Status: {state}",
                    f"Folder: {cwd}",
                    f"Session: {session_id}",
                    f"Model: {AI_MODEL_OVERRIDE or '(opencode default)'}",
                    f"Agent: {AI_AGENT_OVERRIDE or '(opencode default)'}",
                    f"Auto-approve (--auto): {'on' if AI_AUTO else 'off'}",
                    f"Timeout: {AI_TIMEOUT}s",
                    f"Binary: {resolve_opencode_bin()}",
                ]
            ),
        )
        return

    if low == "new":
        AI_SESSIONS.pop(cwd, None)
        AI_SESSION_GEN[cwd] = AI_SESSION_GEN.get(cwd, 0) + 1
        await send_ai_reply(
            f"Next !ai prompt in {cwd} will start a new OpenCode session."
        )
        return

    if low == "stop":
        stopped = await stop_active_ai()
        msg = (
            "Stop requested for running OpenCode prompt."
            if stopped
            else "No OpenCode prompt is currently running."
        )
        await send_ai_reply(msg)
        return

    if low in {"auto", "auto on", "auto off"}:
        if low == "auto on":
            AI_AUTO = True
        elif low == "auto off":
            AI_AUTO = False
        else:
            AI_AUTO = not AI_AUTO
        detail = (
            "ON - OpenCode can edit files and run commands without asking"
            if AI_AUTO
            else "OFF - permission prompts are auto-rejected by opencode run"
        )
        await send_ai_reply(f"Auto-approve (--auto): {detail}.")
        return

    if arg.split(None, 1)[0].lower() == "cd":
        parts = arg.split(None, 1)
        if len(parts) == 1 or not parts[1].strip():
            await send_ai_reply(f"Working directory: {cwd}")
            return
        target = _resolve_dir(parts[1], cwd)
        if not os.path.isdir(target):
            await send_ai_reply(f"Directory not found: {target}")
            return
        CURRENT_CWD = target
        await send_ai_reply(
            f"Working directory: {CURRENT_CWD} (session: {AI_SESSIONS.get(CURRENT_CWD, 'new')})"
        )
        return

    if arg.split(None, 1)[0].lower() == "model":
        parts = arg.split(None, 1)
        if len(parts) == 1 or not parts[1].strip():
            await send_ai_reply(
                f"AI model: {AI_MODEL_OVERRIDE or '(opencode default)'}"
            )
            return
        value = parts[1].strip()
        AI_MODEL_OVERRIDE = "" if value.lower() == "default" else value
        await send_ai_reply(
            f"AI model set to: {AI_MODEL_OVERRIDE or '(opencode default)'}"
        )
        return

    if arg.split(None, 1)[0].lower() == "agent":
        parts = arg.split(None, 1)
        if len(parts) == 1 or not parts[1].strip():
            await send_ai_reply(f"AI agent: {AI_AGENT_OVERRIDE}")
            return
        value = parts[1].strip()
        AI_AGENT_OVERRIDE = AI_AGENT if value.lower() == "default" else value
        await send_ai_reply(f"AI agent set to: {AI_AGENT_OVERRIDE}")
        return

    # Regular prompt to OpenCode.
    opencode_bin = resolve_opencode_bin()
    if os.sep in opencode_bin and not (
        os.path.isfile(opencode_bin) and os.access(opencode_bin, os.X_OK)
    ):
        await send_ai_reply(
            f"OpenCode binary not found or not executable: {opencode_bin}\n"
            "Set OPENCODE_BIN in bot.env."
        )
        return

    lock = _get_lock("ai")
    if lock.locked():
        await send_ai_reply(
            "OpenCode is already running a prompt. Send !ai stop to cancel it, or wait for it to finish."
        )
        return

    async with lock:
        run_cwd = CURRENT_CWD if os.path.isdir(CURRENT_CWD) else str(Path.home())
        LOGGER.info(
            "Running AI prompt from whitelisted user in %s (%d chars)",
            run_cwd,
            len(arg),
        )
        try:
            result = await execute_ai_prompt(opencode_bin, arg, run_cwd)
            reply = format_ai_output(result)
        except Exception as exc:
            LOGGER.exception("OpenCode run failed")
            reply = f"Error running OpenCode: {exc}"
        await send_ai_reply(reply)


async def send_text(
    client: AsyncClient,
    room_id: str,
    text: str,
    *,
    reply_to_event_id: str | None = None,
) -> None:
    text = text or "(no output)"
    for i in range(0, len(text), CHUNK_SIZE):
        part = text[i : i + CHUNK_SIZE]
        content = {
            "msgtype": "m.text",
            "body": part,
            "format": "org.matrix.custom.html",
            "formatted_body": f"<pre><code>{html.escape(part)}</code></pre>",
        }
        if reply_to_event_id:
            content["m.relates_to"] = {
                "m.in_reply_to": {"event_id": reply_to_event_id}
            }
        await client.room_send(
            room_id=room_id,
            message_type="m.room.message",
            content=content,
            ignore_unverified_devices=True,
        )


def _active_verification(client) -> object | None:
    verifications = getattr(client, "key_verifications", None) or {}
    active = []
    for sas in verifications.values():
        if getattr(sas, "canceled", False):
            continue
        device = getattr(sas, "other_olm_device", None)
        if getattr(device, "user_id", ALLOWED_USER_ID) != ALLOWED_USER_ID:
            continue
        active.append(sas)
    return active[-1] if active else None


def _sas_state_name(sas) -> str:
    state = getattr(sas, "state", None)
    if state is None:
        return "unknown"
    return getattr(state, "name", str(state))


def format_verification_sas(sas) -> str:
    if not getattr(sas, "established_sas", None):
        return ""
    lines = []
    try:
        emojis = sas.get_emoji()
    except Exception:
        emojis = []
    if emojis:
        lines.append("Emoji: " + " ".join(f"{emoji} {name}" for emoji, name in emojis))
    try:
        decimals = sas.get_decimals()
    except Exception:
        decimals = ()
    if decimals:
        lines.append("Decimal: " + " ".join(str(number) for number in decimals))
    return "\n".join(lines)


def describe_verification(client) -> str:
    sas = _active_verification(client)
    if sas is None:
        return (
            "No active device verification. In Element open the bot device "
            "session and choose Verify session, then reply !verify accept."
        )
    device = getattr(sas, "other_olm_device", None)
    device_id = getattr(device, "device_id", getattr(device, "id", "?"))
    user_id = getattr(device, "user_id", "?")
    state = _sas_state_name(sas)
    parts = [
        f"Verification with {user_id} ({device_id}) — state: {state}",
        f"transaction_id: {getattr(sas, 'transaction_id', '?')}",
    ]
    sas_text = format_verification_sas(sas)
    if sas_text:
        parts.append(sas_text)
        parts.append(
            "If both devices show the same emoji/numbers: !verify confirm — "
            "otherwise !verify cancel"
        )
    elif state == "started":
        if getattr(sas, "chosen_key_agreement", None):
            parts.append("Accepted; waiting for Element to share its verification key...")
        else:
            parts.append("Pending request: reply !verify accept to continue.")
    elif state == "accepted":
        parts.append("Waiting for Element to share its verification key...")
    elif state == "mac_received":
        if getattr(sas, "verified", False):
            parts.append("Device is verified.")
        else:
            parts.append("MAC received; waiting for confirmation to finish.")
    return "\n".join(parts)


async def handle_verify_command(arg: str, room_id: str, client) -> None:
    parts = (arg or "").strip().split(None, 1)
    sub = parts[0].lower() if parts else ""
    target_device = parts[1].strip() if len(parts) > 1 else ""
    if sub in {"help", "?"}:
        await send_text(client, room_id, VERIFY_HELP_TEXT)
        return
    if sub in {"", "status"}:
        await send_text(client, room_id, describe_verification(client))
        return

    if sub == "start":
        try:
            devices = list(client.device_store.active_user_devices(ALLOWED_USER_ID))
        except Exception:
            devices = []
        if not devices:
            await send_text(
                client,
                room_id,
                "No devices found for allowed user; wait for a sync and try !verify start again.",
            )
            return
        if target_device:
            devices = [
                d
                for d in devices
                if getattr(d, "device_id", getattr(d, "id", "")) == target_device
            ]
            if not devices:
                await send_text(
                    client, room_id, f"Device not found for allowed user: {target_device}"
                )
                return
        started = []
        failed = []
        for device in devices:
            device_id = getattr(device, "device_id", getattr(device, "id", "?"))
            try:
                resp = await client.start_key_verification(device)
            except Exception as exc:
                failed.append(f"{device_id}: {exc}")
                continue
            if isinstance(resp, (ErrorResponse, ToDeviceError)):
                failed.append(f"{device_id}: {resp}")
            else:
                started.append(device_id)
        lines = []
        if started:
            lines.append(
                "Verification started for device(s): " + ", ".join(started) + "."
            )
            lines.append(
                "Open Element and accept the verification request, compare the SAS, "
                "then click 'They match'."
            )
        if failed:
            lines.append("Failed: " + "; ".join(failed))
        await send_text(client, room_id, "\n".join(lines))
        return

    sas = _active_verification(client)
    if sas is None:
        await send_text(client, room_id, "No active device verification.")
        return
    tx_id = getattr(sas, "transaction_id", "")
    state = _sas_state_name(sas)

    if sub == "accept":
        if (
            state != "started"
            or getattr(sas, "we_started_it", False)
            or getattr(sas, "chosen_key_agreement", None)
        ):
            await send_text(
                client,
                room_id,
                "No pending verification request to accept.\n" + describe_verification(client),
            )
            return
        try:
            resp = await client.accept_key_verification(tx_id)
        except Exception as exc:
            LOGGER.warning("Verification accept failed: %s", exc)
            await send_text(client, room_id, f"Verification accept failed: {exc}")
            return
        if isinstance(resp, (ErrorResponse, ToDeviceError)):
            await send_text(client, room_id, f"Verification accept failed: {resp}")
            return
        await send_text(
            client,
            room_id,
            "Verification accepted. Continue comparing the SAS in Element; "
            "waiting for Element's verification key...",
        )
        return

    if sub == "confirm":
        if getattr(sas, "sas_accepted", False):
            await send_text(
                client,
                room_id,
                "Already confirmed on bot side. Confirm 'They match' in Element to finish.",
            )
            return
        if not getattr(sas, "established_sas", None):
            await send_text(
                client,
                room_id,
                "SAS is not ready yet. Wait for Element's verification key or run !verify status.",
            )
            return
        try:
            resp = await client.confirm_short_auth_string(tx_id)
        except Exception as exc:
            LOGGER.warning("Verification confirm failed: %s", exc)
            await send_text(client, room_id, f"Verification confirm failed: {exc}")
            return
        if isinstance(resp, (ErrorResponse, ToDeviceError)):
            await send_text(client, room_id, f"Verification confirm failed: {resp}")
            return
        await send_text(
            client,
            room_id,
            "SAS confirmed on bot side. Now confirm 'They match' in Element to finish.",
        )
        return

    if sub in {"cancel", "reject"}:
        reject = sub == "reject"
        try:
            resp = await client.cancel_key_verification(tx_id, reject=reject)
        except Exception as exc:
            if reject:
                try:
                    resp = await client.cancel_key_verification(tx_id, reject=False)
                except Exception as exc2:
                    LOGGER.warning("Verification cancel failed: %s", exc2)
                    await send_text(client, room_id, f"Verification cancel failed: {exc2}")
                    return
            else:
                LOGGER.warning("Verification cancel failed: %s", exc)
                await send_text(client, room_id, f"Verification cancel failed: {exc}")
                return
        if isinstance(resp, (ErrorResponse, ToDeviceError)):
            await send_text(client, room_id, f"Verification cancel failed: {resp}")
            return
        await send_text(
            client,
            room_id,
            "Verification rejected (SAS mismatch)." if reject else "Verification canceled.",
        )
        return

    await send_text(client, room_id, "Unknown !verify subcommand.\n" + VERIFY_HELP_TEXT)


def register_verification_callbacks(client) -> None:
    if getattr(client, "olm", None) is None:
        LOGGER.info("SAS verification callbacks not registered (E2EE unavailable)")
        return

    async def callback(event) -> None:
        if isinstance(event, KeyVerificationStart):
            await on_verification_start(client, event)
        elif isinstance(event, KeyVerificationKey):
            await on_verification_key(client, event)
        elif isinstance(event, KeyVerificationMac):
            await on_verification_mac(client, event)
        elif isinstance(event, KeyVerificationCancel):
            await on_verification_cancel(client, event)
        elif (
            isinstance(event, UnknownToDeviceEvent)
            and getattr(event, "type", "") == "m.key.verification.request"
        ):
            await on_verification_request(client, event)

    client.add_to_device_callback(
        callback,
        (
            KeyVerificationStart,
            KeyVerificationKey,
            KeyVerificationMac,
            KeyVerificationCancel,
            UnknownToDeviceEvent,
        ),
    )


async def on_verification_request(client, event) -> None:
    """Reply to the modern verification-request flow with m.key.verification.ready."""
    if event.sender != ALLOWED_USER_ID:
        return
    source = getattr(event, "source", None) or {}
    content = source.get("content", {}) if isinstance(source, dict) else {}
    from_device = str(content.get("from_device", "")).strip()
    tx_id = str(content.get("transaction_id", "")).strip()
    methods = content.get("methods") or []
    if not from_device or not tx_id or "m.sas.v1" not in methods:
        return
    try:
        resp = await client.to_device(
            ToDeviceMessage(
                "m.key.verification.ready",
                event.sender,
                from_device,
                {
                    "from_device": DEVICE_ID,
                    "methods": ["m.sas.v1"],
                    "transaction_id": tx_id,
                },
            )
        )
    except Exception as exc:
        LOGGER.warning("Failed to send verification ready: %s", exc)
        return
    if isinstance(resp, (ErrorResponse, ToDeviceError)):
        LOGGER.warning("Verification ready failed: %s", resp)
        return
    await send_text(
        client,
        ALLOWED_ROOM_ID,
        f"Verification request from {event.sender} ({from_device}) accepted; "
        "continue in Element and reply !verify accept when the request appears.",
    )


def _schedule_sas_auto_confirm(client, tx_id: str, sas) -> None:
    async def run() -> None:
        try:
            await asyncio.sleep(max(0.0, SAS_AUTO_CONFIRM_DELAY))
            if (
                getattr(sas, "canceled", False)
                or getattr(sas, "sas_accepted", False)
                or getattr(sas, "verified", False)
                or not getattr(sas, "established_sas", None)
            ):
                return
            resp = await client.confirm_short_auth_string(tx_id)
            if isinstance(resp, (ErrorResponse, ToDeviceError)):
                LOGGER.warning("SAS auto-confirm failed: %s", resp)
                return
            await send_text(
                client,
                ALLOWED_ROOM_ID,
                "SAS confirmed on bot side. Compare the emoji in Element and "
                "click 'They match' there to finish.",
            )
        except asyncio.CancelledError:
            raise
        except Exception:
            LOGGER.exception("SAS auto-confirm failed")

    task = asyncio.create_task(run())
    _VERIFY_TASKS.add(task)
    task.add_done_callback(_VERIFY_TASKS.discard)


async def on_verification_start(client, event) -> None:
    if event.sender != ALLOWED_USER_ID:
        LOGGER.warning(
            "Rejecting key verification start from non-allowed user %s", event.sender
        )
        try:
            await client.cancel_key_verification(event.transaction_id)
        except Exception:
            pass
        return
    sas = (getattr(client, "key_verifications", None) or {}).get(event.transaction_id)
    if sas is None:
        return
    if getattr(sas, "canceled", False):
        reason = getattr(sas, "cancel_reason", "unsupported method")
        await send_text(
            client, ALLOWED_ROOM_ID, f"Verification request was rejected: {reason}"
        )
        return
    device_id = getattr(event, "from_device", "?")
    if (
        SAS_AUTO_VERIFY
        and not getattr(sas, "we_started_it", False)
        and not getattr(sas, "chosen_key_agreement", None)
    ):
        try:
            resp = await client.accept_key_verification(event.transaction_id)
        except Exception as exc:
            LOGGER.warning("Verification auto-accept failed: %s", exc)
            resp = None
        if isinstance(resp, (ErrorResponse, ToDeviceError)):
            LOGGER.warning("Verification auto-accept rejected: %s", resp)
        elif resp is not None:
            await send_text(
                client,
                ALLOWED_ROOM_ID,
                f"Verification request from {event.sender} ({device_id}) auto-accepted.\n"
                "Continue in Element and compare the emoji shown there with the "
                "next message from the bot.",
            )
            return
    await send_text(
        client,
        ALLOWED_ROOM_ID,
        f"Verification requested by {event.sender} ({device_id}).\n"
        "Reply !verify accept to accept, or !verify cancel to cancel.",
    )


async def on_verification_key(client, event) -> None:
    if event.sender != ALLOWED_USER_ID:
        return
    sas = (getattr(client, "key_verifications", None) or {}).get(event.transaction_id)
    if sas is None:
        return
    if getattr(sas, "canceled", False):
        reason = getattr(sas, "cancel_reason", "verification canceled")
        await send_text(client, ALLOWED_ROOM_ID, f"Verification canceled: {reason}")
        return
    sas_text = format_verification_sas(sas)
    body = "Compare the SAS shown in Element with this code:"
    if sas_text:
        body += "\n" + sas_text
    else:
        body += "\n(SAS not ready yet; run !verify status)"
    if SAS_AUTO_VERIFY:
        body += "\nBot will auto-confirm this SAS shortly; click 'They match' in Element if it matches (otherwise cancel there)."
        _schedule_sas_auto_confirm(client, event.transaction_id, sas)
    else:
        body += "\nIf they match: !verify confirm — otherwise !verify cancel"
    await send_text(client, ALLOWED_ROOM_ID, body)


async def on_verification_mac(client, event) -> None:
    if event.sender != ALLOWED_USER_ID:
        return
    sas = (getattr(client, "key_verifications", None) or {}).get(event.transaction_id)
    if sas is None:
        return
    device = getattr(sas, "other_olm_device", None)
    device_id = getattr(device, "device_id", getattr(device, "id", "?"))
    if getattr(sas, "verified", False):
        await send_text(
            client,
            ALLOWED_ROOM_ID,
            f"Verified: {event.sender} ({device_id}) is now a trusted device.",
        )
    elif getattr(sas, "canceled", False):
        reason = getattr(sas, "cancel_reason", "MAC verification failed")
        await send_text(client, ALLOWED_ROOM_ID, f"Verification failed: {reason}")


async def on_verification_cancel(client, event) -> None:
    if event.sender not in {ALLOWED_USER_ID, BOT_USER_ID}:
        return
    code = getattr(event, "code", "m.user")
    reason = getattr(event, "reason", "")
    await send_text(
        client,
        ALLOWED_ROOM_ID,
        f"Verification canceled ({code}): {reason}" if reason else f"Verification canceled ({code}).",
    )


async def on_message(
    room, event: RoomMessageText, client: AsyncClient, start_ts: int
) -> None:
    # Skip historical messages from before bot startup (defense in depth;
    # the initial sync's next_batch token already avoids replaying them).
    event_ts = getattr(event, "server_timestamp", None)
    if event_ts and event_ts < start_ts:
        return
    if event.sender == BOT_USER_ID or event.sender != ALLOWED_USER_ID:
        return
    if room.room_id != ALLOWED_ROOM_ID:
        return

    stripped = event.body.strip()
    if stripped == VERIFY_CMD or stripped.startswith(VERIFY_CMD + " ") or stripped.startswith(VERIFY_CMD + "\n"):
        arg = stripped[len(VERIFY_CMD) :].strip()
        await handle_verify_command(arg, room.room_id, client)
        return

    if stripped == AI_CMD or stripped.startswith(AI_CMD + " ") or stripped.startswith(AI_CMD + "\n"):
        arg = stripped[len(AI_CMD) :].strip()
        await handle_ai_command(
            arg,
            room.room_id,
            client,
            reply_to_event_id=getattr(event, "event_id", None),
        )
        return

    if not stripped.startswith(CMD_PREFIX):
        return

    cmd = stripped[len(CMD_PREFIX) :].strip()
    if not cmd:
        return

    global CURRENT_CWD
    async with _get_lock("shell"):
        cwd = CURRENT_CWD if os.path.isdir(CURRENT_CWD) else str(Path.home())
        LOGGER.info("Running command from %s in %s: %s", event.sender, cwd, cmd)
        try:
            rc, stdout, stderr, timed_out = await asyncio.to_thread(
                run_shell_command, cmd, cwd, CMD_TIMEOUT
            )
            output, new_cwd = _format_shell_output(
                rc, stdout, stderr, timed_out, CMD_TIMEOUT
            )
            if new_cwd:
                CURRENT_CWD = new_cwd
        except Exception as exc:
            output = f"Error: {exc}"

    reply = f"$ {cmd}\n{output}" if ECHO_COMMAND else output
    await send_text(client, room.room_id, reply)


def prepare_store_path() -> str:
    """Create the E2EE state directory with owner-only permissions."""
    raw = STORE_PATH or DEFAULT_STORE_PATH
    path = Path(os.path.expanduser(raw))
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(path, 0o700)
    return str(path)


def create_client() -> AsyncClient:
    """Create the Matrix client, enabling E2EE when nio supports it."""
    try:
        from nio.crypto import ENCRYPTION_ENABLED
    except ImportError:
        ENCRYPTION_ENABLED = False

    if ENCRYPTION_ENABLED:
        store_path = prepare_store_path()
        client = AsyncClient(
            HOMESERVER,
            BOT_USER_ID,
            device_id=DEVICE_ID,
            store_path=store_path,
        )
        client.access_token = ACCESS_TOKEN
        client.user_id = BOT_USER_ID
        client.load_store()
        if client.olm is None:
            LOGGER.warning(
                "E2EE store could not be loaded; encrypted rooms are unavailable"
            )
        else:
            LOGGER.info("E2EE enabled (store: %s)", store_path)
    else:
        LOGGER.warning(
            "matrix-nio E2EE dependencies are missing; "
            "encrypted rooms are unavailable (install matrix-nio[e2e])"
        )
        client = AsyncClient(HOMESERVER, BOT_USER_ID, device_id=DEVICE_ID)
        client.access_token = ACCESS_TOKEN
        client.user_id = BOT_USER_ID
    return client


async def main() -> None:
    validate_config()
    start_ts = int(time.time() * 1000)

    client = create_client()
    token_manager = TokenManager(
        client,
        user_id=BOT_USER_ID,
        device_id=DEVICE_ID,
        access_token=ACCESS_TOKEN,
        refresh_token=REFRESH_TOKEN,
        state_path=TOKEN_STATE_PATH or None,
    )
    try:
        await token_manager.initialize()
    except SystemExit:
        await client.close()
        raise
    client.access_token = token_manager.access_token

    tasks: set[asyncio.Task] = set()

    def on_task_done(task: asyncio.Task) -> None:
        tasks.discard(task)
        if not task.cancelled() and task.exception() is not None:
            LOGGER.error("Message handler error: %r", task.exception())

    # Schedule handling in background tasks so sync_forever never blocks on a
    # long command and `!ai stop` is received while OpenCode is running.
    async def cb(room, event):
        task = asyncio.create_task(on_message(room, event, client, start_ts))
        tasks.add(task)
        task.add_done_callback(on_task_done)

    client.add_event_callback(cb, RoomMessageText)
    register_verification_callbacks(client)

    async def on_error_response(response) -> None:
        if (
            token_manager.enabled
            and isinstance(response, ErrorResponse)
            and getattr(response, "status_code", None) == "M_UNKNOWN_TOKEN"
        ):
            if await token_manager.handle_unknown_token(client.access_token):
                LOGGER.info("Refreshed access token after M_UNKNOWN_TOKEN")
            else:
                raise TokenRefreshError(
                    "Matrix access token is not active and refresh failed"
                )

    if token_manager.enabled:
        client.add_response_callback(on_error_response, ErrorResponse)

    # Initial sync establishes next_batch without executing backlog commands.
    if client.olm:
        try:
            if client.should_upload_keys:
                keys_resp = await client.keys_upload()
                if isinstance(keys_resp, KeysUploadError):
                    LOGGER.warning("Initial E2EE keys upload failed: %s", keys_resp)
            client.olm.users_for_key_query.add(ALLOWED_USER_ID)
            if client.should_query_keys:
                query_resp = await client.keys_query()
                if isinstance(query_resp, ErrorResponse):
                    LOGGER.warning("Initial device key query failed: %s", query_resp)
        except Exception:
            LOGGER.exception("Initial E2EE setup failed")

    initial = await client.sync(timeout=30000, full_state=True)
    if (
        not getattr(initial, "next_batch", None)
        and isinstance(initial, ErrorResponse)
        and getattr(initial, "status_code", None) == "M_UNKNOWN_TOKEN"
        and token_manager.enabled
    ):
        if await token_manager.handle_unknown_token(client.access_token):
            initial = await client.sync(timeout=30000, full_state=True)
    if not getattr(initial, "next_batch", None):
        await client.close()
        raise SystemExit(f"Initial sync failed: {initial}")

    await send_text(client, ALLOWED_ROOM_ID, "Matrix terminal bot online.")
    LOGGER.info("Matrix terminal bot online.")

    refresh_task: asyncio.Task | None = None
    if token_manager.enabled:
        refresh_task = asyncio.create_task(token_manager.run_refresh_loop())
    try:
        await client.sync_forever(timeout=30000)
    finally:
        if refresh_task is not None:
            token_manager.stop()
            refresh_task.cancel()
            await asyncio.gather(refresh_task, return_exceptions=True)
        for task in list(tasks):
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        if _AI_PROC is not None and _AI_PROC.returncode is None:
            try:
                await terminate_process_group(_AI_PROC, grace=3.0)
            except Exception:
                LOGGER.exception("Error terminating OpenCode on shutdown")
        await client.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
