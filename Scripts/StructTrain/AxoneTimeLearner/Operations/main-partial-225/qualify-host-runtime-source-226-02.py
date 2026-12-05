"""Server-only checks of the new physical-control producer; execute no model."""
import ast,hashlib,json,re,socket,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SOURCE=CTL/'host-runtime226-source-02';out=CTL/'host-runtime226-source-qualification-02'
assert socket.gethostname().upper()=='AQUA3060' and not out.exists();out.mkdir()
sys.dont_write_bytecode=True;sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
state=dict(kind='axone_host_runtime_control_source_qualification',finished=False,complete=False,models_executed=False,tests=[])
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    manifest=json.loads((SOURCE/'source.json').read_bytes())
    for r in manifest['files']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256'];ast.parse(raw,filename=r['name'])
    state.update(source_hashes_verified=True,syntax_files=len(manifest['files']));save()
    for name in ('test_host_runtime_control.py','test_host_runtime_control_seal.py'):
        folder=DATA/'Reviews'/('host-runtime226-'+Path(name).stem+'-02')
        with OwnedWorker(python=sys.executable,entry=SOURCE/name,arguments=[],output=folder,
            memory_bytes=256*1024**2,maximum_processes=8,maximum_wall_seconds=120)as worker:job=worker.wait()
        assert job['all_processes_closed'] and job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and not job['descendants_terminated']
        text=(folder/'stderr.log').read_text();count=re.search(r'Ran (\d+) tests?',text)
        assert count and 'OK' in text and 'skipped='not in text
        state['tests'].append(dict(name=name,tests_passed=int(count[1]),closed_worker=job));save()
    state.update(complete=True,tests_passed=sum(r['tests_passed']for r in state['tests']),producer_source_commit=manifest['producer_source_commit'],
        physical_control_executed=False,scientific_execution_authorized=False)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
