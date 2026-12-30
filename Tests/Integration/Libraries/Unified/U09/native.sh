#!/usr/bin/env bash
set -euo pipefail
test "$(hostname)" = M40
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -gt 50
[[ "$1" =~ ^(base|pilot|flow|dev|part02a|part03a|part04a|part0[1-4])$ && "$2" =~ ^([1-9]|10|11|12)$ ]]
ulimit -c 0
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export exe="$PWD/runtime/Release/Test_PulseLib_Topology"
test -x "$exe"
cd "work/native-$1"
run_topology() (
    set -euo pipefail
    src=$1
    dest=${src%.txt}
    mkdir "$dest"
    cd "$dest"
    export TMPDIR="$PWD" TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture"
    /usr/bin/time -v -o timing.log nice -n 8 "$exe" "../$src" . --arrivals >run.log 2>run.err
    grep -F 'Topology ' run.log
)
export -f run_topology
printf '%s\n' *.txt | xargs -P "$2" -n 1 bash -ec 'run_topology "$1"' _
