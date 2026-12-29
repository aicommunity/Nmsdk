#!/usr/bin/env bash
# In a separate M40 run directory. Refuses to replace earlier traces.
set -euo pipefail
test "$(hostname)" = M40
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -gt 20
[[ "$1" =~ ^build[0-9]{2}$ && "$2" =~ ^series[0-9]{2}$ ]]
test "$(cat "logs/$1/exit")" = 0
sha256sum --quiet -c pre.sha256
root=$PWD
out="$PWD/work/$2"
mkdir "$out"
exec >"$out/run.log" 2>&1
trap 'rc=$?; date -u > "$out/end.utc"; echo "$rc" > "$out/exit"' EXIT
date -u >"$out/start.utc"
ulimit -c 0
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir "$out/runtime"
cp runtime/Release/{Test_PulseLib_SegmentedPattern,NeuroModelerConsole.ini} "$out/runtime/"
exe="$out/runtime/Test_PulseLib_SegmentedPattern"
echo "$1" >"$out/build"
sha256sum "work/$2"/runtime/* src/Libraries/Nmsdk-PulseLib/Core/{NPulseLibrary.*,NSegmentedPatternLearner.*,MultiInputPattern.h} \
 src/Tests/Integration/Libraries/{CMakeLists.txt,Unified/U04/test.cpp} tools/{build.sh,run.sh} >"$out/inputs.sha256"
shift 2
pids=()
for i in "$@"; do
    [[ "$i" =~ ^[1-4]$ ]]
    name="m0$i"
    mkdir "$out/$name"
    (cd "$out/$name"
     trap 'rc=$?; echo "$rc" >exit' EXIT
     export TMPDIR="$PWD" TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture"
     nice -n 8 "$exe" "$i" >stdout.log 2>stderr.log
     grep -q "^U04_PASS $name$" stdout.log
     for ext in paths design threshold tsv reload; do ln "$name.$ext" "$out/$name.$ext"; done) &
    pids+=("$!")
done
test "${#pids[@]}" -ge 1
rc=0
for pid in "${pids[@]}"; do wait "$pid" || rc=1; done
cd "$root"
sha256sum --quiet -c "$out/inputs.sha256"
exit "$rc"
