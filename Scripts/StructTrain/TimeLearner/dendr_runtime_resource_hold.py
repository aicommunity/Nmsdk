"""Temporary admission hold backed by actual closed failed-source audits."""
from .native_evidence import load,require
from .external_archive import resolve

HOLD='runs/study-control/resource-holds/native-train-f20000-20261211.json.archive.json'


def training_allowed(context,frequency):
    require(frequency in (2000,20000),'runtime_hold_unknown_frequency')
    if frequency==2000:return True
    path=context.checked()/HOLD
    if not path.exists():return True
    reference=load(path);hold=load(resolve(reference,context))
    require(hold['kind']=='dendr_timelearner2_Train_runtime_resource_hold' and hold['schema_version']==1 and
        hold['frequency_hz']==20000 and hold['method_conditions_removed']==0 and
        hold['native_memory_ceiling_bytes']==16*1024**3 and hold['Train_wall_ceiling_seconds']==86400 and
        len(hold['closed_failure_audits'])==3,'runtime_hold_declaration_changed')
    for ref in hold['closed_failure_audits']:
        audit=load(resolve(ref,context))
        require(audit['execution']=='completed' and audit['validity']=='valid' and audit['native_model_calls']==0 and
            audit['complete_scientific_result_recoverable_without_Train'] is False and
            audit['publication']['packing']['verification']['all_original_bytes_verified'] and
            audit['publication']['restoration']['source_archive_modified'] is False,'runtime_hold_requires_actual_retained_failures')
    return False
