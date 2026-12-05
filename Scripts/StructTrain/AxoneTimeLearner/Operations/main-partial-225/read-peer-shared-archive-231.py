"""Verify three existing real seals on each actual peer; no model is started."""
import ast,contextlib,hashlib,importlib.util,json,os,socket,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');SOURCE=CTL/'peer-main231-runtime-source-01';out=CTL/'peer-main231-shared-archive-read-01'
node=socket.gethostname().upper();assert os.name=='nt'and node in('MINIPC','RYZEN7-5825U')and not out.exists();out.mkdir()
assert sys.version_info[:3]==(3,13,17)and Path(sys.base_prefix).resolve()==Path(r'C:\Projects\nmsdk-axone-tools\python313-3.13.17').resolve()
sys.dont_write_bytecode=True;SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');sys.path[:0]=[str(SOURCE),str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
os.environ['PATH']=r'C:\Program Files\Git\cmd;'+os.environ.get('PATH','')
os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',
    GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_NO_LAZY_FETCH='1')
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import qualified_axone_runtime as q
state=dict(kind='axone_peer_shared_archive_reader_owner',finished=False,complete=False,models_executed=False,execution_node=node)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    before=source_closure(SDK);assert before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'and all(v['status']==''for v in before.values())
    manifest=q.read(SOURCE/'source.json')
    for r in manifest['files']:
        raw=(SOURCE/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256']
    child=CTL/'read-peer-shared-archive-child231.py'
    assert child.is_file();ast.parse(child.read_bytes(),filename=child.name)
    with OwnedWorker(python=sys.executable,entry=child,arguments=[],output=out/'worker',memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=1800)as worker:job=worker.wait()
    state['reader_owned_job']=job;save()
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
    actual=q.read(out/'reading.json');assert actual['complete']and not actual['models_executed']and len(actual['pointers'])==3 and actual['archive_drive']['released']is True
    assert source_closure(SDK)==before
    state.update(complete=True,producer_source_commit=manifest['producer_source_commit'],compiled_source_unchanged=True,verified_real_pointers=3,
        scientific_execution_authorized=False)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
