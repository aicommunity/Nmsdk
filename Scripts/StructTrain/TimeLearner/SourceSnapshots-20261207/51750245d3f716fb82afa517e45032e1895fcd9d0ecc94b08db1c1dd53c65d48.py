from pathlib import Path
import sys,os,json,unittest
A=Path(sys.argv[1]);O=Path(sys.argv[2]);expected=int(sys.argv[3]);sys.path.insert(0,str(A));sys.dont_write_bytecode=True
os.environ['TIMELEARNER_ITI_SOURCE']=str(O/'fixture')
names=['Scripts.StructTrain.TimeLearner.tests.'+n for n in ('test_linux_parallel_frozen_orders','test_external_disk_reservations','test_parallel_output_budget','test_frozen_physical_order_design')]
suite=unittest.defaultTestLoader.loadTestsFromNames(names);assert not unittest.defaultTestLoader.errors and suite.countTestCases()==expected
r=unittest.TextTestRunner(verbosity=2).run(suite);value=dict(testsRun=r.testsRun,expected_tests=expected,skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),new_Native_calls=0)
with(O/'tests.json').open('x')as f:json.dump(value,f,indent=2)
assert r.testsRun==expected and not(r.skipped or r.failures or r.errors),value
