set -euo pipefail
base=/home/user/timelearner-refactor
reader="$base/source-calibrated-frozen-audit-normal-a2"
out="$base/readbacks/s08-calibrated-frozen-audit-normal-a2"
native="$base/readbacks/s08-calibrated-state-normal-a2"
trap 'exit 143' TERM
trap 'exit 130' INT
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while kill -0 1143641 2>/dev/null; do sleep 15; done
test "$(cat "$native/process-exit-status.txt")" = 0
test -f "$native/validation.json"
cd "$reader"
export PYTHONDONTWRITEBYTECODE=1
export TIMELEARNER_CALIBRATED_STATE_DIR="$native/native"
export AUDIT_OUTPUT="$out"
python3 - <<'PY' > "$out/tests.log" 2>&1
import json,os,sys,unittest
from pathlib import Path
names=['test_calibrated_evidence']
suite=unittest.defaultTestLoader.loadTestsFromNames(['Scripts.StructTrain.TimeLearner.tests.'+name for name in names])
assert suite.countTestCases()==9,suite.countTestCases()
result=unittest.TextTestRunner(verbosity=2).run(suite)
record={'reader_revision':'b22c15fec9038185b38c47e7889736e39ac30734','tests':result.testsRun,'errors':len(result.errors),'failures':len(result.failures),'skips':len(result.skipped),'scientific_verdict':None}
Path(os.environ['AUDIT_OUTPUT'],'validation.json').write_text(json.dumps(record,indent=2)+'\n')
sys.exit(0 if result.wasSuccessful() and result.testsRun==9 and not result.skipped else 1)
PY
