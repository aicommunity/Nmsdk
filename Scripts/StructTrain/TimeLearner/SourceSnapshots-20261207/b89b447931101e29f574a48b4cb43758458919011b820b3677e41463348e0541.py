from pathlib import Path
import sys,os,json,io,time
sys.dont_write_bytecode=True
A,M=map(Path,sys.argv[1:]);sys.path.insert(0,str(A));temporary=M/'temporary';temporary.mkdir();os.environ['TEMP']=os.environ['TMP']=str(temporary)
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
import unittest
before=_source_snapshot(A,'73e87d5da9ea390af4a319f52c2346dedad68294');stream=io.StringIO();begun=time.monotonic();names=['Scripts.StructTrain.TimeLearner.tests.test_generated_metadata.GeneratedMetadataTests','Scripts.StructTrain.TimeLearner.tests.test_bundle_metadata_capture.BundleMetadataCaptureTests','Scripts.StructTrain.TimeLearner.tests.test_portable_primary.RetainRegularAliasesTest'];suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n)for n in names);r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);after=_source_snapshot(A,'73e87d5da9ea390af4a319f52c2346dedad68294');assert before==after
value=dict(testsRun=r.testsRun,skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),suites=names,log=stream.getvalue(),source_namespace_unchanged=True,source_commit='73e87d5da9ea390af4a319f52c2346dedad68294',wall_seconds=time.monotonic()-begun,Native_calls=0)
with(M/'test-report.json').open('x',encoding='utf8')as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write(chr(10))
print(json.dumps({k:v for k,v in value.items()if k!='log'}));sys.exit(0 if r.testsRun==20 and not r.skipped and not r.failures and not r.errors else 1)
