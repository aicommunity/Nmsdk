"""Close reader200 uncertainty, retain Native4, run only unstarted Native480.

Uses immutable484 algorithm bodies with a NEW owner metadata namespace.
Existing passed readers25/50/100 are read, never re-executed. Models absent.
"""
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-resume485-source-01'
OWNER=C/'p8-native485-owner-01'
OLD=C/'p8-native484-owner-01'
ENTRY=C/'run-historical-native484.py'
CACHE=C.parent/'nmsdk-axone-timelearner'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
PID=12036
FT='134413625849542662'
JOB_NAME='Local\\AxoneWorker-37570f60-2c72-4c62-b057-1f34f470d836'
M=None
API=None


def need(value,reason):
    if not value:raise ValueError('P8_resume485_'+reason)


def read(path):
    need(0<Path(path).stat().st_size<=1024**2,'metadata_size');return json.loads(Path(path).read_bytes())


def record(path):
    path=Path(path);before=path.stat();digest=hashlib.sha256()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'private_file')
    with path.open('rb') as stream:
        for raw in iter(lambda:stream.read(1024**2),b''):digest.update(raw)
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'input_changed')
    return dict(bytes=before.st_size,sha256=digest.hexdigest())


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=1024**2,'git_bytes');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def initialize():
    global M,API
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_retained_native_resume485_source' and len(own['files'])==2,'source_schema')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and
        p['kind']=='axone_P8_retained_native_resume485_protocol' and p['schema_version']==1 and
        p['retained_native_spans']==[25,50,100,200] and p['retained_reader_spans']==[25,50,100] and
        p['reader_only_span']==200 and p['new_native_spans']==[480] and p['native_replay_allowed'] is False and
        p['models_allowed'] is p['compiler_allowed'] is p['scientific_P8_admitted'] is False,'published_scope')
    need(ENTRY.read_bytes()==blob('3230ca41b5f4f373bbf12b32a4cc1eb8ca718e6d',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-native484/run-historical-native484.py'),'immutable484_body')
    M=load('P8_resume485_original484',ENTRY);unused,old_policy=M.initialize()
    M.OWNER=OWNER
    API=load('P8_resume485_bounded_job_membership',OWN/'bounded_windows_job_membership.py')
    return own,p,old_policy


def run_owned(arguments,output,memory,processes,seconds):
    observations=[]
    with M.OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=arguments,output=output,
        memory_bytes=memory,maximum_processes=processes,maximum_wall_seconds=seconds) as worker:
        API.install(worker,observations);result=worker.wait()
    M.save(Path(output)/'outer-membership-query.json',dict(component=record(OWN/'bounded_windows_job_membership.py'),
        instance_only=True,native_backend_modified=False,observations=observations))
    return result


def qualify_and_inspect():
    """Real inert controller Job plus bounded query contracts; no Native."""
    from types import SimpleNamespace
    class Replies:
        W=SimpleNamespace(DWORD=ctypes.c_ulong)
        def __init__(self,complete):self.capacities=[];self.complete=complete
        def query_job(self,job,kind,data,size,needed):
            capacity=(size-8)//ctypes.sizeof(ctypes.c_size_t);self.capacities.append(capacity)
            values=(ctypes.c_ulong*2).from_buffer(data);values[0]=2;values[1]=2 if self.complete and capacity>=64 else 1
            if values[1]==2:(ctypes.c_size_t*2).from_buffer(data,8)[:]=[111,222]
            return True
        @staticmethod
        def check(value):
            if not value:raise OSError('fixture query refusal')
    good=Replies(True);need(API.members(good,None)==[111,222] and good.capacities==[16,64],'grows_incomplete_success')
    bad=Replies(False)
    try:API.members(bad,None,maximum_rounds=1,pause=lambda _:None)
    except RuntimeError as error:need(str(error)=='bounded_job_membership_complete_query_unavailable','no_empty_fallback')
    else:raise ValueError('P8_resume485_incomplete_query_was_accepted')
    inert=run_owned(['--inert'],C/'p8-resume485-inert-job-01',256*1024**2,4,30)
    need(M.natural(inert),'actual_inert_control_job')
    original=C/'p8-native484-span200-reading-01';identity,request,result=[read(original/n) for n in ('owned-process.json','request.json','result.json')]
    need(identity['pid']==PID and identity['creation_filetime']==result['process_times']['creation_filetime']==FT and
        identity['job_name']==request['job_name']==result['job_name']==JOB_NAME and result['returncode']==0 and
        result['all_processes_closed'] is False and result['reason']=='incomplete_windows_job_membership' and
        request['arguments']==['--reader','200'] and request['entry']==dict(path=str(ENTRY),size=record(ENTRY)['bytes'],sha256=record(ENTRY)['sha256']),
        'original_negative_preserved')
    limits=read(original/'limits-before-exec.json');need(limits['flags'] & 0x2000 and not limits['flags'] & (0x800|0x1000),'kill_on_close_without_breakaway')
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    opening=kernel.OpenJobObjectW;opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];opening.restype=api.W.HANDLE
    get_session=kernel.ProcessIdToSessionId;get_session.argtypes=[api.W.DWORD,ctypes.POINTER(api.W.DWORD)];get_session.restype=api.W.BOOL
    session=api.W.DWORD();api.check(get_session(os.getpid(),ctypes.byref(session)))
    need(session.value!=0,'interactive_task_session_required')
    # Establish the only interactive session for this account, rather than
    # inferring Local\ absence from an unrelated SSH/service namespace.
    wts=ctypes.WinDLL('wtsapi32',use_last_error=True)
    class Session(ctypes.Structure):
        _fields_=[('id',api.W.DWORD),('station',api.W.LPWSTR),('state',ctypes.c_int)]
    enumerate_sessions=wts.WTSEnumerateSessionsW;enumerate_sessions.restype=api.W.BOOL
    enumerate_sessions.argtypes=[api.W.HANDLE,api.W.DWORD,api.W.DWORD,ctypes.POINTER(ctypes.POINTER(Session)),ctypes.POINTER(api.W.DWORD)]
    query=wts.WTSQuerySessionInformationW;query.restype=api.W.BOOL
    query.argtypes=[api.W.HANDLE,api.W.DWORD,ctypes.c_int,ctypes.POINTER(api.W.LPWSTR),ctypes.POINTER(api.W.DWORD)]
    free=wts.WTSFreeMemory;free.argtypes=[ctypes.c_void_p];free.restype=None
    def information(sid,field):
        value=api.W.LPWSTR();size=api.W.DWORD();api.check(query(None,sid,field,ctypes.byref(value),ctypes.byref(size)))
        try:return value.value or ''
        finally:free(ctypes.cast(value,ctypes.c_void_p))
    account=(information(session.value,5).casefold(),information(session.value,7).casefold())
    need(account[0]=='user','actual_task_user')
    values=ctypes.POINTER(Session)();count=api.W.DWORD();api.check(enumerate_sessions(None,0,1,ctypes.byref(values),ctypes.byref(count)))
    try:
        need(0<count.value<=64,'bounded_user_sessions')
        matching=[int(values[i].id) for i in range(count.value) if values[i].id!=0 and values[i].state in (0,1,2,3,4,5) and
            (information(values[i].id,5).casefold(),information(values[i].id,7).casefold())==account]
    finally:free(ctypes.cast(values,ctypes.c_void_p))
    need(matching==[int(session.value)],'only_matching_interactive_user_session')
    ctypes.set_last_error(0);handle=opening(0x0004,False,JOB_NAME);error=ctypes.get_last_error() if not handle else 0
    if handle:
        try:members=API.members(api,handle);need(members==[],'old_reader_job_still_has_processes')
        finally:api.close(handle)
        closure='named_job_observed_kernel_empty'
    else:
        need(error==2,'old_job_open_error_not_absence');closure='named_job_destroyed_in_interactive_task_session'
    # Source launcher is the same interactive User registration contract as484.
    need((C/'p8-native484-source-01/Register-AxoneOwnedPipeline.ps1').read_bytes()==
        (OWN/'Register-AxoneOwnedPipeline.ps1').read_bytes(),'same_interactive_registration_contract')
    evidence=dict(complete=True,query_contract_checks=2,inert_control_owner=inert,original_result=record(original/'result.json'),
        original_job_runtime_promoted=False,scope='post_terminal_kernel_closure_only',job_name=JOB_NAME,
        task_session_id=int(session.value),matching_user_sessions=matching,closure=closure,open_error=error,original_root_exit_filetime=result['process_times']['exit_filetime'],
        target_processes_terminated=False,foreign_jobs_touched=False,native_or_model_executed=False)
    M.artifact_ready()
    for span in (25,50,100,200):
        case=read(OLD/('span'+str(span)+'-case.json'));M.location(span)
        need(M.natural(case['owned_job']) and M.natural(case['seal_job']) and case['quantity_settled'] and case['native_checks_passed'],'retained_native_case')
        with M.redirect_stdout(M.io.StringIO()):M.archive_sealer.verify(M.SimpleNamespace(data_root=D,archive_id=read(OWN/'protocol.json')['archive_id'],
            maximum_bytes=256*1024**2,maximum_files=50000,verify_pointer=Path(case['pointer']['path'])))
        need(read(M.OUT/'whole-worker-job.json')==case['owned_job'],'retained_native_outer_owner')
    evidence['all4_retained_native_archives_reverified']=True
    M.save(Path.cwd()/'verification.json',evidence);return 0


def old_reading(span):
    folder=C/('p8-native484-span'+str(span)+'-reading-01')
    result,identity,request=[read(folder/n) for n in ('result.json','owned-process.json','request.json')]
    proof=read(folder/'verification.json')
    need(M.natural(result) and identity['creation_filetime']==result['process_times']['creation_filetime'] and
        identity['job_name']==request['job_name']==result['job_name'] and request['arguments']==['--reader',str(span)] and
        request['entry']==dict(path=str(ENTRY),size=record(ENTRY)['bytes'],sha256=record(ENTRY)['sha256']) and
        proof['complete'] is True and proof['span_reading']['span_ms']==span and
        proof['span_reading']['panels']==80 and proof['span_reading']['phase_requests']==384,'retained_natural_reader')
    for key in ('input_packet','decoded_output'):
        ref=proof['span_reading'][key];need(record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')},'retained_reader_bound_files')
    return proof['span_reading']


def main():
    own,p,old=initialize()
    if sys.argv[1:]==['--inert']:print('P8 resume485 inert controller');return 0
    if sys.argv[1:]==['--inspect']:return qualify_and_inspect()
    if sys.argv[1:]==['--reader200']:return M.reader_worker(old,200)
    if sys.argv[1:]==['--native480']:return M.case_worker(read(M.OWN/'source.json'),old,480)
    if sys.argv[1:]==['--seal480']:return M.seal_worker(old,480)
    if sys.argv[1:]==['--reader480']:return M.reader_worker(old,480)
    if sys.argv[1:]==['--faults']:return M.fault_worker(old)
    need(not sys.argv[1:],'explicit_continuation');OWNER.mkdir(exist_ok=False)
    state=dict(complete=False,finished=False,native_replayed=False,old_owner_modified=False,models_executed=False,
        compiler_executed=False,scientific_P8_admitted=False)
    try:
        original=read(OLD/'result.json');need(original['finished'] is True and original['complete'] is False,'terminal_original484')
        before=record(OLD/'result.json')
        inspected=run_owned(['--inspect'],C/'p8-resume485-inspection-01',1024**3,8,180)
        need(M.natural(inspected) and read(C/'p8-resume485-inspection-01/verification.json')['complete'],'actual_old_reader_kernel_closure')
        state['inspection_owner']=inspected
        for span in (25,50,100,200):
            case=read(OLD/('span'+str(span)+'-case.json'));need(case['complete'] and case['native_checks_passed'] and
                M.natural(case['owned_job']) and M.natural(case['seal_job']) and case['quantity_settled'],'all4_retained_native_cases')
            M.copy_new(OLD/('span'+str(span)+'-case.json'),OWNER/('span'+str(span)+'-case.json'))
        readers=[old_reading(span) for span in (25,50,100)]
        reading=C/'p8-native485-span200-reading-02';closed=run_owned(['--reader200'],reading,2*1024**3,16,1800)
        state['reader200_owner']=closed;need(M.natural(closed),'new_reader200_closure')
        proof=read(reading/'verification.json');need(proof['complete'],'new_reader200_complete');readers.append(proof['span_reading'])
        M.location(480);need(not M.OUT.exists() and not M.CLAIM.parent.exists() and
            not (C/'p8-native484-span480-job-01').exists(),'480_never_started')
        closed=run_owned(['--native480'],C/'p8-native485-span480-job-01',4*1024**3,32,8400)
        M.location(480);M.save(OWNER/'span480-native-job.json',closed);result=read(M.OUT/'result.json')
        need(closed['all_processes_closed'],'new_native480_outer_closure')
        M.copy_new(OWN/'source.json',M.OUT/'continuation-source.json')
        M.copy_new(OWN/'protocol.json',M.OUT/'continuation-protocol.json')
        for row in own['files']:M.copy_new(OWN/row['name'],M.OUT/('continuation-'+row['name']))
        sealed=run_owned(['--seal480'],C/'p8-native485-span480-seal-01',2*1024**3,16,1800)
        need(M.natural(sealed),'native480_seal');seal=read(C/'p8-native485-span480-seal-01/verification.json')
        ticket=M.bound(result['capacity_ticket']);pointer=M.bound(seal['pointer']);pool=M.DiskCapacity(old['capacity_registry'])
        settled=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
        case=dict(complete=M.natural(closed) and result['complete'] and result['native_checks_passed'],native_checks_passed=result['native_checks_passed'],
            owned_job=closed,seal_job=sealed,pointer=seal['pointer'],quantity_settled=True,capacity_settlement=settled)
        M.save(OWNER/'span480-case.json',case);state['native480_case']=case;need(case['complete'],'new_native480_passed')
        reading=C/'p8-native485-span480-reading-01';closed=run_owned(['--reader480'],reading,2*1024**3,16,1800)
        state['reader480_owner']=closed;need(M.natural(closed),'reader480_closure')
        proof=read(reading/'verification.json');need(proof['complete'],'reader480_complete');readers.append(proof['span_reading'])
        faults=C/'p8-native485-fault-controls-01';closed=run_owned(['--faults'],faults,2*1024**3,16,1800)
        state['fault_owner']=closed;need(M.natural(closed),'fault_control_closure')
        proof=read(faults/'verification.json');need(proof['complete'] and proof['controls_run']==6,'all6_real_data_fault_controls')
        reader=M.load('P8_resume485_actual_reader',M.OWN/'p8_historical_native_request_reader.py')
        need(record(OLD/'result.json')==before,'original_negative_changed')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            engineering_mapping_readback=reader.complete_matrix(readers),reader_qualification_complete=True,retained_native_spans=[25,50,100,200],
            new_native_spans=[480],original484_negative_preserved=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;M.save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
