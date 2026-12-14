"""Finite admission of completed build files, preserving failed Job cleanup."""
import hashlib
import json
from pathlib import Path

ROOT='0e7b1271b5339578553c04e29d41995f4ad7f8fa'
JOB='Local\\AxoneWorker-c2bd1437-6a64-4a1a-b5bb-b85f14fdf517'
CTL=Path(r'C:\Projects\nmsdk-axone-control')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')


def need(value,reason):
    if not value:raise RuntimeError('bound_artifact_'+reason)


def read(path):return json.loads(Path(path).read_bytes())
def record(path):
    raw=Path(path).read_bytes();return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def metadata(stage,commands,job,before,after,attempt,owner,current):
    need(stage.get('kind')=='axone_bound_main_p6_build'and stage.get('root_commit')==ROOT and
        stage.get('finished')is True and stage.get('complete')is True and stage.get('full_sdk_compiled')is True and
        stage.get('models_executed')is False,'completed_build_stage')
    need(commands.get('kind')=='axone_server15_build_result'and commands.get('completed')is True and
        commands.get('error')is None and all(commands.get(k)==0 for k in ('configure_exit','build_exit','deployment_exit'))and
        len(commands.get('preflight_exits',[]))==3 and all(r.get('exit_code')==0 for r in commands['preflight_exits']),
        'all_real_build_commands_zero')
    need(job.get('kind')=='axone_windows_owned_worker_result'and job.get('job_name')==JOB and
        job.get('execution')=='descendants_remaining'and job.get('reason')=='descendants_remaining'and
        job.get('validity')=='valid'and job.get('returncode')==0 and job.get('all_processes_closed')is True and
        job.get('descendants_terminated')is True and job.get('descendants_at_main_exit')==[1520]and
        job.get('job_pids_after_main_signal')==[1520],'exact_closed_auxiliary_cleanup_failure')
    need(before==after and before.get('bound_conditions')==260 and before.get('source_closure')==current and
        current['root']['head']==ROOT and current['Bin']['head']=='552278c42bfce4ccde6b05bd70a5d0ba923fe7a6'and
        all(v.get('status')==''for v in current.values()),'unchanged_actual_source')
    need(attempt.get('root_commit')==ROOT and attempt.get('vc_tools_version')=='14.40.33807'and
        attempt.get('vcpkg_commit')=='5cad485d1ddb649c8fa1022bf0b3908555e6e6ba'and
        attempt.get('qt_root')==r'C:\Qt\5.15.2\msvc2019_64'and attempt.get('jobs')==6,
        'exact_compiled_profile')
    need(owner.get('root_commit')==ROOT and owner.get('finished')is True and owner.get('complete')is False and
        owner.get('phase')=='full_bound_sdk_build'and owner.get('main_p6_dispatch_requested')is False and
        owner.get('build_owned_job')==job,'original_failure_not_promoted')
    return dict(compiled_files_admitted=True,build_repeated=False,original_failed_owner_promoted=False,
        auxiliary_descendant_identity_known=False,original_job_cleanup_forced=True,
        actual_new_binary_25_case_admission_still_required=True,main_p6_models_executed=False)


def admit(current):
    stage=CTL/'bound-main-p6-build-0e7b1271-01';build=DATA/'Builds/build-main-p6-0e7b1271-01'
    paths=[stage/'state.json',build/'build-result.json',DATA/'Reviews/bound-main-p6-build-0e7b1271-01/result.json',
        stage/'source-before.json',stage/'source-after.json',build/'build-attempt.json',
        CTL/'bound-main-p6-203-run-02/steps/result.json']
    proof=metadata(*[read(p)for p in paths],current)
    parent=read(CTL/'bound-main-p6-203-run-02/result.json');job=parent.get('sequence_owned_job',{})
    need(parent.get('finished')is True and parent.get('complete')is False and
        job.get('execution')=='process_error'and job.get('validity')=='valid'and job.get('returncode')==1 and
        job.get('all_processes_closed')is True and job.get('descendants_terminated')is False,
        'closed_original_sequence')
    for path in (DATA/'Runtime/0e7b1271-main-p6-projection-01',
        DATA/'NativeChecks/main-evaluation-admission-full-0e7b1271-01',
        CTL/'main-evaluation-matrix-0e7b1271-01'):
        need(not path.exists(),'no_existing_admission_or_main_matrix')
    proof['evidence']=[record(p)for p in paths]+[record(CTL/'bound-main-p6-203-run-02/result.json')]
    return proof
