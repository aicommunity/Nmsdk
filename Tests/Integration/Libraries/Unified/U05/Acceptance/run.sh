#!/usr/bin/env bash
# Execute from a fresh U05-14 on M40.
set -euo pipefail
test "$(hostname)" = M40
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -gt 50
[[ "$1" =~ ^(prepare|train|test)$ && "$2" =~ ^([1-9]|10|11|12)$ ]]
stage=$1
slots=$2
ulimit -c 0
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
base="$(realpath ../U05-09/work/series09)"
out="$PWD/work/series14"
exe="$PWD/runtime/Release/Test_PulseLib_PathAcceptance"
sha256sum --quiet -c pre.sha256 logs/previous.sha256 logs/source.sha256 logs/active.sha256
(cd "$base" && sha256sum --quiet -c trace.sha256)
grep -qx ACCEPTANCE_CONTRACT_PASS logs/contracts.log
if test "$stage" = prepare; then
    mkdir "$out"
else
    test "$(cat "$out/prepare.exit")" = 0
    (cd "$out" && sha256sum --quiet -c prepare.sha256)
fi
if test "$stage" = test; then
    test "$(cat "$out/train.exit")" = 0
    (cd "$out" && sha256sum --quiet -c train.sha256)
    sha256sum --quiet -c logs/locked.sha256
    grep -qx ACCEPTANCE_TRAIN_CHECKED logs/train_checked.log
fi
test ! -e "$out/$stage.start"
trap 'rc=$?; date -u > "$out/$stage.end"; echo "$rc" > "$out/$stage.exit"' EXIT
date -u > "$out/$stage.start"
echo "$@" > "$out/$stage.command"
export base out exe
trial() (
    set -euo pipefail
    id=$1 kind=$2
    if test "$kind" != test; then mkdir "$out/$id";fi
    cd "$out/$id"
    root="$base"
    case "$id" in *29|*3[0-6]) root="$out";; esac
    test ! -e "$kind.start"
    date -u >"$kind.start"
    trap 'rc=$?; date -u > "$kind.end"; echo "$rc" > "$kind.exit"' EXIT
    export TMPDIR="$PWD" TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture_$kind"
    nice -n 8 "$exe" "$id" "$root" "$kind" >"$kind.log" 2>"$kind.err"
    grep -Fx "ACCEPTANCE_PASS $id $kind" "$kind.log"
)
export -f trial
if test "$stage" = prepare; then
    printf 'D%s\n' {29..36} | xargs -P "$slots" -n 1 bash -ec 'trial "$1" direct' _
    printf '%s\n' W{12,16}{29..36} | xargs -P "$slots" -n 1 bash -ec 'trial "$1" initial' _
else
    for n in 29 30 31 32 33 34 35 36 11 27 09 10 12 25 26 28;do
        printf '%s\n' "T16$n" "T12$n"
    done | xargs -P "$slots" -n 1 bash -ec 'trial "$1" "$0"' "$stage"
fi
sha256sum --quiet -c logs/source.sha256 logs/active.sha256
cd "$out"
case "$stage" in
    prepare)
        sha256sum D*/{paths,reference,center,growth,probes}.tsv W*/{paths,threshold,steps,iterations,anchor}.tsv >prepare.sha256
        test "$(wc -l <prepare.sha256)" = 120 ;;
    train)
        sha256sum T*/{arms,steps,iterations,old,scores,cost}.tsv T*/{R00,A01,A02,D01,D02,J01,J02}/{paths,train}.tsv >train.sha256
        test "$(wc -l <train.sha256)" = 640 ;;
    test)
        sha256sum --quiet -c train.sha256
        sha256sum T*/{first,test}.tsv >test.sha256
        test "$(wc -l <test.sha256)" = 64 ;;
esac
