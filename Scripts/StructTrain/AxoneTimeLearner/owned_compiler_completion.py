"""Complete only our own compiler Job; explicitly account for idle vctip exit.

No compiler flags, SDK or foreign processes are modified. A controlled exit
is allowed only after successful OBJ/link/list outputs and for a childless
vctip from the same compiler directory, created inside the current owned Job.
"""
from contextlib import contextmanager
import ctypes
import json
import os
from pathlib import Path


def retire_idle_vctip(ctx,support,output,compiler):
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    output=Path(output);compiler=Path(compiler).resolve(strict=True)
    identity=support.read(ctx.job/'owned-process.json');request=support.read(ctx.job/'request.json')
    support.need(identity['pid']==os.getpid() and request['job_name']==identity['job_name'] and
                 request['memory_bytes']==6*1024**3 and request['maximum_processes']==16,
                 'compiler_completion_current_owned_context')
    plan=support.read(output/'build-plan.json')
    stems=tuple(plan['compile_arguments'])
    support.need(set(stems) in ({'traincal'},{'traincal','evaluation'},{'peercontrol'},{'conduction'}) and
                 plan.get('declared_compiled_TU_count',plan['new_codegen_units'])==len(stems),
                 'compiler_completion_declared_TU_roster')
    for name in tuple(stem+'-compile-result.json' for stem in stems)+('link-result.json','linked-tests-result.json'):
        support.need(support.read(output/name)['returncode']==0,'compiler_completion_successful_'+name)
    protected={}
    for name,field in [(stem+'-object.json','object') for stem in stems]+[('linked-executable.json','executable')]:
        row=support.read(output/name)[field]
        support.need(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'compiler_completion_existing_artifact')
        protected[row['path']]={k:row[k] for k in ('bytes','sha256')}
    membership=support.load('compiler_completion_members_'+str(os.getpid()),ctx.own/'bounded_windows_job_membership.py')
    fence=support.load('compiler_completion_fence_'+str(os.getpid()),ctx.own/'windows_metadata_fence.py')
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    opening=kernel.OpenJobObjectW;opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_wchar_p];opening.restype=ctypes.c_void_p
    op=kernel.OpenProcess;op.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];op.restype=ctypes.c_void_p
    job=opening(4,False,identity['job_name']);api.check(job)
    expected=compiler.parent/'vctip.exe';console=Path(os.environ['SystemRoot'])/'System32/conhost.exe'
    def actors():
        limits=api.limits(job)
        support.need(limits['flags']==8712 and limits['memory_bytes']==6*1024**3 and limits['maximum_processes']==16,
                     'compiler_completion_original_kernel_budget')
        result=[]
        for pid in membership.members(api,job):
            handle=op(0x1000|0x100000,False,pid);api.check(handle)
            try:result.append(dict(pid=pid,**api.identity(handle),running=api.running(handle)))
            finally:api.close(handle)
        own=[r for r in result if r['pid']==os.getpid()]
        support.need(len(own)==1 and own[0]['creation_filetime']==identity['creation_filetime'],
                     'compiler_completion_exact_worker')
        for row in result:
            if row['pid']==os.getpid():continue
            support.need(Path(row['executable']) in (console,expected),'compiler_completion_no_active_codegen_or_other_process')
            support.need(int(row['creation_filetime'])>=int(identity['creation_filetime']),
                         'compiler_completion_auxiliary_created_in_this_attempt')
        return result
    try:
        before=actors();targets=[r for r in before if Path(r['executable'])==expected]
        support.need(len(targets)<=1,'compiler_completion_one_own_vctip')
        if not targets:return dict(controlled_auxiliary_termination=False,observed_members=before)
        target=targets[0]
        def check():
            current=actors();matches=[r for r in current if r['pid']==target['pid']]
            support.need(len(matches)==1 and matches[0]['creation_filetime']==target['creation_filetime'] and
                         not fence.children(target['pid']),'compiler_completion_same_childless_auxiliary')
            support.need(all(support.record(path)==record for path,record in protected.items()),
                         'compiler_completion_artifacts_unchanged_while_suspended')
            return dict(original_Job=identity['job_name'],observed_members=current,protected_artifacts=protected,
                        no_active_codegen_or_scientific_child=True,auxiliary_natural_exit_attested=False)
        receipt=fence.fence(target['pid'],target['creation_filetime'],target['executable'],check)
        return dict(controlled_auxiliary_termination=True,retirement=receipt,
                    compiler_or_scientific_process_terminated=False,original_worker_terminated=False)
    finally:api.close(job)


@contextmanager
def completion_scope(ctx,support,output,compiler,*,timeout_seconds):
    # Keep the qualified drain on exceptions; failed compilation is never
    # transformed into successful artifact admission by auxiliary handling.
    from owned_compiler_auxiliaries import wait_nonconsole_auxiliaries
    state=dict(kind='axone_owned_compiler_completion',operation_completed=False,
               controlled_auxiliary_termination=False,entire_job_closure_still_required=True)
    try:
        yield state
        state['operation_completed']=True
        state.update(retire_idle_vctip(ctx,support,output,compiler))
    except BaseException as error:
        state['operation_error']=dict(type=type(error).__name__,message=str(error));raise
    finally:
        try:
            observed=wait_nonconsole_auxiliaries(timeout_seconds=timeout_seconds,
                observation_path=Path(output)/'compiler-auxiliary-timeout.json')
            if state['controlled_auxiliary_termination']:
                observed['all_nonconsole_auxiliaries_closed_naturally']=False
                observed['controlled_idle_vctip_exit_accounted']=True
            state['observation']=observed
        finally:
            with (Path(output)/'compiler-auxiliary-lifecycle.json').open('x',encoding='utf-8',newline='\n') as stream:
                json.dump(state,stream,sort_keys=True,indent=2,allow_nan=False);stream.write('\n')
