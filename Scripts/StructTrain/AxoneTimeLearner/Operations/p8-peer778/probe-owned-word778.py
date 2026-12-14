"""Finite owned Word startup/closure probe; no document or scientific execution."""
import ctypes as C
from pathlib import Path
import subprocess
import sys
import time
import traceback
import uuid
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer778-source-01');sys.path.insert(0,str(OWN))
import p8_peer_control_support as s
P=s.read(OWN/'protocol.json')
s.need(P['kind']=='axone_owned_Word_startup_probe778' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_tickets_allowed')),'metadata_role')
ctx=s.PeerControl(778,Path(__file__),P,source_files=4)


def worker():
    result=dict(complete=False,models_executed=False,documents_opened=False,renderer_qualified=False)
    api=None;job=None;process=None;assigned=False;resumed=False
    try:
        own,_=ctx.declaration()
        from Scripts.StructTrain.TimeLearner.windows_process import _Windows
        api=_Windows();exe=Path(P['word_path'])
        s.need(s.record(exe)==P['word_record'],'exact_observed_Word_binary')
        memory=api.Memory();memory.length=C.sizeof(memory);api.check(api.memory_status(C.byref(memory)))
        s.need(memory.available_physical>=1536*1024**2,'available_memory_for_probe')
        name='Local\\AxoneWordProbe778-'+str(uuid.uuid4());job=api.create_job(None,name);api.check(job)
        limits=api.Limits();limits.basic.flags=8712;limits.basic.processes=8;limits.job_memory=1024**3
        api.check(api.set_job(job,9,C.byref(limits),C.sizeof(limits)))
        s.save(ctx.out/'word-limits-before.json',api.limits(job))
        startup=api.Startup();startup.cb=C.sizeof(startup);startup.flags=1;startup.show=0
        process=api.Process();command=C.create_unicode_buffer(subprocess.list2cmdline([str(exe),'/x','/q','/a','/n']))
        api.check(api.create_process(str(exe),command,None,None,False,4|0x08000000,None,str(ctx.out),C.byref(startup),C.byref(process)))
        api.check(api.assign(job,process.process));assigned=True
        belongs=api.W.BOOL();api.check(api.in_job(process.process,job,C.byref(belongs)))
        identity=api.identity(process.process)
        s.need(belongs.value and Path(identity['executable']).samefile(exe),'owned_actual_Word_before_resume')
        s.save(ctx.out/'word-owned-process.json',dict(identity,pid=int(process.pid),job_name=name,suspended_until_limits_applied=True))
        s.need(api.resume(process.thread)!=0xffffffff,'resume_Word');resumed=True;api.close(process.thread);process.thread=None
        user=C.WinDLL('user32',use_last_error=True);callback_type=C.WINFUNCTYPE(api.W.BOOL,api.W.HWND,api.W.LPARAM)
        user.EnumWindows.argtypes=[callback_type,api.W.LPARAM];user.EnumWindows.restype=api.W.BOOL
        user.GetWindowThreadProcessId.argtypes=[api.W.HWND,C.POINTER(api.W.DWORD)];user.GetWindowThreadProcessId.restype=api.W.DWORD
        user.GetClassNameW.argtypes=[api.W.HWND,api.W.LPWSTR,C.c_int];user.GetClassNameW.restype=C.c_int
        user.PostMessageW.argtypes=[api.W.HWND,api.W.UINT,api.W.WPARAM,api.W.LPARAM];user.PostMessageW.restype=api.W.BOOL
        windows=[]
        @callback_type
        def observe(hwnd,_):
            pid=api.W.DWORD();user.GetWindowThreadProcessId(hwnd,C.byref(pid))
            if pid.value==process.pid:
                value=C.create_unicode_buffer(256);user.GetClassNameW(hwnd,value,256)
                if value.value=='OpusApp':windows.append(int(hwnd))
            return True
        deadline=time.monotonic()+90
        while time.monotonic()<deadline and api.running(process.process) and not windows:
            user.EnumWindows(observe,0)
            if not windows:time.sleep(.25)
        s.need(windows,'own_Word_main_window_observed')
        hwnd=windows[0];pid=api.W.DWORD();user.GetWindowThreadProcessId(hwnd,C.byref(pid))
        s.need(pid.value==process.pid and api.identity(process.process)['creation_filetime']==identity['creation_filetime'],'same_owned_window_before_close')
        s.save(ctx.out/'word-window.json',dict(hwnd=hwnd,pid=int(pid.value),class_name='OpusApp',documents_opened=False))
        api.check(user.PostMessageW(hwnd,0x10,0,0))
        deadline=time.monotonic()+30
        while time.monotonic()<deadline and api.pids(job):time.sleep(.25)
        s.need(not api.pids(job),'own_Word_job_naturally_closed')
        code=api.W.DWORD();api.check(api.exit_code(process.process,C.byref(code)))
        s.need(code.value==0 and s.record(exe)==P['word_record'],'natural_zero_exit_and_unchanged_binary')
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            word_identity=identity,word_pid=int(process.pid),word_job=name,word_returncode=int(code.value),
            word_resumed_after_limits=True,own_window_observed=True,natural_Word_closure=True)
    except Exception:result['error']=traceback.format_exc()
    finally:
        if api and process:
            if assigned and api.pids(job):
                api.check(api.terminate_job(job,1));result['own_probe_force_closed']=True
                deadline=time.monotonic()+10
                while time.monotonic()<deadline and api.pids(job):time.sleep(.1)
                result['word_job_all_processes_closed']=not api.pids(job)
            if process.process and api.running(process.process):
                if assigned:api.terminate_job(job,1)
                else:api.terminate_process(process.process,1)
                api.wait(process.process,10000);result['own_probe_force_closed']=True
            if process.thread:api.close(process.thread)
            if process.process:api.close(process.process)
        if api and job:api.close(job)
    result.update(finished=True,word_assigned_before_resume=assigned and resumed)
    s.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
