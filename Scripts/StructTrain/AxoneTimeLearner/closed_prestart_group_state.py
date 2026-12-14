"""Read an actually closed ten-case P4 group; never execute or release work."""
from __future__ import annotations

from contextlib import redirect_stdout
import io
from pathlib import Path
from types import SimpleNamespace

from Scripts.StructTrain.AxoneTimeLearner import main_evaluation_lineage as h
from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as admission
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import private, record

KIND='axone_main_native_group_execution'


def checked_inventory(value):
    h.need(value.get('kind')==KIND and type(value.get('schema_version')) is int and value['schema_version']==1 and value.get('analysis_complete') is True and
        value.get('native_group_complete') is True and value.get('all_owned_worker_jobs_closed') is True and
        value.get('independent_training_audit_complete') is False and value.get('classification_evaluated') is False and
        type(value.get('cases')) is dict and len(value['cases'])==10,'main_native_group_complete_inventory')
    h.need(len({r['native_pointer']['path'] for r in value['cases'].values()})==10,'main_native_group_reused_native_pointer')


def verify(data,pointer_path,seal,root_commit,source,case_id=None):
    pointer_path=private(pointer_path).resolve(strict=True);source=private(source).resolve(strict=True)
    pointer=h.verified_pointer(data,pointer_path,seal,False);folder=h.member(data,pointer['attempt_relative'])
    value=h.read(folder/'result.json');checked_inventory(value)
    h.need(pointer['attempt_relative']=='Experiments/main-native-11b4de07-h13-02' and value.get('prestart_recovery'),
        'closed_prestart_finite_h13_required')
    h.need(value['root_commit']==root_commit,'main_native_group_root_changed')
    auxiliary=value.get('auxiliary_group_producer')
    if auxiliary is None:
        h.need(value['producer_sha256']==h.sha((source/(h.SCRIPTS+'run_main_native_group.py')).read_bytes()),
            'main_native_group_root_or_producer_changed')
    else:
        from Scripts.StructTrain.AxoneTimeLearner import registered_capture_supervision as registered
        name=h.SCRIPTS+'run_main_native_group.py'
        raw=registered.published(auxiliary['root_commit'],name)
        profile=auxiliary['registered_supervision_profile'];profile_path=private(profile['path']).resolve(strict=True)
        h.need(auxiliary['workspace_path']==name and auxiliary['bytes']==len(raw) and
            auxiliary['sha256']==h.sha(raw)==value['producer_sha256'] and
            auxiliary['original_compiled_source_changed'] is False and record(profile_path)==profile,
            'main_native_group_auxiliary_producer_changed')
        registered.admit(profile_path,source=source,protocol=source/(h.BASE+'protocols/P4-main-axone-training-v3.json'),
            selected_test_id='P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+next(iter(value['cases'])),data=data,seal=seal)
    h.need(case_id is None or case_id in value['cases'],'main_native_group_case_missing')
    capture=h.read(folder/'group-capture.json');registry=private(capture['directory']).resolve(strict=True)
    h.need(registry.is_relative_to(data/'GroupWorkers'),'main_native_group_registry_scope')
    files={str(private(p).resolve(strict=True)):p for p in registry.rglob('*') if p.is_file()}
    h.need(set(files)=={r['path'] for r in capture['files']} and all(record(files[r['path']])==r for r in capture['files']),
        'main_native_group_registry_bytes_changed')
    group=h.read(folder/'group-run.json');manifest=h.read(registry/'groups'/value['group_id']/'manifest.json')
    state=h.read(registry/'groups'/value['group_id']/'state.json')
    h.need(group['all_owned_worker_jobs_closed'] is True and group['all_workers_completed'] is True and
        state['state']=='closed' and state['closure']['mode']=='owned_jobs_closed' and len(state['closure']['jobs'])==10 and
        all(r['pids']==[] for r in state['closure']['jobs']) and len(manifest['workers'])==10 and
        {r['case_id'] for r in manifest['workers']}==set(value['cases']),'main_native_group_real_outer_closure_required')
    for selected,row in value['cases'].items():
        path=private(row['native_pointer']['path']).resolve(strict=True)
        h.need(record(path)==row['native_pointer'],'main_native_group_native_pointer_changed')
        native=h.native_case(data,path,seal,'training',selected);gate=native['gate']
        runtime=h.read(gate/'runtime.json')
        h.need(runtime['source_closure']['root']['head']==root_commit,'main_native_group_native_source_changed')
        if auxiliary is not None:
            supervision_before=h.read(gate/'registered-supervision-admission-before.json')
            h.need(supervision_before==h.read(gate/'registered-supervision-admission-after.json') and
                supervision_before['actor_root_commit']==auxiliary['root_commit'] and
                supervision_before['profile_record']=={k:profile[k] for k in ('bytes','sha256')} and
                runtime['auxiliary_supervision']==supervision_before and runtime['windows_backend']['sha256']==registered.BACKEND,
                'main_native_group_registered_supervision_not_rechecked')
        before=h.read(gate/'native-group-admission-before.json');after=h.read(gate/'native-group-admission-after.json')
        h.need(before==after and before['execution_scope']==admission.SCOPE and before['group_id']==value['group_id'] and
            before['case_id']==selected and before['scientific_condition_admitted'] is True and
            before['caller_kernel_job_membership_verified'] is True and before['coordinator_lock_observed_held'] is True,
            'main_native_group_actual_slot_admission_required')
        if value.get('prestart_recovery'):
            proof=before['prestart_recovery'];declared=value['prestart_recovery']
            h.need(proof['case_id']==selected and proof['plan']==declared['plan'] and proof['plan_bin_commit']==declared['bin_commit'] and
                proof['successor_attempt_id']==Path(path).parent.name and proof['original_cpp_started'] is False and
                proof['previous_training_repeated'] is False and proof['primary_claim_released'] is False and
                proof['original_primary_claim']==row['claim_record'] and record(private(proof['original_primary_claim']['path']))==row['claim_record'],
                'main_native_group_prestart_proof_changed')
    return {'kind':'axone_main_preexecuted_group_admission','schema_version':1,'group_pointer':record(pointer_path),
        'root_commit':root_commit,'group_id':value['group_id'],'native_cases':10,'all_owned_jobs_closed':True,
        'new_model_executed':False,'independent_training_audit_attested':False}
