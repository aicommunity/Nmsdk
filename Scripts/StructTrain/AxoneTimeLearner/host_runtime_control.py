"""Physical qualification of b80; the fingerprint comes from captured CPP33."""
import re
from bound_runtime_control import output_bytes,guard_reason,LIMITS,TEST,CONDITION,GIB
ROOT='b80d969ba8fdd93227673bb6a48047aa28b70c42'
NODES={'AQUA3060':'n15','MINIPC':'n08','RYZEN7-5825U':'n14'}
PROFILE='windows_host_runtime_serial_m4_v1'
PRODUCERS=('Run-AxoneHostRuntimeControl.py','host_runtime_control.py','bound_runtime_control.py','node_archive_drive.py')

def need(v,reason):
    if not v:raise ValueError('host_runtime_control_'+reason)

def metadata_label(node):
    need(node in NODES,'metadata_node')
    return 'engineering-host33-b80d969b-01' if node=='AQUA3060' else 'main-evaluation-admission-host-b80d969b-'+NODES[node]+'-01'

def label(node):
    need(node in NODES,'label_node');return 'host-control-b80d969b-'+NODES[node]+'-01'

def validate(value,node,admitted_fingerprint):
    """The caller must supply the independently loaded CPP33 fingerprint."""
    need(node in NODES and value.get('execution_node')==node,'node')
    need(value.get('kind')=='axone_host_runtime_serial_control_contract' and type(value.get('schema_version'))is int and value['schema_version']==1,'kind')
    need(value.get('compiled_root_commit')==ROOT and value.get('execution_profile')==PROFILE,'compiled_root')
    need(type(admitted_fingerprint)is str and re.fullmatch('[0-9a-f]{64}',admitted_fingerprint) and
        value.get('runtime_fingerprint')==admitted_fingerprint,'captured_cpp33_fingerprint')
    need(value.get('expected_test_ids')==[TEST] and value.get('condition_record',{}).get('workspace_path')==CONDITION,'one_frozen_control')
    need(value.get('plasticity_enabled')is False and value.get('scientific_matrix_executed')is False and
        value.get('maximum_parallel_workers')==1,'no_scientific_or_plasticity_admission')
    need(value.get('execution_limits')==LIMITS,'fixed_limits')
    need(value.get('attempt_id')==label(node) and value.get('case_id')=='host_runtime_m4_'+NODES[node],'permanent_identity')
    need(re.fullmatch('[0-9a-f]{40}',value.get('producer_root_commit','')),'producer_root')
    records=value.get('producer_records',[])
    need(len(records)==len(PRODUCERS) and {r.get('workspace_path')for r in records}==
        {'Scripts/StructTrain/AxoneTimeLearner/'+name for name in PRODUCERS},'producer_inventory')
    for row in records:
        need(type(row.get('canonical_lf_bytes'))is int and row['canonical_lf_bytes']>0 and
            re.fullmatch('[0-9a-f]{64}',row.get('canonical_lf_sha256','')),'producer_record')
    for key in ('primary_claim','capacity_ticket','metadata_pointer'):
        r=value.get(key,{})
        need(set(r)=={'archive_relative','bytes','sha256'} and type(r['bytes'])is int and r['bytes']>0 and
            re.fullmatch('[0-9a-f]{64}',r['sha256']) and not r['archive_relative'].startswith(('/','\\')) and
            ':'not in r['archive_relative'] and '..'not in r['archive_relative'].replace('\\','/').split('/'),'reference_'+key)
    need(value['primary_claim']['archive_relative'].startswith('Claims/HostRuntimeControl/'),'claim_scope')
    need(value['capacity_ticket']['archive_relative']=='Reservations/MainDisk/'+label(node)+'.json','ticket_scope')
    need(value['metadata_pointer']['archive_relative']=='Seals/'+metadata_label(node)+'/pointer.archive.json','metadata_scope')
