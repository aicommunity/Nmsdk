"""Bound all reservation source validation including service inventories."""
import hashlib,json,socket,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
OWN=C/'node-reservation278-source-01';OUT=C/'node-reservation278-source-owner-01'
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(v):(OUT/'result.json').write_text(json.dumps(v,indent=2)+'\n')
def main():
    assert not OUT.exists();OUT.mkdir();state=dict(kind='axone_node278_bounded_source_owner',finished=False,complete=False,models_executed=False);save(state)
    try:
        manifest=read(OWN/'source.json')
        for name in('run-node278-source-owner.py','qualify-node278-source.py'):
            row=next(r for r in manifest['files']if Path(r['workspace_path']).name==name)
            path=Path(__file__)if name.startswith('run-')else OWN/name
            assert record(path)=={k:row[k]for k in('bytes','sha256')}
        with OwnedWorker(python=sys.executable,entry=OWN/'qualify-node278-source.py',arguments=[],output=DATA/'Reviews/node-reservation278-source-owner-01',
            memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=3600)as worker:job=worker.wait()
        state['owned_job']=job;save(state);actual=read(C/'node-reservation278-source-qualification-01/result.json');state['qualification']=actual
        assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
        assert actual['finished']and actual['complete']and actual['checks']['tests_run']==28;state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
