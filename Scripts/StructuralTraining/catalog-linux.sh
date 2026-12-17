#!/bin/sh
# Run once for each Qt 5.15 / Qt 6 single-config Ninja Release build.
set -eu
build=$1
scripts=$(dirname "$0")
cmake --build "$build" --target NeuroModeler NeuroModelerConsole
python3 -B "$scripts/probe.py" "$build" --scenarios
for platform in offscreen xcb wayland; do
    if [ "$platform" = xcb ] && [ -z "${DISPLAY:-}" ]; then continue; fi
    if [ "$platform" = wayland ] && [ -z "${WAYLAND_DISPLAY:-}" ]; then continue; fi
    python3 -B "$scripts/study_checks.py" "$build" "catalog-$platform-$$" --workers 1 --platform "$platform"
done
