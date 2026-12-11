"""Supply the immutable compiled fixture path on MINIPC; no Native/model.

The legacy name is an explicit junction to the qualified fd tree, not a claim
that a separate686 execution SDK or its old Python backend has been deployed.
"""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer579-source-01')
spec=importlib.util.spec_from_file_location('P8_peer579_support',OWN/'p8_peer_control_support.py')
s=importlib.util.module_from_spec(spec);sys.modules[spec.name]=s;spec.loader.exec_module(s)
MIB,GIB=s.MIB,s.GIB
ALIAS=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
BIN='e079fc8d44b29ae2434548ba9eafe65a06f2b8a9'
PREFIX='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
FIXTURES=('P1/recovery-selected-profile-v1.json','P1/recovery-alternative-profile-v1.json',
    'protocols/P1-recovery-followup-bursts-v1.json','protocols/P1-recovery-alternative-screen-v1.json',
    'protocols/P1-recovery-alternative-confirmation-v1.json','protocols/P1-recovery-convergence-v1.json')
POLICY=dict(kind='axone_P8_peer579_compiled_fixture_alias',schema_version=1,node='MINIPC',
    compiled_root_alias=str(ALIAS),target=str(s.SDK),execution_SDK_root=s.SDK_ROOT,Bin_head=BIN,
    fixtures=list(FIXTURES),requires_fresh_alias=True,original_686_commit_attested=False,
    offline578_proof=dict(bytes=811,sha256='2b03eacc78810a6224a1efc86f1c20679149de36326f7189c40b328e0d8a628a'),
    source578_root='7f9d385adea05225805f95126baea61636a78031',
    Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,new_reservations_allowed=False,
    global_CRT_or_debugger_changes_allowed=False,existing_SDK_mutation_allowed=False,
    numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800))
ctx=s.PeerControl(579,Path(__file__),POLICY,source_files=5)


def accepted_offline():
    for candidate in (r'Y:\Nmsdk-AxoneTimeLearner-Data',r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data'):
        root=Path(candidate)
        try:
            if s.record(root/'archive.root.json')!=dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'):continue
        except OSError:continue
        base=root/'Reviews/p8-offline578-raw-01';v=s.read(base/'verification.json');closed=s.read(base/'owner.json')
        s.need(s.record(base/'verification.json')==POLICY['offline578_proof'] and v['complete'] is True and
            v['Native_executed'] is v['models_executed'] is v['existing_process_attached'] is False and
            v['producer_root']==POLICY['source578_root'] and v['debugger_returncode']==0 and
            v['original_dump_unchanged'] is v['SDK_unchanged'] is True and
            closed==s.read(base/'owned-job/result.json') and s.natural(closed) and
            closed['process_times']['creation_filetime']=='134414530432525635' and
            closed['process_times']['exit_filetime']=='134414530529232397' and closed['job_name']==
            'Local\\AxoneWorker-2ada5b93-b7cf-4853-b000-88e5b747dcdc','actual_closed578_offline_reading')
        log=Path(v['debugger_output']['path'])
        transported=base/log.name
        s.need(s.record(transported)=={k:v['debugger_output'][k] for k in ('bytes','sha256')} and
            b'axone_followup_input_file' in transported.read_bytes() and
            b'.?AVruntime_error@std@@' in transported.read_bytes(),'actual_object_message_and_RTTI')
        return s.ref(base/'verification.json')
    raise ValueError('P8_peer579_shared_offline578_unavailable')


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration();basis=accepted_offline()
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before=source_closure(s.SDK);s.need(before['root']['head']==s.SDK_ROOT and before['Bin']['head']==BIN and
            not ALIAS.exists() and not ALIAS.is_symlink() and not ALIAS.is_junction(),'fresh_explicit_compiled_root_alias')
        rows=[]
        for name in FIXTURES:
            path=s.SDK/'Bin'/PREFIX/name;raw=ctx.blob(s.SDK/'Bin',BIN,PREFIX+name)
            s.need(path.read_bytes()==raw,'exact_P1_dependency_Git_blob')
            rows.append(dict(workspace_path=PREFIX+name,source=s.ref(path)))
        helper=OWN/'Create-CompiledFixtureAlias579.ps1'
        done=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(helper)],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60,creationflags=0x08000000)
        s.need(len(done.stdout)+len(done.stderr)<=MIB,'bounded_alias_metadata')
        for suffix,raw in [('stdout.log',done.stdout),('stderr.log',done.stderr)]:
            with (ctx.out/('create-alias-'+suffix)).open('xb') as stream:stream.write(raw)
        s.need(done.returncode==0 and ALIAS.is_junction() and ALIAS.resolve(strict=True)==s.SDK.resolve(strict=True),
            'actual_declared_junction_to_qualified_tree')
        for row in rows:
            path=ALIAS/'Bin'/row['workspace_path'];source=Path(row['source']['path'])
            s.need(os.path.samefile(path,source) and s.record(path)==s.record(source),'same_immutable_fixture_through_legacy_path')
            row['compiled_path']=str(path)
        s.need(source_closure(s.SDK)==before,'unchanged_qualified_execution_SDK')
        binding=s.save(ctx.out/'fixture-alias.json',dict(complete=True,path=str(ALIAS),target=str(s.SDK),
            canonical_target=str(ALIAS.resolve(strict=True)),source_closure=before,fixtures=rows,
            compiled_fixture_path_only=True,original_686_commit_attested=False,
            execution_SDK=str(s.SDK),execution_SDK_root=s.SDK_ROOT,original578=basis))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],fixture_binding=binding,
            SDK_unchanged=True,alias_created=True,global_CRT_changed=False,normal_Native_control_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;s.save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
