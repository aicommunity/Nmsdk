"""Read only the retained own577 process dump on .15; never launch a model."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer578-source-01')
spec=importlib.util.spec_from_file_location('P8_peer578_support',OWN/'p8_peer_control_support.py')
s=importlib.util.module_from_spec(spec);sys.modules[spec.name]=s;spec.loader.exec_module(s)
MIB,GIB=s.MIB,s.GIB
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
HEAVY=D/'Reviews/p8-cpp577-diagnostic-heavy-01'
DUMP=HEAVY/'startup-exception.dmp'
CDB=Path(r'C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe')
BASE=D/'Reviews/p8-longwall-runtime519-01'
POLICY=dict(kind='axone_P8_peer578_offline_own_startup_dump',schema_version=1,node='AQUA3060',
    actual_parent_root='39e371e65502219d311088dc6943ebdb36584526',
    actual_parent_bin='291f50e9981cef18038bf3589b7191d3853fbf0c',
    original577_proof=dict(bytes=1182,sha256='8a3d563b75413d67c2cf201ce65e35a0ae030a5b6211f038460dd176dfd69781'),
    dump=dict(bytes=93431048,sha256='085e88d833c2da5a8d94a7362d45c4ed322cdbb28092dcbb087fb8773f67b859'),
    retention=dict(bytes=760,sha256='44a3ea03dbf43628012a8a2160ac36557b51137601679b2569135cb39b5673a3'),
    debugger=dict(bytes=177672,sha256='ca102877214d4fb6340758a10bb649a1cbdd3bb68689ee7c05302c7e39186a28'),
    exception_code='e06d7363',exception_object='0x0000002d0a2feb50',
    throw_info='0x00007ff67ff6f2e8',exception_image_base='0x00007ff67e170000',
    Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,new_reservations_allowed=False,
    existing_process_attachment_allowed=False,global_debugger_or_registry_changes_allowed=False,
    maximum_debugger_wall_seconds=120,maximum_log_bytes=8*MIB,
    numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=600))
ctx=s.PeerControl(578,Path(__file__),POLICY,source_files=4)


def worker():
    state=dict(complete=False,finished=False,models_executed=False,Native_executed=False,compiler_executed=False,
        existing_process_attached=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration();s.need(s.record(CDB)==p['debugger'] and s.record(DUMP)==p['dump'] and
            s.record(HEAVY/'retention.json')==p['retention'],'exact_debugger_and_retained_own_dump')
        retained=s.read(HEAVY/'retention.json')
        s.need(retained['complete'] is True and retained['Native_reexecuted'] is False and retained['path']==str(DUMP) and
            retained['original_owner_and_verification_not_rewritten'] is True,'original_failed577_not_reclassified')
        negative=D/'Reviews/p8-diagnostic577-raw-01'
        s.need(s.record(negative/'verification.json')==p['original577_proof'],'exact_original577_failure')
        owner=s.read(negative/'owner.json');result=s.read(negative/'owned-job/result.json')
        s.need(owner==result and owner['execution']=='process_error' and owner['returncode']==1 and
            owner['validity']=='valid' and owner['all_processes_closed'] is True and owner['descendants_terminated'] is False and
            owner['process_times']['creation_filetime']=='134414499898145654' and
            owner['process_times']['exit_filetime']=='134414499999755254' and owner['job_name']==
            'Local\\AxoneWorker-bc6a2b4f-c3c0-4059-ac7d-9827e2d9d835','actual_closed577_before_offline_reading')
        with DUMP.open('rb') as stream:s.need(stream.read(4)==b'MDMP','real_retained_minidump')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        manifest=s.read(BASE/'runtime.json');verify_runtime(manifest);closure=source_closure(s.SDK)
        s.need(s.record(BASE/'runtime.json')==dict(bytes=16368,sha256='ff1be4cd886b7d9f4dfc6925dde37a65396b7bd7c5db875345565fa0f939fc80'),
            'exact_519_images_for_offline_symbol_resolution')
        symbols=ctx.out/'empty-symbols';symbols.mkdir()
        obj=p['exception_object'];base=p['exception_image_base'];throw=p['throw_info']
        commands=('.echo AX578_OFFLINE_EXCEPTION; .exr -1; .ecxr; kb; '+
            '.echo AX578_EXCEPTION_OBJECT; dq '+obj+' L8; da poi('+obj+'+0x8) L100; da poi('+obj+'+0x10) L100; '+
            '.echo AX578_THROW_TYPE; r @$t0='+base+'; r @$t1='+throw+'; r @$t2=@$t0+dwo(@$t1+0xc); '+
            'dd @$t2 L8; r @$t3=@$t0+dwo(@$t2+0x4); dd @$t3 L8; '+
            'r @$t4=@$t0+dwo(@$t3+0x4); da @$t4+0x10 L100; q')
        args=[str(CDB),'-z',str(DUMP),'-y',str(symbols),'-i',str(BASE/'runtime'),'-c',commands]
        environment=dict(os.environ);environment.update(_NT_SYMBOL_PATH=str(symbols),_NT_ALT_SYMBOL_PATH='')
        s.save(ctx.out/'offline-request.json',dict(arguments=args,cwd=str(ctx.out),dump=s.ref(DUMP),
            retention=s.ref(HEAVY/'retention.json'),debugger=s.ref(CDB),Native_allowed=False,
            only_dump_pseudo_registers_and_dump_memory_read=True,no_live_target=True))
        start=time.monotonic();stopped=False
        with (ctx.out/'debugger-stdout.log').open('xb') as output,(ctx.out/'debugger-stderr.log').open('xb') as errors:
            child=subprocess.Popen(args,cwd=ctx.out,env=environment,stdout=output,stderr=errors,
                stdin=subprocess.DEVNULL,creationflags=0x08000000)
            try:
                while child.poll() is None:
                    s.need(time.monotonic()-start<=p['maximum_debugger_wall_seconds'],'offline_debugger_wall')
                    s.need(sum((ctx.out/name).stat().st_size for name in ('debugger-stdout.log','debugger-stderr.log'))<=p['maximum_log_bytes'],
                        'offline_output_bound');time.sleep(.25)
            finally:
                if child.poll() is None:child.terminate();stopped=True;child.wait(timeout=10)
        s.need(s.record(DUMP)==p['dump'] and s.record(HEAVY/'retention.json')==p['retention'] and
            source_closure(s.SDK)==closure,'unchanged_dump_retention_and_SDK');verify_runtime(manifest)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            debugger_returncode=child.returncode,debugger_forced_stop=stopped,original_dump_unchanged=True,SDK_unchanged=True,
            debugger_output=s.ref(ctx.out/'debugger-stdout.log'),startup_cause_interpretation_attested=False,
            new_Native_processes=0,diagnostic_only=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;s.save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
