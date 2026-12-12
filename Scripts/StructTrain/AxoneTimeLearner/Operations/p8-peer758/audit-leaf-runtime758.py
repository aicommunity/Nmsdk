"""Read the actual closed757 pure decoder, payload and both immutable SDKs."""
import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer758-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01';FIXTURE=C.parent/'nmsdk-axone-sdks/686dbaf1'
spec=importlib.util.spec_from_file_location('audit758_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
support.need(P['kind']=='axone_P8_detached_leaf758_independent_runtime_audit' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','compiler_allowed','scientific_dispatch_admitted')) and
    P['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800),'finite758_read_only_candidate_audit')
ctx=support.PeerControl(758,Path(__file__),P,source_files=6)
OUT=D/'Reviews/p8-detached-leaf758-independent-runtime-audit-01';BUILD=D/'Reviews/p8-detached-leaf757-runtime-candidate-01'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed757/'
ID='AxoneArborEvaluationDecoder.PreservesM4BitsAndPrimaryProjection'


def worker():
    value=dict(complete=False,Native_executed=False,compiler_executed=False,new_scientific_claim_created=False,
        numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        original=C/'p8-peer757-aqua3060-01'
        for name in ('verification.json','owner.json','runtime.json'):
            path=(original/name) if name!='runtime.json' else BUILD/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),'exact_closed757_'+name)
        proof=support.read(original/'verification.json');owner=support.read(original/'owner.json')
        support.need(support.natural(owner) and proof['complete'] is True and
            proof['models_executed'] is proof['scientific_dispatch_admitted'] is False and
            proof['actual_pure_decoder_Native_executed'] is True,'closed757_pure_decoder_only')
        source=support.read(C/'p8-peer757-source-01/source.json')
        support.need((C/'p8-peer757-source-01/source.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'source/source.json') and
            source['root_commit']==P['candidate_source_root'] and source['bin_commit']==P['candidate_source_bin'] and
            len(source['files'])==5,'actual757_source_identity')
        for row in source['files']:
            support.need((C/'p8-peer757-source-01'/row['name']).read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path']),
                'every757_source_git_blob')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.native_gate import audit_junit,supported_specification
        manifest=support.read(BUILD/'runtime.json');old=support.read(D/'Reviews/p8-detached-leaf756-runtime-admission-01/runtime.json')
        verify_runtime(manifest);verify_runtime(old);fp=manifest['runtime_fingerprint']
        support.need(fp==P['candidate_fingerprint']==proof['runtime_fingerprint']==digest_json(runtime_content_identity(manifest)) and
            source_closure(SDK)==manifest['source_closure'] and source_closure(FIXTURE)==old['source_closure'] and
            not FIXTURE.is_junction() and not FIXTURE.is_symlink(),'two_actual_clean_SDKs_and_identity')
        accepted=support.read(D/'Reviews/p8-longwall-runtime519-01/runtime.json');verify_runtime(accepted)
        support.need(manifest['source_closure']==accepted['source_closure'] and manifest['windows_backend']==accepted['windows_backend'] and
            manifest['source_closure']['root']['head']=='fd6950fad4623217ed9661ad6aca8c5d676f0c8e' and
            all(manifest['source_closure'][k]==row for k,row in old['source_closure'].items() if k!='root'),
            'qualified_backend_and_seven_submodules')
        pairs=[(manifest['executable'],old['executable']),(manifest['app_ini'],old['app_ini']),
            *zip(manifest['resolved_libraries'],old['resolved_libraries']),
            *[(manifest['runtime_auxiliary_files'][k],row) for k,row in old['runtime_auxiliary_files'].items()]]
        support.need(len(pairs)==20 and len(manifest['resolved_libraries'])==len(old['resolved_libraries']),'twenty_exact_assets')
        for fresh,original_row in pairs:
            support.need(Path(fresh['path']).name==Path(original_row['path']).name and fresh['size']==original_row['size'] and
                fresh['sha256']==original_row['sha256'] and file_record(Path(fresh['path']))==fresh and
                file_record(Path(original_row['path']))==original_row,'payload_INI_and_DLL_exact')
        support.need(manifest['compiled_fixture_context']==dict(kind='axone_actual_separate_clean_compiled_fixture_SDK',
            compiled_fixture_source_root=str(FIXTURE),compiled_fixture_closure=old['source_closure'],fixture_is_alias=False,
            INI_bytes_unchanged=True,compiled_test_root='92569735dd2b294dddeb16a07c61b19a9890610a',
            control_TU_root='d9fef1707e19f8fab3fb82259882d7b508fdad51',qualified_control_runtime=old['runtime_fingerprint'],
            full_execution_SDK_rebuild_attested=False),'honest_compiled_fixture_provenance')
        expected=dict(old['build_flags']);expected.update(role='axon_P8_detached_leaf_runtime_candidate',
            windows_wall_budget_policy='bounded_7day_v1',windows_maximum_wall_seconds='604800',
            windows_backend_sha256=manifest['windows_backend']['sha256'],SDK_projection_root=manifest['source_closure']['root']['head'],
            runtime_projection_producer_root=source['root_commit'],previous_detached_leaf_runtime_fingerprint=old['runtime_fingerprint'],
            original_INI_bytes_preserved='true',scientific_dispatch_admitted='false')
        support.need(manifest['build_flags']==expected and manifest['compiler']==old['compiler'],'only_declared_metadata_projection')
        process=BUILD/'native-gate/process';closed=support.read(process/'result.json')
        identity=support.read(process/'owned-process.json');request=support.read(process/'request.json')
        support.need(support.natural(closed) and closed==proof['native_process'] and
            identity['creation_filetime']==closed['process_times']['creation_filetime'] and
            identity['job_name']==closed['job_name']==request['job_name'] and
            identity['runtime_fingerprint']==fp and identity['suspended_until_limits_applied'] is True and
            request['runtime']==manifest and request['memory_bytes']==512*MIB and request['maximum_processes']==4 and
            request['maximum_wall_seconds']==3600,'actual_closed_bounded_decoder')
        for name in ('limits-before-exec.json','limits-after.json'):
            limits=support.read(process/name)
            support.need(limits['flags']==8712 and limits['memory_bytes']==512*MIB and limits['maximum_processes']==4 and
                limits['peak_job_memory_bytes']<=512*MIB,'actual_kernel_budget')
        specification=support.read(BUILD/'gate-specification.json')
        support.need(supported_specification(specification) and specification['expected_test_ids']==[ID] and
            specification['maximum_wall_seconds']==3600 and specification['artifact_directories']=={} and
            proof['resource_report']['limits']['maximum_wall_seconds']==180 and proof['resource_report']['first_stop'] is None,
            'finite_pure_decoder_authority')
        gate=support.read(BUILD/'native-gate/result.json')
        support.need(gate==proof['gate'] and gate['assertion_status']=='passed' and gate['validity']=='valid' and
            audit_junit(BUILD/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_pure_decoder_actual_assertion')
        mappings=support.read(process/'loaded-files.json')
        support.need(len(mappings)==closed['observed_module_files']==45 and manifest['executable'] in mappings and
            all(file_record(Path(row['path']))==row for row in mappings) and closed['cooperative_capture']=='completed' and
            closed['runtime_provenance']=='loaded_files_captured','actual_loaded_module_bytes')
        oldproof=support.read(D/'Reviews/p8-detached-leaf756-runtime-admission-01/verification.json');ref=oldproof['protected_inputs']
        support.need(support.record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')},'independent756_protected_index')
        protected=support.read(ref['path'])
        support.need(all(support.record(path)==row for path,row in protected.items()),'all_source_object_header_inputs_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],runtime_fingerprint=fp,
            runtime_manifest=support.ref(BUILD/'runtime.json'),exact_payload_assets=20,actual_observed_module_files=45,
            declared_native_wall_seconds=3600,protected_inputs_rechecked=len(protected),actual_compiled_fixture_SDK_retained=True,
            original755_complete=True,candidate_runtime_verified=True,D4_numerical_control_still_required=True,
            separate_D4_case_and_resource_admission_still_required=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
