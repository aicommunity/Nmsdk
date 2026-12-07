set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-calibration-grid-audit-normal-a1"
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while kill -0 1210438 2>/dev/null; do sleep 15; done
test "$(cat "$base/readbacks/s08-calibration-grid-normal-a1/process-exit-status.txt")" = 0
cd "$base/source-calibration-grid-audit-normal-a1"
export PYTHONDONTWRITEBYTECODE=1 TIMELEARNER_CALIBRATION_TRANSACTION_DIR="$base/readbacks/s08-calibration-grid-normal-a1/native"
export TIMELEARNER_CALIBRATED_STATE_DIR="$TIMELEARNER_CALIBRATION_TRANSACTION_DIR"
OUT="$out" python3 - <<'PY' > "$out/tests.log" 2>&1
import os,json,sys,unittest
from pathlib import Path
suite=unittest.defaultTestLoader.loadTestsFromNames([
 'Scripts.StructTrain.TimeLearner.tests.test_calibration_transaction_evidence',
 'Scripts.StructTrain.TimeLearner.tests.test_calibrated_evidence'])
assert suite.countTestCases()==17,suite.countTestCases()
result=unittest.TextTestRunner(verbosity=2).run(suite)
value={'reader_revision':'aaf59e69006a0583dd4ffbedb208c70e7c76c906','tests':result.testsRun,'errors':len(result.errors),'failures':len(result.failures),'skips':len(result.skipped),'scope':'eight native-grid evidence tests plus nine calibrated persistence/frozen regressions','scientific_verdict':None}
Path(os.environ['OUT'],'validation.json').write_text(json.dumps(value,indent=2)+'\n')
sys.exit(0 if result.wasSuccessful() and result.testsRun==17 and not result.skipped else 1)
PY
