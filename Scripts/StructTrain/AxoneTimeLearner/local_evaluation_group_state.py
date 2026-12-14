"""Verify a genuinely closed ten-outcome P6 group without executing a model."""
from __future__ import annotations

from pathlib import Path
from . import main_evaluation_lineage as h
from . import all_span_local_evaluation as e
from . import local_evaluation_group_admission as admission
from .windows_group_reservation import private, record

KIND='axone_local_evaluation_native_group_execution'
METHODS=('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')


def members(span):
    h.need(type(span) is int and span in e.SPANS,'local_group_known_duration')
    return [f'span{span}_{state}_{method}' for state in ('uniform','hetero') for method in METHODS]


def checked_inventory(value):
    h.need(value.get('kind')==KIND and type(value.get('schema_version')) is int and value['schema_version']==1 and
        value.get('analysis_complete') is True and value.get('native_group_complete') is True and
        value.get('all_owned_worker_jobs_closed') is True and value.get('independent_evaluation_audit_complete') is False and
        value.get('classification_evaluated') is False and value.get('new_training') is False and
        type(value.get('cases')) is dict and set(value['cases'])==set(members(value.get('span_ms'))),
        'local_native_group_complete_inventory')
    h.need(len({r['native_pointer']['path'] for r in value['cases'].values()})==10,'local_native_group_reused_native_pointer')


def verify(data,pointer_path,seal,root_commit,source,case_id=None):
    data=private(data).resolve(strict=True);source=private(source).resolve(strict=True)
    pointer_path=private(pointer_path).resolve(strict=True)
    pointer=h.verified_pointer(data,pointer_path,seal,False);folder=h.member(data,pointer['attempt_relative'])
    value=h.read(folder/'result.json');checked_inventory(value)
    h.need(value['root_commit']==root_commit and value['producer_sha256']==
        h.sha((source/(h.SCRIPTS+'run_local_evaluation_native_group.py')).read_bytes()),'local_native_group_root_or_producer_changed')
    h.need(case_id is None or case_id in value['cases'],'local_native_group_case_missing')
    capture=h.read(folder/'group-capture.json');registry=private(capture['directory']).resolve(strict=True)
    h.need(registry.is_relative_to(data/'GroupWorkers'),'local_native_group_registry_scope')
    files={str(private(p).resolve(strict=True)):p for p in registry.rglob('*') if p.is_file()}
    h.need(set(files)=={r['path'] for r in capture['files']} and all(record(files[r['path']])==r for r in capture['files']),
        'local_native_group_registry_bytes_changed')
    group=h.read(folder/'group-run.json');manifest=h.read(registry/'groups'/value['group_id']/'manifest.json')
    state=h.read(registry/'groups'/value['group_id']/'state.json')
    h.need(group['all_owned_worker_jobs_closed'] is True and group['all_workers_completed'] is True and
        state['state']=='closed' and state['closure']['mode']=='owned_jobs_closed' and len(state['closure']['jobs'])==10 and
        all(r['pids']==[] for r in state['closure']['jobs']) and len(manifest['workers'])==10 and
        {r['case_id'] for r in manifest['workers']}==set(value['cases']),'local_native_group_real_outer_closure_required')
    for selected,row in value['cases'].items():
        path=private(row['native_pointer']['path']).resolve(strict=True)
        h.need(record(path)==row['native_pointer'],'local_native_group_native_pointer_changed')
        native=e.evaluation_case(data,path,seal);gate=native['gate']
        h.need(native['case_id']==selected and native['pointer']['manifest']['sha256']==row['native_manifest_sha256'] and
            native['pointer']['status']['process_closure']=='bound_windows_job_closed' and
            h.read(gate/'runtime.json')['source_closure']['root']['head']==root_commit,'local_native_group_native_scope_changed')
        before=h.read(gate/'native-group-admission-before.json');after=h.read(gate/'native-group-admission-after.json')
        h.need(before==after and before['execution_scope']==admission.SCOPE and before['group_id']==value['group_id'] and
            before['case_id']==selected and before['scientific_condition_admitted'] is True and
            before['scientific_execution_authorized'] is True and before['classification_attested'] is False and
            before['caller_kernel_job_membership_verified'] is True and before['coordinator_lock_observed_held'] is True,
            'local_native_group_actual_slot_admission_required')
    return {'kind':'axone_local_evaluation_preexecuted_group_admission','schema_version':1,'group_pointer':record(pointer_path),
        'root_commit':root_commit,'group_id':value['group_id'],'span_ms':value['span_ms'],'native_cases':10,
        'all_owned_jobs_closed':True,'new_model_executed':False,'independent_evaluation_audit_attested':False}
