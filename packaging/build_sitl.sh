#!/usr/bin/env bash
# Build ArduPlane SITL and copy what the app bundles into packaging/sitl.
# Usage: packaging/build_sitl.sh /path/to/ardupilot
# Runs on Linux, macOS, and Cygwin on Windows (like ArduPilot's own
# Tools/scripts/cygwin_build.sh, which Mission Planner's SITL comes from).
set -euo pipefail

AP="$(cd "$1" && pwd)"
OUT="$(cd "$(dirname "$0")" && pwd)/sitl"
PY="${PYTHON:-python3}"
rm -rf "$OUT"
mkdir -p "$OUT"
cd "$AP"

case "$(uname -s)" in
    CYGWIN*) TOOLCHAIN="--toolchain x86_64-pc-cygwin"; EXE=arduplane.exe ;;
    *) TOOLCHAIN=""; EXE=arduplane ;;
esac

"$PY" ./waf configure --board sitl $TOOLCHAIN
"$PY" ./waf plane

cp -v build/sitl/bin/arduplane "$OUT/$EXE"
cp -v Tools/autotest/models/plane.parm "$OUT/plane.parm"
cp -v COPYING.txt "$OUT/ArduPilot-LICENSE.txt"
{
    echo "ArduPilot source: https://github.com/ArduPilot/ardupilot"
    echo "Commit: $(git rev-parse HEAD)"
    echo "Describe: $(git describe --tags --always 2>/dev/null || true)"
} > "$OUT/ardupilot-version.txt"

if [ "$EXE" = arduplane.exe ]; then
    # The Cygwin runtime DLLs the binary needs, so it runs without Cygwin
    cygcheck "$OUT/$EXE" | grep -oP 'cyg[^\s\\/]+\.dll' | sort -u | while read -r dll; do
        cp -v "/usr/bin/$dll" "$OUT/"
    done
fi
ls -l "$OUT"
