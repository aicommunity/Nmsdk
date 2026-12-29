#!/usr/bin/env bash
# Post hoc native check using the exact same 17 grid points for every variant.
set -euo pipefail
test "$(hostname)" = M40
test ! -e work/matched
ulimit -c 0
python3 tools/build_extra.py matched
export base="$PWD/work/series05" target="$PWD/work/matched"
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
printf '%s\n' R12 S12 S16 R16 D | xargs -P 3 -n 1 bash -ec '
    for n in 09 10 11 12;do
        for k in {1..120};do test ! -s "$base/$1$n/exit" || break; sleep 3; done
        test "$(cat "$base/$1$n/exit")" = 0
    done
    mkdir "$target/run/$1"
    cd "$target/run/$1"
    export TMPDIR="$PWD" TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture"
    nice -n 15 "$target/runtime/Test_PulseLib_StemMatched" "$base" "$1" >stdout.log 2>stderr.log
    grep -Fx REPLAY_PASS stdout.log
    echo "$1 verified"
' _
cd "$target/run"
for file in D/*.tsv;do cmp "$file" "../../replay/run/${file#D/}";done
sha256sum */*.tsv >matched.sha256
