"""Retire only the exact idle653 vctip auxiliary after completed compilation/link.

This explicitly records controlled auxiliary termination. It cannot certify
natural closure of that auxiliary or admit the resulting scientific runtime.
"""
import ctypes
import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer655-source-01')
spec=importlib.util.spec_from_file_location('vctip655_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_exact_owned_vctip655_retirement' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['compiler_allowed'] is P['scientific_process_mutation_allowed'] is False and
    P['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=600),'finite655_scope')
ctx=support.PeerControl(655,Path(__file__),P,source_files=5)


def worker():
    state=dict(complete=False,controlled_auxiliary_termination=False,Native_executed=False,compiler_executed=False,
               scientific_runtime_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();observed=support.C/'p8-peer654-aqua3060-01'
        for name in ('verification.json','owner.json'):
            support.need((observed/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-observation654/'+name),'actual654_Git_receipt')
        proof=support.read(observed/'verification.json')
        support.need(proof['complete'] is True and support.natural(support.read(observed/'owner.json')),'closed654')
        targets=[r for r in proof['members'] if r['pid']==17720]
        support.need(len(targets)==1 and targets[0]['creation_filetime']=='134414956246788512' and
            Path(targets[0]['executable']).name=='vctip.exe','one_exact_owned_auxiliary')
        target=targets[0];build=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-attachment653-build-01')
        fence=support.load('vctip655_fence',OWN/'windows_metadata_fence.py')
        def check():
            records={}
            for name in ('traincal-compile-result.json','traincal-object.json','link-result.json','linked-executable.json','linked-inventory.json'):
                path=build/name
                support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                    'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-build653-startup/'+name),'exact_successful653_artifact')
                records[name]=support.ref(path)
            support.need(support.read(build/'link-result.json')['returncode']==0 and
                         support.read(build/'traincal-compile-result.json')['returncode']==0 and
                         not fence.children(17720),'completed_codegen_and_childless_auxiliary')
            for name,field in [('traincal-object.json','object'),('linked-executable.json','executable')]:
                row=support.read(build/name)[field]
                support.need(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'compiled_bytes_still_present')
            from Scripts.StructTrain.TimeLearner.windows_process import _Windows
            api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
            opening=kernel.OpenJobObjectW;opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_wchar_p];opening.restype=ctypes.c_void_p
            job=opening(4,False,proof['original653_identity']['job_name']);api.check(job)
            op=kernel.OpenProcess;op.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];op.restype=ctypes.c_void_p
            handle=None
            try:
                limits=api.limits(job);membership=support.load('vctip655_members',OWN/'bounded_windows_job_membership.py')
                support.need(limits['memory_bytes']==6*1024**3 and limits['maximum_processes']==16 and
                    set(membership.members(api,job))=={12016,10504,17720},'no_active_compiler_linker_or_Native_in653_Job')
                handle=op(0x1000|0x100000,False,17720);api.check(handle)
                identity=api.identity(handle);belongs=api.W.BOOL();api.check(api.in_job(handle,job,ctypes.byref(belongs)))
                support.need(bool(belongs.value) and identity['creation_filetime']==target['creation_filetime'] and
                    identity['executable']==target['executable'],'exact_auxiliary_in_original653_Job')
            finally:
                if handle:api.close(handle)
                api.close(job)
            return dict(completed_artifacts=records,original_Job_membership_verified=True,
                        no_active_codegen_or_scientific_child=True,auxiliary_natural_exit_attested=False)
        receipt=fence.fence(17720,target['creation_filetime'],target['executable'],check)
        state.update(complete=True,controlled_auxiliary_termination=True,retirement=receipt,
                     original653_controller_terminated=False,old_scientific_processes_modified=False,
                     final653_closure_and_independent_artifact_admission_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    support.save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
