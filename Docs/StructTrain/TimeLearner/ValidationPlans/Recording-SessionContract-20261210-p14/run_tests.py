import sys,json,unittest
from pathlib import Path
source=Path(sys.argv[1]);output=Path(sys.argv[2]);sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.recording_validation import MODULES
from Scripts.StructTrain.TimeLearner.validation import package_fingerprint
suite=unittest.defaultTestLoader.loadTestsFromNames(['Scripts.StructTrain.TimeLearner.tests.'+n for n in MODULES])
def ids(value):
 for item in value:
  if isinstance(item,unittest.TestSuite):yield from ids(item)
  else:yield item.id()
names=list(ids(suite));assert len(names)==len(set(names))
result=unittest.TextTestRunner(stream=sys.stdout,verbosity=2).run(suite)
report=dict(kind='recording_python_regression_run',schema_version=1,testsRun=result.testsRun,test_ids=names,
 failures=[dict(id=t.id(),traceback=s) for t,s in result.failures],errors=[dict(id=t.id(),traceback=s) for t,s in result.errors],
 skipped=[dict(id=str(t),reason=s) for t,s in result.skipped],package_fingerprint=package_fingerprint(),
 scientific_verdict=None,native_execution=False)
with output.open('x',encoding='utf-8') as stream:json.dump(report,stream,indent=2)
raise SystemExit(0 if result.wasSuccessful() and not result.skipped and result.testsRun==141 else 1)
