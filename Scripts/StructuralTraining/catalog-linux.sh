#!/bin/sh
# Run once for each Qt 5.15 / Qt 6 single-config Ninja Release build.
set -eu
build=$1
scripts=$(dirname "$0")
cmake --build "$build" --target NeuroModeler NeuroModelerConsole
python3 -B "$scripts/probe.py" "$build" --scenarios
"${CXX:-c++}" -std=c++17 -O2 "$scripts/../../Tests/Integration/GUI/StableRangeTest.cpp" -o "$build/StableRangeTest"
"$build/StableRangeTest"
python3 -B "$scripts/check_manual.py"
for platform in offscreen xcb wayland; do
    if [ "$platform" = xcb ] && [ -z "${DISPLAY:-}" ]; then continue; fi
    if [ "$platform" = wayland ] && [ -z "${WAYLAND_DISPLAY:-}" ]; then continue; fi
    python3 -B "$scripts/study_checks.py" "$build" "workspace-$platform-$$" workspace workspace-en --workers 1 --platform "$platform"
    python3 -B "$scripts/study_checks.py" "$build" "catalog-$platform-$$" --workers 1 --platform "$platform"
done
