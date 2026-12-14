"""Copy compact closed source/compiler receipts; never read scientific traces."""
import ast,hashlib,json,os,socket,subprocess,sys,traceback
from datetime import datetime,timezone
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\732244a2');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'shared-training274-readback-source-01';OUT=C/'shared-training274-readback-01'
REVIEW=DATA/'Reviews/shared-training274-readback-01';sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
def worker():
    state=dict(kind='axone_shared_training274_compact_readback',finished=False,complete=False,models_executed=False,compiler_repeated=False)
    try:
        publication=read(OWN/'publication.json');pack=C/publication['pack']['name'];assert record(pack)=={k:publication['pack'][k]for k in('bytes','sha256')}
        with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',publication['root_commit']+':'+publication['workspace_path']],creationflags=0x08000000)
        assert Path(__file__).read_bytes()==raw and record(__file__)==publication['entry_record'];ast.parse(raw)
        finite=read(C/'shared-training274-finite-01/result.json');accepted=read(DATA/'Reviews/shared-training274-finite-01/verification.json')
        assert finite['complete']and finite['finished']and natural(finite['owned_job'])and finite['qualification']==accepted
        assert accepted['complete']and accepted['finished']and accepted['source_files_verified']==613 and accepted['actual_translation_units_syntax_checked']==2
        assert accepted['new_physical_tests_declared']==21 and accepted['new_physical_tests_executed']==0
        pairs=[]
        for version in('01','02','03','04'):
            q=C/('shared-training274-source-qualification-'+version);syntax=DATA/('Reviews/shared-training274-syntax-'+version)
            owner=read(q/'result.json');assert owner['finished']and owner['owned_job']['all_processes_closed']
            pairs +=[(C/('shared-training274-source-'+version)/'source.json','source-manifest'+version),
                (q/'result.json','source-owner'+version),(q/'qualification.json','qualification'+version),
                (syntax/'syntax.json','syntax'+version),(syntax/'result.json','syntax-job'+version)]
        for version in('03','04'):
            pairs +=[(C/('shared-training274-auxiliary-owner-'+version)/'result.json','auxiliary-owner'+version),
                (C/('shared-training274-auxiliary-observer-'+version)/'result.json','auxiliary-observer'+version)]
        pairs +=[(C/'shared-training274-finite-01/result.json','finite-owner01'),
            (DATA/'Reviews/shared-training274-finite-01/verification.json','finite-acceptance01'),
            (DATA/'Reviews/shared-training274-finite-01/result.json','finite-job01')]
        dest=OUT/'files';assert not dest.exists();dest.mkdir();records=[];total=0
        for p,label in pairs:
            read(p);raw=p.read_bytes();assert len(raw)<=1024**2;total+=len(raw);assert total<=8*1024**2
            name='shared-training274-'+label+'.json';target=dest/name;target.write_bytes(raw);assert record(p)==record(target)
            records.append(dict(name=name,original_path=str(p),**record(target)))
        save(dest/'transport-manifest.json',dict(kind='axone_shared_training274_compact_transport',complete=True,
            observed_utc=datetime.now(timezone.utc).isoformat(),files=records,models_executed=False,compiler_repeated=False))
        state.update(complete=True,files=len(records),total_bytes=total,compiled_units=2,physical_tests_executed=0,
            transport_manifest=record(dest/'transport-manifest.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(Path.cwd()/'verification.json',state);return 0 if state['complete']else 1
def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]and not OUT.exists();OUT.mkdir();state=dict(kind='axone_shared_training274_readback_owner',finished=False,complete=False,models_executed=False)
    save(OUT/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,memory_bytes=2*1024**3,maximum_processes=12,maximum_wall_seconds=1200)as worker_job:job=worker_job.wait()
        state['owned_job']=job;save(OUT/'result.json',state);assert natural(job)
        proof=read(REVIEW/'verification.json');assert proof['finished']and proof['complete'];state.update(complete=True,verification=proof)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'result.json',state);return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
