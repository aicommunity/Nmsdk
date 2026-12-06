"""Qualify only the corrected reader call before reading any scientific data."""
import ast,hashlib,json,os,shutil,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');BASE=CTL/'qualified-science234-source-01';OWN=CTL/'reader-cli249-source-01';OUT=CTL/'reader-cli249-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert not OUT.exists();OUT.mkdir();os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def files(root):return {p.relative_to(root).as_posix():record(p)for p in root.rglob('*')if p.is_file()}
state=dict(kind='axone_peer_reader_CLI_recovery_source_qualification',finished=False,complete=False,models_executed=False,numeric_reader_executed=False)
def save():(OUT/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    manifest=read(OWN/'source.json');before=source_closure(SDK);old=files(BASE);source=OUT/'source';shutil.copytree(BASE,source)
    for r in manifest['packs']:
        path=CTL/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')}
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE/r['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for r in manifest['files']:
        path=OWN/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')}
        raw=path.read_bytes()
        if path.suffix=='.py':ast.parse(raw,filename=path.name)
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',str(CACHE),'show',manifest['root_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        assert raw.replace(b'\r\n',b'\n')==published;(source/r['name']).write_bytes(published)
    projected=files(source);(OUT/'source-files.json').write_text(json.dumps(projected,indent=2)+'\n')
    with OwnedWorker(python=sys.executable,entry=source/'test-reader-cli249.py',arguments=[],output=DATA/'Reviews/reader-cli249-source-tests-01',
        memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=300)as worker:job=worker.wait()
    state['test_owned_job']=job;save();tests=read(DATA/'Reviews/reader-cli249-source-tests-01/tests.json')
    assert tests['tests_run']==8 and tests['failures']==tests['errors']==tests['skipped']==0
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
    assert source_closure(SDK)==before and files(BASE)==old and files(source)==projected
    state.update(complete=True,tests_passed=8,producer_source_commit=manifest['root_commit'],compiled_source_unchanged=True,original_science_source_unchanged=True,
        source_projection_unchanged=True,original_ten_Native_passes_and_CLI_failures_checked=True,frozen_reader_numerics_unchanged=True)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
