"""Fence two exact idle metadata observers. Never open a scientific PID."""
import ctypes,hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');OUT=CTL/'queue-pipeline250-fence-01';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
sys.path[:0]=[str(SDK)];from Scripts.StructTrain.TimeLearner.windows_process import _Windows
assert not OUT.exists();OUT.mkdir()
TARGETS=[dict(pid=14896,creation_ms=1796521034512,role='queue246',path=CTL/'peer-main-queue246-authority-n15-01/result.json'),
    dict(pid=5264,creation_ms=1796503635740,role='first235',path=CTL/'qualified-science235-first-finalization-01/result.json')]
def read(p):return json.loads(Path(p).read_bytes())
def record(p):return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def expected_identity(target,identity):
    return int(identity['creation_filetime'])//10000-11644473600000==target['creation_ms']and os.path.samefile(identity['executable'],sys.executable)
def validate_documents(queue,first):
    assert queue['kind']=='axone_peer_main_dynamic_queue'and queue['finished']is False and queue['complete']is False
    assert queue['authority_implementation_commit']=='d7e6a143cdc0507bc57c9b835a68b9f55789abb8'and queue['compiled_root_commit']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'
    assert queue['reader_jobs']=={}and queue['last_bin_commit']=='9b515db21b73d03de3cb59d4ea59e97133222918'
    assert [(r['group_ordinal'],r['phase'])for r in queue['groups']]==[(1,'review'),(2,'bootstrap'),(3,'bootstrap')]
    assert len(queue['failures'])==1 and queue['failures'][0]['group']==1 and'reader_owner_not_closed'in queue['failures'][0]['error']
    assert first['finished']is False and first['readings']==[]and len(first['failures'])==1 and first['failures'][0]['group_ordinal']==1
    assert first['failures'][0]['owned_job']['all_processes_closed']is True and first['failures'][0]['owned_job']['returncode']==1
    assert first['pending']==[dict(group=2,node='n08'),dict(group=3,node='n15')]
state=dict(kind='axone_queue_pipeline_exact_observer_fence',finished=False,complete=False,models_stopped=False,
    Native_restarted=False,old_original_results_modified=False,targets=[])
def save():(OUT/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save();api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);ntdll=ctypes.WinDLL('ntdll',use_last_error=True)
open_process=kernel.OpenProcess;open_process.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];open_process.restype=api.W.HANDLE
suspend=ntdll.NtSuspendProcess;suspend.argtypes=[api.W.HANDLE];suspend.restype=ctypes.c_long
resume=ntdll.NtResumeProcess;resume.argtypes=[api.W.HANDLE];resume.restype=ctypes.c_long
handles=[]
try:
    qual=read(CTL/'queue-pipeline250-source-qualification-01/result.json');assert qual['finished']is True and qual['complete']is True and qual['models_executed']is False
    # Stable handles plus exact creation/image identity prevent PID reuse from
    # targeting another process. Suspension closes the child-creation race.
    for target in TARGETS:
        handle=open_process(0x101801,False,target['pid']);assert handle
        identity=api.identity(handle);assert expected_identity(target,identity)
        row=dict(role=target['role'],pid=target['pid'],identity=identity,python_image=record(Path(identity['executable'])),suspended=False,terminated=False)
        state['targets'].append(row);handles.append((handle,target,row));assert suspend(handle)==0;row['suspended']=True;save()
    for handle,target,row in handles:
        script='$ProgressPreference="SilentlyContinue";@(Get-CimInstance Win32_Process -Filter "ParentProcessId='+str(target['pid'])+'"|Select-Object ProcessId,ParentProcessId,CreationDate,Name)|ConvertTo-Json -Compress'
        result=subprocess.run(['powershell.exe','-NoProfile','-Command',script],capture_output=True,creationflags=0x08000000);assert result.returncode==0
        children=json.loads(result.stdout or b'[]');assert not children,'owned_observer_has_a_live_child';row['no_child_processes_verified']=True
    values=[read(target['path'])for target in TARGETS];validate_documents(*values)
    shared=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1')
    for tag in('n14','n08','n15'):assert not list((shared/tag).glob('g[0-9][0-9].json'))
    for handle,target,row in handles:
        assert api.identity(handle)==row['identity'];before=target['path'].read_bytes();(OUT/(target['role']+'-predecessor.json')).write_bytes(before)
        api.check(api.terminate_process(handle,9001));assert api.wait(handle,10000)==0;row.update(terminated=True,controlled_exit_code=9001)
        assert target['path'].read_bytes()==before;state[target['role']+'_record']=record(target['path']);save()
    state.update(complete=True,producer_source_commit=qual['producer_source_commit'],no_new_execution_tickets=True,
        separate_g01_reader_not_touched=True,old_files_retained_with_original_finished_false=True)
except Exception:state['error']=traceback.format_exc()
finally:
    for handle,target,row in handles:
        if row['suspended']and not row['terminated']:
            row['resume_status']=resume(handle)
        api.close(handle)
    state['finished']=True;save()
raise SystemExit(0 if state['complete']else 1)
