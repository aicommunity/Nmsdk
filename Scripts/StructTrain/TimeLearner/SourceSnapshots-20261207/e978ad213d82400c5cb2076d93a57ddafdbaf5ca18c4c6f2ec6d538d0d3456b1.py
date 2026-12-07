from pathlib import Path
import importlib.util,json,sys,unittest
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());sys.path.insert(0,q['actor'])
spec=importlib.util.spec_from_file_location('primary_record_regressions',c/'test_primary_artifact_records.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
suite=unittest.defaultTestLoader.loadTestsFromModule(module);assert suite.countTestCases()==8
result=unittest.TextTestRunner(verbosity=2).run(suite);actual=dict(testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures));p=Path(q['output'])/'strict-test-result.json'
with p.open('x')as f:json.dump(actual,f);f.write(chr(10))
assert actual==dict(testsRun=8,skipped=0,errors=0,failures=0),actual
