#!/usr/bin/env bash
# Execute from a fresh study directory next to U05 on M40.
set -euo pipefail
test "$(hostname)" = M40
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -gt 50
[[ "$1" =~ ^build[0-9]{2}$ && "$2" =~ ^(active|integer)$ && "$3" =~ ^([1-9]|10|11|12)$ ]]
test "$(cat "logs/$1/exit")" = 0
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c probes.sha256
sha256sum --quiet -c protocol/previous.sha256
base="$(realpath ../U05-09/work/series09)"
(cd "$base" && sha256sum --quiet -c trace.sha256)
if test "$2" = active; then
    test "$(cat domain/exit)" = 0
    grep -q "'ok': True" logs/integer_checked.log
    (cd domain && sha256sum --quiet -c trace.sha256)
    out="$PWD/work/series12"
else
    out="$PWD/domain"
fi
mkdir "$out"
exec >"$out/run.log" 2>&1
trap 'rc=$?; date -u > "$out/end.utc"; echo "$rc" > "$out/exit"' EXIT
date -u >"$out/start.utc"
ulimit -c 0
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir "$out/runtime"
cp runtime/Release/{Test_PulseLib_RelayDeadline,NeuroModelerConsole.ini} "$out/runtime/"
exe="$out/runtime/Test_PulseLib_RelayDeadline"
echo "$@" >"$out/command"
sha256sum "${out#$PWD/}"/runtime/* src/Libraries/Nmsdk-PulseLib/Core/{NRelayDeadlineLearner.h,NIntervalRelayLearner.h,NOverlappingRelayLearner.h,NStagedRelayLearner.h,NIterativeRelayLearner.h,NActiveStemLearner.h,NToleranceThresholdLearner.h,NAxoneSegment.*,NResponseWidthLearner.*,NOmissionThresholdLearner.h,NFixedTopologyLearner.*,NSegmentedPatternLearner.*,NPulseLibrary.*,NAxoneRelayChain.h} \
 src/Tests/Integration/Libraries/{CMakeLists.txt,Unified/U05/WidthExperiment.h,Unified/U05/Deadline/test.cpp} tools/{build.sh,run.sh} protocol/{Protocol.md,probes.tsv} >"$out/inputs.sha256"
slots=$3
kind="$2"
probes="$PWD/protocol/probes.tsv"
export out exe base kind probes
run_trial() (
    set -euo pipefail
    id="$1"
    mkdir "$out/$id"
    cd "$out/$id"
    trap 'rc=$?; date -u >end.utc; echo "$rc" >exit' EXIT
    date -u >start.utc
    export TMPDIR="$PWD" TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture"
    nice -n 8 "$exe" "$id" "$base" "$kind" "$probes" >stdout.log 2>stderr.log
    grep -Ex "DEADLINE_PASS $id" stdout.log
)
export -f run_trial
run_batch() {
    printf '%s\n' "$@" | xargs -P "$slots" -n 1 bash -ec 'run_trial "$1"' _
}
jobs=()
for n in 13 14 17 18 21 22 04 08 28 03 07 12 27 16 01 02 05 06 09 10 11 15 19 20 23 24 25 26; do
    jobs+=("T12$n" "T16$n")
done
test "${#jobs[@]}" = 56
run_batch "${jobs[@]}"
sha256sum --quiet -c "$out/inputs.sha256"
(cd "$base" && sha256sum --quiet -c trace.sha256)
(cd "$out" && find T* -maxdepth 2 -type f \( -name '*.tsv' -o -name 'design.txt' \) -print0 | LC_ALL=C sort -z | xargs -0 sha256sum >trace.sha256)
