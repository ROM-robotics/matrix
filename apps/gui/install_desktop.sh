#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="$SCRIPT_DIR/matrix_term_bot_gui.py"
HELPER="$SCRIPT_DIR/matrix_term_bot_service_helper.py"
ICON="$SCRIPT_DIR/matrix-term-bot-manager.png"

APPS_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"
DESKTOP_DIR="$HOME/Desktop"
DESKTOP_FILE="$APPS_DIR/matrix-term-bot-manager.desktop"

mkdir -p "$APPS_DIR" "$ICON_DIR" "$DESKTOP_DIR"
cp "$ICON" "$ICON_DIR/matrix-term-bot-manager.png"
rm -f "$HOME/.local/share/icons/hicolor/scalable/apps/matrix-term-bot-manager.svg"
chmod +x "$APP" "$HELPER"

cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=Matrix Terminal Bot Manager
Comment=Start, stop, install, and uninstall the Matrix terminal bot service
Exec=/usr/bin/python3 "$APP"
Icon=$ICON_DIR/matrix-term-bot-manager.png
Terminal=false
Categories=Utility;System;
StartupNotify=true
EOF

cp "$DESKTOP_FILE" "$DESKTOP_DIR/matrix-term-bot-manager.desktop"
chmod +x "$DESKTOP_FILE" "$DESKTOP_DIR/matrix-term-bot-manager.desktop"

if command -v gio >/dev/null 2>&1; then
    gio set "$DESKTOP_FILE" metadata::trusted true 2>/dev/null || true
    gio set "$DESKTOP_DIR/matrix-term-bot-manager.desktop" metadata::trusted true 2>/dev/null || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi

echo "Desktop icon installed: $DESKTOP_DIR/matrix-term-bot-manager.desktop"
