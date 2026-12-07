from pathlib import Path
import sys,json,unittest,os
A=Path(sys.argv[1]);O=Path(sys.argv[2]);sys.path.insert(0,str(A));sys.dont_write_bytecode=True
names=['Scripts.StructTrain.TimeLearner.tests.test_linux_parallel_frozen_orders','Scripts.StructTrain.TimeLearner.tests.test_external_disk_reservations','Scripts.StructTrain.TimeLearner.tests.test_parallel_output_budget']
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
v=dict(testsRun=r.testsRun,expected_tests=22,skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),new_Native_calls=0)
with (O/'tests.json').open('x')as f:json.dump(v,f,indent=2)
assert r.testsRun==22 and not(r.skipped or r.failures or r.errors),v
