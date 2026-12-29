#!/usr/bin/env bash
# Execute from a fresh study directory next to U05 on M40.
set -euo pipefail
test "$(hostname)" = M40
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -gt 50
[[ "$1" =~ ^build[0-9]{2}$ && "$2" =~ ^series[0-9]{2}$ && "$3" =~ ^([1-9]|10|11|12)$ ]]
test "$(cat "logs/$1/exit")" = 0
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c protocol/previous.sha256
base="$(realpath ../U05-06/work/series06)"
(cd "$base" && sha256sum --quiet -c trace.sha256)
out="$PWD/work/$2"
test "$2" = series07 && test ! -e "$out/run.log" || exit 1
(cd "$out" && sha256sum --quiet -c ../part00.sha256)
exec >"$out/run.log" 2>&1
trap 'rc=$?; date -u > "$out/end.utc"; echo "$rc" > "$out/exit"' EXIT
date -u >"$out/start.utc"
ulimit -c 0
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir "$out/runtime"
cp runtime/Release/{Test_PulseLib_StagedRelay,NeuroModelerConsole.ini} "$out/runtime/"
exe="$out/runtime/Test_PulseLib_StagedRelay"
echo "$@" >"$out/command"
sha256sum "work/$2"/runtime/* src/Libraries/Nmsdk-PulseLib/Core/{NStagedRelayLearner.h,NIterativeRelayLearner.h,NActiveStemLearner.h,NToleranceThresholdLearner.h,NAxoneSegment.*,NResponseWidthLearner.*,NOmissionThresholdLearner.h,NFixedTopologyLearner.*,NSegmentedPatternLearner.*,NPulseLibrary.*,NAxoneRelayChain.h} \
 src/Tests/Integration/Libraries/{CMakeLists.txt,Unified/U05/WidthExperiment.h,Unified/U05/Stages/test.cpp} tools/{build.sh,run.sh,reuse.sh} >"$out/inputs.sha256"
slots=$3
export out exe base
run_trial() (
    set -euo pipefail
    id="$1"
    if [[ "$id" != D* ]] && (( 10#${id: -2} > 12 ));then
        for k in {1..180};do
            test ! -s "$out/D${id: -2}/exit" || break
            sleep 2
        done
        test "$(cat "$out/D${id: -2}/exit")" = 0
    fi
    mkdir "$out/$id"
    cd "$out/$id"
    trap 'rc=$?; date -u >end.utc; echo "$rc" >exit' EXIT
    date -u >start.utc
    export TMPDIR="$PWD" TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture"
    nice -n 8 "$exe" "$id" >stdout.log 2>stderr.log
    grep -Ex "RELAY_(PASS|REFUSED) $id" stdout.log
)
export -f run_trial
run_batch() {
    printf '%s\n' "$@" | xargs -P "$slots" -n 1 bash -ec 'run_trial "$1"' _
}
jobs=(D{13..20} B1210 C1210 B1610 C1610)
for n in {13..20} {01..09} 11 12; do
    for gain in 12 16; do
        if (( 10#$n > 12 ));then jobs+=("I$gain$n");fi
        jobs+=("B$gain$n" "C$gain$n")
    done
done
test "${#jobs[@]}" = 104
run_batch "${jobs[@]}"
sha256sum --quiet -c "$out/inputs.sha256"
(cd "$base" && sha256sum --quiet -c trace.sha256)
(cd "$out" && sha256sum --quiet -c ../part00.sha256 && sha256sum [DIBC]*/*.{tsv,txt} >trace.sha256)
