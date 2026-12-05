"""Finite physical controls for captured CPP33/CPP51 runtimes, without Train."""
import hashlib,json,os,re
from pathlib import Path
import qualified_axone_runtime as runtime
need=runtime.need;read=runtime.read;record=runtime.record
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
TEST='P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen'
CONDITION=BASE+'P5/local-m4-v1/aligned_teacher_frozen.json'
NODES={'AQUA3060':'n15','MINIPC':'n08','RYZEN7-5825U':'n14'}
GIB=1024**3;MIB=1024**2
LIMITS=dict(native_memory_bytes=GIB,worker_memory_bytes=1280*MIB,coordinator_memory_bytes=512*MIB,
 aggregate_memory_bytes=13*GIB,minimum_free_memory_bytes=2*GIB,native_wall_seconds=1800,
 worker_wall_seconds=2100,barrier_wall_seconds=300,maximum_processes=8,maximum_workers=10,
 maximum_primary_bytes=64*MIB,maximum_log_bytes=2*MIB,reserved_primary_bytes=256*MIB,
 group_metadata_bytes=128*MIB,minimum_local_free_bytes=32*GIB,minimum_archive_free_bytes=64*GIB)
PRODUCERS=('Run-AxoneQualifiedRuntimeControl.py','Run-AxoneQualifiedRuntimeGroup.py',
 'qualified_runtime_control.py','qualified_axone_runtime.py','node_archive_drive.py','qualified_control_prestart.py')

def write(path,value):
    with Path(path).open('xb')as f:
        f.write((json.dumps(value,indent=2,allow_nan=False)+'\n').encode());f.flush();os.fsync(f.fileno())

def label(profile,node,role):
    runtime.metadata_label(profile,node)
    need(role=='serial'or re.fullmatch('p0[0-9]',role or ''),'control_role')
    return 'qc-'+runtime.PROFILES[profile]['root'][:8]+'-'+NODES[node]+'-'+role+'-01'

def identity(profile,node,role,fingerprint):
    runtime.metadata_label(profile,node)
    need(type(fingerprint)is str and re.fullmatch('[0-9a-f]{64}',fingerprint),'control_fingerprint')
    return dict(compiled_root_commit=runtime.PROFILES[profile]['root'],execution_node=node,
        role=role,selected_test_id=TEST,runtime_fingerprint=fingerprint)

def validate(value,node):
    profile=value.get('runtime_profile');runtime.metadata_label(profile,node)
    role=value.get('control_role');attempt=label(profile,node,role)
    need(value.get('kind')=='axone_qualified_runtime_control_contract'and type(value.get('schema_version'))is int and value['schema_version']==1,'control_kind')
    need(value.get('compiled_root_commit')==runtime.PROFILES[profile]['root']and value.get('execution_node')==node and
        value.get('attempt_id')==attempt and value.get('case_id')==role,'control_identity')
    need(value.get('execution_limits')==LIMITS and value.get('expected_test_ids')==[TEST]and
        value.get('plasticity_enabled')is False and value.get('scientific_matrix_executed')is False,'control_scope')
    need(value.get('primary_identity')==identity(profile,node,role,value.get('runtime_fingerprint')),'primary_identity')
    need(re.fullmatch('[0-9a-f]{40}',value.get('producer_root_commit','')),'producer_root')
    records=value.get('producer_records',[])
    need(len(records)==len(PRODUCERS)and {r.get('workspace_path')for r in records}=={SCRIPTS+n for n in PRODUCERS},'control_producer_inventory')
    for r in records:
        need(type(r.get('canonical_lf_bytes'))is int and r['canonical_lf_bytes']>0 and
            re.fullmatch('[0-9a-f]{64}',r.get('canonical_lf_sha256','')),'control_producer_record')
    for k in ('metadata_pointer','primary_claim','capacity_ticket'):
        r=value.get(k,{})
        need(set(r)=={'archive_relative','bytes','sha256'}and type(r['bytes'])is int and r['bytes']>0 and
            re.fullmatch('[0-9a-f]{64}',r['sha256'])and
            re.fullmatch('[A-Za-z0-9_./-]+',r['archive_relative'])and '..'not in r['archive_relative'].split('/')and
            not r['archive_relative'].startswith('/'),'control_reference_'+k)
    need(value['metadata_pointer']['archive_relative']=='Seals/'+runtime.metadata_label(profile,node)+'/pointer.archive.json','control_exact_metadata')
    if 'reservation_root_commit'in value:
        need(value['reservation_root_commit']=='7fbf822c4578ddfebb80e93a7cd6ed9d378d5785'and
            value['producer_root_commit']!=value['reservation_root_commit']and 'prestart_recovery'in value and
            value.get('metadata_revision')in('inventory-and-canonical-ticket-v2','archive-role-v3'),'control_finite_prestart_scope')
        if value['metadata_revision']=='archive-role-v3':
            need(role!='serial'and 'parallel_prestart_recovery'in value,'control_only_unstarted_parallel_v3')
    need(value['capacity_ticket']['archive_relative']=='Reservations/MainDisk/'+attempt+'.json'and
        value['primary_claim']['archive_relative'].startswith('Claims/QualifiedRuntimeControl/'),'control_claim_scope')
    r=value.get('condition_record',{})
    need(r.get('workspace_path')==CONDITION and type(r.get('canonical_lf_bytes'))is int and r['canonical_lf_bytes']>0 and
        re.fullmatch('[0-9a-f]{64}',r.get('canonical_lf_sha256','')),'control_condition')

def producers(value,own):
    for r in value['producer_records']:
        raw=(Path(own)/Path(r['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==r['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],'control_producer_changed')

def native_scope(document):
    """Used by the archive adapter before accepting even an unstarted failure."""
    profile=document.get('runtime_profile');node=document.get('execution_node');role=document.get('control_role')
    runtime.metadata_label(profile,node);label(profile,node,role)
    need(type(document.get('schema_version'))is int and document['schema_version']==1 and
        document.get('compiled_root_commit')==runtime.PROFILES[profile]['root']and
        document.get('expected_cases')==1 and document.get('selected_test_id')==TEST and
        document.get('models_requested')is True and type(document.get('models_executed'))in(bool,type(None))and
        document.get('plasticity_enabled')is False and document.get('scientific_matrix_executed')is False,'control_native_scope')

def output_bytes(folder):
    total=logs=0
    for p in Path(folder).rglob('*'):
        try:
            if not p.is_file():continue
            size=p.stat().st_size
        except FileNotFoundError:continue
        total+=size
        if p.suffix=='.log':logs+=size
    return total,logs
