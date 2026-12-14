"""Read the exact653 Job in the same interactive Windows session; never mutate it."""
import ctypes
import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer654-source-01')
spec=importlib.util.spec_from_file_location('observer654_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_readonly_compiler_job654_observation' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['process_mutation_allowed'] is False and
    P['limits']==dict(memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600),'readonly654_scope')
ctx=support.PeerControl(654,Path(__file__),P,source_files=4)


def worker():
    value=dict(complete=False,processes_created_or_stopped_by_observation=False,compiler_executed=False,
               Native_executed=False,models_executed=False,full_P8_accepted=False)
    job=None;api=None
    try:
        own,_=ctx.declaration()
        target=support.C/'p8-peer653-aqua3060-01/owned-job/owned-process.json'
        support.need(target.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-build653-startup/owned-job-owned-process.json'),
            'original653_owned_identity')
        identity=support.read(target)
        support.need(identity['pid']==12016 and identity['creation_filetime']=='134414955835817203' and
            identity['job_name']==r'Local\AxoneWorker-af91ad30-04d1-4104-b296-0321b6cd8ac9','exact653_actor')
        from Scripts.StructTrain.TimeLearner.windows_process import _Windows
        membership=support.load('observer654_members',OWN/'bounded_windows_job_membership.py')
        api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        opening=kernel.OpenJobObjectW;opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_wchar_p];opening.restype=ctypes.c_void_p
        job=opening(4,False,identity['job_name']);api.check(job)
        limits=api.limits(job)
        support.need(limits['memory_bytes']==6*1024**3 and limits['maximum_processes']==16,'original653_kernel_budget')
        op=kernel.OpenProcess;op.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];op.restype=ctypes.c_void_p
        members=[];observations=[]
        for pid in membership.members(api,job,observations):
            handle=op(0x1000|0x100000,False,pid);api.check(handle)
            try:members.append(dict(pid=pid,**api.identity(handle),running=api.running(handle)))
            finally:api.close(handle)
        selected=[r for r in members if r['pid']==identity['pid']]
        support.need(len(selected)==1 and selected[0]['creation_filetime']==identity['creation_filetime'],
            'same_original653_worker_still_present')
        value.update(complete=True,producer_root=own['root_commit'],original653_identity=identity,
                     actual_kernel_limits=limits,members=members,membership_queries=observations,
                     actual_named_Job_observation=True,terminal_653_proof_available=(target.parent.parent/'owner.json').exists())
    except Exception:value['error']=traceback.format_exc()
    finally:
        if job and api:api.close(job)
    support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
