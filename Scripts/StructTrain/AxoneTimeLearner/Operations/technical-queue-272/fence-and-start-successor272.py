"""Fence only the exact idle old metadata authority, then start its qualified successor."""
import ctypes,hashlib,json,os,socket,subprocess,sys,time,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');SOURCE=C/'technical-queue272-source-qualification-01/source'
SHARED=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1')
FENCE=C/'technical-queue272-fence-01';REVIEW=DATA/'Reviews/technical-queue272-fence-01'
OLD=C/'peer-main-queue250-authority-n15-01/result.json';LEGACY=C/'queue-pipeline250-source-qualification-03/source'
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
def ref(path):return dict(path=str(path),**record(path))
def save(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def natural(job):return job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
def inventory(root):return {p.relative_to(root).as_posix():record(p)for p in root.rglob('*')if p.is_file()}

def checked_source():
    accepted=read(SOURCE.parent/'result.json');assert accepted['finished']and accepted['complete']and accepted['source_tests_passed']==50 and accepted['actual_Windows_fence_fixtures']==2
    declaration=read(SOURCE/'source.json');assert accepted['producer_source_commit']==declaration['producer_source_commit']
    expected=read(SOURCE.parent/'source-files.json');assert inventory(SOURCE)==expected and record(Path(__file__))==expected[Path(__file__).name]
    assert inventory(LEGACY)==read(LEGACY.parent/'source-files.json')
    return declaration,expected

def target():
    code='$ProgressPreference="SilentlyContinue";Get-CimInstance Win32_Process -Filter "ProcessId=5304"|Select-Object ProcessId,Name,CreationDate,CommandLine|ConvertTo-Json -Compress'
    done=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000,timeout=15)
    assert done.returncode==0;row=json.loads(done.stdout);assert row['ProcessId']==5304 and row['Name'].lower()=='python.exe'
    assert int(row['CreationDate'].split('(')[1].split(')')[0])==1796528843414
    command=row['CommandLine'];assert str(LEGACY/'Run-Server15PeerMainQueuePipeline.py')in command and str(OLD.parent)in command and '--output'in command
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenProcess
    opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];opening.restype=api.W.HANDLE
    handle=opening(0x101000,False,5304);assert handle
    try:
        identity=api.identity(handle);assert int(identity['creation_filetime'])//10000-11644473600000==1796528843414
        assert os.path.samefile(identity['executable'],sys.executable)and api.running(handle)
        return identity
    finally:api.close(handle)

def worker():
    declaration,expected=checked_source();sys.path[:0]=[str(SOURCE)]
    import peer_main_pipeline_queue as queue
    import peer_main_queue_successor as successor
    import windows_metadata_fence as windows
    assert not FENCE.exists();FENCE.mkdir()
    state=dict(kind=successor.KIND,finished=False,complete=False,models_stopped=False,Native_repeated=False,
        old_result_modified=False,dispatch_tickets_modified=False,claims_modified=False,old_authority_stopped=False,
        attempts=0,phase='waiting_for_idle_metadata_authority')
    def update():save(FENCE/'result.json',state)
    update();deadline=time.monotonic()+8*3600
    try:
        while True:
            assert time.monotonic()<deadline,'idle_authority_wait_deadline';identity=target()
            state['attempts']+=1;update()
            def documents():
                prior=read(OLD);completed={}
                plan=read(SHARED/'plan.json')
                for row in prior['groups']:
                    if row['phase']=='complete':
                        evidence=row['finalizer'];assert record(evidence['path'])=={k:evidence[k]for k in('bytes','sha256')}
                        completed[row['group_ordinal']]=read(evidence['path'])
                successor.predecessor_ready(plan,prior,completed)
                current=subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin',
                    'rev-parse','refs/heads/work/axone_timelearner/236-main-peer-dispatch'],creationflags=0x08000000,timeout=15).decode().strip()
                if current!=prior['last_bin_commit']:raise ValueError('unsettled_publication')
                tickets={};claims={}
                assigned={row['group_ordinal']:row for row in prior['groups']}
                for node,tag in queue.NODES.items():
                    for path in (SHARED/tag).glob('g[0-9][0-9].json'):
                        ticket=read(path);ordinal=ticket['group_ordinal'];row=assigned[ordinal]
                        assert row['execution_node']==node and ticket['condition_ids']==row['condition_ids']
                        assert ticket['queue_source_commit']==successor.QUEUE and ticket['scientific_producer_root']==queue.SCIENCE_PRODUCER and ticket['compiled_root_commit']==queue.p.ROOT
                        tickets[str(path)]=record(path)
                assert len(tickets)==len([row for row in prior['groups']if row['group_ordinal']>=4])
                local=C/'main-peer-queue-executions-v1'
                if local.exists():
                    for path in local.glob('*.json'):claims[str(path)]=record(path)
                for row in prior['groups']:
                    name=f"peer-main-b80d969b-g{row['group_ordinal']:02d}-{queue.NODES[row['execution_node']]}-01"
                    bundle=SHARED.parent/name;index=read(bundle/'index.json')
                    for declared in index['contracts']:
                        contract_path=bundle/declared['filename'];assert record(contract_path)=={k:declared[k]for k in('bytes','sha256')}
                        reference=read(contract_path)['primary_claim'];path=DATA/reference['archive_relative']
                        assert path.resolve().is_relative_to(DATA)and record(path)=={k:reference[k]for k in('bytes','sha256')}
                        claims[str(path)]=record(path);started=path.with_suffix('.started.json')
                        if started.exists():claims[str(started)]=record(started)
                snapshot=FENCE/'queue250-predecessor.json';snapshot.write_bytes(OLD.read_bytes())
                assert read(snapshot)==prior and record(snapshot)==record(OLD)
                save(FENCE/'tickets-inventory.json',tickets);save(FENCE/'claims-inventory.json',claims)
                return dict(predecessor=ref(OLD),snapshot=ref(snapshot),tickets=tickets,claims=claims,last_bin=current)
            try:proof=windows.fence(5304,identity['creation_filetime'],sys.executable,documents,
                expected_console=dict(pid=6772,creation_unix_ms=1796528843468))
            except ValueError as error:
                if not any(reason in str(error)for reason in ('metadata_has_worker_child','successor_live_numeric_reader',
                    'successor_unclosed_cached_reader','unsettled_publication')):raise
                state.update(last_idle_refusal=str(error),phase='waiting_for_idle_metadata_authority');update();time.sleep(5);continue
            captured=proof['documents']
            state.update(old_authority_stopped=True,phase='old_metadata_authority_closed_post_checks_pending',
                retained_process_proof=proof)
            update()
            assert record(OLD)=={k:captured['predecessor'][k]for k in('bytes','sha256')}
            assert all(record(path)==value for path,value in captured['tickets'].items())
            assert all(record(path)==value for path,value in captured['claims'].items())
            assert inventory(SOURCE)==expected
            state.update(complete=True,old_authority_stopped=True,same_process_handle_used=True,no_worker_children_verified=True,
                console_closed_naturally=proof['console_closed_naturally'],original_files_preserved=True,last_bin_ref_preserved=True,
                target=dict(pid=5304,expected_creation_unix_ms=1796528843414,identity=proof['identity'],same_handle_exit_times=proof['same_handle_exit_times']),
                predecessor=captured['predecessor'],predecessor_snapshot=captured['snapshot'],
                tickets_inventory=ref(FENCE/'tickets-inventory.json'),claims_inventory=ref(FENCE/'claims-inventory.json'),
                process_image=ref(Path(proof['identity']['executable'])),console_identity=proof['console_identity'],console_pid=proof['console_pid'],
                producer_source_commit=declaration['producer_source_commit'],phase='old_metadata_authority_closed_successor_not_started')
            break
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete']else 1

def main():
    checked_source();out=C/'technical-queue272-handoff-owner-01';assert not out.exists();out.mkdir()
    state=dict(kind='axone_technical_queue272_handoff_owner',finished=False,complete=False,models_stopped=False)
    save(out/'result.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=REVIEW,
            memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=8*3600+1800)as owned:job=owned.wait()
        state['fence_owned_job']=job;save(out/'result.json',state);proof=read(FENCE/'result.json');state['fence_record']=ref(FENCE/'result.json')
        assert natural(job)and proof['finished']and proof['complete']
        done=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(SOURCE/'register-successor272.ps1')],
            capture_output=True,creationflags=0x08000000,timeout=60)
        state.update(registration_returncode=done.returncode,registration_stdout=done.stdout.decode(errors='replace'),registration_stderr=done.stderr.decode(errors='replace'))
        assert done.returncode==0;state.update(complete=True,phase='successor_task_registered')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(out/'result.json',state);return 0 if state['complete']else 1

if __name__=='__main__':
    assert sys.argv[1:]in ([],['--worker'])
    raise SystemExit(worker()if sys.argv[1:]else main())
