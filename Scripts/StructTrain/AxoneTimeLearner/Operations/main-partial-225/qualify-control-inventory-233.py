"""Read both real captures and test runtime copy without executing the binary."""
import ast,hashlib,json,os,re,socket,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
SOURCE=CTL/'qualified-control233-source-02';out=CTL/'control-inventory233-source-qualification-02'
assert socket.gethostname().upper()=='AQUA3060'and not out.exists();out.mkdir();sys.dont_write_bytecode=True;sys.path[:0]=[str(SOURCE),str(SDK)]
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
os.environ['AXONE_CONTROL_COPY_PROOF_ROOT']=str(out)
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
state=dict(kind='axone_control_inventory_projection_qualification',finished=False,complete=False,models_executed=False,tests=[])
def read(p):return json.loads(Path(p).read_bytes())
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);manifest=read(SOURCE/'source.json')
    for r in manifest['files']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];ast.parse(raw,filename=r['name'])
    for name in ('test_control_inventory_projection.py','test_qualified_runtime_control.py','test_qualified_axone_runtime.py'):
        folder=DATA/'Reviews'/('inventory233-'+Path(name).stem+'-02')
        with OwnedWorker(python=sys.executable,entry=SOURCE/name,arguments=[],output=folder,memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600)as worker:job=worker.wait()
        state['last_test_job']=job;save()
        assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
        text=(folder/'stderr.log').read_text();count=re.search(r'Ran (\d+) tests?',text);assert count and 'OK'in text and 'skipped='not in text
        state['tests'].append(dict(name=name,tests_passed=int(count[1]),closed_worker=job));save()
    assert source_closure(SDK)==before
    state.update(complete=True,tests_passed=sum(r['tests_passed']for r in state['tests']),producer_source_commit=manifest['producer_source_commit'],
        source_files=len(manifest['files']),actual_cpp33_and_cpp51_read=True,real_runtime_copy_checked=True,compiled_source_unchanged=True,scientific_execution_authorized=False)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
