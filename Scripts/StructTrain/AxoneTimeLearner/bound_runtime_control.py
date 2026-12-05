"""Finite admission for a fresh numerical control of the changed 0af executable."""
import re
ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
NODES={'AQUA3060':'n15','MINIPC':'n08','RYZEN7-5825U':'n14'}
TEST='P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen'
CONDITION='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/local-m4-v1/aligned_teacher_frozen.json'
PROFILE='windows_bound_runtime_serial_m4_v1'
GIB=1024**3
LIMITS=dict(memory_bytes=GIB,maximum_processes=8,maximum_wall_seconds=1800,
    maximum_primary_bytes=2*GIB,maximum_log_bytes=8*1024**2,minimum_free_bytes=64*GIB,reserved_bytes=3*GIB)
PRODUCERS=('Run-AxoneBoundRuntimeControl.py','bound_runtime_control.py','node_archive_drive.py')
def need(value,reason):
    if not value:raise ValueError('bound_runtime_control_'+reason)
def validate(value,node):
    need(node in NODES and value.get('execution_node')==node,'exact_node')
    need(value.get('kind')=='axone_bound_runtime_serial_control_contract' and type(value.get('schema_version'))is int and value['schema_version']==1,'kind')
    need(value.get('compiled_root_commit')==ROOT and value.get('execution_profile')==PROFILE,'fixed_runtime')
    need(value.get('expected_test_ids')==[TEST] and value.get('condition_record',{}).get('workspace_path')==CONDITION,'one_frozen_control')
    need(value.get('plasticity_enabled')is False and value.get('scientific_matrix_executed')is False and
        value.get('maximum_parallel_workers')==1,'no_scientific_or_plasticity_admission')
    need(value.get('execution_limits')==LIMITS,'fixed_limits')
    need(value.get('attempt_id')=='bound-control-0af2f8e0-'+NODES[node]+'-01' and
        value.get('case_id')=='bound_runtime_m4_'+NODES[node],'permanent_identity')
    need(re.fullmatch('[0-9a-f]{40}',value.get('producer_root_commit','')),'producer_root')
    need(value.get('runtime_fingerprint')=='30ee8b560b033a07a49e1c2694d012b8088a516f77fb18b5d4857864951676dc','runtime_fingerprint')
    records=value.get('producer_records',[])
    need(len(records)==len(PRODUCERS) and {r.get('workspace_path')for r in records}==
        {'Scripts/StructTrain/AxoneTimeLearner/'+name for name in PRODUCERS},'producer_inventory')
    for row in records:
        need(type(row.get('canonical_lf_bytes'))is int and row['canonical_lf_bytes']>0 and
            re.fullmatch('[0-9a-f]{64}',row.get('canonical_lf_sha256','')),'producer_record')
    for key in('primary_claim','capacity_ticket','metadata_pointer'):
        row=value.get(key,{})
        need(set(row)=={'archive_relative','bytes','sha256'} and type(row['bytes'])is int and row['bytes']>0 and
            re.fullmatch('[0-9a-f]{64}',row['sha256']) and not row['archive_relative'].startswith(('/','\\')) and
            ':'not in row['archive_relative'] and '..'not in row['archive_relative'].replace('\\','/').split('/'),'reference_'+key)
    need(value['primary_claim']['archive_relative'].startswith('Claims/BoundRuntimeControl/'),'claim_scope')
    need(value['capacity_ticket']['archive_relative']=='Reservations/MainDisk/'+value['attempt_id']+'.json','ticket_scope')
    tag=''if node=='AQUA3060'else'-'+NODES[node]
    need(value['metadata_pointer']['archive_relative']=='Seals/main-evaluation-admission-full-0af2f8e0'+tag+'-01/pointer.archive.json','metadata_scope')
def output_bytes(output):
    total=logs=0
    for path in output.rglob('*'):
        try:
            if not path.is_file():continue
            size=path.stat().st_size
        except FileNotFoundError:continue
        total+=size
        if path.suffix=='.log':logs+=size
    return total,logs
def guard_reason(primary,logs,free):
    if primary>=LIMITS['maximum_primary_bytes']-32*1024**2:return 'primary_threshold'
    if logs>=LIMITS['maximum_log_bytes']-1024**2:return 'log_threshold'
    if free<LIMITS['minimum_free_bytes']:return 'free_disk_threshold'
    return None
