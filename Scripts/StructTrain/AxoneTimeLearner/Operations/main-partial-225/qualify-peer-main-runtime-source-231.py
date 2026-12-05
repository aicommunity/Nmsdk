"""Import executors and test real frozen contracts without starting models."""
import ast,hashlib,importlib.util,json,os,re,socket,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');SOURCE=CTL/'peer-main231-runtime-source-01';out=CTL/'peer-main231-runtime-source-qualification-01'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir()
sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(SDK)]
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
state=dict(kind='axone_peer_main_runtime_source_qualification',finished=False,complete=False,models_executed=False)
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);assert before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'and all(v['status']==''for v in before.values())
    manifest=read(SOURCE/'source.json')
    for r in manifest['files']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];ast.parse(raw,filename=r['name'])
    for name in ('Run-AxonePeerMainEvaluationWorker.py','Run-AxonePeerMainEvaluationGroup.py'):
        spec=importlib.util.spec_from_file_location('peer_main_import_'+Path(name).stem.replace('-','_'),SOURCE/name)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    state['command_modules_imported_without_execution']=2;save()
    folder=DATA/'Reviews/peer-main231-runtime-source-tests-01'
    with OwnedWorker(python=sys.executable,entry=SOURCE/'test_peer_main_evaluation.py',arguments=[],output=folder,
        memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=300)as worker:job=worker.wait()
    state['test_owned_job']=job;save()
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
    text=(folder/'stderr.log').read_text();count=re.search(r'Ran (\d+) tests?',text);assert count and 'OK'in text and 'skipped='not in text
    assert source_closure(SDK)==before
    state.update(complete=True,tests_passed=int(count[1]),source_files=len(manifest['files']),producer_source_commit=manifest['producer_source_commit'],
        compiled_source_unchanged=True,scientific_execution_authorized=False,actual_new_main_windows_executed=0)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
