"""Insert qualified frozen controls after original stages; fence only idle288."""
import copy
import native_sequence_guard as original

OLD_ROOT='35ee1a4c2909782d3baa9004df34222483933b04'
PIPELINE_ROOT='a155e212f21d8d2f7847331b9efd0e6bab2da0f2'
PIPELINE_BIN='f94c893bdeed94ad000f4343c2ccc73d7d256f8b'
PIPELINE_WORKSPACE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/native-group-control-2d04abb4-v3/pipeline301.json'
PIPELINE_RECORD=dict(bytes=1291,sha256='8b6e78ab5c228b7349081b3d5ae0abf0f310a1066636c0410e3b478535a5af7f')
closed_stage=original.closed_stage


def need(condition,reason):
    if not condition:raise ValueError('native_control_sequence_'+reason)


def launch(value):
    need(value['original_waiter_pid']==16464 and value['original_waiter_creation_unix_ms']==1796602288170 and
        value['old_sequence_producer']==OLD_ROOT,'declared_idle288_identity')
    legacy=copy.deepcopy(value);legacy.update(original_waiter_pid=11536,original_waiter_creation_unix_ms=1796582704978)
    expected=original.launch(legacy)
    need(value['controller_envelope']==dict(memory_bytes=32*1024**3,maximum_processes=64,maximum_wall_seconds=345000),
        'controller_envelope')
    need(value['control_pipeline']==dict(root_commit=PIPELINE_ROOT,bin_commit=PIPELINE_BIN,workspace_path=PIPELINE_WORKSPACE,
        record=PIPELINE_RECORD,memory_bytes=24*1024**3,maximum_processes=64,maximum_wall_seconds=48000,
        direct_sequence_parent_required=True,after_original216_and_targeted13=True,before_original_poller_resume=True),
        'qualified_control_pipeline_binding')
    return expected


def handoff(config,old,ready,original195,*,producer_root,no_native_outputs,same_waiter_identity):
    launch(config)
    need(old['kind']=='axone_reserved_native_sequence_owner' and old['producer_root']==OLD_ROOT and
        old['finished'] is False and old['complete'] is False and old['models_executed'] is False and
        old['phase']=='waiting_for_original175_and195_closure' and old['stages']=={},'waiter288_not_idle')
    need(ready['kind']=='axone_native_sequence_ready' and ready['producer_root']==producer_root and
        ready['source_admission_verified'] is True and ready['models_executed'] is False and
        ready['awaiting_metadata_handoff'] is True and type(ready['pid']) is int and ready['pid']>0 and
        ready['control_pipeline_root']==PIPELINE_ROOT,'replacement_not_ready')
    envelope=ready['controller_envelope']
    need(envelope['verified'] is True and envelope['pid']==ready['pid'] and
        {k:envelope['actual_kernel_limits'][k] for k in ('flags','memory_bytes','maximum_processes')}==
        dict(flags=8712,memory_bytes=32*1024**3,maximum_processes=64),'replacement_not_bounded')
    need(original195==dict(pid=10588,running=True,creation_unix_ms=1796592816864,owner_finished=False),'original195_not_live')
    need(no_native_outputs is True and same_waiter_identity is True,'native_already_started_or_wrong_process')
    return dict(waiter_was_idle=True,original195_running=True,original216_not_started=True,
        no_native_or_scientific_process_stop_authorized=True)


def resume_admitted(stages,job,pipeline):
    return (set(stages)=={'shared216','targeted13'} and all(closed_stage(v) for v in stages.values()) and
        job.get('all_processes_closed') is True and job.get('validity')=='valid' and
        job.get('execution') in ('completed','process_error') and job.get('returncode') in (0,1) and
        job.get('descendants_terminated') is False and pipeline.get('source_root')==PIPELINE_ROOT and
        pipeline.get('compiled_root')=='2d04abb47fb0feca0782f0986bd7c254aa43c8aa' and
        pipeline.get('finished') is True and pipeline.get('all_owned_jobs_closed') is True and
        pipeline.get('safe_to_resume_original_science') is True)
