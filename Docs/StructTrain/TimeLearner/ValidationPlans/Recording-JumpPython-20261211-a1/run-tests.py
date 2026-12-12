import json,sys,io,unittest
from pathlib import Path
source,output=sys.argv[1:];sys.path.insert(0,source)
from Scripts.StructTrain.TimeLearner.recording_validation import MODULES
suite=unittest.defaultTestLoader.loadTestsFromNames(['Scripts.StructTrain.TimeLearner.tests.'+n for n in MODULES])
def ids(s):
 for t in s:
  if isinstance(t,unittest.TestSuite):yield from ids(t)
  else:yield t.id()
names=list(ids(suite));log=io.StringIO();r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
p=Path(output);p.with_suffix('.log').write_text(log.getvalue(),encoding='utf-8')
q=dict(kind='recording_python_regression_run',schema_version=1,testsRun=r.testsRun,test_ids=names,failures=[(t.id(),v) for t,v in r.failures],errors=[(t.id(),v) for t,v in r.errors],skipped=[(t.id(),v) for t,v in r.skipped],source_commit='7e6929ade6ef8c65255c3040b4257432da90af6d',full_R1_R4_acceptance=False,scientific_verdict=None)
p.write_text(json.dumps(q,indent=2)+'\n',encoding='utf-8');assert r.testsRun==158 and not r.failures and not r.errors and not r.skipped
