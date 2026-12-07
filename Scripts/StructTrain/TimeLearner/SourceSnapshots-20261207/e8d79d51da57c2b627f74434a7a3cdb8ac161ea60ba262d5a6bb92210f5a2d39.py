from pathlib import Path
import hashlib,importlib,importlib.util,json,sys,tempfile,unittest
sys.dont_write_bytecode=True
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());out=Path(q['output'])/'gates';out.mkdir()
sys.path.insert(0,q['actor']);importlib.import_module('Scripts.StructTrain.TimeLearner')
tempfile.tempdir=str(out/'temporary');Path(tempfile.tempdir).mkdir()
def bind(name,path):
 raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==q['files'][path.name]['sha256']
 spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module
prefix='Scripts.StructTrain.TimeLearner.'
for name in ['git_source_projection','git_source_restore','candidate_window_contract']:bind(prefix+name,c/(name+'.py'))
suite=unittest.TestSuite()
for name in ['test_git_source_projection','test_git_source_restore','test_candidate_window_declared_envelope']:
 module=bind(prefix+'tests.'+name+'_bound',c/(name+'.py'));suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
assert suite.countTestCases()==13,suite.countTestCases()
with(out/'unittest.log').open('w',encoding='utf8')as stream:r=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
result=dict(testsRun=r.testsRun,failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),successful=r.wasSuccessful(),files=q['files'],new_Train=False,native_runtime_admitted=False)
(out/'tests.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
assert r.testsRun==13 and not r.failures and not r.errors and not r.skipped
(out/'terminal.json').write_text(json.dumps(dict(execution='completed',validity='production_transport_and_window_arithmetic_tests',**result),indent=2)+'\n')
