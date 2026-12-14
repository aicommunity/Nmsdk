"""Bound the complete source qualification, including Git and source inventories."""
import hashlib,json,socket,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
OWN=C/'private-peer-native266-source-01';OUT=C/'private-peer-native266-source-envelope-01'
REVIEW=DATA/'Reviews/private-peer-native266-source-envelope-01'
def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=sha)
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def main():
    assert not OUT.exists();OUT.mkdir()
    state=dict(kind='axone_private_peer266_bounded_source_owner',complete=False,finished=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        manifest=read(OWN/'source.json')
        for name in('run-private-peer266-source-owner.py','qualify-private-peer266-source.py'):
            row=next(r for r in manifest['files']if Path(r['workspace_path']).name==name)
            path=Path(__file__)if name.startswith('run-')else OWN/name
            assert record(path)=={k:row[k]for k in('bytes','sha256')}
        with OwnedWorker(python=sys.executable,entry=OWN/'qualify-private-peer266-source.py',arguments=[],output=REVIEW,
            memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=3600)as worker:job=worker.wait()
        state['owned_job']=job;save(OUT/'result.json',state)
        actual=read(C/'private-peer-native266-source-qualification-01/result.json');state['qualification']=actual
        assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
        assert actual['finished']and actual['complete']and actual['checks']['tests_run']==20
        state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state)
    return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
