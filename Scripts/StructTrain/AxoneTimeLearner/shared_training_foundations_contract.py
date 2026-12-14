"""Full 216-case P8 gate for the compiled shared-training SDK; metadata tools stay separate."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import re
import subprocess
from pathlib import Path

KIND = 'axone_shared_training_foundations_contract'
PROTOCOL_ID = 'P8-shared-training-foundations-3fad7436-v1'
OUTPUT = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/'+PROTOCOL_ID+'.json'
COMPILED_ROOT = '3fad74364933325d415c4dc6bfb25d9ec74f8eb8'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
TOOLS = (SCRIPTS+'Run-Server15NativeGate.py', SCRIPTS+'shared_training_foundations_contract.py')
CACHE_REPOSITORY = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
BUILD_NAME = '3fad7436-axone-shared-release-01'
SCOPES = (('AxoneArborTrainingCohortChecks.inc','AxoneArborTrainingCohortCheck',15,'Test_PulseLib_AxoneNativeProbe.cpp'),
          ('AxoneArborFeedbackCohortChecks.inc','AxoneArborFeedbackCohortCheck',23,'Test_PulseLib_AxoneNativeProbe.cpp'),
          ('AxonePrivateMutationManagedChecks.inc','AxonePrivateMutationManagedCheck',8,'Test_PulseLib_AxoneManagedTraining.cpp'),
          ('AxonePrivateMutationLocalChecks.inc','AxonePrivateMutationLocalCheck',2,'Test_PulseLib_AxoneNativeProbe.cpp'),
          ('AxonePrivatePeerContinuationChecks.inc','AxonePrivatePeerContinuationCheck',12,'Test_PulseLib_AxoneNativeProbe.cpp'),
          ('AxoneArborInterleavedTrainingChecks.inc','AxoneArborInterleavedTrainingCheck',20,'Test_PulseLib_AxoneNativeProbe.cpp'),
          ('AxoneArborSharedTrainingChecks.inc','AxoneArborSharedTrainingCheck',21,'Test_PulseLib_AxoneNativeProbe.cpp'))
EXTRA = ('Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborTrainingBinding.h',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborTrainingBinding.cpp',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborFeedbackCohort.inc',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneLocalTraining.h',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneLocalTraining.cpp',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxonePrivateMutation.h',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxonePeerContinuation.h',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneManagedTraining.h',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneManagedTraining.cpp',
         'Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.h',
         'Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp',
         'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborInterleavedTraining.h',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborInterleavedTraining.cpp',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborSharedTraining.h',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborSharedTraining.cpp',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneSharedDelayTransaction.h',
         'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneSharedDelayTransaction.cpp',
         'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-shared-training-full-sdk-v1.json')

def need(condition, reason):
    if not condition: raise ValueError('shared_training_foundations_'+reason)

def read(path):
    path=Path(path);need(path.stat().st_size<=1024**2,'metadata_size_budget')
    return json.loads(path.read_bytes())

def record(path):
    path=Path(path)
    with path.open('rb') as stream: digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=digest)

def source_record(source,name):
    raw=(source/name).read_bytes().replace(b'\r\n',b'\n')
    return dict(workspace_path=name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())

def git(repository,*arguments):
    return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repository),*arguments],
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))

def contract(source,tools):
    source=Path(source)
    need(type(tools) is dict and set(tools)=={'root_commit','records'},'tools_shape')
    need(re.fullmatch('[0-9a-f]{40}',tools['root_commit']) is not None,'tools_commit')
    need(type(tools['records']) is list and [r.get('workspace_path')for r in tools['records']]==list(TOOLS),'tools_inventory')
    for row in tools['records']:
        need(set(row)=={'workspace_path','canonical_lf_bytes','canonical_lf_sha256'} and type(row['canonical_lf_bytes'])is int and
            row['canonical_lf_bytes']>0 and re.fullmatch('[0-9a-f]{64}',row['canonical_lf_sha256'])is not None,'tools_record')
    name=source/(SCRIPTS+'generate_arbor_local_sequence_contract.py')
    spec=importlib.util.spec_from_file_location('cohort153_prior_contract',name)
    prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    base=prior.contracts(source)[prior.FOUNDATIONS]
    expected=list(base['expected_test_ids']);need(len(expected)==len(set(expected))==115,'prior115_inventory')
    for filename,suite,count,unit in SCOPES:
        cpp=(source/'Tests/Integration/Libraries'/unit).read_text(encoding='utf-8')
        need('#include "../Support/'+filename+'"'in cpp,'real_translation_unit_include')
        tests=[suite+'.'+v for v in re.findall(r'TEST_F\('+suite+r',\s*(\w+)\)',(source/'Tests/Integration/Support'/filename).read_text(encoding='utf-8'))]
        need(len(tests)==len(set(tests))==count,'cohort_inventory');expected.extend(tests)
    need(len(expected)==len(set(expected))==216,'complete216_inventory')
    build_recipe=read(source/EXTRA[-1])
    need(build_recipe['kind']=='axone_shared_training_full_sdk_protocol'and build_recipe['expected_test_ids']==expected,'actual_build_inventory_changed')
    names=list(dict.fromkeys([r['workspace_path']for r in base['source_records']]+list(EXTRA)+['Tests/Integration/Support/'+v[0]for v in SCOPES]))
    return dict(kind=KIND,schema_version=1,protocol_id=PROTOCOL_ID,test_target='Test_PulseLib_StorageComponents',
        runtime_execution_allowed=True,compiled_root_commit=COMPILED_ROOT,metadata_tools=tools,
        source_records=[source_record(source,n)for n in names],expected_test_ids=expected,
        maximum_wall_seconds=86400,maximum_memory_bytes=8*1024**3,maximum_expected_primary_bytes=8*1024**3,
        wall_budget_basis='Fixed before the first full216 execution: retain the unmodified195 engineering inventory and add21 shared-delay search cases. Reserve24h/8GiB; previous153/175/195 attempts and all scientific conditions keep their original limits.',
        receiver_counts=[1,2,4,8,16],source_pattern_scope='Engineering M=2 at 2000 Hz only; full M=4 five-span science remains required.',
        ordinary_pulse_source=True,whole_packet_on_every_branch=True,old115_required=True,
        cohort15_required=True,feedback23_required=True,private_receipt10_required=True,private_peer12_required=True,interleaved20_required=True,shared21_required=True,
        private_peer_continuation_implemented=True,interleaved_physical_coordinator_implemented=True,
        joint_final_barrier_orchestration_implemented=True,shared_plasticity_implemented=True,shared_delay_search_implemented=True,
        shared_delay_physics='phenomenological_DelayTime',local_STDP_implemented=False,shared_physical_Ns_Rs_plasticity_implemented=False,uniform_parameter_shift_is_not_uniform_arrival_shift=True,full_P8_completed=False,
        scientific_result=None,fresh_joint_evaluation_required=True,
        runtime_projection_policy='exclude_only_Lib.CMake_static_link_archives')

def validate(value,source):
    need(type(value)is dict and value==contract(Path(source),value.get('metadata_tools')),'inventory_source_or_semantics_changed')

def admit_source(value,source,producer):
    source=Path(source);producer=Path(producer)
    need(git(source,'rev-parse','HEAD').decode().strip()==COMPILED_ROOT,'wrong_compiled_source')
    validate(value,source)
    tools=value['metadata_tools'];paths=(producer,producer.with_name('shared_training_foundations_contract.py'))
    for declared,path in zip(tools['records'],paths):
        raw=path.read_bytes().replace(b'\r\n',b'\n')
        need(source_record(path.parent,path.name)==dict(declared,workspace_path=path.name),'metadata_tool_changed')
        published=git(CACHE_REPOSITORY,'show',tools['root_commit']+':'+declared['workspace_path'])
        need(raw==published,'metadata_tool_not_published_git_bytes')
    return dict(compiled_root_commit=COMPILED_ROOT,metadata_tools=tools,
        original_compiled_SDK_not_modified=True,gate_producer=record(producer),contract_helper=record(paths[1]))

def inventory(root):
    result={}
    for path in sorted(Path(root).rglob('*')):
        need(not path.is_symlink()and not path.is_junction(),'runtime_reparse_point')
        if path.is_file():
            row=record(path);row.pop('path');result[path.relative_to(root).as_posix()]=row
    return result

def semantic_flags(admission):
    return dict(axon_cohort_verifier_sha256=admission['contract_helper']['sha256'],
                axon_cohort_tools_commit=admission['metadata_tools']['root_commit'])

def remaining_auxiliary_pids(job):
    # Windows Job membership is an unordered inventory, queried twice around
    # the main process exit. Do not assign meaning to enumeration order.
    snapshots=[job['job_pids_after_main_signal'],job['descendants_at_main_exit']]
    for pids in snapshots:
        need(type(pids)is list and bool(pids)and all(type(pid)is int and pid>0 for pid in pids)
             and len(pids)==len(set(pids)),'auxiliary_inventory')
    need(set(snapshots[0])==set(snapshots[1]),'auxiliary_inventory')
    return sorted(snapshots[0])

def natural(job):
    return (job.get('execution')=='completed'and job.get('validity')=='valid'and job.get('returncode')==0
            and job.get('all_processes_closed')is True and job.get('descendants_terminated')is False)

def build_admission(data):
    """Finite acceptance of existing artifacts; preserve a negative original Job."""
    owner_path=CONTROL/'shared-sdk275-build-owner-01/result.json';owner=read(owner_path)
    need(owner.get('finished')is True,'full_build_not_closed')
    need(owner.get('root_commit')==COMPILED_ROOT,'build_source_changed')
    prepared=owner['preparation'];preflight=owner['preflight']
    need(prepared['complete']and prepared['finished']and prepared['accepted_source_files']==613 and prepared['physical_tests_executed']==0,'prepared_source_not_accepted')
    need(preflight['complete']and preflight['finished']and preflight['physical_tests_declared']==216 and preflight['accepted_source_files']==613,'source_or_inventory_not_verified')
    need(natural(owner['preparation_owned_job'])and natural(owner['preflight_owned_job']),'preparation_jobs_not_closed')
    controller_path=owner_path.parent/'build-controller/result.json';controller=read(controller_path)
    build_path=Path(data)/('Builds/build-axone-shared-'+COMPILED_ROOT[:8]+'-01/build-result.json');built=read(build_path)
    review=Path(data)/('Reviews/build-axone-shared-'+COMPILED_ROOT[:8]+'-01')
    job=read(review/'result.json');owned=read(review/'owned-process.json');request=read(review/'request.json')
    need(controller['root_commit']==prepared['root_commit']==COMPILED_ROOT,'build_source_changed')
    need(controller['finished']and controller['complete']and controller['full_sdk_compiled']and not controller['models_executed']and controller['physical_tests_executed']==0,'full_build_controller_not_accepted')
    need(controller.get('actual_shared_translation_unit_compiled')is True and controller.get('actual_interleaved_translation_unit_compiled')is True and
         controller.get('linked_required_native_test_inventory')==216,'shared_CPP_compiler_admission_missing')
    need(built['completed']and built['error']is None and all(built[k]==0 for k in('configure_exit','build_exit','deployment_exit')),'full_build_commands_failed')
    recipe=read(Path(r'C:\Projects\nmsdk-axone-sdks')/COMPILED_ROOT[:8]/EXTRA[-1])
    need([r['target']for r in built['preflight_exits']]==recipe['preflight_targets']and len(built['preflight_exits'])==4 and
         all(r['exit_code']==0 for r in built['preflight_exits']),'actual_P7_P8_shared_objects_not_compiled')
    need(owner['build_owned_job']==job and job['all_processes_closed']is True and job['validity']=='valid'and job['returncode']==0,'build_job_not_closed')
    need(owned['job_name']==job['job_name']==request['job_name']and owned['creation_filetime']==job['process_times']['creation_filetime'],'build_job_identity_changed')
    need(Path(request['entry']['path'])==Path(r'C:\Projects\nmsdk-axone-sdks')/COMPILED_ROOT[:8]/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15SharedTrainingBuild275.py','build_entry_changed')
    need(controller['source_before']==controller['source_after']==prepared['prepared_source_closure'],'compiled_source_changed')
    need(owner['reference_sources_after']==prepared['reference_sources'],'old_sources_changed')
    auxiliary={}
    if not natural(job):
        need(job['execution']=='descendants_remaining'and job['descendants_terminated']is True and owner['complete']is False,'unexpected_original_build_failure')
        observer_path=CONTROL/'shared-sdk275-auxiliary-observer-01/result.json';observer=read(observer_path)
        observer_owner=read(CONTROL/'shared-sdk275-auxiliary-owner-01/result.json')
        need(observer_owner['finished']and observer_owner['complete']and natural(observer_owner['owned_job'])and observer_owner['observer']==observer,'auxiliary_observer_owner_not_closed')
        need(observer['finished']and observer['complete']and observer['build_owned_job_result']==job and not observer['processes_stopped']and not observer['job_limits_changed'],'auxiliary_observer_not_closed')
        need(observer['observed_job']==owned,'auxiliary_observed_another_job')
        known={r['pid']:r for r in observer['auxiliaries']}
        for pid in remaining_auxiliary_pids(job):
            need(pid in known,'unknown_remaining_build_process');row=known[pid]
            need(row['job_membership_verified']and row['query_handle_retained']and row['same_handle_exit_times']is not None,'auxiliary_identity_not_captured')
            need(Path(row['executable']).name.lower()in('conhost.exe','vctip.exe','mspdbsrv.exe'),'remaining_process_is_not_compiler_auxiliary')
            need(row['same_handle_exit_times']['creation_filetime']==row['creation_filetime']and record(row['executable'])==row['image_record'],'auxiliary_identity_changed')
            need(int(row['same_handle_exit_times']['exit_filetime'])>=int(job['process_times']['exit_filetime']),'auxiliary_was_not_remaining_at_main_exit')
        auxiliary=dict(original_owner_remains_negative=True,observer=record(observer_path),job=job)
    return dict(owner=owner,controller=controller,job=job,original_build_auxiliary_failure=auxiliary,
                evidence=[record(p)for p in(owner_path,controller_path,build_path)])

def admit_runtime(value,source,producer,*,data,runtime,cache,wall_seconds,memory_bytes,partition,case_id):
    result=admit_source(value,source,producer)
    need(partition=='all'and case_id is None,'full_unsplit216_gate_required')
    need(wall_seconds==value['maximum_wall_seconds']and memory_bytes==value['maximum_memory_bytes'],'process_limits_changed')
    accepted=build_admission(data)
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    closure=source_closure(Path(source))
    need(closure==accepted['controller']['source_before'],'compiled_source_changed')
    need(all(r['status']==''and ('recorded_gitlink'not in r or r['head']==r['recorded_gitlink'])for r in closure.values()),'dirty_compiled_closure')
    build=Path(r'C:\Projects\nmsdk-axone-builds')/BUILD_NAME
    need(Path(cache).resolve()==(build/'CMakeCache.txt').resolve(),'wrong_compiled_cache')
    original=Path(data)/'Runtime'/BUILD_NAME;full=inventory(original)
    projected={n:r for n,r in full.items()if not(n.startswith('Lib.CMake/')and n.lower().endswith('.lib'))}
    need(bool(projected)and inventory(runtime)==projected,'runtime_projection_changed')
    result.update(scope='completed_compiled_artifacts_and_separate_metadata_tools_only',full_P8_accepted=False,
        source_closure=closure,build_evidence=accepted['evidence'],original_build_auxiliary_failure=accepted['original_build_auxiliary_failure'],
        runtime_files=projected,cache=record(cache))
    return result

