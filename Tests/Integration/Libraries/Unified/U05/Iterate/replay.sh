#!/usr/bin/env bash
# Matched secondary check on the 42 D errors on new01. Read-only models.
set -euo pipefail
test "$(hostname)" = M40
test ! -e work/replay
sha256sum --quiet -c pre.sha256
ulimit -c 0
python3 tools/build_replay.py
export target="$PWD/work/replay" base="$PWD/work/series06"
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
date -u >"$target/start.utc"
printf '%s\n' D{05..08} I12{05..08} I16{05..08} | xargs -P 3 -n 1 bash -ec '
    for k in {1..300};do
        if test -s "$base/$1/exit";then break;fi
        if test -s "$base/exit";then exit 2;fi
        sleep 4
    done
    test "$(cat "$base/$1/exit")" = 0
    mkdir "$target/$1"
    cd "$target/$1"
    export TMPDIR="$PWD" TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture"
    nice -n 15 "$target/runtime/Test_PulseLib_IterativeReplay" "$base" "$1" >stdout.log 2>stderr.log
    grep -Fx "REPLAY_PASS $1" stdout.log
' _
cd "$target"
sha256sum [DI]*/replay.tsv [DI]*/stdout.log >replay.sha256
date -u >end.utc
