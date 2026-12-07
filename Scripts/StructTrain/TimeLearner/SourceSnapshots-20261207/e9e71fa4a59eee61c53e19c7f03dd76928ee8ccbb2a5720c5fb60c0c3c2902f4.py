from pathlib import Path
import sys,os,unittest,json
sys.dont_write_bytecode=True
source,native,output=map(Path,sys.argv[1:]);sys.path.insert(0,str(source));os.environ['TIMELEARNER_INHIBITION_OWNERSHIP_NATIVE']=str(native)
suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_native_inhibition_ownership')
r=unittest.TextTestRunner(verbosity=2).run(suite)
output.write_text(json.dumps(dict(testsRun=r.testsRun,failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped)),indent=2)+'\n','utf8')
raise SystemExit(0 if r.wasSuccessful()and r.testsRun==4 and not r.skipped else 1)
