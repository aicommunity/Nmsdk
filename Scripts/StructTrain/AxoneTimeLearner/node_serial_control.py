"""Finite admission for the first physical M4 control on each Windows peer."""
from __future__ import annotations

ROOT='2afbe2145151b9f11f9a93649ec1d3a34cb1ae77'
NODES={'MINIPC':'n08','RYZEN7-5825U':'n14'}
TEST='P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen'
PROFILE='windows_node_serial_m4_v1'
GIB=1024**3
LIMITS=dict(memory_bytes=GIB,maximum_processes=8,maximum_wall_seconds=1800,
    maximum_primary_bytes=2*GIB,maximum_log_bytes=8*1024**2,minimum_free_bytes=64*GIB,
    reserved_bytes=3*GIB)


def need(value,reason):
    if not value:raise ValueError(reason)


def validate(contract,node):
    need(node in NODES and contract.get('execution_node')==node,'node_control_exact_node')
    need(contract.get('kind')=='axone_windows_node_serial_control_contract' and
        type(contract.get('schema_version')) is int and contract['schema_version']==1,
        'node_control_contract_kind')
    need(contract.get('compiled_root_commit')==ROOT and contract.get('execution_profile')==PROFILE and
        contract.get('expected_test_ids')==[TEST] and contract.get('models_executed_by_tests') is True and
        contract.get('scientific_matrix_executed') is False and contract.get('maximum_parallel_workers')==1,
        'node_control_fixed_physical_control')
    need(contract.get('execution_limits')==LIMITS,'node_control_fixed_limits')
    revision=contract.get('contract_revision',1)
    need(type(revision) is int and revision in (1,2),'node_control_contract_revision')
    suffix='02'if revision==2 else '01'
    need(contract.get('attempt_id')=='node-control-2afbe214-'+NODES[node]+'-'+suffix and
        contract.get('case_id')=='node_serial_m4_'+NODES[node],'node_control_permanent_identity')
    if revision==2:
        binding=contract.get('precalculation_recovery',{})
        need(binding.get('original_attempt_id')=='node-control-2afbe214-'+NODES[node]+'-01' and
            binding.get('model_calculate_called') is False and
            binding.get('original_primary_producer_root_commit')=='bd09f593b3f9b177fe7315581e4816224a3c9d58' and
            type(binding.get('negative_pointer')) is dict and type(binding.get('admission')) is dict,
            'node_control_exact_precalculation_recovery')
    need(contract.get('baseline_manifest_sha256')==
        '688a2471bab154982bf51297639f981c43f3dae915ae1b9d386ed1baec444eb9',
        'node_control_fixed_baseline')
    root=contract.get('producer_root_commit')
    need(type(root) is str and len(root)==40 and all(c in '0123456789abcdef'for c in root),'node_control_producer_commit')
    records=contract.get('producer_records')
    prefix='Scripts/StructTrain/AxoneTimeLearner/'
    need(type(records) is list and len(records)==4 and {r.get('workspace_path')for r in records}==
        {prefix+n for n in ('Run-AxoneNodeSerialControl.py','node_serial_control.py','Run-AxoneMetadataWorker.py','node_archive_drive.py')},
        'node_control_exact_producer_records')
    for r in records:
        need(type(r.get('canonical_lf_bytes')) is int and r['canonical_lf_bytes']>0 and
            type(r.get('canonical_lf_sha256')) is str and len(r['canonical_lf_sha256'])==64 and
            all(c in '0123456789abcdef' for c in r['canonical_lf_sha256']),'node_control_producer_record')
    need(contract.get('condition_record',{}).get('workspace_path')==
        'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/local-m4-v1/aligned_teacher_frozen.json',
        'node_control_condition_scope')
    references=[(name,contract.get(name))for name in ('primary_claim','capacity_ticket','metadata_pointer')]
    if revision==2:
        references.extend((name,binding[name])for name in ('negative_pointer','admission'))
        need(binding['negative_pointer'].get('archive_relative')=='Seals/'+binding['original_attempt_id']+'/pointer.archive.json' and
            binding['admission'].get('archive_relative','').startswith('Claims/NodeSerialControl/') and
            binding['admission'].get('archive_relative','').endswith('.recovery-02.json'),'node_control_recovery_reference_scope')
    for name,value in references:
        need(type(value) is dict and set(value)=={'archive_relative','bytes','sha256'} and
            type(value['archive_relative']) is str and value['archive_relative'] and
            not value['archive_relative'].startswith(('/','\\')) and ':' not in value['archive_relative'] and
            '..' not in value['archive_relative'].replace('\\','/').split('/') and
            type(value['bytes']) is int and value['bytes']>0 and type(value['sha256']) is str and
            len(value['sha256'])==64 and all(c in '0123456789abcdef' for c in value['sha256']),
            'node_control_invalid_reference:'+name)
    need(contract['primary_claim']['archive_relative'].startswith('Claims/NodeSerialControl/') and
        contract['capacity_ticket']['archive_relative']=='Reservations/MainDisk/'+contract['attempt_id']+'.json' and
        contract['metadata_pointer']['archive_relative']=='Seals/main-evaluation-admission-full-2afbe214-'+NODES[node]+
            '-03/pointer.archive.json','node_control_reference_scope')


def guard_reason(primary_bytes,log_bytes,free_bytes):
    if primary_bytes>=LIMITS['maximum_primary_bytes']-32*1024**2:return 'node_control_primary_threshold'
    if log_bytes>=LIMITS['maximum_log_bytes']-1024**2:return 'node_control_log_threshold'
    if free_bytes<LIMITS['minimum_free_bytes']:return 'node_control_free_disk_threshold'
    return None


def output_bytes(output):
    total=logs=0
    for path in output.rglob('*'):
        # QSaveFile atomically renames temporary files. Disappearing output
        # names are normal between directory enumeration and stat.
        try:
            if not path.is_file():continue
            size=path.stat().st_size
        except FileNotFoundError:continue
        total+=size
        if path.suffix=='.log':logs+=size
    return total,logs
