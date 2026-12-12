"""Project independently audited755/756 payload; pure decoder only, no D4 body."""
import copy
import importlib.util
from pathlib import Path
import shutil
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer757-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01';FIXTURE=C.parent/'nmsdk-axone-sdks/686dbaf1'
spec=importlib.util.spec_from_file_location('conduction737_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
support.need(P['kind']=='axone_P8_detached_leaf757_runtime_candidate' and P['node']=='AQUA3060' and
    P['Native_pure_decoder_allowed'] is True and P['models_allowed'] is P['compiler_allowed'] is P['scientific_dispatch_admitted'] is False and
    P['declared_native_wall_seconds']==3600 and P['smoke_guard_wall_seconds']==180 and
    P['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800),'finite737_projection_and_pure_decoder_only')
ctx=support.PeerControl(757,Path(__file__),P,source_files=5)
OUT=D/'Reviews/p8-detached-leaf757-runtime-candidate-01'
BASE=D/'Reviews/p8-detached-leaf756-runtime-admission-01'
ID='AxoneArborEvaluationDecoder.PreservesM4BitsAndPrimaryProjection'



def worker():
    value=dict(complete=False,models_executed=False,compiler_executed=False,new_scientific_claim_created=False,
               numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    guard=None
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for name in ('verification.json','owner.json','runtime.json'):
            path=(C/'p8-peer756-aqua3060-01'/name) if name!='runtime.json' else BASE/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-admission756/'+name),'exact756_'+name)
        audited=support.read(C/'p8-peer756-aqua3060-01/verification.json')
        support.need(support.natural(support.read(C/'p8-peer756-aqua3060-01/owner.json')) and
            audited['complete'] is audited['original755_complete'] is audited['independent_artifact_audit'] is True and
            audited['scientific_runtime_admitted'] is False and
            audited['test_id']=='AxoneP8LeafReplay.SavedBoundaryStreamsOnDetachedLeaf',
            'closed756_audited_exact_leaf_payload')
        sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner import windows_process,native_gate
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
        from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
        support.need(Path(windows_process.__file__).resolve()==(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py').resolve() and
            Path(native_gate.__file__).resolve()==(SDK/'Scripts/StructTrain/TimeLearner/native_gate.py').resolve(),'actual_qualified_longwall_modules')
        old=support.read(BASE/'runtime.json');verify_runtime(old);OLD_FP=old['runtime_fingerprint']
        support.need(OLD_FP==audited['runtime_fingerprint'] and source_closure(FIXTURE)==old['source_closure'] and
            old['build_flags']['control_source_root']=='d9fef1707e19f8fab3fb82259882d7b508fdad51' and
            old['build_flags']['independent_artifact_audit']=='true','unchanged_audited_leaf_payload_and_fixture_SDK')
        accepted=support.read(D/'Reviews/p8-longwall-runtime519-01/runtime.json');verify_runtime(accepted)
        closure=source_closure(SDK)
        support.need(closure==accepted['source_closure'] and closure['root']['head']=='fd6950fad4623217ed9661ad6aca8c5d676f0c8e' and
            all(closure[k]==row for k,row in old['source_closure'].items() if k!='root'),'same_qualified_backend_and_seven_submodules')
        flags=accepted['build_flags'];support.need(flags['windows_maximum_wall_seconds']=='604800' and flags['windows_wall_budget_policy']=='bounded_7day_v1','qualified_seven_day_policy')
        resources=support.load('conduction737_resources',OWN/'p8_local_cohort_dispatch.py').resources
        support.need(resources()['available_physical_bytes']>=4*GIB and shutil.disk_usage(D).free>=265*GIB,'actual_resources_and_old_grants')
        runtime=OUT/'runtime';runtime.mkdir();rows=[old['executable'],old['app_ini'],*old['resolved_libraries'],*old['runtime_auxiliary_files'].values()]
        support.need(len(rows)==len({Path(row['path']).name for row in rows})==20,'exact_twenty_assets')
        protected={}
        for row in rows:
            path=Path(row['path']);expected=dict(bytes=row['size'],sha256=row['sha256'])
            support.need(support.record(path)==expected,'original_fixed_asset');protected[str(path)]=expected
            target=runtime/path.name;shutil.copyfile(path,target);support.need(support.record(target)==expected,'unchanged_payload_INI_and_DLL_copy')
        manifest=copy.deepcopy(old);manifest.update(source_closure=closure,windows_source_root=str(SDK),
            executable=file_record(runtime/Path(old['executable']['path']).name),app_ini=file_record(runtime/Path(old['app_ini']['path']).name),
            resolved_libraries=[file_record(runtime/Path(row['path']).name) for row in old['resolved_libraries']],
            runtime_auxiliary_files={k:file_record(runtime/Path(row['path']).name) for k,row in old['runtime_auxiliary_files'].items()},
            windows_backend=file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'))
        manifest['compiled_fixture_context']=dict(kind='axone_actual_separate_clean_compiled_fixture_SDK',compiled_fixture_source_root=str(FIXTURE),
            compiled_fixture_closure=old['source_closure'],fixture_is_alias=False,INI_bytes_unchanged=True,compiled_test_root='92569735dd2b294dddeb16a07c61b19a9890610a',
            control_TU_root='d9fef1707e19f8fab3fb82259882d7b508fdad51',qualified_control_runtime=OLD_FP,full_execution_SDK_rebuild_attested=False)
        manifest['build_flags'].update(role='axon_P8_detached_leaf_runtime_candidate',windows_wall_budget_policy=flags['windows_wall_budget_policy'],
            windows_maximum_wall_seconds=flags['windows_maximum_wall_seconds'],windows_backend_sha256=manifest['windows_backend']['sha256'],
            SDK_projection_root=closure['root']['head'],runtime_projection_producer_root=own['root_commit'],
            previous_detached_leaf_runtime_fingerprint=OLD_FP,original_INI_bytes_preserved='true',scientific_dispatch_admitted='false')
        manifest['loader_environment']['PATH']=str(runtime)+';'+str(support.GIT.parent)+r';C:\Windows\System32'
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);verify_runtime(manifest)
        support.save(OUT/'runtime.json',manifest);support.save(OUT/'protected-payload.json',protected)
        guard=OutputBudgetGuard(OUT,OUT/'resource-cancel.json',dict(maximum_wall_seconds=180,maximum_memory_bytes=512*MIB,
            maximum_primary_bytes=128*MIB,maximum_log_bytes=16*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.))
        support.save(OUT/'preflight.json',dict(resources=resources(),output=guard.preflight()))
        specification=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(OUT/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=3600,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=512*MIB,maximum_processes=4),worker_lock=str(OUT/'native-worker.lock'),artifact_directories={})
        support.need(native_gate.supported_specification(specification),'supported_actual_one_hour_gate_declaration')
        support.save(OUT/'gate-specification.json',specification)
        gate=native_gate.run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=guard,cancel_file=guard.cancel)
        closed=support.read(OUT/'native-gate/process/result.json')
        support.need(support.natural(closed) and gate['assertion_status']=='passed' and gate['validity']=='valid' and
            native_gate.audit_junit(OUT/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_pure_decoder_smoke_passed')
        support.need(source_closure(SDK)==closure and source_closure(FIXTURE)==old['source_closure'] and
            all(support.record(path)==row for path,row in protected.items()),'both_SDKs_and_original_payload_unchanged')
        verify_runtime(manifest)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            actual_pure_decoder_Native_executed=True,declared_native_wall_seconds=3600,smoke_actual_wall_seconds=closed['wall_seconds'],
            gate=gate,native_process=closed,runtime_fingerprint=manifest['runtime_fingerprint'],runtime_manifest=support.ref(OUT/'runtime.json'),
            executable_INI_DLL_bytes_unchanged=True,original_control_still_required=True,independent_runtime_readback_required=True)
    except Exception:value['error']=traceback.format_exc()
    if guard is not None:value['resource_report']=guard.report()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
