#!/bin/sh
# Use a configured local Linux Qt build tree. No system settings are changed.
set -eu
build=$1
cmake --build "$build" --target Test_WatchReliability NeuroModeler
for scale in 1 1.25 1.5 1.75 2; do
    QT_SCALE_FACTOR=$scale ctest --test-dir "$build" -R '^WatchReliabilityTest$' --output-on-failure
done
# CTest forces offscreen. Run again with the actual platform if present.
exe=$(find "$build" -type f -name Test_WatchReliability -executable -print -quit)
test -n "$exe"
if [ -n "$DISPLAY" ]; then QT_QPA_PLATFORM=xcb "$exe"; fi
if [ -n "$WAYLAND_DISPLAY" ]; then QT_QPA_PLATFORM=wayland "$exe"; fi
