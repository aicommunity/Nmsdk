"""One immutable dispatch identity for each original missing P6 tail."""
import hashlib,json,re
ROOT='63e99adf89d52de7105113ad8878ad35d3f44142'
PROFILE='P6-main-retained-window-continuation-v1'
PREFIX='P6Retained/AxoneRetainedMainEvaluation.ImportsFrozenPostCalModelAndMeasuresOnlyMissingWindows/'
PRODUCERS=('Run-AxoneRetainedMainWorker.py','qualified_axone_runtime.py','retained_main_runtime_contract.py','Seal-Server15Attempt.py','retained_main_group_admission.py')
def need(v,reason):
    if not v:raise ValueError('retained_main_runtime_'+reason)
def identity(condition):
    need(condition['kind']=='axone_retained_main_p6_continuation_condition'and condition['original_native_execution_verified']is False and
        condition['training_repeated']is False and condition['calibration_repeated']is False and condition['complete_old_windows_repeated']is False,'condition_scope')
    value=dict(protocol_id=PROFILE,condition_id=condition['id'],original_native_manifest_sha256=condition['original_native_pointer']['manifest_sha256'],
        post_cal_archive_raw_sha256=condition['post_cal_archive']['raw_sha256'],missing_windows=[r['id']for r in condition['windows']])
    raw=json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest(),value
def validate(value,condition,original,source_record,ordinal,node):
    need(node=='AQUA3060'and value['execution_node']==node,'authority_node')
    need(value['kind']=='axone_retained_main_native_contract'and type(value['schema_version'])is int and value['schema_version']==1 and
        value['compiled_root_commit']==ROOT and value['runtime_profile']=='retained_main'and value['protocol_id']==PROFILE,'contract_scope')
    need(value['case_id']==condition['id']and value['condition_record']==source_record and value['expected_test_ids']==[PREFIX+condition['id']]and
        value['attempt_id']==f'retained-main-63e99adf-{ordinal:03d}-01','one_exact_condition')
    need(value['execution_limits']==original['execution_limits']and value['maximum_new_presentations']==len(condition['windows'])and
        value['maximum_parallel_native_workers']==10,'unchanged_limits_and_tail')
    key,expected=identity(condition);need(value['primary_identity']==expected and value['primary_key']==key,'permanent_identity')
    need(re.fullmatch('[0-9a-f]{40}',value['producer_root_commit'])and re.fullmatch('[0-9a-f]{64}',value['runtime_fingerprint']),'producer_and_runtime_hash')
    records=value['producer_records'];need(len(records)==len(PRODUCERS)and {r['workspace_path']for r in records}==
        {'Scripts/StructTrain/AxoneTimeLearner/'+n for n in PRODUCERS},'producer_inventory')
    for r in records:need(type(r['canonical_lf_bytes'])is int and r['canonical_lf_bytes']>0 and re.fullmatch('[0-9a-f]{64}',r['canonical_lf_sha256']),'producer_record')
    need(value['primary_claim']['archive_relative']=='Claims/RetainedMainWindow/'+key+'.json'and
        value['capacity_ticket']['archive_relative']=='Reservations/MainDisk/'+value['attempt_id']+'.json','claim_and_ticket_scope')
