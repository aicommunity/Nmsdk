#!/usr/bin/env bash
# Execute from a fresh study directory next to U05 on M40.
set -euo pipefail
test "$(hostname)" = M40
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -gt 50
[[ "$1" =~ ^build[0-9]{2}$ && "$2" =~ ^series[0-9]{2}$ && "$3" =~ ^([1-9]|10|11|12)$ ]]
test "$(cat "logs/$1/exit")" = 0
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c protocol/previous.sha256
base="$(realpath ../U05-08/work/series08)"
(cd "$base" && sha256sum --quiet -c trace.sha256)
out="$PWD/work/$2"
test "$2" = series09 && test ! -e "$out/run.log" || exit 1
(cd "$out" && sha256sum --quiet -c ../part00.sha256)
exec >"$out/run.log" 2>&1
trap 'rc=$?; date -u > "$out/end.utc"; echo "$rc" > "$out/exit"' EXIT
date -u >"$out/start.utc"
ulimit -c 0
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir "$out/runtime"
cp runtime/Release/{Test_PulseLib_IntervalRelay,NeuroModelerConsole.ini} "$out/runtime/"
exe="$out/runtime/Test_PulseLib_IntervalRelay"
echo "$@" >"$out/command"
sha256sum "work/$2"/runtime/* src/Libraries/Nmsdk-PulseLib/Core/{NIntervalRelayLearner.h,NOverlappingRelayLearner.h,NStagedRelayLearner.h,NIterativeRelayLearner.h,NActiveStemLearner.h,NToleranceThresholdLearner.h,NAxoneSegment.*,NResponseWidthLearner.*,NOmissionThresholdLearner.h,NFixedTopologyLearner.*,NSegmentedPatternLearner.*,NPulseLibrary.*,NAxoneRelayChain.h} \
 src/Tests/Integration/Libraries/{CMakeLists.txt,Unified/U05/WidthExperiment.h,Unified/U05/Memory/test.cpp} tools/{build.sh,run.sh,reuse.sh} >"$out/inputs.sha256"
slots=$3
export out exe base
run_trial() (
    set -euo pipefail
    id="$1"
    if [[ "$id" != D* && ${id: -2} > 20 ]]; then
        direct="$out/D${id: -2}"
        for attempt in {1..300}; do
            if test -s "$direct/exit"; then break; fi
            sleep 3
        done
        test "$(cat "$direct/exit")" = 0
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
jobs=(D{21..28} W1213 W1613 W1210 W1610)
for n in {21..28};do
    for gain in 12 16;do jobs+=("Q$gain$n" "W$gain$n");done
done
for n in {01..09} 11 12 {14..20};do jobs+=("W12$n" "W16$n");done
test "${#jobs[@]}" = 80
run_batch "${jobs[@]}"
sha256sum --quiet -c "$out/inputs.sha256"
(cd "$base" && sha256sum --quiet -c trace.sha256)
(cd "$out" && sha256sum --quiet -c ../part00.sha256 && sha256sum [DQW]*/*.{tsv,txt} >trace.sha256)
