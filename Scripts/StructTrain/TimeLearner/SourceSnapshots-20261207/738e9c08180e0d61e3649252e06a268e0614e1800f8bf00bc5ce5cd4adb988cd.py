from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,sys,unittest
A=Path('/home/user/Nmsdk-experiments/operators/cadence32-archive-7817e37324aa-20261202');sys.path.insert(0,str(A));sys.dont_write_bytecode=True
names=['Scripts.StructTrain.TimeLearner.tests.'+n for n in ('test_linux_parallel_frozen_orders','test_external_disk_reservations','test_parallel_output_budget','test_frozen_physical_order_design')]
suite=unittest.defaultTestLoader.loadTestsFromNames(names)
print(json.dumps(dict(expected_tests=suite.countTestCases(),modules=names,loader_errors=unittest.defaultTestLoader.errors)))
'''
v=remote('Worker4-balanced-gate-count-20261202','4',s)
assert not v['loader_errors'] and v['expected_tests']>=30
(T/'tl-Worker4-balanced-gate-count-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8');print(json.dumps(v))
