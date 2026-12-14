"""Retire the exact idle734 compiler helper; never compile or run a model."""
import ctypes
import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer736-source-01')
spec=importlib.util.spec_from_file_location('retire736_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_idle734_compiler_auxiliary736_retirement' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','compiler_allowed','scientific_process_mutation_allowed')) and
    P['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=600),'finite736_auxiliary_only')
ctx=support.PeerControl(736,Path(__file__),P,source_files=6)
BUILD=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-conduction734-build-01')
ID='AxoneP8ConductionPassive.CapturesFirstReferenceWithPassiveIntermediateSites'


def worker():
    value=dict(complete=False,controlled_auxiliary_termination=False,compiler_executed=False,Native_executed=False,
        original_worker_terminated=False,scientific_process_modified=False,scientific_runtime_admitted=False,full_P8_accepted=False)
    job=None;api=None
    try:
        own,_=ctx.declaration();source=support.C/'p8-peer734-source-01'
        support.need((source/'compile-conduction-passive734.py').read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer734/compile-conduction-passive734.py'),'exact734_body')
        source_record=support.read(source/'source.json')
        support.need(source_record['root_commit']=='2a288ffea04bf7c1483ed9b058a8ebac209e6e91' and
            source_record['bin_commit']=='a3bad4424191abd1072608485ff8a8c948d72325' and len(source_record['files'])==11,'original734_producer')
        support.need(support.record(source/'owned_compiler_completion.py')==dict(bytes=6453,
            sha256='2436403a166ca7327c70fcc2645a3be02dc9ea0d54ef6b149e7401a9f6d6babc'),'original_unmodified_completion_helper')
        identity=support.read(support.C/'p8-peer734-aqua3060-01/owned-job/owned-process.json')
        support.need(identity['pid']==6340 and identity['creation_filetime']=='134415263840627108' and
            identity['job_name']==r'Local\AxoneWorker-8fd1a2e8-2a89-410e-9823-6b6a905bb641','exact734_worker')
        protected={}
        plan=support.read(BUILD/'build-plan.json')
        support.need(set(plan['compile_arguments'])=={'conduction'} and plan['new_codegen_units']==1 and
            len(plan['object_inputs'])==97,'original_single_added_TU')
        for name in ('conduction-compile-result.json','link-result.json','linked-tests-result.json'):
            support.need(support.read(BUILD/name)['returncode']==0,'completed_'+name)
            protected[str(BUILD/name)]=support.record(BUILD/name)
        support.need(support.read(BUILD/'linked-inventory.json')==dict(test_ids=[ID],test_bodies_executed=False),
            'listed_only_no_test_body')
        obj=support.read(BUILD/'conduction-object.json')
        support.need(obj['compile_result']==support.read(BUILD/'conduction-compile-result.json'),'actual_compile_record')
        for row in (obj['object'],obj['source'],support.read(BUILD/'linked-executable.json')['executable']):
            expected={k:row[k] for k in ('bytes','sha256')}
            support.need(support.record(row['path'])==expected,'saved_artifact_bytes');protected[row['path']]=expected
        from Scripts.StructTrain.TimeLearner.windows_process import _Windows
        api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        opening=kernel.OpenJobObjectW;opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_wchar_p];opening.restype=ctypes.c_void_p
        op=kernel.OpenProcess;op.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];op.restype=ctypes.c_void_p
        job=opening(4,False,identity['job_name']);api.check(job)
        membership=support.load('retire736_members',OWN/'bounded_windows_job_membership.py')
        fence=support.load('retire736_fence',OWN/'windows_metadata_fence.py')
        compiler=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe')
        def actors():
            limits=api.limits(job)
            support.need(limits['flags']==8712 and limits['memory_bytes']==6*1024**3 and
                limits['maximum_processes']==16,'original734_kernel_limits')
            rows=[]
            for pid in membership.members(api,job):
                handle=op(0x1000|0x100000,False,pid);api.check(handle)
                try:rows.append(dict(pid=pid,**api.identity(handle),running=api.running(handle)))
                finally:api.close(handle)
            original=[r for r in rows if r['pid']==6340]
            support.need(len(original)==1 and original[0]['creation_filetime']==identity['creation_filetime'],'same734_worker')
            for row in rows:
                if row['pid']==6340:continue
                support.need(Path(row['executable']) in (Path(r'C:\Windows\System32\conhost.exe'),compiler.parent/'vctip.exe') and
                    int(row['creation_filetime'])>=int(identity['creation_filetime']),'no_compiler_linker_or_scientific_child')
            return rows
        before=actors();targets=[r for r in before if Path(r['executable'])==compiler.parent/'vctip.exe']
        support.need(len(targets)==1 and targets[0]['pid']==8412 and
            targets[0]['creation_filetime']=='134415264563041480','one_exact_own734_vctip')
        target=targets[0]
        def check():
            current=actors();selected=[r for r in current if r['pid']==target['pid']]
            support.need(len(selected)==1 and selected[0]['creation_filetime']==target['creation_filetime'] and
                not fence.children(target['pid']),'same_childless734_auxiliary')
            support.need(all(support.record(path)==row for path,row in protected.items()),'saved_artifacts_unchanged')
            return dict(original_Job=identity['job_name'],actors=current,protected_artifacts=protected,
                codegen_and_link_completed=True,test_bodies_executed=False,auxiliary_natural_exit_attested=False)
        receipt=fence.fence(target['pid'],target['creation_filetime'],target['executable'],check)
        value.update(complete=True,controlled_auxiliary_termination=True,retirement=receipt,
            final734_negative_closure_still_required=True,compilation_retry_allowed=False)
    except Exception:value['error']=traceback.format_exc()
    finally:
        if job and api:api.close(job)
    support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
