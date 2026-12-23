# AGENTS.md

## Project Overview
- **Name:** `matrix-term-bot`
- **Primary Language:** Python 3 (stdlib + `matrix-nio`)
- **Scope:** Single-file Matrix bot that executes whitelisted `!cmd ` shell commands on a Linux host and posts the output back to an allowed room.

## Repository Layout
- `matrix_term_bot.py` — bot entry point (installed to `/opt/matrix-term-bot/`)
- `requirements.txt` — pinned Python dependency (`matrix-nio`)
- `bot.env.example` — template for `/etc/matrix-term-bot/bot.env`
- `matrix-term-bot.service` — systemd unit template
- `README.md` — setup and usage guide
- `gemini.md` — original design/setup conversation notes (reference only)

## Python Dependencies & Stack
- **Python Version:** 3.10+ (match target Ubuntu 24.04 / 26.04 venv environment)
- **Environment Policy:** Always use the project virtualenv (`.venv`); do not run `pip install` into global/system Python. The only system package allowed is `libolm-dev` when E2EE is requested.
- **Approved Modules:** `asyncio`, `subprocess`, `html`, `os`, `time`, `logging`, `matrix-nio` (pinned in `requirements.txt`), optional `matrix-nio[e2e]` only when encrypted rooms are requested.
- **Testing:** `pytest` when tests exist; keep command handling and formatting in plain functions so they are testable without a live homeserver.
- **Disallowed / Avoid:** heavy web frameworks, hardcoded credentials/tokens, committing a real `bot.env`, global pip installs, GUI/ROS/hardware imports.

## OS & Environment Matrix
- **Development OS:** Ubuntu 26.04 LTS (`x86_64`)
- **Target OS (Primary):** Ubuntu 24.04 / 26.04 LTS (`x86_64`, systemd)
- **Network:** outbound HTTPS/WebSocket to the Matrix homeserver only; no inbound ports, public IP, port forwarding, or cloud/VPS required.

## Code & Security Rules
- Bot configuration comes from `MATRIX_*` env vars; missing required values must fail fast at startup.
- Never hardcode `MATRIX_ACCESS_TOKEN`, user IDs, or room IDs in source; keep placeholders in `bot.env.example` only.
- Enforce both sender whitelist (`MATRIX_ALLOWED_USER`) and room whitelist (`MATRIX_ALLOWED_ROOM`); ignore the bot's own messages and anything not starting with `!cmd `.
- Never log the access token; log only startup, command execution, and errors.
- HTML-escape command output before placing it in `formatted_body`.
- Run blocking subprocesses via `asyncio.to_thread`; keep `CMD_TIMEOUT` configurable (default 30s). Long jobs belong in a detached `tmux` session instead of a raised timeout.
- `/etc/matrix-term-bot` must be `root:root` with mode `700`; `bot.env` must be mode `600`.
- Service runs as an unprivileged user (`User=mr_robot`), with `NoNewPrivileges=true`; do not add sandbox options (e.g. `ProtectHome`, `PrivateTmp`) that break `/home` or `/tmp` access for user commands.

## Verification Commands
Run checks matching the requested change before finishing:
- **Syntax check:**
  ```bash
  python3 -m py_compile matrix_term_bot.py
  ```
- **Unit tests (if present):**
  ```bash
  .venv/bin/python -m pytest -q
  ```
- **Systemd unit validation:**
  ```bash
  systemd-analyze verify ./matrix-term-bot.service
  ```
- **Live smoke test (manual, on host):**
  ```bash
  systemctl status matrix-term-bot.service --no-pager
  journalctl -u matrix-term-bot.service -n 50 --no-pager
  ```
  Then send `!cmd uptime` from the whitelisted user in the whitelisted room.
- If a target cannot be tested, report "syntax/logic review only" instead of claiming it was tested.


## Custom Rules
- rom_dynamics_rules/.rom_dynamics_rules/rules ထဲက  markdown rules များကို လိုက်နာပါ။