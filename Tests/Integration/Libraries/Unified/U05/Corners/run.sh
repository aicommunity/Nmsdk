#!/usr/bin/env bash
# Execute from a fresh study directory next to U05 on M40.
set -euo pipefail
test "$(hostname)" = M40
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -gt 50
[[ "$1" =~ ^build[0-9]{2}$ && "$2" =~ ^series[0-9]{2}$ && "$3" =~ ^([1-9]|10)$ ]]
test "$(cat "logs/$1/exit")" = 0
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c protocol/previous.sha256
base="$(realpath ../U05-03/work/series03)"
(cd "$base" && sha256sum --quiet -c trace.sha256)
out="$PWD/work/$2"
mkdir "$out"
exec >"$out/run.log" 2>&1
trap 'rc=$?; date -u > "$out/end.utc"; echo "$rc" > "$out/exit"' EXIT
date -u >"$out/start.utc"
ulimit -c 0
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir "$out/runtime"
cp runtime/Release/{Test_PulseLib_ToleranceThreshold,NeuroModelerConsole.ini} "$out/runtime/"
exe="$out/runtime/Test_PulseLib_ToleranceThreshold"
echo "$@" >"$out/command"
sha256sum "work/$2"/runtime/* src/Libraries/Nmsdk-PulseLib/Core/{NToleranceThresholdLearner.h,NResponseWidthLearner.*,NOmissionThresholdLearner.h,NFixedTopologyLearner.*,NSegmentedPatternLearner.*,NPulseLibrary.*,NAxoneRelayChain.h} \
 src/Tests/Integration/Libraries/{CMakeLists.txt,Unified/U05/WidthExperiment.h,Unified/U05/Corners/test.cpp} tools/{build.sh,run.sh} >"$out/inputs.sha256"
slots=$3
shift 3
test "$#" -gt 0
for id in "$@"; do [[ $id =~ ^V20(0[1-9]|1[0-9]|2[0-4])$ ]]; mkdir "$out/$id"; done
export out exe base
printf '%s\n' "$@" | xargs -P "$slots" -n 1 bash -ec '
    cd "$out/$1"
    trap "rc=\$?; date -u >end.utc; echo \$rc >exit" EXIT
    date -u >start.utc
    export TMPDIR="$PWD" TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture"
    nice -n 8 "$exe" "$1" >stdout.log 2>stderr.log
    grep -Fx "CORNERS_PASS $1" stdout.log
    if [[ "$1" =~ ^V200[1-8]$ ]]; then
        cmp design.txt "$base/$1/design.txt"
        cmp paths.tsv "$base/$1/paths.tsv"
        cmp probes.tsv "$base/$1/probes.tsv"
        cmp growth.tsv "$base/$1/growth.tsv"
    fi
' _
sha256sum --quiet -c "$out/inputs.sha256"
(cd "$base" && sha256sum --quiet -c trace.sha256)
(cd "$out" && sha256sum V20*/*.{tsv,txt} >trace.sha256)
