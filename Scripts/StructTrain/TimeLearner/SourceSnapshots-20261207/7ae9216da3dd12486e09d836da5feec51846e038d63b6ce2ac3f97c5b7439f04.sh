set -euo pipefail
base=/home/user/timelearner-refactor
src="$base/source-order-fixed-a1"
build="$base/build-order-fixed-normal-a1"
out="$base/readbacks/s08-calibration-grid-normal-a2"
runtime="$base/runtime-s08-calibration-grid-normal-a2"
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while kill -0 1210438 2>/dev/null; do sleep 15; done
test "$(cat "$base/readbacks/s08-calibration-grid-normal-a1/process-exit-status.txt")" = 0
test -z "$(git -C "$src" status --porcelain --untracked-files=no --ignore-submodules=all)"
git -C "$src" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git c83f0ca4c7f11cb1957d690f7297fdbaaf110c8a > "$out/checkout.log" 2>&1
git -C "$src" -c submodule.recurse=false checkout --detach c83f0ca4c7f11cb1957d690f7297fdbaaf110c8a >> "$out/checkout.log" 2>&1
git -C "$src" submodule update --init --recursive >> "$out/checkout.log" 2>&1
test "$(git -C "$src/Libraries/Nmsdk-PulseLib" rev-parse HEAD)" = c36e27273b194752b3ad78184b8205c351bf3ce2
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
./Test_PulseLib_StorageComponents --gtest_filter='NativeCalibrationTransaction.*' --gtest_output="xml:$out/native.xml" > "$out/native.log" 2>&1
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
assert cases=={('NativeCalibrationTransaction',top+'N1_2000') for top in ('Classic','Branch')}
assert len(list(r.iter('testcase')))==2 and not list(r.iter('failure')) and not list(r.iter('error')) and not list(r.iter('skipped'))
states=list((out/'native').glob('*_calibrated_state.json'));assert len(states)==2
for path in states:
 p=json.loads(path.read_text());proof=p['calibration_proof']
 assert p['kind']=='timelearner_calibrated_recognition_state' and p['recognition_certificate'] is None
 assert p['model_revision']==p['source_candidate']['model_revision']
 assert proof['calibrated'] is True and proof['grid_selection_verified'] is False and proof['execution_attested'] is False
 assert p['neuron']['metadata']['calibration']['status']=='calibrated'
 for phase in ('search','confirmation'):
  assert len(proof[phase]['requests'])==len(proof[phase]['observations'])==2
  assert proof[phase+'_assessment']['criterion_met'] is True
reports=list((out/'native').glob('*_grid_transaction.json'));assert len(reports)==12,len(reports)
statuses={}
for path in reports:
 p=json.loads(path.read_text());status=p['status'];statuses[status]=statuses.get(status,0)+1
 assert p['kind']=='native_threshold_calibration_transaction' and p['evaluation_verdict'] is None
 assert p['calibrated'] is (status=='calibrated')
 assert p['source_restored'] is (status in ('nonseparable','budget_exhausted','cancelled'))
 if status=='calibrated':
  assert len(p['candidates'])==2 and p['selected_index']==1
  assert p['candidates'][0]['assessment']['criterion_met'] is False
  assert p['candidates'][1]['assessment']['criterion_met'] is True
  assert len(p['confirmation']['observations'])==2
assert statuses=={'calibrated':2,'nonseparable':2,'budget_exhausted':2,'cancelled':4,'recovery_required':2},statuses
guards=list((out/'native').glob('*_grid_context_guard.json'));assert len(guards)==4
for path in guards:
 p=json.loads(path.read_text());assert p['status']=='recovery_required' and p['source_restored'] is False and p['calibrated'] is False
 assert ('clock_moved_backwards' if '_clock_' in path.name else 'context_changed') in p['reason']
value={'context_guards':4,'kind':'native_calibration_grid_gate','schema_version':1,'native_cases':2,'transaction_reports':12,'statuses':statuses,'native_root':'c83f0ca4c7f11cb1957d690f7297fdbaaf110c8a','scope':'Classic/Branch N1 2000Hz declared grid driver native commit rollback and cancellation; no full stage8/CLI/independent Test acceptance','scientific_verdict':None}
(out/'validation.json').write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value))
PY
