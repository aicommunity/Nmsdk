"""One owned CDB startup diagnostic of the pure decoder, never science.

No attachment to existing processes, global debugger settings, installation,
compiler, training, calibration, evaluation, reservation or physical claim.
"""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer577-source-01')
spec=importlib.util.spec_from_file_location('P8_peer577_support',OWN/'p8_peer_control_support.py')
s=importlib.util.module_from_spec(spec);sys.modules[spec.name]=s;spec.loader.exec_module(s)
MIB,GIB=s.MIB,s.GIB
PRIMARY=s.C/'p8-peer574-minipc-01'
CDB=Path(r'C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe')
ID='AxoneArborEvaluationDecoder.PreservesM4BitsAndPrimaryProjection'
POLICY=dict(kind='axone_P8_peer577_owned_startup_diagnostic',schema_version=1,node='MINIPC',
 actual_parent_root='0926add9a4cba770d68fbfa224afdef7d84a30b0',
 actual_parent_bin='43b8af08d5d283bc127c358ffbf0f8d5765f707e',
 closed574_proof=dict(bytes=1224,sha256='bdfe702fd230e4602b684796b96d8c0413b0e9401109a816dec7f31e1cbdc06e'),
 debugger=dict(bytes=177672,sha256='ca102877214d4fb6340758a10bb649a1cbdd3bb68689ee7c05302c7e39186a28'),
 expected_runtime_fingerprint='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c',
 pure_Native_ID=ID,diagnostic_only=True,new_pure_decoder_invocations=1,
 existing_process_attachment_allowed=False,global_debugger_or_registry_changes_allowed=False,
 compiler_allowed=False,models_allowed=False,Train_allowed=False,Cal_allowed=False,Test_allowed=False,
 Native_allowed=True,scientific_Native_allowed=False,new_claims_allowed=False,new_reservations_allowed=False,
 debugger_may_terminate_its_own_child_at_captured_exception=True,
 cooperative_runtime_capture_and_normal_gate_admission_attested=False,
 maximum_debugger_wall_seconds=180,maximum_log_bytes=8*MIB,
 maximum_dump_bytes=256*MIB,heavy_relative_directory='Reviews/p8-cpp577-diagnostic-heavy-01',
 heavy_dump_only_in_identified_15E=True,capture_first_CPP_and_fast_fail=True,
 numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False,
 limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=900))
ctx=s.PeerControl(577,Path(__file__),POLICY,source_files=4)


def failure_basis():
    proof=s.read(PRIMARY/'verification.json');owner=s.read(PRIMARY/'owner.json')
    native=s.read(PRIMARY/'native-gate/process/result.json')
    s.need(s.record(PRIMARY/'verification.json')==POLICY['closed574_proof'] and
        proof['complete'] is False and proof['finished'] is True and proof['Native_launch_consumed'] is True and
        proof['scientific_dispatch_admitted'] is False,'exact_original_failed_proof')
    original_own=s.C/'p8-peer574-source-01';source=s.read(original_own/'source.json')
    s.need(source['root_commit']==POLICY['actual_parent_root'] and source['bin_commit']==POLICY['actual_parent_bin'] and
        len(source['files'])==3,'exact_original574_source_pair')
    for row in source['files']:
        s.need((original_own/row['name']).read_bytes()==ctx.blob(original_own/'git-receiver',
            source['root_commit'],row['workspace_path']),'every_original574_source_blob')
    s.need((original_own/'protocol.json').read_bytes()==ctx.blob(original_own/'git-receiver/Bin',
        source['bin_commit'],source['policy_workspace_path']),'original574_protocol_blob')
    s.need(proof['Native_executed'] is True and proof['models_executed'] is proof['Train_executed'] is
        proof['Cal_executed'] is proof['Test_executed'] is False,'original_non_scientific_scope')
    s.need(owner==s.read(PRIMARY/'owned-job/result.json') and owner['execution']=='process_error' and
        owner['returncode']==1 and owner['validity']=='valid' and owner['all_processes_closed'] is True and
        owner['descendants_terminated'] is False and owner['process_times']['creation_filetime']=='134414484490977162' and
        owner['process_times']['exit_filetime']=='134414485061687519' and owner['job_name']==
        'Local\\AxoneWorker-a246fc27-26c9-48ef-ad33-ba9f006d39d4','original_whole574_owner_closed')
    s.need(native['returncode']==3221226505 and native['validity']=='provenance_missing' and
        native['reason']=='windows_cooperative_capture_not_ready' and native['all_processes_closed'] is True and
        native['descendants_terminated'] is False and native['process_times']['creation_filetime']=='134414484631346258' and
        native['process_times']['exit_filetime']=='134414485036768302' and native['job_name']==
        'Local\\TimeLearner-562f155b-f242-45bb-b805-a4a3fac5dfa4','original_failed574_Native_closed')
    refused=s.C/'p8-peer575-minipc-01'
    s.need(s.record(refused/'verification.json')==dict(bytes=1711,sha256='54284198784bf39c392d141998a104a1791afbd8c3ea380870d42b19f518b175'),
        'exact_closed575_before_debugger_creation_refusal')
    report=s.read(refused/'verification.json');closed=s.read(refused/'owner.json')
    s.need(report['complete'] is False and 'TypeError: environment can only contain strings' in report['error'] and
        closed==s.read(refused/'owned-job/result.json') and closed['execution']=='process_error' and closed['validity']=='valid' and
        closed['returncode']==1 and closed['all_processes_closed'] is True and closed['descendants_terminated'] is False and
        closed['process_times']['creation_filetime']=='134414491976630119' and
        closed['process_times']['exit_filetime']=='134414492012595864' and closed['job_name']==
        'Local\\AxoneWorker-ec51236f-913c-4c30-a715-7289b5cb0fd7','actual_closed575_creation_failure')
    observed=s.C/'p8-peer576-minipc-01';observation=s.read(observed/'verification.json');closed=s.read(observed/'owner.json')
    s.need(s.record(observed/'verification.json')==dict(bytes=903,sha256='84d83b74aef2f86f98edcb660c1aac760c5a2758e6793e0df250a461aa14658a') and
        observation['complete'] is observation['debugger_started'] is observation['original574_unchanged'] is True and
        observation['startup_cause_interpretation_attested'] is observation['normal_Native_admission'] is False and
        closed==s.read(observed/'owned-job/result.json') and s.natural(closed) and
        closed['process_times']['creation_filetime']=='134414494615757545' and
        closed['process_times']['exit_filetime']=='134414494680180675' and closed['job_name']==
        'Local\\AxoneWorker-1f7b0972-8f00-425b-b852-d4c3a7d55d32','exact_closed576_CPP_observation')
    return dict(owner=s.ref(PRIMARY/'owner.json'),native=s.ref(PRIMARY/'native-gate/process/result.json'),
        verification=s.ref(PRIMARY/'verification.json'))


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Train_executed=False,
        Cal_executed=False,Test_executed=False,debugger_started=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration();basis=failure_basis();s.need(s.record(CDB)==p['debugger'],'exact_existing_debugger')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        manifest=s.read(PRIMARY/'runtime.json');verify_runtime(manifest)
        closure=source_closure(s.SDK);s.need(closure==manifest['source_closure'] and
            manifest['runtime_fingerprint']==p['expected_runtime_fingerprint'],'exact_clean_scientific_runtime_basis')
        original={str(v.relative_to(PRIMARY)):s.record(v) for v in PRIMARY.rglob('*') if v.is_file()}
        symbol=ctx.out/'empty-symbols';symbol.mkdir()
        shared=None
        for value in (r'Y:\Nmsdk-AxoneTimeLearner-Data',r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data'):
            try:
                candidate=Path(value)
                if s.record(candidate/'archive.root.json')==dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4') and s.read(candidate/'archive.root.json')['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154':
                    shared=candidate;break
            except OSError:pass
        s.need(shared is not None,'identified_shared_15E_for_dump')
        heavy=shared/p['heavy_relative_directory'];heavy.mkdir(exist_ok=False);dump=heavy/'startup-exception.dmp'
        fault='.echo AX577_CAPTURED_EXCEPTION; .exr -1; .ecxr; kb; lm; .dump /ma '+str(dump)+'; q'
        commands='.echo AX577_INITIAL_STOP; .exr -1; kb; lm; sxe -c "'+fault+'" 0xc0000409; sxe -c "'+fault+'" eh; g'
        args=[str(CDB),'-G','-xe','0xc0000409','-y',str(symbol),'-c',commands,
            manifest['executable']['path'],'--gtest_filter='+ID,'--gtest_output=xml:'+str(ctx.out/'diagnostic-native.xml')]
        environment=dict(os.environ)
        for key,value in manifest['loader_environment'].items():
            if value is None:environment.pop(key,None)
            else:s.need(type(key) is str and type(value) is str,'string_environment_or_explicit_unset');environment[key]=value
        environment.update(_NT_SYMBOL_PATH=str(symbol),_NT_ALT_SYMBOL_PATH='')
        # Never attach by PID/name. CDB creates exactly its own declared child.
        s.save(ctx.out/'debugger-request.json',dict(arguments=args,cwd=str(ctx.out),debugger=s.ref(CDB),
            runtime=s.ref(PRIMARY/'runtime.json'),cooperative_capture=False,diagnostic_only=True,
            normal_Native_gate_admission=False,original_failure=basis))
        start=time.monotonic();state['debugger_creation_attempted']=True;stopped=False
        with (ctx.out/'debugger-stdout.log').open('xb') as output,(ctx.out/'debugger-stderr.log').open('xb') as errors:
            child=subprocess.Popen(args,cwd=ctx.out,env=environment,stdout=output,stderr=errors,
                stdin=subprocess.DEVNULL,creationflags=0x08000000)
            state['debugger_started']=True
            try:
                while child.poll() is None:
                    s.need(time.monotonic()-start<=p['maximum_debugger_wall_seconds'],'debugger_wall_bound')
                    s.need(sum((ctx.out/name).stat().st_size for name in ('debugger-stdout.log','debugger-stderr.log'))<=p['maximum_log_bytes'],
                        'debugger_output_bound');time.sleep(.25)
                    s.need(not dump.exists() or dump.stat().st_size<=p['maximum_dump_bytes'],'dump_output_bound')
            finally:
                if child.poll() is None:child.terminate();stopped=True;child.wait(timeout=10)
        verify_runtime(manifest)
        s.need(source_closure(s.SDK)==closure and original==
            {str(v.relative_to(PRIMARY)):s.record(v) for v in PRIMARY.rglob('*') if v.is_file()},'unchanged574_and_SDK')
        s.need(dump.is_file() and 0<dump.stat().st_size<=p['maximum_dump_bytes'] and
            b'AX577_CAPTURED_EXCEPTION' in (ctx.out/'debugger-stdout.log').read_bytes(),'actual_exception_and_dump_captured')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            debugger_returncode=child.returncode,debugger_forced_stop=stopped,original574_unchanged=True,SDK_unchanged=True,
            debugger_output=s.ref(ctx.out/'debugger-stdout.log'),diagnostic_only=True,
            heavy_dump=s.ref(dump),dump_in_15E=True,
            startup_cause_interpretation_attested=False,normal_Native_admission=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;s.save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
