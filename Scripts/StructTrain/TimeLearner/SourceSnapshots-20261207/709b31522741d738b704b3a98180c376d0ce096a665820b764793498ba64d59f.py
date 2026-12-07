from pathlib import Path
import sys,os,json,unittest
q=json.loads(Path(sys.argv[1]).read_bytes());C=Path(sys.argv[1]).resolve().parent;O=Path(sys.argv[2]);sys.dont_write_bytecode=True;sys.path.insert(0,q['actor']);decl=json.loads((C/'declaration.json').read_bytes());os.environ['TIMELEARNER_MIGRATION_CLI_CONTROLS']=str(C);os.environ['TMPDIR']=str(O/'cli');(O/'cli').mkdir()
for name,env in decl['repository_fixtures'].items():os.environ[env]=str(O/'fixtures'/name)
os.environ['GIT_NO_LAZY_FETCH']='1';os.environ['GIT_OPTIONAL_LOCKS']='0'
os.environ['GIT_TRACE2_EVENT']=str(O/'git-read-trace.jsonl')
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_current_script_migration_cli'));v=dict(testsRun=r.testsRun,expected_tests=1,skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),source_records_expected=q['expected_source_records'],historical_scripts_executed=False,new_Native_calls=0)
with (O/'tests.json').open('x')as f:json.dump(v,f,indent=2)
assert r.testsRun==1 and not(r.skipped or r.failures or r.errors),v
