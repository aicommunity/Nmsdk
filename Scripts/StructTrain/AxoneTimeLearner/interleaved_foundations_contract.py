"""Full 195-case P8 gate for the compiled interleaved SDK; metadata tools stay separate."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import re
import subprocess
from pathlib import Path

KIND = 'axone_interleaved_foundations_contract'
PROTOCOL_ID = 'P8-interleaved-foundations-732244a2-v1'
OUTPUT = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/'+PROTOCOL_ID+'.json'
COMPILED_ROOT = '732244a2a3cb8c120225db88d2a6e19ebfb1a3d7'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
TOOLS = (SCRIPTS+'Run-Server15NativeGate.py', SCRIPTS+'interleaved_foundations_contract.py')
CACHE_REPOSITORY = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
BUILD_NAME = '732244a2-axone-admission-release-01'
SCOPES = (('AxoneArborTrainingCohortChecks.inc','AxoneArborTrainingCohortCheck',15,'Test_PulseLib_AxoneNativeProbe.cpp'),
          ('AxoneArborFeedbackCohortChecks.inc','AxoneArborFeedbackCohortCheck',23,'Test_PulseLib_AxoneNativeProbe.cpp'),
          ('AxonePrivateMutationManagedChecks.inc','AxonePrivateMutationManagedCheck',8,'Test_PulseLib_AxoneManagedTraining.cpp'),
          ('AxonePrivateMutationLocalChecks.inc','AxonePrivateMutationLocalCheck',2,'Test_PulseLib_AxoneNativeProbe.cpp'),
          ('AxonePrivatePeerContinuationChecks.inc','AxonePrivatePeerContinuationCheck',12,'Test_PulseLib_AxoneNativeProbe.cpp'),
          ('AxoneArborInterleavedTrainingChecks.inc','AxoneArborInterleavedTrainingCheck',20,'Test_PulseLib_AxoneNativeProbe.cpp'))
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
         'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-interleaved-full-sdk-v1.json')

def need(condition, reason):
    if not condition: raise ValueError('interleaved_foundations_'+reason)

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
    need(len(expected)==len(set(expected))==195,'complete195_inventory')
    build_recipe=read(source/EXTRA[-1])
    need(build_recipe['kind']=='axone_interleaved_full_sdk_protocol'and build_recipe['expected_test_ids']==expected,'actual_build_inventory_changed')
    names=list(dict.fromkeys([r['workspace_path']for r in base['source_records']]+list(EXTRA)+['Tests/Integration/Support/'+v[0]for v in SCOPES]))
    return dict(kind=KIND,schema_version=1,protocol_id=PROTOCOL_ID,test_target='Test_PulseLib_StorageComponents',
        runtime_execution_allowed=True,compiled_root_commit=COMPILED_ROOT,metadata_tools=tools,
        source_records=[source_record(source,n)for n in names],expected_test_ids=expected,
        maximum_wall_seconds=86400,maximum_memory_bytes=8*1024**3,maximum_expected_primary_bytes=8*1024**3,
        wall_budget_basis='Before the first 195-case execution: the original 153 gate closed at its fixed three-hour limit, while the first 175 gate measured managed sequences for 1/2/4/8 receivers at 22.284/79.061/286.966/1276.255 seconds. Reserve twenty-four hours for all195 engineering cases including20 new interleaving cases and the16-receiver paths. Existing153/175 and scientific attempts retain their original limits.',
        receiver_counts=[1,2,4,8,16],source_pattern_scope='Engineering M=2 at 2000 Hz only; full M=4 five-span science remains required.',
        ordinary_pulse_source=True,whole_packet_on_every_branch=True,old115_required=True,
        cohort15_required=True,feedback23_required=True,private_receipt10_required=True,private_peer12_required=True,interleaved20_required=True,
        private_peer_continuation_implemented=True,interleaved_physical_coordinator_implemented=True,
        joint_final_barrier_orchestration_implemented=True,shared_plasticity_implemented=False,full_P8_completed=False,
        scientific_result=None,fresh_joint_evaluation_required=True,
        runtime_projection_policy='exclude_only_Lib.CMake_static_link_archives')

def validate(value,source):
    need(type(value)is dict and value==contract(Path(source),value.get('metadata_tools')),'inventory_source_or_semantics_changed')

def admit_source(value,source,producer):
    source=Path(source);producer=Path(producer)
    need(git(source,'rev-parse','HEAD').decode().strip()==COMPILED_ROOT,'wrong_compiled_source')
    validate(value,source)
    tools=value['metadata_tools'];paths=(producer,producer.with_name('interleaved_foundations_contract.py'))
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

def admit_runtime(value,source,producer,*,data,runtime,cache,wall_seconds,memory_bytes,partition,case_id):
    result=admit_source(value,source,producer)
    need(partition=='all'and case_id is None,'full_unsplit195_gate_required')
    need(wall_seconds==value['maximum_wall_seconds']and memory_bytes==value['maximum_memory_bytes'],'process_limits_changed')
    owner_path=CONTROL/'interleaved-sdk269-build-owner-03/result.json';owner=read(owner_path)
    need(owner['finished']is True,'full_build_not_closed')
    need(owner.get('root_commit')==COMPILED_ROOT,'build_source_changed')
    retained=owner['retained_SDK_admission']
    need(retained['complete']and retained['finished']and retained['source_files_verified']==610 and retained['physical_tests_declared']==195 and retained['physical_tests_executed']==0,'interleaved_source_or_inventory_not_verified')
    controller_path=owner_path.parent/'build-controller/result.json';controller=read(controller_path)
    build_path=Path(data)/'Builds/build-axone-admission-732244a2-01/build-result.json';built=read(build_path)
    job=read(Path(data)/'Reviews/build-axone-admission-732244a2-01/result.json')
    need(owner['root_commit']==controller['root_commit']==COMPILED_ROOT,'build_source_changed')
    need(controller['finished']and controller['complete']and controller['full_sdk_compiled']and not controller['models_executed'],'full_build_controller_not_accepted')
    need(built['completed']and built['error']is None and all(built[k]==0 for k in('configure_exit','build_exit','deployment_exit')),'full_build_commands_failed')
    recipe=read(source/EXTRA[-1])
    need([r['target']for r in built['preflight_exits']]==recipe['preflight_targets']and len(built['preflight_exits'])==3 and all(r['exit_code']==0 for r in built['preflight_exits']),'actual_P7_P8_interleaved_objects_not_compiled')
    need(all(controller.get(k)is True for k in('actual_P7_translation_unit_compiled','actual_P8_translation_unit_compiled','actual_interleaved_translation_unit_compiled')),'interleaved_CPP_compiler_admission_missing')
    need(owner['build_owned_job']==job and job['all_processes_closed']is True and job['validity']=='valid'and job['returncode']==0,'build_job_not_closed')
    auxiliary={}
    if not(job['execution']=='completed'and job['descendants_terminated']is False):
        need(job['execution']=='descendants_remaining'and job['descendants_terminated']is True and owner['complete']is False,'unexpected_original_build_failure')
        observer_path=CONTROL/'interleaved-sdk269-auxiliary-observer-03/result.json';observer=read(observer_path)
        need(observer['finished']and observer['complete']and observer['build_owned_job_result']==job,'auxiliary_observer_not_closed')
        known={r['pid']:r for r in observer['auxiliaries']}
        for pid in remaining_auxiliary_pids(job):
            need(pid in known,'unknown_remaining_build_process');row=known[pid]
            need(row['job_membership_verified']and row['query_handle_retained']and row['same_handle_exit_times']is not None,'auxiliary_identity_not_captured')
            need(Path(row['executable']).name.lower()in('conhost.exe','vctip.exe','mspdbsrv.exe'),'remaining_process_is_not_compiler_auxiliary')
            need(row['same_handle_exit_times']['creation_filetime']==row['creation_filetime']and record(row['executable'])==row['image_record'],'auxiliary_identity_changed')
            need(int(row['same_handle_exit_times']['exit_filetime'])>=int(job['process_times']['exit_filetime']),'auxiliary_was_not_remaining_at_main_exit')
        auxiliary=dict(original_owner_remains_negative=True,observer=record(observer_path),job=job)
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    closure=source_closure(Path(source))
    need(closure==controller['source_before']==controller['source_after'],'compiled_source_changed')
    need(all(r['status']==''and ('recorded_gitlink'not in r or r['head']==r['recorded_gitlink'])for r in closure.values()),'dirty_compiled_closure')
    build=Path(r'C:\Projects\nmsdk-axone-builds')/BUILD_NAME
    need(Path(cache).resolve()==(build/'CMakeCache.txt').resolve(),'wrong_compiled_cache')
    original=Path(data)/'Runtime'/BUILD_NAME;full=inventory(original)
    projected={n:r for n,r in full.items()if not(n.startswith('Lib.CMake/')and n.lower().endswith('.lib'))}
    need(bool(projected)and inventory(runtime)==projected,'runtime_projection_changed')
    result.update(scope='completed_compiled_artifacts_and_separate_metadata_tools_only',full_P8_accepted=False,
        source_closure=closure,build_evidence=[record(p)for p in(owner_path,controller_path,build_path)],
        original_build_auxiliary_failure=auxiliary,runtime_files=projected,cache=record(cache))
    return result
