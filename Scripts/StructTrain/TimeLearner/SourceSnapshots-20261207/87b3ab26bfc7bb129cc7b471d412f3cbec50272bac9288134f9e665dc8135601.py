from pathlib import Path
import json,os,sys
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.validation import run_suite,fixture_fingerprint
from Scripts.StructTrain.TimeLearner.native_evidence import require
output=Path(d['output']);temporary=output/'tmp';temporary.mkdir();os.environ['TMPDIR']=str(temporary)
bindings=dict(TIMELEARNER_MATCHED_COUNT_NATIVE=str(Path(d['source_job'])/'train/native'),TIMELEARNER_MATCHED_COUNT_ORIGINAL=str(c/'original-fixture'))
suite=json.loads((c/'suite.json').read_bytes())
before={k:fixture_fingerprint(Path(v),suite['fixtures'][k]['pattern']) for k,v in bindings.items()}
result=run_suite(suite,bindings,output/'validation')
require({k:fixture_fingerprint(Path(v),suite['fixtures'][k]['pattern']) for k,v in bindings.items()}==before,'closed_count_primary_changed_after_audit')
raise SystemExit(0 if result['assertion_status']=='passed' else 1)
