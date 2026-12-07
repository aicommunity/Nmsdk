set -euo pipefail
data=/home/user/timelearner-refactor
src="$data/source-threshold-audit-a2"
out="$data/readbacks/s08-threshold-candidate-audit-normal-a2"
native="$data/readbacks/s08-threshold-candidate-normal-a2"
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'status=$?; echo "$status" > "$out/process-exit-status.txt"' EXIT
while kill -0 959629 2>/dev/null; do sleep 3; done
test -f "$native/process-exit-status.txt"
test "$(cat "$native/process-exit-status.txt")" = 0
test "$(cat "$native/native-exit-status.txt")" = 0
cd "$src"
export PYTHONDONTWRITEBYTECODE=1
export TIMELEARNER_THRESHOLD_CANDIDATE_DIR="$native/native"
export TIMELEARNER_RECOGNITION_EVIDENCE_DIR=/home/user/timelearner-refactor/readbacks/s08-recognition-normal-a4/native
export TIMELEARNER_FROZEN_TRIAL_DIR=/home/user/timelearner-refactor/readbacks/s08-frozen-trials-normal-a5/native
export TIMELEARNER_DOMAIN_EVIDENCE_DIR=/home/user/timelearner-refactor/readbacks/s07-domain-physics-normal-a1/native
OUT="$out" NATIVE="$native" python3 -u - <<'PY' > "$out/python.log" 2>&1
import json,os,unittest,subprocess
from pathlib import Path
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
n=Path(os.environ["NATIVE"]);out=Path(os.environ["OUT"])
native=json.loads((n/"native-validation.json").read_text());assert native["tests"]==12 and native["errors"]==native["failures"]==native["skips"]==0
runtime=json.loads((n/"runtime-before.json").read_text());verify_runtime(runtime)
mods=["test_threshold_candidate_evidence","test_recognition_evidence","test_recognition_trial_evidence","test_recognition_metrics","test_analysis_cli"]
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(["Scripts.StructTrain.TimeLearner.tests."+m for m in mods]))
record={"kind":"timelearner_threshold_candidate_audit","schema_version":1,"root":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),"native_tests":12,"tests":r.testsRun,"skips":len(r.skipped),"errors":len(r.errors),"failures":len(r.failures),"candidate_packages":len(list(Path(os.environ["TIMELEARNER_THRESHOLD_CANDIDATE_DIR"]).glob("*_recognition_candidate.json"))),"scientific_verdict":None}
(out/"validation.json").write_text(json.dumps(record,indent=2)+"\n")
assert r.wasSuccessful() and not r.skipped,record
PY
