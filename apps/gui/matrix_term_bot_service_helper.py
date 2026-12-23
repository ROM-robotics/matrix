#!/usr/bin/python3
"""Privileged helper for the Matrix Terminal Bot Manager GUI.

Run through pkexec:
    pkexec /usr/bin/python3 matrix_term_bot_service_helper.py install
    pkexec /usr/bin/python3 matrix_term_bot_service_helper.py uninstall
    pkexec /usr/bin/python3 matrix_term_bot_service_helper.py start|stop|restart

Install/update no longer asks for credentials interactively: it reads the
repo's .env file (or keeps the existing /etc/matrix-term-bot/bot.env when the
repo file is absent), installs it as root-only bot.env, installs the code and
E2EE dependencies into /opt/matrix-term-bot, and enables the systemd unit.
"""

from __future__ import annotations

import grp
import os
import pwd
import shutil
import subprocess
import sys
from pathlib import Path

SERVICE_NAME = "matrix-term-bot.service"
OPT_DIR = Path("/opt/matrix-term-bot")
ETC_DIR = Path("/etc/matrix-term-bot")
ENV_FILE = ETC_DIR / "bot.env"
UNIT_PATH = Path("/etc/systemd/system") / SERVICE_NAME
REPO_ROOT = Path(__file__).resolve().parents[2]
REPO_ENV_FILE = REPO_ROOT / ".env"

REQUIRED_ENV_KEYS = (
    "MATRIX_HOMESERVER",
    "MATRIX_BOT_USER_ID",
    "MATRIX_DEVICE_ID",
    "MATRIX_ACCESS_TOKEN",
    "MATRIX_ALLOWED_USER",
    "MATRIX_ALLOWED_ROOM",
)
PLACEHOLDER_TOKENS = {"syt_...", "syt_replace_with_real_token"}


def run(cmd: list[str], check: bool = True) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        if len(detail) > 4000:
            detail = detail[-4000:]
        raise RuntimeError(f"{' '.join(cmd)} failed ({proc.returncode}): {detail}")
    return (proc.stdout or "").strip()


def require_root() -> None:
    if os.geteuid() != 0:
        raise SystemExit("This helper must be run as root (use pkexec).")


def parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def validate_env_file(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise SystemExit(f"Missing config file: {path}")
    values = parse_env_file(path)
    missing = [key for key in REQUIRED_ENV_KEYS if not values.get(key)]
    if missing:
        raise SystemExit("Missing required values in bot env: " + ", ".join(missing))

    token = values["MATRIX_ACCESS_TOKEN"]
    if token in PLACEHOLDER_TOKENS or token.startswith("REPLACE"):
        raise SystemExit(
            "MATRIX_ACCESS_TOKEN is still a placeholder; fill real token in .env first."
        )
    device_id = values["MATRIX_DEVICE_ID"]
    if "REPLACE" in device_id:
        raise SystemExit(
            "MATRIX_DEVICE_ID is still a placeholder; set it to /account/whoami device_id."
        )
    if not values["MATRIX_HOMESERVER"].startswith(("http://", "https://")):
        raise SystemExit("MATRIX_HOMESERVER must start with http:// or https://")
    if not values["MATRIX_BOT_USER_ID"].startswith("@"):
        raise SystemExit("MATRIX_BOT_USER_ID must look like @bot:server")
    if not values["MATRIX_ALLOWED_USER"].startswith("@"):
        raise SystemExit("MATRIX_ALLOWED_USER must look like @user:server")
    if not values["MATRIX_ALLOWED_ROOM"].startswith("!"):
        raise SystemExit("MATRIX_ALLOWED_ROOM must look like !roomid:server")

    timeout = values.get("CMD_TIMEOUT", "30")
    try:
        if int(timeout) <= 0:
            raise ValueError
    except ValueError:
        raise SystemExit("CMD_TIMEOUT must be a positive integer")
    return values


def resolve_service_user() -> tuple[str, str]:
    uid: int | None = None
    pkexec_uid = os.environ.get("PKEXEC_UID", "").strip()
    if pkexec_uid:
        try:
            candidate = int(pkexec_uid)
            if candidate != 0:
                uid = candidate
        except ValueError:
            pass
    if uid is None:
        repo_uid = REPO_ROOT.stat().st_uid
        if repo_uid != 0:
            uid = repo_uid
    if uid is None and REPO_ENV_FILE.is_file():
        env_uid = REPO_ENV_FILE.stat().st_uid
        if env_uid != 0:
            uid = env_uid
    if uid is None or uid == 0:
        raise SystemExit(
            "Cannot determine non-root service user; launch the GUI as your desktop user."
        )
    try:
        pw = pwd.getpwuid(uid)
        group_name = grp.getgrgid(pw.pw_gid).gr_name
    except KeyError:
        raise SystemExit(f"Unknown Linux user/group for uid {uid}")
    return pw.pw_name, group_name


def install() -> None:
    if REPO_ENV_FILE.is_file():
        source_env = REPO_ENV_FILE
    elif ENV_FILE.is_file():
        source_env = ENV_FILE
    else:
        raise SystemExit(
            "Missing .env in repo. Create ~/Desktop/Git/matrix/.env with real "
            "MATRIX_* values first, then run Install / Update again."
        )
    validate_env_file(source_env)
    user_name, group_name = resolve_service_user()

    src_bot = REPO_ROOT / "matrix_term_bot.py"
    src_req = REPO_ROOT / "requirements.txt"
    for src in (src_bot, src_req):
        if not src.is_file():
            raise SystemExit(f"Missing source file: {src}")

    OPT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_bot, OPT_DIR / "matrix_term_bot.py")
    shutil.copy2(src_req, OPT_DIR / "requirements.txt")

    venv_dir = OPT_DIR / ".venv"
    venv_python = venv_dir / "bin" / "python"
    if not venv_python.exists():
        run([sys.executable, "-m", "venv", str(venv_dir)])

    run(
        [
            str(venv_python),
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "-r",
            str(OPT_DIR / "requirements.txt"),
        ]
    )

    ETC_DIR.mkdir(parents=True, exist_ok=True)
    os.chown(ETC_DIR, 0, 0)
    os.chmod(ETC_DIR, 0o700)

    ENV_FILE.write_bytes(source_env.read_bytes())
    os.chown(ENV_FILE, 0, 0)
    os.chmod(ENV_FILE, 0o600)

    unit = f"""[Unit]
Description=Matrix Terminal Remote Bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User={user_name}
Group={group_name}
WorkingDirectory=/opt/matrix-term-bot
EnvironmentFile=/etc/matrix-term-bot/bot.env
Environment=PYTHONUNBUFFERED=1
Environment=PATH=%h/.opencode/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/snap/bin
ExecStart=/opt/matrix-term-bot/.venv/bin/python /opt/matrix-term-bot/matrix_term_bot.py
Restart=always
RestartSec=10

# Basic hardening (avoid PrivateTmp/ProtectHome: user commands may need /home or /tmp)
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
"""
    UNIT_PATH.write_text(unit, encoding="utf-8")
    os.chmod(UNIT_PATH, 0o644)

    run(["systemctl", "daemon-reload"])
    run(["systemctl", "enable", SERVICE_NAME])
    run(["systemctl", "restart", SERVICE_NAME])
    print(
        f"Install/Update complete: {SERVICE_NAME} enabled and started "
        f"(service user: {user_name})."
    )


def uninstall() -> None:
    run(["systemctl", "disable", "--now", SERVICE_NAME], check=False)
    if UNIT_PATH.exists():
        UNIT_PATH.unlink()
    run(["systemctl", "daemon-reload"], check=False)
    run(["systemctl", "reset-failed", SERVICE_NAME], check=False)
    shutil.rmtree(ETC_DIR, ignore_errors=True)
    shutil.rmtree(OPT_DIR, ignore_errors=True)
    print(
        "Uninstall complete: service, config, and /opt files removed. "
        "E2EE store in the service user's home was preserved."
    )


def main() -> int:
    require_root()
    if len(sys.argv) != 2:
        print(
            "Usage: helper.py install | uninstall | start | stop | restart",
            file=sys.stderr,
        )
        return 2

    action = sys.argv[1]
    if action == "install":
        install()
    elif action == "uninstall":
        uninstall()
    elif action in {"start", "stop", "restart"}:
        run(["systemctl", action, SERVICE_NAME])
        print(f"systemctl {action} {SERVICE_NAME}: OK")
    else:
        print(f"Unknown action: {action}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    try:
        rc = main()
    except (RuntimeError, SystemExit) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
    raise SystemExit(rc)
