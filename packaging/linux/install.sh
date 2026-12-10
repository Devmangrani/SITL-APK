#!/bin/sh
# Install SITL Simulator for the current user: menu entry and desktop icon.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.local/opt/sitl-simulator"
APPS="$HOME/.local/share/applications"

rm -rf "$DEST"
mkdir -p "$DEST" "$APPS"
cp -r "$HERE/SITL Simulator/." "$DEST/"
cp "$HERE/icon.png" "$DEST/icon.png"

cat > "$APPS/sitl-simulator.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=SITL Simulator
Comment=ArduPlane SITL with MAVLink outputs on UDP 14550-14553
Exec="$DEST/SITL Simulator"
Icon=$DEST/icon.png
Terminal=false
Categories=Science;Simulation;
DESKTOP
chmod +x "$APPS/sitl-simulator.desktop"

DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
if [ -d "$DESKTOP_DIR" ]; then
    cp "$APPS/sitl-simulator.desktop" "$DESKTOP_DIR/"
    gio set "$DESKTOP_DIR/sitl-simulator.desktop" metadata::trusted true 2>/dev/null || true
fi
echo "Installed to $DEST"
