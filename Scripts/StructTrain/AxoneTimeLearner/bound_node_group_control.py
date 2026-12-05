"""Ten-worker qualification for the exact 0af executable; no scientific dispatch.

Filesystem, memory and copy helpers are shared with the accepted node runner.
Its legacy runtime constants and execution paths are not changed or reused.
"""
import copy,os,re,sys
from pathlib import Path
import node_group_control as shared
ROOT='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
PROFILE='windows_bound_runtime_parallel_m4_v1'
FINGERPRINT='30ee8b560b033a07a49e1c2694d012b8088a516f77fb18b5d4857864951676dc'
TEST=shared.TEST;NODES=dict(shared.NODES);ARCHIVE=shared.ARCHIVE
SCRIPTS=shared.SCRIPTS;BASE=shared.BASE;GIB=shared.GIB;MIB=shared.MIB
LIMITS=copy.deepcopy(shared.LIMITS)
PRODUCERS=('Run-AxoneBoundNodeGroupControl.py','Run-AxoneBoundNodeGroupSlot.py','bound_node_group_control.py',
    'node_group_control.py','node_archive_drive.py','windows_group_coordinator.py','windows_group_reservation.py',
    'windows_owned_worker.py','Run-AxoneMetadataWorker.py','Launch-AxoneBoundNodeGroupControl.ps1')
need=shared.need;read=shared.read;record=shared.record;write=shared.write;load=shared.load
reference=shared.reference;producer_files=shared.producer_files;tag=shared.tag
memory=shared.memory;two_memory_samples=shared.two_memory_samples;enough=shared.enough
files=shared.files;output_bytes=shared.output_bytes;copy_closed=shared.copy_closed;archive=shared.archive
def label(node_tag,index):return 'bound-group-0af2f8e0-'+node_tag+'-p'+str(index).zfill(2)+'-01'
def group_label(node_tag):return 'bound-group-0af2f8e0-'+node_tag+'-01'
def sdk():return Path(r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
def local_data(node_tag):return Path(r'C:\Projects\nmsdk-axone-staging')/(node_tag+'-0af-bound-group-01')
def registry():return Path(r'C:\Projects\nmsdk-axone-control\bg220-01')
def environment():
    sys.dont_write_bytecode=True
    need(os.name=='nt' and sys.version_info[:3]==(3,13,17) and Path(sys.base_prefix).resolve()==
        Path(r'C:\Projects\nmsdk-axone-tools\python313-3.13.17').resolve(),'bound_group_private_python')
    sys.path[:0]=[str(Path(__file__).parent),str(sdk()),str(sdk()/SCRIPTS)]
    os.environ.update(GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_NO_LAZY_FETCH='1',
        GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_OPTIONAL_LOCKS='0')
    os.environ['PATH']=r'C:\Program Files\Git\cmd'+os.pathsep+os.environ.get('PATH','')
def validate_group(value,node):
    need(node in NODES and value.get('execution_node')==node,'bound_group_exact_node')
    need(value.get('kind')=='axone_bound_runtime_node_group_contract' and type(value.get('schema_version'))is int and
        value['schema_version']==1 and value.get('compiled_root_commit')==ROOT and value.get('execution_profile')==PROFILE and
        value.get('runtime_fingerprint')==FINGERPRINT and value.get('models_requested')is True and
        value.get('plasticity_enabled')is False and value.get('scientific_matrix_executed')is False and
        value.get('expected_test_id')==TEST,'bound_group_exact_nonplastic_runtime')
    need(value.get('execution_limits')==LIMITS,'bound_group_fixed_limits')
    slots=value.get('slots');need(type(slots)is list and len(slots)==10 and
        [v['case_id']for v in slots]==['p'+str(i).zfill(2)for i in range(10)] and
        [v['attempt_id']for v in slots]==[label(NODES[node],i)for i in range(10)],'bound_group_ten_exact_slots')
    for row in slots:
        need(set(row)=={'case_id','attempt_id','configuration'} and row['configuration']['workspace_path']==
            BASE+'execution/bound-node-group-control-v1/'+NODES[node]+'/'+row['case_id']+'.json','bound_group_slot_configuration')
    records=value.get('producer_records');need(type(records)is list and len(records)==len(PRODUCERS) and
        {r['workspace_path']for r in records}=={SCRIPTS+name for name in PRODUCERS},'bound_group_producer_inventory')
    need(re.fullmatch('[0-9a-f]{40}',value.get('producer_root_commit','')),'bound_group_producer_root')
    for name in('serial_native_pointer','serial_analysis_pointer'):
        record_value=value.get(name,{})
        expected='Seals/bound-control-0af2f8e0-'+NODES[node]+'-01'+(''if name=='serial_native_pointer'else'-analysis-01')+'/pointer.archive.json'
        need(record_value.get('archive_relative')==expected,'bound_group_exact_serial_reference')
def runtime_context(group,data,path):
    need(record(path)==group['runtime_context_record'],'bound_group_context_changed')
    value=read(path)
    need(value.get('kind')=='axone_bound_runtime_group_context' and value.get('compiled_root_commit')==ROOT and
        value.get('runtime_fingerprint')==FINGERPRINT,'bound_group_context_identity')
    need(value['serial_native_pointer']==group['serial_native_pointer'] and
        value['serial_analysis_pointer']==group['serial_analysis_pointer'],'bound_group_context_references')
    native=read(reference(data,group['serial_native_pointer']));analysis=read(reference(data,group['serial_analysis_pointer']))
    for pointer in(native,analysis):
        manifest=data/pointer['manifest_relative'];need(record(manifest)['sha256']==pointer['manifest']['sha256'],'bound_group_serial_manifest')
    need(native['status']['native_checks_passed']is True and native['status']['process_closure']=='bound_windows_job_closed' and
        analysis['status']['analysis_complete']is True,'bound_group_real_serial_admission')
    directory=data/native['attempt_relative'];runtime=read(directory/'runtime.json')
    need(runtime['source_closure']==value['compiled_source_closure'] and runtime['build_flags']==value['build_flags'] and
        runtime['runtime_fingerprint']==FINGERPRINT and runtime['source_closure']['root']['head']==ROOT,'bound_group_runtime_from_actual_serial')
    report=read(data/analysis['attempt_relative']/'result.json')
    need(report['windows']==9 and report['samples_per_window']==30001 and report['analysis_complete'] and
        report['native_manifest_sha256']==native['manifest']['sha256'] and
        all(pair[key]['bytewise_equal']for pair in report['trace_pairs']for key in('trace','feedback_trace')),'bound_group_all_serial_samples')
    return value
