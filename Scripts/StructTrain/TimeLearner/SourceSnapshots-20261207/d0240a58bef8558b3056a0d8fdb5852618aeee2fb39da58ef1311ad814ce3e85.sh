set -euo pipefail
base=/home/user/timelearner-refactor
src="$base/source-order-fixed-a1"
build="$base/build-order-fixed-normal-a1"
out="$base/readbacks/s08-threshold-contract-normal-a2"
runtime="$base/runtime-s08-threshold-contract-normal-a2"
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while kill -0 1057771 2>/dev/null; do sleep 15; done
test "$(cat "$base/readbacks/s08-threshold-assessment-normal-a1/process-exit-status.txt")" = 0
test -z "$(git -C "$src" status --porcelain --untracked-files=no --ignore-submodules=all)"
git -C "$src" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git 0afbf97c4ba9df4591eebe9a41fb916e02d1903e > "$out/checkout.log" 2>&1
git -C "$src" -c submodule.recurse=false checkout --detach 0afbf97c4ba9df4591eebe9a41fb916e02d1903e >> "$out/checkout.log" 2>&1
git -C "$src" submodule update --init --recursive >> "$out/checkout.log" 2>&1
test "$(git -C "$src/Libraries/Nmsdk-PulseLib" rev-parse HEAD)" = 479084f4c35d61f60ef9b37eb0da246bc8dec87a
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
./Test_PulseLib_StorageComponents --gtest_filter='NativeThresholdContract.*:NativeThresholdCandidate.ClassicN1_2000:NativeThresholdCandidate.BranchN1_2000:NativeThresholdPotential.ClassicN1_2000:NativeThresholdPotential.BranchN1_2000' --gtest_output="xml:$out/native.xml" > "$out/native.log" 2>&1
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
export TIMELEARNER_THRESHOLD_CONTRACT_DIR="$out/native"
OUT="$out" python3 - <<'PY' > "$out/readback.log" 2>&1
import json,os,sys,unittest,xml.etree.ElementTree as E
from pathlib import Path
out=Path(os.environ['OUT'])
r=E.parse(out/'native.xml').getroot()
cases={(c.attrib['classname'],c.attrib['name']) for c in r.iter('testcase')}
expected={('NativeThresholdContract','StorageAliasesUseActualImplementations'),('NativeThresholdContract','SignedIaFImageProducesMeasuredSpike')} | {(kind,top+'N1_2000') for kind in ('NativeThresholdCandidate','NativeThresholdPotential') for top in ('Classic','Branch')}
assert cases==expected and len(list(r.iter('testcase')))==6
assert not list(r.iter('failure')) and not list(r.iter('error')) and not list(r.iter('skipped'))
suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_threshold_contract_evidence')
assert suite.countTestCases()==6
result=unittest.TextTestRunner(verbosity=2).run(suite)
value={'kind':'timelearner_signed_threshold_contract_gate','schema_version':1,'native_cases':6,'python_tests':result.testsRun,'errors':len(result.errors),'failures':len(result.failures),'skips':len(result.skipped),'native_root':'0afbf97c4ba9df4591eebe9a41fb916e02d1903e','scope':'signed value/image semantics and 2kHz Classic/Branch N1; no full IaF structural training claim','scientific_verdict':None}
(out/'validation.json').write_text(json.dumps(value,indent=2)+'\n')
sys.exit(0 if result.wasSuccessful() and result.testsRun==6 and not result.skipped else 1)
PY
