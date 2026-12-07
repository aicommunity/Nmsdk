set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-calibration-grid-audit-normal-a2"
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
while kill -0 1217683 2>/dev/null; do sleep 15; done
test "$(cat "$base/readbacks/s08-calibration-grid-normal-a2/process-exit-status.txt")" = 0
cd "$base/source-calibration-grid-audit-normal-a2"
export PYTHONDONTWRITEBYTECODE=1 TIMELEARNER_CALIBRATION_TRANSACTION_DIR="$base/readbacks/s08-calibration-grid-normal-a2/native"
export TIMELEARNER_CALIBRATED_STATE_DIR="$TIMELEARNER_CALIBRATION_TRANSACTION_DIR"
OUT="$out" python3 - <<'PY' > "$out/tests.log" 2>&1
import os,json,sys,unittest
from pathlib import Path
suite=unittest.defaultTestLoader.loadTestsFromNames([
 'Scripts.StructTrain.TimeLearner.tests.test_calibration_transaction_evidence',
 'Scripts.StructTrain.TimeLearner.tests.test_calibrated_evidence'])
assert suite.countTestCases()==17,suite.countTestCases()
result=unittest.TextTestRunner(verbosity=2).run(suite)
value={'reader_revision':'b1b8f0611c818afc0128ff7b04193b5ecac25191','tests':result.testsRun,'errors':len(result.errors),'failures':len(result.failures),'skips':len(result.skipped),'scope':'eight native-grid evidence tests plus nine calibrated persistence/frozen regressions','scientific_verdict':None}
Path(os.environ['OUT'],'validation.json').write_text(json.dumps(value,indent=2)+'\n')
sys.exit(0 if result.wasSuccessful() and result.testsRun==17 and not result.skipped else 1)
PY
