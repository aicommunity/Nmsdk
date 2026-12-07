from pathlib import Path
import json,os,sys,unittest
sys.dont_write_bytecode=True
source=Path(sys.argv[1]);artifacts=Path(sys.argv[2]);output=Path(sys.argv[3]);sys.path.insert(0,str(source));os.environ['TIMELEARNER_PHYSICAL_SNAPSHOT_DIR']=str(artifacts)
suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_physical_snapshot_native')
result=unittest.TextTestRunner(verbosity=2).run(suite)
value=dict(testsRun=result.testsRun,errors=len(result.errors),failures=len(result.failures),skipped=len(result.skipped),uses_real_native_corpus=True)
with output.open('x',encoding='utf8')as f:json.dump(value,f,indent=2)
sys.exit(0 if result.testsRun==4 and not(result.errors or result.failures or result.skipped)else 1)
