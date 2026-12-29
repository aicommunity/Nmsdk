#!/usr/bin/env bash
# Regression of the extracted measurement fixture against two U05.03 runs.
set -euo pipefail
test "$(hostname)" = M40
test "$(cat logs/build02/exit)" = 0
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c protocol/previous.sha256
export QT_QPA_PLATFORM=offscreen LC_ALL=C.UTF-8 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
ulimit -c 0
out="$PWD/work/regression02"
mkdir "$out" "$out/runtime"
exec >"$out/run.log" 2>&1
trap 'rc=$?; date -u > "$out/end.utc"; echo "$rc" > "$out/exit"' EXIT
date -u >"$out/start.utc"
base="$(realpath ../U05-03/work/series03)"
cp runtime/Release/{Test_PulseLib_ResponseWidth,NeuroModelerConsole.ini} "$out/runtime/"
sha256sum src/Tests/Integration/Libraries/Unified/U05/{WidthExperiment.h,Width/test.cpp} \
 work/regression02/runtime/{Test_PulseLib_ResponseWidth,NeuroModelerConsole.ini} tools/regression.sh >"$out/inputs.sha256"
for key in A01 V2005; do
    mkdir "$out/$key"
    (
        cd "$out/$key"
        export TMPDIR="$PWD" TIMELEARNER_EXECUTION_OUTPUT="$PWD/capture"
        nice -n 10 "$out/runtime/Test_PulseLib_ResponseWidth" "$key" >stdout.log 2>stderr.log
        grep -Fx "WIDTH_PASS $key" stdout.log
        for f in cold.tsv design.txt growth.tsv paths.tsv probes.tsv threshold.tsv trace.tsv; do
            cmp "$f" "$base/$key/$f"
            echo "OK $key/$f"
        done
    )
done
sha256sum --quiet -c "$out/inputs.sha256"
(cd "$out" && sha256sum A01/*.{tsv,txt} V2005/*.{tsv,txt} >regression.sha256)
