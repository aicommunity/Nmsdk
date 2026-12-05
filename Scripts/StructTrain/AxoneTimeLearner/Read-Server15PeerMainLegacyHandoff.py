"""Read terminal legacy tasks and their actual closed Jobs; never stop anything."""
import argparse,ctypes,hashlib,json,os,socket,subprocess,sys,traceback
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
    assert os.name=='nt'and socket.gethostname().upper()=='AQUA3060'
    out=a.output.resolve();assert out.is_relative_to(CTL)and not out.exists();out.mkdir()
    state=dict(kind='axone_peer_main_exclusive_legacy_handoff',finished=False,complete=False,models_executed=False,
        legacy_waiter_terminal=False,original_group_jobs_closed=False,legacy_claims_released=False,no_process_stopped=True)
    def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    save()
    try:
        sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK));os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before=source_closure(SDK);assert before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'and all(v['status']==''for v in before.values())
        taskscript=Path(__file__).with_name('Read-Server15PeerMainLegacyTasks.ps1')
        taskprobe=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(taskscript)],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
        (out/'tasks.stdout.json').write_bytes(taskprobe.stdout);(out/'tasks.stderr.log').write_bytes(taskprobe.stderr)
        assert taskprobe.returncode==0,taskprobe.stderr.decode(errors='replace')
        tasks=json.loads(taskprobe.stdout);assert len(tasks)==2
        legacy_path=CTL/'main-p6-remaining-211-01/result.json';legacy=read(legacy_path)
        assert legacy['finished']is True and legacy['complete']is False and legacy['batches']==[] and legacy['completed_groups']==0 and 'original_first_group_owner_failed_no_automatic_retry'in legacy['error']
        jobs=[]
        for path,key in ((CTL/'compiled-bound-p6-211-source-01/result.json','continuation_owned_job'),
            (CTL/'compiled-bound-p6-211-01/controller/result.json','matrix_owned_job')):
            value=read(path);assert value['finished']is True and value['complete']is False
            job=value[key];assert job['all_processes_closed']is True and job['returncode']==1 and job['execution']=='process_error'and not job['descendants_terminated']
            jobs.append(dict(source=record(path),key=key,job=job))
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);open_job=kernel.OpenJobObjectW
        open_job.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_wchar_p];open_job.restype=ctypes.c_void_p
        close=kernel.CloseHandle;close.argtypes=[ctypes.c_void_p];close.restype=ctypes.c_int
        for row in jobs:
            ctypes.set_last_error(0);handle=open_job(4,False,row['job']['job_name'])
            if handle:close(handle);raise AssertionError('Legacy owned Job still has a live handle; inspect before publication')
            assert ctypes.get_last_error()==2
            row['kernel_job_absent_in_current_interactive_session']=True
        closures=[]
        for i in range(10):
            path=DATA/'NativeChecks'/f'ae-0af2f8e0-{i:03d}-01/native-gate/process/result.json';job=read(path)
            assert job['all_processes_closed']is True and job['execution']=='timeout'and job['validity']=='provenance_missing'
            closures.append(dict(record=record(path),job_name=job['job_name'],all_processes_closed=True,original_failure_preserved=True))
        assert source_closure(SDK)==before
        state.update(complete=True,legacy_waiter_terminal=True,original_group_jobs_closed=True,tasks=tasks,legacy_owner=record(legacy_path),
            owned_job_closures=jobs,original_native_closures=closures,compiled_source_unchanged=True,
            kernel_absence_scope='Current interactive session; closure reports and Task Scheduler instance inventory are checked separately',
            task_probe_producer=record(taskscript),source_producer=record(Path(__file__)),new_scientific_execution_authorized=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save();return 0 if state['complete']else 1

if __name__=='__main__':raise SystemExit(main())
