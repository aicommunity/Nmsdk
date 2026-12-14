"""Qualify the successor; never fence the real authority or dispatch a model."""
import ast,hashlib,importlib.util,json,os,shutil,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
LEGACY=C/'queue-pipeline250-source-qualification-03/source';OWN=C/'technical-queue272-source-01'
OUT=C/'technical-queue272-source-qualification-01';REVIEW=DATA/'Reviews/technical-queue272-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

def read(path):
    path=Path(path);assert path.stat().st_size<=1024**2,'metadata_size_budget'
    return json.loads(path.read_bytes())
def record(path):
    path=Path(path)
    with path.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)
def inventory(root):return {p.relative_to(root).as_posix():record(p)for p in root.rglob('*')if p.is_file()}
def save(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def git(repository,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repository),*args],creationflags=0x08000000)

def worker():
    assert not OUT.exists();OUT.mkdir()
    state=dict(kind='axone_technical_queue_successor_source_qualification',finished=False,complete=False,models_executed=False,
        real_authority_fenced=False,queue_modified=False,dispatch_tickets_created=False,source_tests_passed=0)
    def update():save(OUT/'result.json',state)
    update()
    try:
        manifest=read(OWN/'source.json')
        for package,repository in ((manifest['pack'],CACHE),(manifest['bin_pack'],CACHE/'Bin')):
            pack=C/package['name'];assert record(pack)=={k:package[k]for k in('bytes','sha256')}
            with pack.open('rb')as stream:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repository),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0,done.stderr.decode(errors='replace')
        assert Path(__file__).read_bytes().replace(b'\r\n',b'\n')==git(CACHE,'show',manifest['producer_source_commit']+':'+manifest['entry_workspace_path'])
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before=source_closure(SDK);old=inventory(LEGACY)
        assert old==read(LEGACY.parent/'source-files.json')and before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'
        source=OUT/'source';shutil.copytree(LEGACY,source);own_records=[]
        for row in manifest['files']:
            raw=git(CACHE,'show',manifest['producer_source_commit']+':'+row['workspace_path'])
            path=source/Path(row['workspace_path']).name;path.write_bytes(raw)
            if path.suffix=='.py':ast.parse(raw,filename=row['workspace_path'])
            else:
                assert path.suffix=='.ps1'
                command="$e=$null;$t=$null;$null=[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e);if($e.Count){$e|Out-String;exit 1}"
                parsed=subprocess.run(['powershell.exe','-NoProfile','-Command',command],capture_output=True,creationflags=0x08000000,timeout=30)
                assert parsed.returncode==0,parsed.stdout.decode(errors='replace')
            assert record(path)=={k:row[k]for k in('bytes','sha256')};own_records.append(dict(name=path.name,**record(path)))
        source_manifest=dict(producer_source_commit=manifest['producer_source_commit'],original_queue_source_commit=manifest['original_queue_source_commit'],files=own_records)
        save(source/'source.json',source_manifest);projection=inventory(source);save(OUT/'source-files.json',projection)
        recipe=read(OWN/'protocol.json')
        assert record(OWN/'protocol.json')==manifest['protocol_record']
        assert (OWN/'protocol.json').read_bytes().replace(b'\r\n',b'\n')==git(CACHE/'Bin','show',manifest['bin_commit']+':'+manifest['protocol_workspace_path'])
        assert recipe['source_tests_required']==50 and recipe['actual_Windows_fence_fixtures_required']==2 and recipe['runtime_execution_allowed']is False
        with OwnedWorker(python=sys.executable,entry=source/'run-successor272-tests.py',arguments=[],
            output=DATA/'Reviews/technical-queue272-source-tests-01',memory_bytes=512*1024**2,maximum_processes=24,maximum_wall_seconds=600)as owned:job=owned.wait()
        state['test_owned_job']=job;update();tests=read(DATA/'Reviews/technical-queue272-source-tests-01/tests.json');state['tests']=tests;update()
        assert natural(job)and tests['complete']and tests['tests_run']==50 and tests['actual_Windows_fence_fixtures']==2
        sys.path[:0]=[str(source)]
        import peer_main_pipeline_queue as queue
        closure=read(DATA/'Reviews/technical-group271-02/technical-closure.json');closure_job=read(DATA/'Reviews/technical-group271-02/result.json')
        plan=read(Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1\plan.json'))
        queue.technical_closed(plan,6,'AQUA3060',closure,closure_job)
        assert inventory(LEGACY)==old and source_closure(SDK)==before and inventory(source)==projection
        state.update(complete=True,producer_source_commit=manifest['producer_source_commit'],source_tests_passed=50,
            actual_Windows_fence_fixtures=2,actual_g06_technical_receipt_verified=True,compiled_source_unchanged=True,
            legacy_authority_sources_unchanged=True,source_projection_unchanged=True,
            source_inventory=dict(path=str(OUT/'source-files.json'),**record(OUT/'source-files.json')),
            phase='qualified_real_authority_handoff_still_required')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1

def main():
    config=read(OWN/'source.json');assert record(Path(__file__))==config['entry_record']
    out=C/'technical-queue272-source-owner-01';assert not out.exists();out.mkdir()
    state=dict(kind='axone_technical_queue272_bounded_source_owner',finished=False,complete=False,models_executed=False)
    save(out/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,
            memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=3600)as owned:job=owned.wait()
        state['owned_job']=job;save(out/'result.json',state);proof=read(OUT/'result.json');state['qualification']=proof
        assert natural(job)and proof['finished']and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'result.json',state);return 0 if state['complete']else 1

if __name__=='__main__':
    assert sys.argv[1:]in ([],['--worker'])
    raise SystemExit(worker()if sys.argv[1:]else main())
