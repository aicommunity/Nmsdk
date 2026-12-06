"""Reserve the stopped n15 issuer, await175/195, run full216 once, then resume it."""
import ctypes,hashlib,importlib.util,io,json,os,shutil,socket,subprocess,sys,time,traceback,uuid
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436');ROOT='3fad74364933325d415c4dc6bfb25d9ec74f8eb8'
OWN=C/'node-reservation278-source-01';QUAL=C/'node-reservation278-source-qualification-01';SOURCE=QUAL/'source'
OUT=C/'shared216278-native-owner-01';ATTEMPT='shared-training-foundations216-3fad7436-01';NATIVE=DATA/'NativeChecks'/ATTEMPT
GATE=C/'shared-native277-source-qualification-01/source/Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'
RUNTIME=DATA/'Runtime/3fad7436-shared-foundations-projection-01';BUILD=Path(r'C:\Projects\nmsdk-axone-builds\3fad7436-axone-shared-release-01')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
def read(p):
    p=Path(p)
    for attempt in range(50):
        assert p.stat().st_size<=1024**2,'metadata_size_budget'
        try:return json.loads(p.read_bytes())
        except json.JSONDecodeError:
            if attempt==49:raise
            time.sleep(.01)
def record(p):
    p=Path(p)
    with p.open('rb')as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=p.stat().st_size,sha256=digest)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def natural(j):return j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def sources():
    manifest=read(OWN/'source.json');qualification=read(QUAL/'result.json');envelope=read(C/'node-reservation278-source-owner-01/result.json')
    assert qualification['finished']and qualification['complete']and qualification['checks']['tests_run']==28 and qualification['checks']['actual_Windows_private_lock_fixtures']==2
    assert envelope['finished']and envelope['complete']and natural(envelope['owned_job'])and envelope['qualification']==qualification
    for row in manifest['files']:
        p=SOURCE/row['workspace_path'];assert record(p)=={k:row[k]for k in('bytes','sha256')}
    own=next(r for r in manifest['files']if Path(r['workspace_path']).name==Path(__file__).name)
    assert record(__file__)=={k:own[k]for k in('bytes','sha256')}
    config=read(QUAL/'launch.json');assert record(QUAL/'launch.json')=={k:qualification['launch_config'][k]for k in('bytes','sha256')}
    publication=read(C/'node-reservation278-launch-01/publication.json');pack=C/publication['bin_pack']['name']
    assert record(pack)=={k:publication['bin_pack'][k]for k in('bytes','sha256')}
    with pack.open('rb')as f:done=subprocess.run([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0
    published=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',publication['bin_commit']+':'+publication['workspace_path']],creationflags=0x08000000)
    assert published==(QUAL/'launch.json').read_bytes().replace(b'\r\n',b'\n')
    assert config['producer_root']==manifest['root_commit']and config['compiled_root']==ROOT and config['attempt']==ATTEMPT
    c=load('shared216_admitted_contract',GATE.with_name('shared_training_foundations_contract.py'))
    protocol=Path(config['protocol']['path']);assert record(protocol)=={k:config['protocol'][k]for k in('bytes','sha256')}
    raw=subprocess.check_output([str(GIT),'-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',config['protocol']['bin_commit']+':'+config['protocol']['workspace_path']],creationflags=0x08000000)
    assert raw==protocol.read_bytes().replace(b'\r\n',b'\n')
    recipe=read(protocol);c.admit_source(recipe,SDK,GATE)
    artifact=read(C/'shared-native277-artifact-owner-01/result.json')
    assert artifact['finished']and artifact['complete']and natural(artifact['owned_job'])and artifact['verification']['complete']
    assert artifact['verification']['runtime_projection']==str(RUNTIME)and artifact['verification']['native216_started']is False
    n=load('node278_reservation',SOURCE/'Scripts/StructTrain/AxoneTimeLearner/node_native_reservation.py')
    return config,c,recipe,protocol,n
def resume_poller(node):
    before_claim=record(node.CLAIMS/(node.GROUP+'.json'))
    entry=SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Operations/node-reservation-278/register-resumed-poller278.ps1'
    done=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(entry)],capture_output=True,creationflags=0x08000000)
    (OUT/'resume.stdout.log').write_bytes(done.stdout);(OUT/'resume.stderr.log').write_bytes(done.stderr);assert done.returncode==0
    proof=json.loads(done.stdout.decode('utf-8-sig'));assert proof['source_unchanged']and proof['source_commit']==node.QUEUE
    path=C/'peer-main-queue236-node-n15-02/result.json';deadline=time.monotonic()+120
    while not path.exists():assert time.monotonic()<deadline,'poller_resume_start_deadline';time.sleep(1)
    current=read(path);assert current['kind']=='axone_peer_main_queue_node'and current['execution_node']=='AQUA3060'and current['queue_source_commit']==node.QUEUE
    assert all(r['group_name']!=node.GROUP for r in current['groups'])and record(node.CLAIMS/(node.GROUP+'.json'))==before_claim
    return dict(task=proof,initial_poller_result=record(path),old_g06_claim_unchanged=True,old_g06_not_replayed=True)
def main():
    config,c,recipe,protocol,node=sources()
    for role in('NativeChecks','Reviews','Seals'):assert not(DATA/role/ATTEMPT).exists(),'Native216_already_started_do_not_repeat'
    assert not OUT.exists();OUT.mkdir();state=dict(kind='axone_full216_reserved_node_native_owner',finished=False,complete=False,models_executed=False,
        root_commit=ROOT,controller_root_commit=config['producer_root'],native216_started=False,poller_restarted=False,full_P8_accepted=False,
        phase='reserving_the_already_closed_node_issuer',old_model_or_compiler_repeated=False)
    def update():save(OUT/'result.json',state)
    update();reservation=None;native_lock=None;native_closed=False;resume_allowed=False;success=False
    try:
        reservation=node.StoppedNodeReservation();reservation.__enter__()
        state.update(node_reservation=reservation.proof,reserved_input_records=reservation.inputs,phase='waiting_for_original175_and195_closure');update()
        deadline=time.monotonic()+2*86400
        while True:
            reservation.check();owners=[read(C/name)for name in('private-peer175266-native-owner-01/result.json','interleaved195270-native-owner-02/result.json')]
            if node.native_barriers_closed(owners):break
            assert time.monotonic()<deadline,'original_native_closure_wait_deadline';time.sleep(10)
        state.update(original_native_barriers_closed=True,phase='waiting_for_original_native_slot');update()
        while native_lock is None:
            reservation.check();candidate=exclusive_dispatch(C/'local-evaluation-admission-worker.lock')
            try:candidate.__enter__();native_lock=candidate
            except OSError:assert time.monotonic()<deadline,'native_slot_wait_deadline';time.sleep(1)
        reservation.check(scheduler=True)
        assert not(DATA/'Locks/native-worker.lock.group-active.json').exists(),'unresolved_scientific_group'
        assert memory()['available_physical_bytes']>=12*1024**3 and shutil.disk_usage(DATA).free>=64*1024**3+recipe['maximum_expected_primary_bytes']
        for role in('NativeChecks','Reviews','Seals'):assert not(DATA/role/ATTEMPT).exists(),'Native216_already_started_do_not_repeat'
        policy=config['capacity_policy'];registry=Path(policy['registry_directory']);assert registry.resolve().is_relative_to(C)and record(registry/'capability.json')==policy['capability_record']
        pool=DiskCapacity(registry);capability=pool.capability
        assert Path(capability['disk_root']).resolve()==DATA and capability['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154'and capability['volume_serial']=='CC129017'
        with pool.transaction()as db:quantity=pool.quantities(db)
        assert quantity['capacity_bytes']-quantity['reserved_bytes']-quantity['committed_bytes']>=recipe['maximum_expected_primary_bytes'],'native_quantity_capacity'
        ticket=pool.reserve(ATTEMPT,'shared216_full',ROOT,recipe['maximum_expected_primary_bytes'],uuid.uuid4().hex)
        admission=pool.admit(ticket,case_id='shared216_full',root_commit=ROOT,storage_id=capability['storage_id'],minimum_bytes=recipe['maximum_expected_primary_bytes'])
        state.update(quantity_capacity_before=quantity,quantity_reservation=admission,phase='first_real_unsplit216_native',models_executed=None,native216_started=True);update()
        args=['--source-root',str(SDK),'--runtime',str(RUNTIME),'--cache',str(BUILD/'CMakeCache.txt'),'--protocol',str(protocol),
            '--data-root',str(DATA),'--output',str(NATIVE),'--archive-id','7d37d9df-beda-4bdd-9cc2-7068e364f154','--expected-root-commit',ROOT,
            '--partition','all','--wall-seconds',str(recipe['maximum_wall_seconds']),'--memory-bytes',str(recipe['maximum_memory_bytes'])]
        stop=None
        with OwnedWorker(python=sys.executable,entry=GATE,arguments=args,output=DATA/'Reviews'/ATTEMPT,
            memory_bytes=10*1024**3,maximum_processes=32,maximum_wall_seconds=87000)as worker_job:
            while True:
                try:reservation.check()
                except Exception:stop='node_reservation_changed';state['reservation_error']=traceback.format_exc()
                count=total=logs=0
                for path in NATIVE.rglob('*')if NATIVE.exists()else[]:
                    try:
                        if not path.is_file():continue
                        size=path.stat().st_size
                    except FileNotFoundError:continue
                    count+=1;total+=size
                    if path.suffix=='.log':logs+=size
                if total>=recipe['maximum_expected_primary_bytes']-16*1024**2:stop='primary_budget'
                elif logs>=16*1024**2:stop='log_budget'
                elif count>=1000000:stop='primary_file_budget'
                elif shutil.disk_usage(DATA).free<64*1024**3:stop='free_disk_budget'
                job=worker_job.cancel()if stop else worker_job.poll()
                if job is not None:break
                time.sleep(1)
        state.update(native_owned_job=job,stop_reason=stop);update();native_closed=job['all_processes_closed'];assert native_closed
        seal=load('shared216_archive',SDK/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
        with redirect_stdout(io.StringIO()):
            seal.seal(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',attempt=NATIVE,role='native',seal_id=ATTEMPT,
                maximum_bytes=recipe['maximum_expected_primary_bytes'],maximum_files=1000000))
            seal.verify(SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=DATA/'Seals'/ATTEMPT/'pointer.archive.json',
                maximum_bytes=recipe['maximum_expected_primary_bytes'],maximum_files=1000000))
        actual=read(NATIVE/'result.json');pointer=read(DATA/'Seals'/ATTEMPT/'pointer.archive.json')
        state.update(native_pointer=record(DATA/'Seals'/ATTEMPT/'pointer.archive.json'),models_executed=True if actual.get('native_checks_passed')is True else None,
            quantity_settlement=pool.commit_closed(read(ticket)['token'],pointer['total_bytes'],pointer));update()
        reservation.check(scheduler=True);resume_allowed=True
        success=natural(job)and stop is None and actual['complete']and actual['native_checks_passed']and actual['expected_cases']==216 and actual['selected_test_id']is None
        state.update(complete=success,phase='full216_closed_poller_resume_pending');update()
    except Exception:state['error']=traceback.format_exc()
    finally:
        if native_lock is not None:native_lock.__exit__(None,None,None)
        if reservation is not None:reservation.__exit__(None,None,None)
        if resume_allowed and native_closed:
            try:state.update(poller_resume=resume_poller(node),poller_restarted=True,phase='full216_closed_and_original_science_poller_resumed')
            except Exception:state['resume_error']=traceback.format_exc();state['complete']=False
        state['finished']=True;update()
    return 0 if state['complete']else 1
if __name__=='__main__':raise SystemExit(main())
