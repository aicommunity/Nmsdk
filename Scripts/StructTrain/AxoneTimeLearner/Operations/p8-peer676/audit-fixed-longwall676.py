"""Independent readback of fixed payload674, both SDKs and captured long-wall smoke."""
import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer676-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01';FIXTURE=C.parent/'nmsdk-axone-sdks/686dbaf1'
spec=importlib.util.spec_from_file_location('audit676_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
support.need(P['kind']=='axone_P8_fixed_longwall676_independent_audit' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['compiler_allowed'] is P['scientific_dispatch_admitted'] is False and
    P['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800),'finite676_read_only_candidate_audit')
ctx=support.PeerControl(676,Path(__file__),P,source_files=6)
OUT=D/'Reviews/p8-fixed-longwall676-independent-audit-01';BUILD=D/'Reviews/p8-fixed-payload674-longwall-candidate-01'
FP='d13bad1c6c23c97f424d3ca6ee37cd4b5e53b0e3f6d0b28a8ea202be5142077e'
ID='AxoneArborEvaluationDecoder.PreservesM4BitsAndPrimaryProjection'


def worker():
    value=dict(complete=False,Native_executed=False,compiler_executed=False,new_scientific_claim_created=False,
               numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for name in ('verification.json','owner.json','runtime.json'):
            path=(C/'p8-peer674-aqua3060-01'/name) if name!='runtime.json' else BUILD/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed674/'+name),'exact_closed674_'+name)
        proof=support.read(C/'p8-peer674-aqua3060-01/verification.json');owner=support.read(C/'p8-peer674-aqua3060-01/owner.json')
        support.need(support.natural(owner) and proof['complete'] is True and proof['models_executed'] is proof['scientific_dispatch_admitted'] is False and
            owner['process_times']['creation_filetime']=='134415019408917861' and owner['process_times']['exit_filetime']=='134415019886228985','closed674_pure_smoke_only')
        source=support.read(C/'p8-peer674-source-01/source.json')
        support.need(source['root_commit']=='196c13044c21585370f445e8225431762d8942e6' and source['bin_commit']=='e1762ec061112f7af605fecde92f094fbe0b4316' and len(source['files'])==5,'actual674_source_identity')
        for row in source['files']:
            support.need((C/'p8-peer674-source-01'/row['name']).read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path']),'every674_source_git_blob')
        sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.native_gate import audit_junit,supported_specification
        manifest=support.read(BUILD/'runtime.json');old=support.read(D/'Reviews/p8-fixed-control670-runtime-admission-01/runtime.json')
        verify_runtime(manifest);verify_runtime(old)
        support.need(manifest['runtime_fingerprint']==FP and digest_json(runtime_content_identity(manifest))==FP and
            source_closure(SDK)==manifest['source_closure'] and source_closure(FIXTURE)==old['source_closure'] and
            not FIXTURE.is_junction() and not FIXTURE.is_symlink(),'two_actual_clean_SDKs_and_identity')
        accepted=support.read(D/'Reviews/p8-longwall-runtime519-01/runtime.json');verify_runtime(accepted)
        support.need(manifest['source_closure']==accepted['source_closure'] and manifest['windows_backend']==accepted['windows_backend'] and
            manifest['source_closure']['root']['head']=='fd6950fad4623217ed9661ad6aca8c5d676f0c8e' and
            all(manifest['source_closure'][k]==row for k,row in old['source_closure'].items() if k!='root'),'qualified_seven_day_backend_and_submodules')
        pairs=[(manifest['executable'],old['executable']),(manifest['app_ini'],old['app_ini']),
            *zip(manifest['resolved_libraries'],old['resolved_libraries']),
            *[(manifest['runtime_auxiliary_files'][k],row) for k,row in old['runtime_auxiliary_files'].items()]]
        support.need(len(pairs)==20 and len(manifest['resolved_libraries'])==len(old['resolved_libraries']),'twenty_exact_assets')
        for fresh,original in pairs:
            support.need(Path(fresh['path']).name==Path(original['path']).name and fresh['size']==original['size'] and fresh['sha256']==original['sha256'] and
                file_record(Path(fresh['path']))==fresh and file_record(Path(original['path']))==original,'payload_INI_and_DLL_exact')
        fixtures=manifest['compiled_fixture_context']
        support.need(fixtures==dict(kind='axone_actual_separate_clean_compiled_fixture_SDK',compiled_fixture_source_root=str(FIXTURE),
            compiled_fixture_closure=old['source_closure'],fixture_is_alias=False,INI_bytes_unchanged=True,compiled_test_root='92569735dd2b294dddeb16a07c61b19a9890610a',
            control_TU_root='93436c7077fb1e22329c4d0d4f8d73d95159b254',qualified_control_runtime=old['runtime_fingerprint'],full_execution_SDK_rebuild_attested=False),'honest_compiled_fixture_provenance')
        allowed=dict(role='axon_P8_fixed_payload_longwall_candidate',windows_wall_budget_policy='bounded_7day_v1',windows_maximum_wall_seconds='604800',
            windows_backend_sha256=manifest['windows_backend']['sha256'],SDK_projection_root=manifest['source_closure']['root']['head'],
            runtime_projection_producer_root=source['root_commit'],previous_fixed_control_runtime_fingerprint=old['runtime_fingerprint'],
            original_INI_bytes_preserved='true',scientific_dispatch_admitted='false')
        expected=dict(old['build_flags']);expected.update(allowed)
        support.need(manifest['build_flags']==expected and manifest['compiler']==old['compiler'],'only_declared_metadata_projection')
        process=BUILD/'native-gate/process';closed=support.read(process/'result.json');identity=support.read(process/'owned-process.json');request=support.read(process/'request.json')
        support.need(support.natural(closed) and closed==proof['native_process'] and identity['pid']==16364 and
            identity['creation_filetime']==closed['process_times']['creation_filetime']=='134415019656894458' and closed['process_times']['exit_filetime']=='134415019664270601' and
            identity['job_name']==closed['job_name']==request['job_name']==r'Local\TimeLearner-6ea39978-0fff-4d51-a607-ccccccb04a0a' and
            identity['runtime_fingerprint']==FP and identity['suspended_until_limits_applied'] is True and request['runtime']==manifest and
            request['memory_bytes']==512*MIB and request['maximum_processes']==4 and request['maximum_wall_seconds']==187200,'actual_closed_52_hour_declaration')
        for name in ('limits-before-exec.json','limits-after.json'):
            limits=support.read(process/name);support.need(limits['flags']==8712 and limits['memory_bytes']==512*MIB and limits['maximum_processes']==4 and limits['peak_job_memory_bytes']<=512*MIB,'kernel_budget')
        specification=support.read(BUILD/'gate-specification.json')
        support.need(supported_specification(specification) and specification['expected_test_ids']==[ID] and specification['maximum_wall_seconds']==187200 and
            specification['artifact_directories']=={} and proof['resource_report']['limits']['maximum_wall_seconds']==180 and proof['resource_report']['first_stop'] is None,'finite_pure_decoder_authority')
        gate=support.read(BUILD/'native-gate/result.json');support.need(gate==proof['gate'] and gate['assertion_status']=='passed' and gate['validity']=='valid' and
            audit_junit(BUILD/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_pure_decoder_actual_assertion')
        mappings=support.read(process/'loaded-files.json')
        support.need(len(mappings)==closed['observed_module_files']==45 and manifest['executable'] in mappings and
            all(file_record(Path(row['path']))==row for row in mappings) and closed['cooperative_capture']=='completed' and
            closed['runtime_provenance']=='loaded_files_captured','actual_loaded_module_bytes')
        oldproof=support.read(D/'Reviews/p8-fixed-control670-runtime-admission-01/verification.json');ref=oldproof['protected_inputs']
        support.need(support.record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')},'independent670_protected_index')
        protected=support.read(ref['path'],1024**2);support.need(all(support.record(path)==row for path,row in protected.items()),'all_compiled_source_object_header_inputs_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],runtime_fingerprint=FP,runtime_manifest=support.ref(BUILD/'runtime.json'),
            exact_payload_assets=20,actual_observed_module_files=45,declared_native_wall_seconds=187200,protected_inputs_rechecked=len(protected),
            actual_fixed_fixture_SDK_retained=True,longwall_candidate_verified=True,numerical_control675_still_required=True,
            case_resource_and_technical_repeat_lineage_admission_still_required=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())