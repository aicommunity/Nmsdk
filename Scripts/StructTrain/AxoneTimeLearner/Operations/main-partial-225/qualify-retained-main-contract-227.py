"""Check CPP51 metadata declaration against unchanged b80 source plus exact deltas."""
import ast,copy,hashlib,importlib.util,json,os,socket,sys,traceback,unittest
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
SOURCE=CTL/'retained-main227-contract-source-01';out=CTL/'retained-main227-contract-qualification-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
def read(p):return json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
state=dict(kind='axone_retained_main_cpp51_contract_qualification',finished=False,complete=False,models_executed=False,cpp51_executed=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);assert before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'and all(v['status']==''for v in before.values())
    manifest=read(SOURCE/'source.json');files={r['workspace_path']:r for r in manifest['files']};assert len(files)==len(manifest['files'])
    for r in files.values():
        raw=(SOURCE/r['workspace_path']).read_bytes();assert len(raw)==r['bytes']and sha(raw)==r['sha256']
        if r['workspace_path'].endswith('.py'):ast.parse(raw,filename=r['workspace_path'])
    def blob(n):return (SOURCE/n).read_bytes()if n in files else(SDK/n).read_bytes()
    module=load('retained_contract',SOURCE/'Scripts/StructTrain/AxoneTimeLearner/retained_main_contract.py')
    gate=load('retained_gate',SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py')
    value=module.admission(SDK,blob);assert len(value['expected_test_ids'])==51
    syntax=read(CTL/'retained-main227-syntax-01/result.json');assert syntax['complete']and syntax['compiler_returncode']==0
    for n in module.CPP:assert blob(n)==(CTL/'retained-main227-source-01'/n).read_bytes()
    class ContractChecks(unittest.TestCase):
        def test_exact_fifty_one_cpp_ids(self):self.assertEqual(len(gate.declared_tests(value,'','all')),51)
        def test_replay_is_identical(self):self.assertEqual(module.admission(SDK,blob),value)
        def test_metadata_does_not_authorize_calculate(self):self.assertFalse(value['model_calculate_called_by_tests']);self.assertFalse(value['scientific_continuation_admitted_by_these_checks'])
        def reject(self,mutate):
            v=copy.deepcopy(value);mutate(v)
            with self.assertRaises(ValueError):module.validate(v,SDK,blob)
        def test_no_missing_cpp_guard(self):self.reject(lambda v:v['expected_test_ids'].pop())
        def test_no_declared_model_execution(self):self.reject(lambda v:v.update(model_calculate_called_by_tests=True))
        def test_no_changed_source_hash(self):self.reject(lambda v:v['source_records'][0].update(canonical_lf_sha256='0'*64))
    with(out/'tests.log').open('x')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ContractChecks))
    assert result.wasSuccessful()and result.testsRun==6 and not result.skipped
    raw=module.encoded(value);assert len(raw)<=1024**2
    target=out/'generated'/module.ADMISSION;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    assert source_closure(SDK)==before
    state.update(complete=True,tests_passed=6,cpp_cases_declared=51,source_records=len(value['source_records']),
        cpp_matches_actual_msvc_syntax=True,protocol_record=dict(workspace_path=module.ADMISSION,bytes=len(raw),sha256=sha(raw)),
        producer_source_commit=manifest['producer_source_commit'],source_files=len(files))
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
