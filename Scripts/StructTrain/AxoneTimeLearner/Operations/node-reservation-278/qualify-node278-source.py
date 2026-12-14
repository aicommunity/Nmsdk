"""Bounded qualification of the idle node reservation; no production lock/model."""
import ast,hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436');OLD=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
ROOT='3fad74364933325d415c4dc6bfb25d9ec74f8eb8';CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'node-reservation278-source-01';OUT=C/'node-reservation278-source-qualification-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
def read(p):
    p=Path(p);assert p.stat().st_size<=1024**2
    return json.loads(p.read_bytes())
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def git(*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),*args],creationflags=0x08000000)
def save():(OUT/'result.json').write_text(json.dumps(state,indent=2)+'\n')
assert not OUT.exists();OUT.mkdir()
state=dict(kind='axone_node278_reservation_source_qualification',finished=False,complete=False,models_executed=False,production_node_lock_acquired=False)
save()
try:
    manifest=read(OWN/'source.json');before={str(p):source_closure(p)for p in(SDK,OLD)};pack=C/manifest['pack']['name']
    assert before[str(SDK)]['root']['head']==ROOT and record(pack)=={k:manifest['pack'][k]for k in('bytes','sha256')}
    with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0,done.stderr.decode(errors='replace')
    source=OUT/'source';files=[]
    for row in manifest['files']:
        raw=git('show',manifest['root_commit']+':'+row['workspace_path'])
        if row['workspace_path'].endswith('.py'):ast.parse(raw,filename=row['workspace_path'])
        target=source/row['workspace_path'];target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        assert record(target)=={k:row[k]for k in('bytes','sha256')};files.append(dict(workspace_path=row['workspace_path'],**record(target)))
        if target.suffix=='.ps1':
            code="$e=$null;$t=$null;[void][System.Management.Automation.Language.Parser]::ParseFile('"+str(target)+"',[ref]$t,[ref]$e);if($e.Count){$e|ForEach-Object{$_.Message};exit 1}"
            done=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000)
            assert done.returncode==0,done.stdout.decode(errors='replace')
    for name in('run-node278-source-owner.py','qualify-node278-source.py','run-first-shared216278.py'):
        row=next(r for r in manifest['files']if Path(r['workspace_path']).name==name)
        assert record(OWN/name)=={k:row[k]for k in('bytes','sha256')}
    state.update(root_commit=manifest['root_commit'],compiled_root_commit=ROOT,source_files_verified=len(files),phase='real_private_Windows_lock_and_source_checks');save()
    with OwnedWorker(python=sys.executable,entry=source/'Scripts/StructTrain/AxoneTimeLearner/Operations/node-reservation-278/check-node278.py',
        arguments=[],output=DATA/'Reviews/node-reservation278-source-checks-01',memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1800)as worker:job=worker.wait()
    state['checks_owned_job']=job;save();checks=read(DATA/'Reviews/node-reservation278-source-checks-01/checks.json');state['checks']=checks;save()
    assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
    assert checks['complete']and checks['tests_run']==28 and checks['actual_Windows_private_lock_fixtures']==2 and checks['failures']==checks['errors']==checks['skipped']==0
    prior=read(C/'interleaved195270-native-source-02/source.json')['capacity_policy']
    assert prior['registry_directory']==str(C/'bound-runtime-control-primary-capacity-v1')
    assert prior['capability_record']==dict(bytes=443,sha256='e52a2fe02135f4f3031b1f637fd44a7b413fce67bc02cb36a6aba4fd9fdd6ee6')
    assert record(Path(prior['registry_directory'])/'capability.json')==prior['capability_record']
    protocol=C/'shared-native277-source-qualification-01/published/Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-shared-training-foundations-3fad7436-v1.json'
    assert record(protocol)==dict(bytes=661980,sha256='2b920047bb88ae462e6f632d32d06bc01e82c90bb2a943eba991e1e8a215a082')
    recipe=read(protocol);assert recipe['maximum_wall_seconds']==86400 and recipe['maximum_memory_bytes']==8*1024**3 and recipe['maximum_expected_primary_bytes']==8*1024**3
    config=dict(kind='axone_first_unsplit216_reserved_node_launch',version=1,producer_root=manifest['root_commit'],compiled_root=ROOT,
        attempt='shared-training-foundations216-3fad7436-01',execution_node='AQUA3060',capacity_policy=prior,
        protocol=dict(path=str(protocol),**record(protocol),bin_commit='f81d6cebeee013bfadb91e0438dad751755116ab',
            workspace_path='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-shared-training-foundations-3fad7436-v1.json'),
        controller_outer_memory_bytes=10*1024**3,controller_maximum_processes=32,native_owned_wall_seconds=87000,
        prior_native_wait_seconds=172800,scheduler_limit='PT96H',original_node_lock=str(C/'main-peer-queue-node-n15.lock'),
        original_native_lock=str(C/'local-evaluation-admission-worker.lock'),native_count=216,partition='all',
        scientific_queue_source='174170e8c61427766897a4c3b658dc0b8ef3a3a1',scientific_queue_modified=False,old_g06_replayed=False,
        resume_original_poller_after_all_owned_processes_closed=True,models_executed_by_qualification=False,full_P8_accepted=False)
    path=OUT/'launch.json';path.write_text(json.dumps(config,indent=2)+'\n')
    assert all(source_closure(p)==before[str(p)]for p in(SDK,OLD))
    assert all(record(source/r['workspace_path'])=={k:r[k]for k in('bytes','sha256')}for r in files)
    state.update(complete=True,compiled_SDKs_unchanged=True,source_projection_unchanged=True,launch_config=dict(path=str(path),**record(path)),phase='source_and_private_locks_accepted_production_reservation_not_yet_acquired')
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
