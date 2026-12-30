#!/usr/bin/env bash
# Run only from a new U05-13/ on M40. Never write into a previous series.
set -euo pipefail
test "$(hostname)" = M40
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -gt 50
[[ "$1" =~ ^(train|test)$ && "$2" =~ ^([1-9]|10|11|12)$ ]]
stage=$1
slots=$2
ulimit -c 0
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
base="$(realpath ../U05-12/work/series12)"
out="$PWD/work/series13"
exe="$PWD/runtime/Release/Test_PulseLib_JointMargin"
sha256sum --quiet -c pre.sha256 logs/previous.sha256 logs/source.sha256 logs/active.sha256
(cd "$base" && sha256sum --quiet -c trace.sha256)
grep -qx MARGIN_CONTRACT_PASS logs/contracts.log
if test "$stage" = train; then
    mkdir "$out"
else
    test "$(cat "$out/train.exit")" = 0
    (cd "$out" && sha256sum --quiet -c train.sha256)
    sha256sum --quiet -c logs/locked.sha256
    test -s logs/train_checked.log
    grep -qx MARGIN_TRAIN_CHECKED logs/train_checked.log
    test ! -e "$out/test.start"
fi
trap 'rc=$?; date -u > "$out/$stage.end"; echo "$rc" > "$out/$stage.exit"' EXIT
date -u > "$out/$stage.start"
echo "$@" > "$out/$stage.command"
export base out exe stage
trial() (
    set -euo pipefail
    id="$1"
    if test "$stage" = train;then mkdir "$out/$id";fi
    cd "$out/$id"
    test ! -e "$stage.start"
    date -u >"$stage.start"
    trap 'rc=$?; date -u > "$stage.end"; echo "$rc" > "$stage.exit"' EXIT
    export TMPDIR="$PWD" TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture_$stage"
    nice -n 8 "$exe" "$id" "$base" "$stage" >"$stage.log" 2>"$stage.err"
    grep -Fx "MARGIN_PASS $id $stage" "$stage.log"
)
export -f trial
for n in 11 27 13 14 17 18 21 22 04 08 28 03 07 12 16 01 02 05 06 09 10 15 19 20 23 24 25 26; do
    printf '%s\n' "T16$n" "T12$n"
done | xargs -P "$slots" -n 1 bash -ec 'trial "$1"' _
sha256sum --quiet -c logs/source.sha256 logs/active.sha256
cd "$out"
if test "$stage" = train;then
    sha256sum T*/{arms,steps,last}.tsv T*/S*/{paths,train}.tsv >train.sha256
    test "$(wc -l <train.sha256)" = 840
else
    sha256sum --quiet -c train.sha256
    sha256sum T*/{first,test}.tsv >test.sha256
    test "$(wc -l <test.sha256)" = 112
fi
