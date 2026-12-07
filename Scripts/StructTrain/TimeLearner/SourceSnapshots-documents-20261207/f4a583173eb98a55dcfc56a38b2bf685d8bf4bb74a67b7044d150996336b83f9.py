"""Finish interrupted Python postprocessing of an already completed Native case.

No process is launched and no existing file is rewritten. A separately named
manifest and terminal retain the original failed controller and its reason.
Only a completed, captured, closed Native invocation is eligible.
"""
from pathlib import Path
import json

from .native_pipeline_worker import (audit_execution,audit_run_manifest,validate_job,
    _load_source_case,_artifact_files,_record,_signed)
from .contained_process import inspect
from .runtime import file_record
from .recognition_metrics import load_physical_model_data_evaluation
from .trial_response_timing import summarize_trial_timing
from .linux_parallel_frozen_orders import verify_closed_limits


def load(p):return json.loads(Path(p).read_bytes())
def require(value,reason):
    if not value:raise ValueError(reason)
def write(p,v):
    with Path(p).open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')


def recover(case,output,request,declaration):
    case=Path(case).resolve(strict=True);output=Path(output).resolve(strict=True)
    q=load(request);case_id=case.name;R=case/'run';M=R/'postprocessing-recovered-run-manifest.json'
    T=case/'postprocessing-recovered-terminal.json';proof=output/'closed-case-recovery-proof.json'
    require(case.parent.parent==Path(q['base'])/'readbacks' and case_id in declaration['cases'] and
        not M.exists() and not T.exists() and not proof.exists(),'closed_case_recovery_owned_new_metadata')
    require(not(R/'run-manifest.json').exists() and not(case/'terminal.json').exists(),
        'closed_case_recovery_not_an_existing_completed_case')
    outer=inspect(case/'controller/contained');inner=inspect(R/'process/contained')
    verify_closed_limits(case/'controller/contained',outer,q['worker_memory_bytes'])
    verify_closed_limits(R/'process/contained',inner,q['native_memory_bytes'])
    controller=load(case/'controller/result.json');process=load(R/'process/result.json')
    require(controller['execution']=='process_error' and controller['reason']=='parallel_orders_cancelled' and
        controller['all_processes_closed'] and process['execution']=='completed' and
        process['returncode']==0 and process['runtime_provenance']=='loaded_files_captured' and
        process['all_processes_closed'],'closed_case_recovery_completed_Native_required')
    native_request=load(R/'process/contained/request.json')
    require(native_request['controller']==dict(pid=outer['binding']['initial_main_pid'],
        start_ticks=outer['binding']['initial_start_ticks']),'closed_case_recovery_controller_binding')
    before=[_record(p,R)for p in _artifact_files(R)]
    runtime=load(R/'process/runtime.json');job=load(R/'input/job.json')
    require(file_record(Path(q['runtime']['path']))==q['runtime'] and runtime==load(q['runtime']['path']) and
        job==load(case/'job.json'),'closed_case_recovery_unchanged_runtime_and_job')
    sources=[p for p in (R/'input/source').iterdir()if p.is_file()]
    require(len(sources)==1,'closed_case_recovery_single_bound_source');source=sources[0]
    model=_load_source_case('physical-model-evaluate',source)
    preflight=validate_job('physical-model-evaluate',job,model)
    analysis=audit_execution('physical-model-evaluate',R/'native',job,model)
    require(analysis['frozen_model_verified'] and analysis['metrics']['model_revision']==q['model_revision'] and
        analysis['metrics']['effective_threshold']==q['threshold'],'closed_case_recovery_frozen_model_changed')
    from .job_source_transport import TRANSPORT
    import Scripts.StructTrain.TimeLearner.native_pipeline_worker as pipeline
    manifest=dict(kind='timelearner_native_pipeline_run_manifest',schema_version=5,operation='physical-model-evaluate',
        process_policy=load(R/'input/process-policy.json'),job_source_transport=dict(transport=TRANSPORT,path='input/native-job-source.json'),
        execution=process['execution'],validity='valid',job_sha256=job['sha256'],source_package_path=source.relative_to(R).as_posix(),
        runtime_fingerprint=runtime['runtime_fingerprint'],source_closure=runtime['source_closure'],preflight=preflight,analysis=analysis,
        analysis_code=[dict(path=p.name,sha256=file_record(p)['sha256'])for p in sorted(Path(pipeline.__file__).parent.glob('*.py'))],
        artifacts=before,independent_partition_verified=False,evaluation_verdict=None)
    write(M,_signed(manifest));require(audit_run_manifest(M)['run_evidence_consistent'],'closed_case_recovery_full_pipeline_audit')
    require([_record(p,R)for p in _artifact_files(R)if p!=M]==before,'closed_case_recovery_original_bytes_changed')
    spec,observations=load_physical_model_data_evaluation(R/'native/evaluation.json');metrics=analysis['metrics']
    require(len(observations)==8,'closed_case_recovery_complete_eight_required')
    row=declaration['cases'][case_id]
    write(proof,dict(kind='timelearner_closed_Native_postprocessing_recovery',schema_version=1,
        original_case_directory=str(case),original_controller_result=file_record(case/'controller/result.json'),
        completed_native_result=file_record(R/'process/result.json'),recovered_manifest=file_record(M),
        original_files_unchanged=True,original_failed_controller_not_relabelled=True,new_Native_calls=0))
    write(T,dict(execution='completed',validity='valid',case_id=case_id,design=row['design'],counts=metrics['pooled_counts'],
        timing=summarize_trial_timing(spec,observations,metrics),model_revision=q['model_revision'],threshold=q['threshold'],
        source_training_outcome=q['original_training_outcome'],condition_fingerprint=row['condition']['condition_fingerprint'],
        native_manifest=file_record(M),controller_postprocessing_recovery=file_record(proof),
        source_controller_execution='process_error',Native_execution='completed',new_Train=False,new_Native_calls=0,
        new_threshold_selection=False,all_native_groups_closed=True,scientific_verdict=None))
    return file_record(T)
