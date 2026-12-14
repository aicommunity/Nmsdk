"""Retry syntax after a source-projection include failure; never repeat Native."""
import ast,hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');BASE=Path(r'C:\Projects\nmsdk-axone-sdks\0b08cc3c');ACTIVE=Path(r'C:\Projects\nmsdk-axone-sdks\3cafcc70')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');OWN=CTL/'cohort245-syntax02-source-01';out=CTL/'cohort245-syntax02-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert not out.exists();out.mkdir();os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','');sys.path[:0]=[str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
state=dict(kind='axone_controller_cohort_source_syntax_corrected_projection',finished=False,complete=False,models_executed=False,
    cohort_physical_tests_executed=0,full_SDK_compiled=False,original_failure_preserved=True,source_projection_is_not_SDK=True)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    prior=read(CTL/'cohort245-source-qualification-01/result.json')
    assert prior['finished']is True and prior['complete']is False and prior['source_files_verified']==600
    assert prior['syntax_owned_job']['all_processes_closed']is True
    refused=read(DATA/'Reviews/cohort245-syntax-01/syntax.json')
    assert refused['finished']is True and refused['complete']is False and len(refused['commands'])==1
    assert refused['commands'][0]['returncode']==2 and'C1083'in(DATA/'Reviews/cohort245-syntax-01/syntax-0.stdout.log').read_text()
    before=source_closure(BASE);active_before=source_closure(ACTIVE)
    assert all(v['status']==''for v in before.values())and all(v['status']==''for v in active_before.values())
    manifest=read(OWN/'source.json')
    for r in manifest['packs']:
        path=CTL/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')}
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for r in manifest['files']:
        path=OWN/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')};ast.parse(path.read_bytes(),filename=r['name'])
        published=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',manifest['root_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        assert path.read_bytes().replace(b'\r\n',b'\n')==published
    old_manifest=read(CTL/'cohort245-source-01/source.json');source=CTL/'cohort245-source-qualification-01/source'
    assert manifest['pulse_commit']==old_manifest['pulse_commit']==prior['pulse_commit']
    for commit in(old_manifest['root_commit'],manifest['root_commit']):
        tree=subprocess.check_output([str(GIT),'-C',str(CACHE),'rev-parse',commit+':Tests/Integration'],creationflags=0x08000000).decode().strip()
        if commit==old_manifest['root_commit']:old_tree=tree
        else:assert tree==old_tree,'CPP_test_scope_changed'
    records=read(source.parent/'source-files.json')
    assert len(records)==600 and{p.relative_to(source).as_posix()for p in source.rglob('*')if p.is_file()}=={r['path']for r in records}
    for r in records:
        raw=(source/r['path']).read_bytes();assert record(source/r['path'])=={k:r[k]for k in('bytes','sha256')}
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==r['blob']
    with OwnedWorker(python=sys.executable,entry=OWN/'compile-cohort245-syntax.py',arguments=[],output=DATA/'Reviews/cohort245-syntax-02',
        memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1200)as worker:job=worker.wait()
    state['syntax_owned_job']=job;save();syntax=read(DATA/'Reviews/cohort245-syntax-02/syntax.json');state['syntax_result']=syntax;save()
    assert syntax['complete']and syntax['syntax_files_checked']==2 and all(r['returncode']==0 for r in syntax['commands'])
    assert natural(job)and source_closure(BASE)==before and source_closure(ACTIVE)==active_before
    assert all(record(source/r['path'])=={k:r[k]for k in('bytes','sha256')}for r in records)
    state.update(complete=True,root_commit=manifest['root_commit'],pulse_commit=manifest['pulse_commit'],source_files_verified=600,
        actual_translation_units_syntax_checked=2,frozen_SDKs_unchanged=True,source_projection_unchanged=True,
        new_physical_tests_declared=15,existing_single_attachment_tests_still_declared=14,
        phase='physical_tests_full_build_and_interleaving_still_required')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
