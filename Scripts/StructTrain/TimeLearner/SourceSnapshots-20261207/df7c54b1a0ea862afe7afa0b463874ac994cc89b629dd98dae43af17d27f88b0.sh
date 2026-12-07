set -euo pipefail
base=/home/user/timelearner-refactor
src="$base/source-order-fixed-a1"
build="$base/build-order-fixed-normal-a1"
out="$base/readbacks/s08-calibrated-state-normal-a1"
runtime="$base/runtime-s08-calibrated-state-normal-a1"
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while kill -0 1127508 2>/dev/null; do sleep 15; done
test "$(cat "$base/readbacks/s08-calibration-persistence-normal-a1/process-exit-status.txt")" = 0
test -z "$(git -C "$src" status --porcelain --untracked-files=no --ignore-submodules=all)"
git -C "$src" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git fc36f38bdf2b204cb448ba6971425c4ec26890f1 > "$out/checkout.log" 2>&1
git -C "$src" -c submodule.recurse=false checkout --detach fc36f38bdf2b204cb448ba6971425c4ec26890f1 >> "$out/checkout.log" 2>&1
git -C "$src" submodule update --init --recursive >> "$out/checkout.log" 2>&1
test "$(git -C "$src/Libraries/Nmsdk-PulseLib" rev-parse HEAD)" = 353882b0391cb40d193599350f8b5dbac1df21e2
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
./Test_PulseLib_StorageComponents --gtest_filter='NativeCalibratedState.*' --gtest_output="xml:$out/native.xml" > "$out/native.log" 2>&1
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
assert cases=={('NativeCalibratedState',top+'N1_2000') for top in ('Classic','Branch')}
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
value={'kind':'native_calibrated_state_gate','schema_version':1,'native_cases':2,'calibrated_states':2,'native_root':'fc36f38bdf2b204cb448ba6971425c4ec26890f1','scope':'Classic/Branch N1 2000Hz selected-primary-pair calibration state; no full grid-selection/PostTune/independent Test acceptance','scientific_verdict':None}
(out/'validation.json').write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value))
PY
