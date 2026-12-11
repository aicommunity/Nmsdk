"""Independently read closed580 with its fixture binding; no Native replay."""
import importlib.util
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OWN=C/'p8-peer581-source-01'
spec=importlib.util.spec_from_file_location('P8_peer581_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
PeerControl,need,record,ref,read,save,load,natural=(getattr(support,n) for n in ('PeerControl','need','record','ref','read','save','load','natural'))
SDK=support.SDK;MIB,GIB=support.MIB,support.GIB
PRIMARY=C/'p8-peer580-minipc-01'
ROOT580='e497a1e49c69e1d34bfaad0c5e932502f6baba6c'
BIN580='2610b10077cd6c11ea4069161925416a29e3f01c'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneArborEvaluationDecoder.PreservesM4BitsAndPrimaryProjection'
POLICY=dict(kind='axone_P8_peer581_runtime_reading',schema_version=1,node='MINIPC',
    actual_parent_root=ROOT580,expected_runtime_fingerprint=FP,
    expected_owner=dict(pid=11812,creation_filetime='134414543903266255',exit_filetime='134414544110520159',
        job='Local\\AxoneWorker-59546c8b-ae51-46d3-9ca7-c7f8d6bafef0'),
    expected_Native=dict(pid=1420,creation_filetime='134414543999033435',exit_filetime='134414544029811445',
        job='Local\\TimeLearner-0d24207f-b27b-4ee6-be7d-d18e97c5dfdc'),
    Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,
    numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800))
ctx=PeerControl(581,Path(__file__),POLICY,source_files=4)


def actor(directory,expected,*,memory,processes,wall):
    closed,identity,request=[read(directory/n) for n in ('result.json','owned-process.json','request.json')]
    need(natural(closed) and identity['pid']==expected['pid'] and identity['creation_filetime']==
        closed['process_times']['creation_filetime']==expected['creation_filetime'] and
        closed['process_times']['exit_filetime']==expected['exit_filetime'] and
        identity['job_name']==request['job_name']==closed['job_name']==expected['job'] and
        identity['suspended_until_limits_applied'] is True,'exact_closed_actual_actor')
    need(request['memory_bytes']==memory and request['maximum_processes']==processes and
        request['maximum_wall_seconds']==wall,'exact_actual_request')
    for name in ('limits-before-exec.json','limits-after.json'):
        value=read(directory/name);need(value['flags']==8712 and value['memory_bytes']==memory and
            value['maximum_processes']==processes and value['peak_job_memory_bytes']<=memory,'actual_kernel_limits')
    return closed,identity,request


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,new_claims_created=False,
        numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration();parent_own=C/'p8-peer580-source-01'
        path=parent_own/'prepare-minipc-runtime580.py'
        need(path.read_bytes()==ctx.blob(parent_own/'git-receiver',ROOT580,
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer580/prepare-minipc-runtime580.py'),'actual_qualified580_source')
        parent=load('P8_peer581_parent580',path)
        # This separately loaded helper instance writes declaration logs to our
        # own subdirectory; no original580 code, SDK or runtime is changed.
        parent.OUT=ctx.out/'parent-source-reading';parent.OUT.mkdir(exist_ok=False)
        parent_source,_=parent.declaration();need(parent_source['root_commit']==ROOT580 and parent_source['bin_commit']==BIN580,'parent_declared_commit_pair')
        root,base,transport=parent.shared_basis();old=read(base/'runtime.json');manifest=read(PRIMARY/'runtime.json')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
        proof=read(PRIMARY/'verification.json')
        fixtures=parent.fixture_basis()
        need(manifest['compiled_fixture_context']==proof['compiled_fixture_context']==fixtures,
            'actual_runtime_and_closed_proof_bind_verified_compiled_fixture_context')
        need(record(PRIMARY/'verification.json')==dict(bytes=3086,sha256='2ee8cff4e337080f9af38317560a480521d93d3b5eb483ab5032754619cd9528') and
            proof['complete'] is proof['finished'] is proof['actual_pure_Native_smoke_passed'] is proof['Native_executed'] is True and
            proof['producer_root']==ROOT580 and proof['producer_bin']==BIN580 and proof['copied_assets']==20 and
            proof['models_executed'] is proof['compiler_executed'] is proof['Train_executed'] is proof['Cal_executed'] is
            proof['Test_executed'] is proof['numerical_equivalence_attested'] is proof['scientific_dispatch_admitted'] is False,'exact_actual580_proof')
        owner,_,_=actor(PRIMARY/'owned-job',p['expected_owner'],memory=2*GIB,processes=16,wall=1800)
        need(owner==read(PRIMARY/'owner.json'),'same_closed_controller_result')
        process=PRIMARY/'native-gate/process';native,identity,request=actor(process,p['expected_Native'],memory=512*MIB,processes=4,wall=108000)
        need(native['cooperative_capture']=='completed' and native['runtime_provenance']=='loaded_files_captured' and
            native==read(PRIMARY/'smoke-result.json')['process'],'exact_closed_pure_Native')
        closure=source_closure(SDK);need(closure==manifest['source_closure']==proof['source_closure']==old['source_closure'] and len(closure)==8,'exact_clean_SDK')
        verify_runtime(manifest);need(runtime_content_identity(manifest)==old['runtime_identity']==manifest['runtime_identity'] and
            digest_json(manifest['runtime_identity'])==manifest['runtime_fingerprint']==FP and
            manifest['build_flags']==old['build_flags'],'same_semantic_identity_and_basis_flags')
        runtime=PRIMARY/'runtime';rows=[manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]
        need(len(rows)==20 and {v.name for v in runtime.iterdir()}=={Path(r['path']).name for r in rows},'exact_copied_runtime_namespace')
        assets={Path(r['path']).name:r for r in [old['executable'],old['app_ini'],*old['resolved_libraries'],*old['runtime_auxiliary_files'].values()]}
        for row in rows:
            path=Path(row['path']);original=assets[path.name]
            need(path.parent==runtime and file_record(path)==row and record(path)==record(base/'runtime'/path.name)==
                dict(bytes=original['size'],sha256=original['sha256']),'every_runtime_asset_byte_equal')
        compiler=Path(manifest['compiler']['path'])
        need(compiler==PRIMARY/'compiler-provenance/cl.exe' and record(compiler)==record(transport/'compiler-cl.exe')==
            dict(bytes=old['compiler']['size'],sha256=old['compiler']['sha256']),'copied_compiler_provenance_only')
        need(request['runtime']==manifest and request['arguments']==['--gtest_filter='+ID,
            '--gtest_output=xml:'+str(PRIMARY/'native-gate/native.xml'),'--timelearner-capture-directory',str(process)],'exact_pure_Native_arguments')
        spec=read(PRIMARY/'gate-specification.json');gate=read(PRIMARY/'native-gate/result.json')
        need(spec['schema_version']==7 and spec['expected_test_ids']==[ID] and spec['artifact_directories']=={} and
            spec['source_root']==str(SDK) and spec['maximum_wall_seconds']==108000 and
            gate['validity']=='valid' and gate['assertion_status']=='passed' and
            audit_junit(PRIMARY/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'single_actual_passing_pure_decoder')
        ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=identity['pid'],creation_filetime=identity['creation_filetime'])
        need(read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),
            'exact_late_kernel_bound_capture_handshake')
        mappings,boundary=read(process/'loaded-files.json'),read(process/'boundary-loaded-files.json')
        need(type(mappings) is list and type(boundary) is list and len(mappings)==native['observed_module_files'] and
            1<=len(boundary)<=len(mappings)<=128 and read(process/'partial-loaded-files.json')==mappings,'actual_terminal_native_mappings')
        declared={Path(v['path']).name.casefold():v for v in [manifest['executable'],*manifest['resolved_libraries']]};known=[];other=[]
        for row in mappings:
            need(file_record(Path(row['path']))==row,'actual_mapped_file_bytes');key=Path(row['path']).name.casefold()
            if key in declared:
                need(os.path.samefile(row['path'],declared[key]['path']) and row['size']==declared[key]['size'] and
                    row['sha256']==declared[key]['sha256'],'loaded_private_declared_code_bytes');known.append(row)
            else:other.append(row)
        need(all(row in mappings for row in boundary) and any(os.path.samefile(row['path'],manifest['executable']['path']) for row in boundary),
            'actual_executable_in_boundary_and_boundary_subset')
        save(ctx.out/'runtime-reading.json',dict(complete=True,runtime=ref(PRIMARY/'runtime.json'),deployment=ref(PRIMARY/'deployment.json'),
            basis=ref(base/'runtime.json'),runtime_fingerprint=FP,source_closure=closure,assets=20,
            same_INI_and_semantic_flags_and_compiler_bytes=True,actual_closed_owner=owner,actual_closed_Native=native,
            actual_known_code_mappings=known,other_actual_mappings=other,observed_files=len(mappings),boundary_files=len(boundary),
            mappings_are_point_in_time_or_poll_set_not_lifetime_closure=True,Native_replayed=False,
            compiled_fixture_context=fixtures,
            numerical_equivalence_attested=False,scientific_dispatch_admitted=False))
        need(source_closure(SDK)==closure and parent.fixture_basis()==fixtures,'unchanged_SDK_and_fixture_context_after_reading');verify_runtime(manifest)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],runtime_fingerprint=FP,
            actual_closed_actors=2,actual_runtime_files=20,actual_observed_module_files=len(mappings),runtime_reading=ref(ctx.out/'runtime-reading.json'),
            peer_runtime_qualified=True,numerical_admission_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
