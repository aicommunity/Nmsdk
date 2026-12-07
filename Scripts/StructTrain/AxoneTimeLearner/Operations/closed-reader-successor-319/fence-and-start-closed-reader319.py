"""Fence only exact idle queue299 metadata, then launch its qualified successor."""
import ctypes
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SOURCE=D/'Reviews/closed-reader319-source-01/source';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
LEGACY=C/'technical-queue272-source-qualification-01/source';SCIENCE=C/'qualified-science234-source-01'
SHARED=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0]=[str(SOURCE),str(LEGACY),str(SCIENCE),str(SDK)]
import closed_reader_launch319 as launch
import peer_main_closed_reader_successor as policy
import peer_main_pipeline_queue as queue
import windows_metadata_fence as windows
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    temp=path.with_name(path.name+'.tmp')
    with temp.open('wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    os.replace(temp,path)


def branch():
    return subprocess.check_output([str(GIT),'-c','gc.auto=0','-C',r'C:\Projects\nmsdk-axone-timelearner\Bin',
        'rev-parse','refs/heads/work/axone_timelearner/236-main-peer-dispatch'],creationflags=0x08000000,timeout=15).decode().strip()


def target():
    code='$ProgressPreference="SilentlyContinue";Get-CimInstance Win32_Process -Filter "ProcessId=5868"|Select-Object ProcessId,Name,CommandLine|ConvertTo-Json -Compress'
    done=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000,timeout=15)
    assert done.returncode==0 and len(done.stdout)<=65536
    row=json.loads(done.stdout);assert row['ProcessId']==policy.PID and row['Name'].lower()=='python.exe'
    assert str(launch.OLD299/'Run-Server15PeerMainClosedQueue.py') in row['CommandLine']
    assert str(launch.PRIOR.parent) in row['CommandLine'] and '--output' in row['CommandLine']
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenProcess
    opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];opening.restype=api.W.HANDLE
    handle=opening(0x101000,False,policy.PID);assert handle
    try:
        identity=api.identity(handle);assert identity['creation_filetime']==policy.CREATION
        assert api.running(handle) and os.path.samefile(identity['executable'],sys.executable)
        return identity
    finally:api.close(handle)


def worker():
    own,_=launch.checked(SOURCE);assert launch.record(__file__)==launch.record(SOURCE/Path(__file__).name)
    launch.FENCE.mkdir(exist_ok=False)
    state=dict(kind=policy.KIND,finished=False,complete=False,models_stopped=False,native_repeated=False,
        old_result_modified=False,dispatch_tickets_modified=False,claims_modified=False,attempts=0,
        phase='awaiting_exact_idle_metadata',producer_root=own['root_commit'])
    def update():save(launch.FENCE/'result.json',state)
    update();deadline=time.monotonic()+8*3600
    try:
        while True:
            assert time.monotonic()<deadline,'idle_metadata_wait_deadline';identity=target()
            state['attempts']+=1;update()
            def documents():
                prior=launch.read(launch.PRIOR);launch.inputs(prior)
                current=branch()
                if current!=prior['last_bin_commit']:raise ValueError('unsettled_publication')
                assigned={row['group_ordinal']:row for row in prior['groups']};tickets={};claims={}
                for node,tag in queue.NODES.items():
                    for path in (SHARED/tag).glob('g[0-9][0-9].json'):
                        ticket=launch.read(path);ordinal=ticket['group_ordinal'];row=assigned[ordinal]
                        assert row['execution_node']==node and ticket['condition_ids']==row['condition_ids']
                        assert ticket['queue_source_commit']==policy.QUEUE and ticket['scientific_producer_root']==queue.SCIENCE_PRODUCER
                        assert ticket['compiled_root_commit']==queue.p.ROOT;tickets[str(path)]=launch.record(path)
                assert len(tickets)==len([row for row in prior['groups'] if row['group_ordinal']>=4])
                local=C/'main-peer-queue-executions-v1'
                if local.exists():
                    for path in local.glob('*.json'):claims[str(path)]=launch.record(path)
                for row in prior['groups']:
                    name=f"peer-main-b80d969b-g{row['group_ordinal']:02d}-{queue.NODES[row['execution_node']]}-01"
                    directory=SHARED.parent/name;index=launch.read(directory/'index.json')
                    for item in index['contracts']:
                        contract_path=directory/item['filename']
                        assert launch.record(contract_path)=={key:item[key] for key in ('bytes','sha256')}
                        reference=launch.read(contract_path)['primary_claim'];path=D/reference['archive_relative']
                        assert path.resolve().is_relative_to(D) and launch.record(path)=={key:reference[key] for key in ('bytes','sha256')}
                        claims[str(path)]=launch.record(path);started=path.with_suffix('.started.json')
                        if started.exists():claims[str(started)]=launch.record(started)
                snapshot=launch.FENCE/'queue299-predecessor.json';save(snapshot,prior)
                # Preserve the original bytes as well as parsed fields.
                snapshot.write_bytes(launch.PRIOR.read_bytes())
                assert launch.read(snapshot)==prior and launch.record(snapshot)==launch.record(launch.PRIOR)
                save(launch.FENCE/'tickets-inventory.json',tickets);save(launch.FENCE/'claims-inventory.json',claims)
                return dict(predecessor=launch.reference(launch.PRIOR),tickets=tickets,claims=claims,last_bin=current)
            try:proof=windows.fence(policy.PID,identity['creation_filetime'],sys.executable,documents)
            except ValueError as error:
                if not any(reason in str(error) for reason in ('metadata_has_worker_child','closed_reader_successor_no_live_numeric_reader','unsettled_publication')):raise
                state.update(last_idle_refusal=str(error),phase='awaiting_exact_idle_metadata');update();time.sleep(5);continue
            captured=proof['documents'];state.update(phase='exact_metadata_closed_postchecks_pending',retained_process_proof=proof);update()
            assert launch.record(launch.PRIOR)=={key:captured['predecessor'][key] for key in ('bytes','sha256')}
            assert all(launch.record(path)==record for path,record in captured['tickets'].items())
            assert all(launch.record(path)==record for path,record in captured['claims'].items())
            assert branch()==captured['last_bin'];launch.checked(SOURCE)
            state.update(complete=True,predecessor=captured['predecessor'],same_process_handle_used=True,no_worker_children_verified=True,
                console_closed_naturally=proof['console_closed_naturally'],original_files_preserved=True,last_bin_ref_preserved=True,
                tickets_inventory=launch.reference(launch.FENCE/'tickets-inventory.json'),claims_inventory=launch.reference(launch.FENCE/'claims-inventory.json'),
                process_image=launch.reference(Path(proof['identity']['executable'])),phase='idle_metadata_closed_successor_not_started')
            policy.validate_fence(dict(state,finished=True),captured['predecessor']);break
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;update();return 0 if state['complete'] else 1


def main():
    launch.checked(SOURCE);output=C/'closed-reader319-handoff-owner-01';output.mkdir(exist_ok=False)
    state=dict(kind='axone_closed_reader319_handoff_owner',finished=False,complete=False,models_stopped=False,native_repeated=False)
    save(output/'result.json',state)
    try:
        with exclusive_dispatch(C/'closed-reader319-handoff.lock'):
            with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/closed-reader319-fence-job-01',
                memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=8*3600+1800) as worker_job:job=worker_job.wait()
            state['fence_owned_job']=job;save(output/'result.json',state)
            assert launch.natural(job) and launch.read(launch.FENCE/'result.json')['complete']
            deadline=time.monotonic()+120
            while True:
                old=launch.read(C/'closed-queue299-runtime-owner-02/result.json')
                if old.get('finished') is True:break
                assert time.monotonic()<deadline,'old_metadata_owner_closure_wait';time.sleep(.25)
            launch.admit_runtime(SOURCE)
            entry=SOURCE/'register-closed-reader319.ps1'
            done=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(entry)],capture_output=True,creationflags=0x08000000,timeout=60)
            (output/'registration.stdout.log').write_bytes(done.stdout);(output/'registration.stderr.log').write_bytes(done.stderr)
            assert done.returncode==0
            result=C/'peer-main-queue319-authority-n15-01/result.json';deadline=time.monotonic()+120
            while not result.exists():assert time.monotonic()<deadline,'new_metadata_authority_start_wait';time.sleep(.25)
            current=launch.read(result);assert current['authority_implementation_commit']==launch.read(launch.OWN/'source.json')['root_commit']
            assert next(row for row in current['groups'] if row['group_ordinal']==10)['phase']=='complete'
            state.update(complete=True,new_authority_result=launch.reference(result),phase='closed_g10_reader_adopted_original_queue_resumed')
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(output/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--worker'])
    raise SystemExit(worker() if sys.argv[1:] else main())
