from pathlib import Path
import sys,json,unittest
q=json.loads(Path(sys.argv[1]).read_bytes());O=Path(sys.argv[2]);sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n)for n in q['test_modules'])
r=unittest.TextTestRunner(verbosity=2).run(suite)
v=dict(testsRun=r.testsRun,expected_tests=q['expected_tests'],skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),new_Native_calls=0)
with(O/'tests.json').open('x')as f:json.dump(v,f,indent=2)
if not(r.testsRun==q['expected_tests']and not(r.skipped or r.failures or r.errors)):raise SystemExit(1)
