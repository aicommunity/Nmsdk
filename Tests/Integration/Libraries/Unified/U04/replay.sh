#!/usr/bin/env bash
# Full-precision cold reconstruction in independent processes on M40.
set -euo pipefail
test "$(hostname)" = M40
[[ "$1" =~ ^build[0-9]{2}$ && "$2" =~ ^series[0-9]{2}$ && "$3" =~ ^replay[0-9]{2}$ ]]
test "$(cat "logs/$1/exit")" = 0
test "$(cat "work/$2/exit")" = 0
sha256sum --quiet -c pre.sha256
(cd "work/$2" && sha256sum --quiet -c trace.sha256)
out="$PWD/work/$3"
mkdir "$out"
exec >"$out/run.log" 2>&1
trap 'rc=$?; date -u > "$out/end.utc"; echo "$rc" > "$out/exit"' EXIT
date -u >"$out/start.utc"
ulimit -c 0
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
exe="$PWD/runtime/Release/Test_PulseLib_SegmentedPattern"
sha256sum runtime/Release/{Test_PulseLib_SegmentedPattern,NeuroModelerConsole.ini} src/Tests/Integration/Libraries/Unified/U04/test.cpp tools/replay.sh >"$out/inputs.sha256"
for i in 1 2 3 4; do
    m="m0$i"
    cp "work/$2/$m.design" "$out/"
    (cd "$out"
     TIMELEARNER_EXECUTION_OUTPUT="$PWD/$m" "$exe" replay "$i")
    sed -n '2,1601p;1601q' "work/$2/$m.tsv" | cmp - "$out/$m.replay"
done
sha256sum --quiet -c "$out/inputs.sha256"
(cd "$out" && sha256sum m??.{replay,design} >replay.sha256)
