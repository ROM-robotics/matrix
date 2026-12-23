#!/usr/bin/python3
"""PyQt6 desktop manager for the Matrix Terminal Bot systemd service.

The GUI only installs/updates or uninstalls the service. Credentials and
options stay in the repo's .env file; no key/field prompts are shown.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent.parent
HELPER = APP_DIR / "matrix_term_bot_service_helper.py"
ICON_PATH = APP_DIR / "matrix-term-bot-manager.svg"
PYTHON = "/usr/bin/python3"
SERVICE_NAME = "matrix-term-bot.service"
UNIT_PATH = Path("/etc/systemd/system/matrix-term-bot.service")
ENV_PATH = Path("/etc/matrix-term-bot/bot.env")
REPO_ENV_PATH = REPO_ROOT / ".env"

# Color profile 4 tokens (rom_dynamics_rules/.rom_dynamics_rules/rules/07_ui_color_profile.md)
# background #413D3A · background_deep #2C2724 · surface #4B4744 · surface_alt #EAE9E5
# foreground #FFFFFF · foreground_muted #A39F9B · foreground_on_light #2C2724
# accent_orange / button_primary #EF7C4B · button_primary_hover #E26A38
# button_primary_pressed #C9592B · button_secondary #4B4744 · button_secondary_hover #5A5551
# button_disabled #57534F · button_disabled_foreground #8F8B87
STYLESHEET = """
QWidget {
    background-color: #413D3A;
    color: #FFFFFF;
    font-size: 13px;
}
QFrame#card {
    background-color: #4B4744;
    border-radius: 10px;
}
QFrame#card QLabel {
    background-color: transparent;
}
QLabel#title {
    font-size: 21px;
    font-weight: 700;
    color: #FFFFFF;
}
QLabel#muted {
    color: #A39F9B;
}
QLabel#sectionTitle {
    font-size: 15px;
    font-weight: 600;
    color: #FFFFFF;
}
QPushButton {
    background-color: #EF7C4B;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 8px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #E26A38;
}
QPushButton:pressed {
    background-color: #C9592B;
}
QPushButton:disabled {
    background-color: #57534F;
    color: #8F8B87;
}
QPushButton#secondary {
    background-color: #4B4744;
    color: #FFFFFF;
    border: 1px solid #5A5551;
}
QPushButton#secondary:hover {
    background-color: #5A5551;
}
QPushButton#secondary:pressed {
    background-color: #413D3A;
}
QPushButton#secondary:disabled {
    background-color: #57534F;
    color: #8F8B87;
    border: 1px solid #57534F;
}
QPlainTextEdit {
    background-color: #2C2724;
    color: #FFFFFF;
    border: 1px solid #5A5551;
    border-radius: 6px;
    padding: 8px;
    font-family: monospace;
}
QMessageBox {
    background-color: #4B4744;
}
"""


class CommandWorker(QThread):
    result = pyqtSignal(bool, str)

    def __init__(self, cmd: list[str]) -> None:
        super().__init__()
        self._cmd = cmd

    def run(self) -> None:
        try:
            proc = subprocess.run(
                self._cmd, capture_output=True, text=True, timeout=600
            )
            output = (proc.stdout + proc.stderr).strip()
            self.result.emit(proc.returncode == 0, output)
        except Exception as exc:
            self.result.emit(False, str(exc))


class ManagerWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.worker: CommandWorker | None = None
        self.busy = False

        self.setWindowTitle("Matrix Terminal Bot Manager")
        if ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.resize(760, 640)
        self.setStyleSheet(STYLESHEET)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        title = QLabel("Matrix Terminal Bot Manager")
        title.setObjectName("title")
        subtitle = QLabel(
            "systemd service ကို install / update ဒါမှမဟုတ် uninstall လုပ်ရန် — "
            ".env ထဲမှာ bot values ထည့်ထားပါ"
        )
        subtitle.setObjectName("muted")
        subtitle.setWordWrap(True)
        root.addWidget(title)
        root.addWidget(subtitle)

        root.addWidget(self._build_status_card())
        root.addWidget(self._build_log_card())

        self.refresh_status()
        self.refresh_log()

    def _build_status_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        top = QHBoxLayout()
        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet("color: #A39F9B; font-size: 18px;")
        self.status_label = QLabel("Checking...")
        self.status_label.setObjectName("sectionTitle")
        self.unit_label = QLabel("")
        self.unit_label.setObjectName("muted")
        top.addWidget(self.status_dot)
        top.addWidget(self.status_label)
        top.addStretch(1)
        top.addWidget(self.unit_label)
        layout.addLayout(top)

        buttons = QHBoxLayout()
        self.install_btn = QPushButton("Install / Update")
        self.uninstall_btn = QPushButton("Uninstall")
        self.uninstall_btn.setObjectName("secondary")
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setObjectName("secondary")
        self.install_btn.clicked.connect(self.on_install_clicked)
        self.uninstall_btn.clicked.connect(self.on_uninstall_clicked)
        self.refresh_btn.clicked.connect(self.refresh_all)
        buttons.addWidget(self.install_btn)
        buttons.addWidget(self.uninstall_btn)
        buttons.addWidget(self.refresh_btn)
        buttons.addStretch(1)
        layout.addLayout(buttons)

        note = QLabel(
            "env source: repo .env (ရှိရင်) → /etc/matrix-term-bot/bot.env; "
            "မရှိရင် ရှိပြီးသား bot.env ကို ထိန်းထားမယ်"
        )
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addWidget(note)
        return card

    def _build_log_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)

        top = QHBoxLayout()
        heading = QLabel("Service Log / Output")
        heading.setObjectName("sectionTitle")
        log_refresh = QPushButton("Refresh Log")
        log_refresh.setObjectName("secondary")
        log_refresh.clicked.connect(self.refresh_log)
        top.addWidget(heading)
        top.addStretch(1)
        top.addWidget(log_refresh)
        layout.addLayout(top)

        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMinimumHeight(240)
        layout.addWidget(self.log_box)
        return card

    def refresh_all(self) -> None:
        self.refresh_status()
        self.refresh_log()

    def refresh_status(self) -> None:
        installed = UNIT_PATH.exists()
        if not installed:
            self._set_status("Not installed", "#A39F9B")
            self.unit_label.setText(
                f"repo .env: {'ရှိ' if REPO_ENV_PATH.exists() else 'မရှိ'} · "
                f"bot.env: {'ရှိ' if ENV_PATH.exists() else 'မရှိ'}"
            )
            active = ""
        else:
            active = self._systemctl(["is-active"])
            enabled = self._systemctl(["is-enabled"])
            if active == "active":
                self._set_status("Active (running)", "#EF7C4B")
            elif active in {"activating", "reloading"}:
                self._set_status(f"Transitioning ({active})", "#A39F9B")
            elif active == "failed":
                self._set_status("Failed", "#C9592B")
            else:
                self._set_status(f"Stopped ({active or 'inactive'})", "#A39F9B")
            self.unit_label.setText(f"enabled: {enabled or 'unknown'}")

        self.install_btn.setEnabled(not self.busy)
        self.uninstall_btn.setEnabled(not self.busy and installed)
        self.refresh_btn.setEnabled(not self.busy)

    def _set_status(self, text: str, color: str) -> None:
        self.status_label.setText(text)
        self.status_label.setStyleSheet(
            f"color: {color}; font-size: 15px; font-weight: 600;"
        )
        self.status_dot.setStyleSheet(f"color: {color}; font-size: 18px;")

    def _systemctl(self, args: list[str]) -> str:
        try:
            proc = subprocess.run(
                ["systemctl", *args, SERVICE_NAME],
                capture_output=True,
                text=True,
                timeout=5,
            )
            return proc.stdout.strip() or proc.stderr.strip()
        except Exception:
            return ""

    def refresh_log(self) -> None:
        try:
            proc = subprocess.run(
                ["journalctl", "-u", SERVICE_NAME, "-n", "40", "--no-pager"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if proc.returncode == 0:
                self.log_box.setPlainText(
                    proc.stdout.strip() or "(no journal entries yet)"
                )
            else:
                self.log_box.setPlainText(
                    (proc.stderr or proc.stdout).strip()
                    or "Cannot read journal log."
                )
        except Exception as exc:
            self.log_box.setPlainText(f"Log unavailable: {exc}")

    def set_busy(self, busy: bool) -> None:
        self.busy = busy
        for btn in (self.install_btn, self.uninstall_btn, self.refresh_btn):
            btn.setEnabled(False)
        if not busy:
            self.refresh_status()

    def on_install_clicked(self) -> None:
        self.run_action("install")

    def on_uninstall_clicked(self) -> None:
        reply = QMessageBox.question(
            self,
            "Uninstall service",
            "Service, /etc/matrix-term-bot နဲ့ /opt/matrix-term-bot ကို ဖျက်မှာ သေချာပါသလား? "
            "(E2EE store ကို မဖျက်ပါ)",
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.run_action("uninstall")

    def run_action(self, action: str) -> None:
        if self.busy:
            return
        cmd = ["pkexec", PYTHON, str(HELPER), action]
        self.worker = CommandWorker(cmd)
        self.worker.result.connect(
            lambda ok, out, act=action: self._action_done(act, ok, out)
        )
        self.set_busy(True)
        self.log_box.appendPlainText(f">>> {action} ...")
        self.worker.start()

    def _action_done(self, action: str, ok: bool, output: str) -> None:
        self.set_busy(False)
        if output:
            self.log_box.appendPlainText(output)
        if not ok:
            QMessageBox.warning(
                self, f"{action} failed", output or "Command failed"
            )
        elif action in {"install", "uninstall"}:
            QMessageBox.information(
                self, f"{action} complete", output or "Done"
            )
        self.refresh_status()
        self.refresh_log()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Matrix Terminal Bot Manager")
    if ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(ICON_PATH)))
    win = ManagerWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
