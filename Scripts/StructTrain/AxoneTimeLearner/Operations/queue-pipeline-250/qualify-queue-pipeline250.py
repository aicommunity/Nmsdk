"""Qualify scheduling and the actual archived g01 release; execute no model."""
import ast,hashlib,json,os,shutil,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');BASE=CTL/'qualified-science234-source-01';ORIGINAL=CTL/'peer-main-queue236-source-01'
RECOVERY=CTL/'queue-authority246-source-01';OWN=CTL/'queue-pipeline250-source-01';OUT=CTL/'queue-pipeline250-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
assert not OUT.exists();OUT.mkdir();os.environ['PATH']=str(GIT.parent)+';'+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def files(root):return {p.relative_to(root).as_posix():record(p)for p in root.rglob('*')if p.is_file()}
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and job['descendants_terminated']is False
state=dict(kind='axone_peer_main_pipeline_queue_source_qualification',finished=False,complete=False,models_executed=False,
    no_New_Native_or_training_executed=True,full_numeric_attestation_still_required=True,stages=[])
def save():(OUT/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    manifest=read(OWN/'source.json');before=source_closure(SDK);old={str(root):files(root)for root in(BASE,ORIGINAL,RECOVERY)}
    source=OUT/'source';shutil.copytree(BASE,source)
    for path in ORIGINAL.iterdir():
        if path.is_file()and path.suffix=='.py':shutil.copy2(path,source/path.name)
    for name in('queue_authority_recovery.py','test_queue_authority_recovery.py'):shutil.copy2(RECOVERY/name,source/name)
    for r in manifest['packs']:
        path=CTL/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')}
        with path.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE/r['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    own_records=[]
    for r in manifest['files']:
        path=OWN/r['name'];assert record(path)=={k:r[k]for k in('bytes','sha256')};raw=path.read_bytes()
        if path.suffix=='.py':ast.parse(raw,filename=path.name)
        published=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',str(CACHE),'show',manifest['producer_source_commit']+':'+r['workspace_path']],creationflags=0x08000000)
        assert raw.replace(b'\r\n',b'\n')==published;target=source/r['name'];target.write_bytes(published);own_records.append(dict(name=r['name'],**record(target)))
    source_manifest=dict(producer_source_commit=manifest['producer_source_commit'],original_queue_source_commit='174170e8c61427766897a4c3b658dc0b8ef3a3a1',files=own_records)
    (source/'source.json').write_text(json.dumps(source_manifest,indent=2)+'\n');projected=files(source)
    (OUT/'source-files.json').write_text(json.dumps(projected,indent=2)+'\n')
    tests_output=DATA/'Reviews/queue-pipeline250-source-tests-01'
    with OwnedWorker(python=sys.executable,entry=source/'run-pipeline250-tests.py',arguments=[],output=tests_output,memory_bytes=1024**3,maximum_processes=12,maximum_wall_seconds=600)as worker:job=worker.wait()
    state['stages'].append(dict(stage='source_tests',owned_job=job));save();assert natural(job)
    tests=read(tests_output/'tests.json');assert tests['source_tests_passed']==31 and tests['failures']==tests['errors']==tests['skipped']==0 and tests['actual_frozen_CLI_help_checked']is True
    release=CTL/'queue-pipeline250-g01-transport-release-01'
    with OwnedWorker(python=sys.executable,entry=source/'Make-PeerMainTransportRelease.py',
        arguments=['--contract-directory',r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-b80d969b-g01-n14-01','--output',str(release),'--producer-source-commit',manifest['producer_source_commit']],
        output=DATA/'Reviews/queue-pipeline250-g01-transport-release-01-job',memory_bytes=2*1024**3,maximum_processes=8,maximum_wall_seconds=3600)as worker:job=worker.wait()
    state['stages'].append(dict(stage='actual_ten_saved_archives_and_transport',owned_job=job));save();assert natural(job)
    actual=read(release/'transport-complete.json');assert actual['complete']and len(actual['cases'])==10 and actual['full_numeric_reading_attested']is False
    assert source_closure(SDK)==before and all(files(Path(root))==value for root,value in old.items())and files(source)==projected
    shared=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1')
    for tag in('n14','n08','n15'):assert not list((shared/tag).glob('g[0-9][0-9].json'))
    claims=CTL/'main-peer-queue-executions-v1';assert not claims.exists()or not list(claims.iterdir())
    state.update(complete=True,producer_source_commit=manifest['producer_source_commit'],source_tests_passed=31,
        actual_ten_Native_archive_and_transport_release_verified=True,g01_transport_release_record=record(release/'transport-complete.json'),
        compiled_source_unchanged=True,original_sources_unchanged=True,source_projection_unchanged=True,
        no_new_dispatch_tickets_or_node_claims=True,source_projection_is_not_compiled_SDK=True)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
