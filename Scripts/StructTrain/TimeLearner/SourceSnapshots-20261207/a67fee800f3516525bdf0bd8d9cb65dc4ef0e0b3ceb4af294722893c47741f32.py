"""Thin caller of the frozen production coordinator; no copied native pipeline."""
from pathlib import Path
import json,os,sys
sys.dont_write_bytecode=True
request=Path(sys.argv[1]).resolve(strict=True)
q=json.loads(request.read_bytes())
sys.path.insert(0,q['python_source'])
from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
for key in set(ARTIFACT_ENVIRONMENT)|{'TIMELEARNER_TEST_MODEL_TIME_US','TIMELEARNER_CANONICAL_PACKAGE','TIMELEARNER_COMPAT_BASELINE','TIMELEARNER_COMPAT_CHILD','TIMELEARNER_ARCHIVE_CHILD_INPUT','TIMELEARNER_ARCHIVE_CHILD_OUTPUT'}:
    os.environ.pop(key,None)
from Scripts.StructTrain.TimeLearner.stock_gen_psi_coordinator import run
run(request)
