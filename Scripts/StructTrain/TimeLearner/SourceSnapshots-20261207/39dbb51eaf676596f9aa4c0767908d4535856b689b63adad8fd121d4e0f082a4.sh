set -euo pipefail
base=/home/user/timelearner-refactor
src="$base/source-order-fixed-a1"
build="$base/build-order-fixed-normal-a1"
data=/home/user/timelearner-refactor
out="$data/readbacks/s08-threshold-candidate-normal-a2"
runtime="$data/runtime-s08-threshold-candidate-normal-a2"
trap 'status=$?; echo "$status" > "$out/process-exit-status.txt"' EXIT
git -C "$src" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git ff987acea813c1e1055d6ff4767d7ac5c0dde23e > "$out/checkout.log" 2>&1
git -C "$src" -c submodule.recurse=false checkout --detach ff987acea813c1e1055d6ff4767d7ac5c0dde23e >> "$out/checkout.log" 2>&1
git -C "$src" submodule update --init --recursive >> "$out/checkout.log" 2>&1
test "$(git -C "$src/Libraries/Nmsdk-PulseLib" rev-parse HEAD)" = fbc1b4630f486a94ea3c5172bcc7dd2aaa3baeff
git -C "$src" submodule status --recursive > "$out/source-closure.txt"
cp "$build/CMakeCache.txt" "$out/cache-before.txt"
cmake -S "$src" -B "$build" -DNMSDK_DEPLOY_ROOT="$runtime" -DNMSDK_RESOURCE_ROOT="$src/Bin" > "$out/configure.log" 2>&1
cmake --build "$build" --target Test_PulseLib_StorageComponents -j 1 > "$out/build.log" 2>&1
mkdir -p "$out/native"
export QT_QPA_PLATFORM=offscreen ASAN_OPTIONS=detect_leaks=0 PYTHONDONTWRITEBYTECODE=1
cd "$src"
python3 -m Scripts.StructTrain.TimeLearner.runtime --root "$src" --executable "$runtime/Test_PulseLib_StorageComponents" --app-ini "$runtime/NeuroModelerConsole.ini" --cache "$build/CMakeCache.txt" --output "$out/runtime-before.json"
cd "$runtime"
export TIMELEARNER_EXECUTION_OUTPUT="$out/native"
status=0
for phase in 2k expanded; do
 if test "$phase" = 2k; then filter='NativeThresholdCandidate.*_2000'; else filter='NativeThresholdCandidate.*_20000:NativeRecognitionOwner.ClassicFreshDestination:NativeRecognitionOwner.BranchFreshDestination:NativeRecognitionState.ClassicN0Identity:NativeRecognitionState.BranchN1HistoricalScale'; fi
 set +e
 ./Test_PulseLib_StorageComponents --gtest_filter="$filter" --gtest_output="xml:$out/native-$phase.xml" >> "$out/native.log" 2>&1
 status=$?
 set -e
 echo "$status" > "$out/native-$phase-exit-status.txt"
 if test "$status" != 0; then break; fi
done
echo "$status" > "$out/native-exit-status.txt"
cd "$src"
RUNTIME_MANIFEST="$out/runtime-before.json" python3 - <<'PY' > "$out/runtime-after.json"
import os,json
from pathlib import Path
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
r=json.loads(Path(os.environ["RUNTIME_MANIFEST"]).read_text())
print(json.dumps({"verified":True,"executable":str(verify_runtime(r)),"scientific_verdict":None},indent=2))
PY
test "$status" = 0
OUT="$out" python3 - <<'PY'
import json,os,xml.etree.ElementTree as E
from pathlib import Path
out=Path(os.environ["OUT"]);r=E.Element("testsuites")
for phase,n in (("2k",4),("expanded",8)):
 part=E.parse(out/("native-"+phase+".xml")).getroot()
 assert len(list(part.iter("testcase")))==n
 for child in part:r.append(child)
cases=list(r.iter("testcase"))
expected={("NativeThresholdCandidate",top+norm+"_"+freq) for top in ("Classic","Branch") for norm in ("N0","N1") for freq in ("2000","20000")}
expected|={("NativeRecognitionOwner","ClassicFreshDestination"),("NativeRecognitionOwner","BranchFreshDestination"),("NativeRecognitionState","ClassicN0Identity"),("NativeRecognitionState","BranchN1HistoricalScale")}
assert {(c.attrib["classname"],c.attrib["name"]) for c in cases}==expected
r.attrib.update(tests="12",failures="0",errors="0",disabled="0")
E.ElementTree(r).write(out/"native.xml",encoding="utf-8",xml_declaration=True)
assert len(cases)==12,(len(cases),r.attrib)
assert not list(r.iter("failure")) and not list(r.iter("skipped")) and not list(r.iter("error"))
(out/"native-validation.json").write_text(json.dumps({"tests":len(cases),"errors":0,"failures":0,"skips":0,"scientific_verdict":None},indent=2)+"\n")
PY
