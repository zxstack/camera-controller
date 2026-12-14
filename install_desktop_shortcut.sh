#!/bin/bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ICON_PATH="$DIR/icons/camera.svg"
EXEC_PATH="$DIR/run.sh"

# Get localized Desktop directory
DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/سطح المكتب")"
APPS_DIR="$HOME/.local/share/applications"

mkdir -p "$DESKTOP_DIR"
mkdir -p "$APPS_DIR"

DESKTOP_CONTENT="[Desktop Entry]
Version=1.0
Type=Application
Name=كاميرا المراقبة
GenericName=Smart Camera Controller
Comment=مشاهدة والتحكم بكاميرا الواي فاي
Exec=$EXEC_PATH
Icon=$ICON_PATH
Terminal=false
Categories=AudioVideo;Video;Network;
StartupNotify=true
"

# 1. System Applications Menu
echo "$DESKTOP_CONTENT" > "$APPS_DIR/smart-camera.desktop"
chmod +x "$APPS_DIR/smart-camera.desktop"

# 2. Desktop Shortcut
DESKTOP_FILE="$DESKTOP_DIR/كاميرا المراقبة.desktop"
echo "$DESKTOP_CONTENT" > "$DESKTOP_FILE"
chmod +x "$DESKTOP_FILE"

# Trust desktop file on Cinnamon / GNOME
if command -v gio &>/dev/null; then
    gio set "$DESKTOP_FILE" metadata::trusted true 2>/dev/null || true
fi

echo "✓ تم تثبيت الاختصار بنجاح على سطح المكتب وفي قائمة التطبيقات!"
