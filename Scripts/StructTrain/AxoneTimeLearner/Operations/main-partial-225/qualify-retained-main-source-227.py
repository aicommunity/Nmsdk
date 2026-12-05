"""Generate and negatively test ten real retained-window declarations on .15."""
import ast,copy,hashlib,importlib.util,json,os,socket,sys,traceback,unittest
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');SOURCE=CTL/'retained-main227-source-01'
out=CTL/'retained-main227-source-qualification-01'
assert socket.gethostname().upper()=='AQUA3060' and not out.exists();out.mkdir()
sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
def read(p):return json.loads(Path(p).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
state=dict(kind='axone_retained_main_continuation_source_qualification',finished=False,complete=False,models_executed=False,
    cpp_compiled=False,scientific_execution_authorized=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);assert before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42' and all(v['status']==''for v in before.values())
    manifest=read(SOURCE/'source.json')
    for r in manifest['files']:
        raw=(SOURCE/r['workspace_path']).read_bytes();assert len(raw)==r['bytes'] and sha(raw)==r['sha256']
        if r['workspace_path'].endswith('.py'):ast.parse(raw,filename=r['workspace_path'])
    s=importlib.util.spec_from_file_location('retained_generator',SOURCE/'Scripts/StructTrain/AxoneTimeLearner/generate_retained_main_continuation.py')
    generator=importlib.util.module_from_spec(s);s.loader.exec_module(generator)
    models=read(CTL/'retained-postcal-models-225-01/result.json')
    partial=[read(DATA/'Experiments'/f'retained-main-p6-225-{i:03d}-01'/'result.json')for i in range(10)]
    owner=read(CTL/'remaining-main-partial-225-owner-01/result.json');assert owner['finished']and owner['complete']and owner['actual_windows']==2283
    generated=generator.generate(SDK,DATA,models,partial)
    class ActualRetainedDeclarations(unittest.TestCase):
        def test_actual_evidence_generates_ten_and_index(self):self.assertEqual(len(generated),11)
        def test_all_547_missing_windows_only(self):
            configs=[json.loads(v)for n,v in generated.items()if not n.endswith('index.json')]
            self.assertEqual(sum(len(c['windows'])for c in configs),547)
            self.assertTrue(all(not w['id'].startswith('cal')for c in configs for w in c['windows']))
        def test_replay_is_identical_declaration(self):self.assertEqual(generator.generate(SDK,DATA,models,partial),generated)
        def reject(self,mutate):
            changed=copy.deepcopy(partial);mutate(changed)
            with self.assertRaises(ValueError):generator.generate(SDK,DATA,models,changed)
        def test_no_promoted_old_native(self):self.reject(lambda v:v[0].update(native_execution_verified=True))
        def test_no_complete_old_test_claim(self):self.reject(lambda v:v[0].update(complete_test_attested=True))
        def test_no_changed_missing_tail(self):self.reject(lambda v:v[0]['missing_windows'].pop())
        def test_no_changed_case_order(self):self.reject(lambda v:v.reverse())
        def test_no_other_original_runtime(self):self.reject(lambda v:v[0].update(original_runtime_root='0'*40))
        def test_no_changed_postcal_archive(self):
            changed=copy.deepcopy(models);changed['cases'][0]['archive_raw_sha256']='0'*64
            with self.assertRaises(ValueError):generator.generate(SDK,DATA,changed,partial)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ActualRetainedDeclarations)
    with(out/'tests.log').open('x')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    assert result.wasSuccessful() and result.testsRun==9 and not result.skipped
    files=[]
    for relative,raw in generated.items():
        assert len(raw)<=1024**2
        p=out/'generated'/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        files.append(dict(workspace_path=relative,bytes=len(raw),sha256=sha(raw)))
    assert source_closure(SDK)==before
    state.update(complete=True,tests_passed=9,conditions=10,new_presentations=547,generated_files=files,
        producer_source_commit=manifest['producer_source_commit'],source_files=len(manifest['files']),original_source_unchanged=True)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
