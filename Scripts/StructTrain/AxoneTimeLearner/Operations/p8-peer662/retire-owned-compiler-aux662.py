"""Close only idle661 vctip after two saved OBJ, never retry compilation."""
import ctypes
import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer662-source-01')
spec=importlib.util.spec_from_file_location('retire662_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_idle661_compiler_auxiliary662_retirement' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['compiler_allowed'] is P['scientific_process_mutation_allowed'] is False and
    P['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=600),'finite662_auxiliary_only')
ctx=support.PeerControl(662,Path(__file__),P,source_files=6)
BUILD=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-attachment661-build-01')


def worker():
    value=dict(complete=False,controlled_auxiliary_termination=False,compiler_executed=False,Native_executed=False,
               original_worker_terminated=False,scientific_process_modified=False,full_P8_accepted=False)
    job=None;api=None
    try:
        own,_=ctx.declaration();source=support.C/'p8-peer661-source-01'
        support.need((source/'compile-native-rewire661.py').read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer661/compile-native-rewire661.py'),'exact661_body')
        source_record=support.read(source/'source.json')
        support.need(source_record['root_commit']=='92569735dd2b294dddeb16a07c61b19a9890610a','original661_producer')
        identity=support.read(support.C/'p8-peer661-aqua3060-01/owned-job/owned-process.json')
        support.need(identity['pid']==14272 and identity['creation_filetime']=='134414981495403169' and
            identity['job_name']==r'Local\AxoneWorker-7e902ce9-5706-491b-a495-e0530b717d76','exact661_worker')
        protected={}
        for stem in ('traincal','evaluation'):
            row=support.read(BUILD/(stem+'-object.json'))
            support.need(row['compile_result']==support.read(BUILD/(stem+'-compile-result.json')) and
                         row['compile_result']['returncode']==0,'both661_TUs_successfully_compiled')
            for record in (row['object'],row['source']):
                expected={k:record[k] for k in ('bytes','sha256')}
                support.need(support.record(record['path'])==expected,'saved661_OBJ_and_source_bytes')
                protected[record['path']]=expected
        support.need(not (BUILD/'link-result.json').exists() and
                     not (BUILD/'runtime/Test_PulseLib_StorageComponents.exe').exists(),'661_prelink_metadata_refusal_only')
        from Scripts.StructTrain.TimeLearner.windows_process import _Windows
        api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        opening=kernel.OpenJobObjectW;opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_wchar_p];opening.restype=ctypes.c_void_p
        op=kernel.OpenProcess;op.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];op.restype=ctypes.c_void_p
        job=opening(4,False,identity['job_name']);api.check(job)
        membership=support.load('retire662_members',OWN/'bounded_windows_job_membership.py')
        fence=support.load('retire662_fence',OWN/'windows_metadata_fence.py')
        compiler=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin\Hostx64\x64\cl.exe')
        def actors():
            limits=api.limits(job);support.need(limits['memory_bytes']==6*1024**3 and limits['maximum_processes']==16,'661_kernel_limits')
            rows=[]
            for pid in membership.members(api,job):
                handle=op(0x1000|0x100000,False,pid);api.check(handle)
                try:rows.append(dict(pid=pid,**api.identity(handle),running=api.running(handle)))
                finally:api.close(handle)
            original=[r for r in rows if r['pid']==14272]
            support.need(len(original)==1 and original[0]['creation_filetime']==identity['creation_filetime'],'same661_worker')
            for row in rows:
                if row['pid']==14272:continue
                support.need(Path(row['executable']) in (Path(r'C:\Windows\System32\conhost.exe'),compiler.parent/'vctip.exe'),
                             'no_active_compiler_linker_or_Native_in661_Job')
            return rows
        before=actors();targets=[r for r in before if Path(r['executable'])==compiler.parent/'vctip.exe']
        support.need(len(targets)==1 and targets[0]['pid']==15668 and
                     int(targets[0]['creation_filetime'])>int(identity['creation_filetime']),'one_exact_own661_vctip')
        target=targets[0]
        def check():
            current=actors();selected=[r for r in current if r['pid']==target['pid']]
            support.need(len(selected)==1 and selected[0]['creation_filetime']==target['creation_filetime'] and
                         not fence.children(target['pid']),'same_childless661_auxiliary')
            support.need(all(support.record(path)==record for path,record in protected.items()),'both_saved_OBJ_unchanged')
            return dict(original_Job=identity['job_name'],actors=current,protected_artifacts=protected,
                        codegen_completed=True,link_not_started=True,auxiliary_natural_exit_attested=False)
        receipt=fence.fence(target['pid'],target['creation_filetime'],target['executable'],check)
        value.update(complete=True,controlled_auxiliary_termination=True,retirement=receipt,
                     final661_negative_closure_still_required=True,compilation_retry_allowed=False)
    except Exception:value['error']=traceback.format_exc()
    finally:
        if job and api:api.close(job)
    support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
