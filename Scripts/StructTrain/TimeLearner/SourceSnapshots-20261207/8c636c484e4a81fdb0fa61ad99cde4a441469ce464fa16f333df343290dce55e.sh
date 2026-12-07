set -euo pipefail
base=/home/user/timelearner-refactor
src="$base/source-order-fixed-a1"
build="$base/build-order-fixed-normal-a1"
out="$base/readbacks/s08-calibration-persistence-normal-a1"
runtime="$base/runtime-s08-calibration-persistence-normal-a1"
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while kill -0 1123419 2>/dev/null; do sleep 15; done
test "$(cat "$base/readbacks/s08-threshold-signed-full-normal-a1/process-exit-status.txt")" = 0
test -z "$(git -C "$src" status --porcelain --untracked-files=no --ignore-submodules=all)"
git -C "$src" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git 158727b7275e3d3c702bdeb78f98f2d489a5d11f > "$out/checkout.log" 2>&1
git -C "$src" -c submodule.recurse=false checkout --detach 158727b7275e3d3c702bdeb78f98f2d489a5d11f >> "$out/checkout.log" 2>&1
git -C "$src" submodule update --init --recursive >> "$out/checkout.log" 2>&1
test "$(git -C "$src/Libraries/Nmsdk-PulseLib" rev-parse HEAD)" = efd343a9add299c60410e93caec07eb9b3513266
test "$(git -C "$src/Bin" rev-parse HEAD)" = 5e9d37841398ae6a714f9d9248ecf8e052f6e8da
git -C "$src" submodule status --recursive > "$out/source-closure.txt"
cmake -S "$src" -B "$build" -DNMSDK_DEPLOY_ROOT="$runtime" -DNMSDK_RESOURCE_ROOT="$src/Bin" > "$out/configure.log" 2>&1
cmake --build "$build" --target Test_PulseLib_StorageComponents -j 1 > "$out/build.log" 2>&1
cd "$src"
export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
python3 -m Scripts.StructTrain.TimeLearner.runtime --root "$src" --executable "$runtime/Test_PulseLib_StorageComponents" --app-ini "$runtime/NeuroModelerConsole.ini" --cache "$build/CMakeCache.txt" --output "$out/runtime-before.json"
mkdir "$out/native"
cd "$runtime"
export TIMELEARNER_EXECUTION_OUTPUT="$out/native"
set +e
./Test_PulseLib_StorageComponents --gtest_filter='NativeCalibrationPersistence.*' --gtest_output="xml:$out/native.xml" > "$out/native.log" 2>&1
status=$?
set -e
echo "$status" > "$out/native-exit-status.txt"
cd "$src"
RUNTIME_MANIFEST="$out/runtime-before.json" python3 - <<'PY' > "$out/runtime-after.json"
import os,json
from pathlib import Path
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
print(json.dumps({'verified':True,'executable':str(verify_runtime(json.loads(Path(os.environ['RUNTIME_MANIFEST']).read_text()))),'scientific_verdict':None}))
PY
test "$status" = 0
OUT="$out" python3 - <<'PY' > "$out/readback.log" 2>&1
import json,os,xml.etree.ElementTree as E
from pathlib import Path
out=Path(os.environ['OUT']);r=E.parse(out/'native.xml').getroot()
cases={(c.attrib['classname'],c.attrib['name']) for c in r.iter('testcase')}
assert cases=={('NativeCalibrationPersistence',top+'N1_2000') for top in ('Classic','Branch')}
assert len(list(r.iter('testcase')))==2 and not list(r.iter('failure')) and not list(r.iter('error')) and not list(r.iter('skipped'))
markers=list((out/'native').glob('*_calibration_persistence.json'))
proposals=[json.loads(p.read_text()) for p in (out/'native').glob('*_threshold_proposal.json') if not p.name.endswith('_signed_bounds_threshold_proposal.json')]
assert len(proposals)==2
assert len(markers)==4+2*sum(p['threshold'] is not None for p in proposals)
for path in markers:
 m=json.loads(path.read_text());a=json.loads(path.with_name(path.name.replace('_calibration_persistence.json','_calibration_assessment.json')).read_text())
 assert m['equal'] is True and m['trials']==4 and m['calibrated'] is False and m['assessment_sha256']==a['sha256']
value={'kind':'native_calibration_persistence_gate','schema_version':1,'native_cases':2,'roundtrip_matrices':len(markers),'native_root':'158727b7275e3d3c702bdeb78f98f2d489a5d11f','scope':'Classic/Branch N1 2000Hz; real raw observation roundtrip and corruption rejection; not calibrated model export','scientific_verdict':None}
(out/'validation.json').write_text(json.dumps(value,indent=2)+'\n')
print(json.dumps(value))
PY
