"""Load a real captured C++ admission for the two declared AX kernels."""
import copy,hashlib,json,re,shutil
from pathlib import Path,PurePosixPath
from xml.etree import ElementTree as ET
PROFILES={
 'main_peers':dict(root='b80d969ba8fdd93227673bb6a48047aa28b70c42',cases=33,
    kind='axone_main_peer_host_admission_contract',protocol='P6-main-peer-host-admission-v1',
    protocol_file='P6-main-peer-host-admission-v1.json',
    metadata={'AQUA3060':'engineering-host33-b80d969b-01','MINIPC':'main-evaluation-admission-host-b80d969b-n08-01',
        'RYZEN7-5825U':'main-evaluation-admission-host-b80d969b-n14-01'}),
 'retained_main':dict(root='63e99adf89d52de7105113ad8878ad35d3f44142',cases=51,
    kind='axone_retained_main_continuation_admission_contract',protocol='P6-retained-main-continuation-admission-v1',
    protocol_file='P6-retained-main-continuation-admission-v1.json',
    metadata={'AQUA3060':'engineering-retained51-63e99adf-01'})}

def need(v,reason):
    if not v:raise ValueError('qualified_axone_runtime_'+reason)
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):
    with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def record(p):return dict(bytes=Path(p).stat().st_size,sha256=sha(p))
def member(root,name):
    need(type(name)is str and name and '\\'not in name and ':'not in name and
        not PurePosixPath(name).is_absolute()and all(s not in ('','..','.')for s in name.split('/')),'relative_member')
    p=Path(root)/name;need(p.resolve(strict=True).is_relative_to(Path(root).resolve(strict=True))and
        not p.is_symlink()and not p.is_junction(),'member_scope');return p
def reference(data,r):
    need(set(r)=={'archive_relative','bytes','sha256'}and type(r['bytes'])is int and r['bytes']>0 and
        re.fullmatch('[0-9a-f]{64}',r['sha256']),'reference_shape')
    p=member(data,r['archive_relative']);need(record(p)=={k:r[k]for k in('bytes','sha256')},'reference_changed');return p
def metadata_label(profile,node):
    need(profile in PROFILES and node in PROFILES[profile]['metadata'],'declared_profile_node')
    return PROFILES[profile]['metadata'][node]

def inventory_values(rows):
    """Project the two real record schemas; never rewrite a frozen snapshot."""
    need(type(rows)is dict and bool(rows),'inventory_mapping')
    result={}
    for name,row in rows.items():
        need(type(row)is dict and set(row)in({'size','sha256'},{'bytes','sha256'}),'inventory_record_schema')
        amount=row['bytes']if 'bytes'in row else row['size']
        need(type(amount)is int and amount>=0 and type(row['sha256'])is str and re.fullmatch('[0-9a-f]{64}',row['sha256']),'inventory_record_value')
        result[name]=dict(bytes=amount,sha256=row['sha256'])
    return result

def load(profile,node,data,admission_reference):
    """No process is launched. The caller verifies the actual archive volume."""
    description=PROFILES.get(profile);need(description is not None,'known_profile')
    expected=metadata_label(profile,node);pointer_path=reference(data,admission_reference);pointer=read(pointer_path)
    need(admission_reference['archive_relative']=='Seals/'+expected+'/pointer.archive.json'and
        pointer['attempt_relative']=='NativeChecks/'+expected and pointer['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154'and
        pointer['volume_serial']=='CC129017','exact_admission_pointer')
    s=pointer['status'];p=s['process_evidence']
    need(s['role']=='native'and s['native_checks_passed']is True and s['validity']=='valid'and s['assertion_status']=='passed'and
        s['process_closure']=='bound_windows_job_closed'and p['runtime_provenance']=='loaded_files_captured'and p['cooperative_capture']=='completed','captured_cpp_admission')
    manifest_path=member(data,pointer['manifest_relative']);need(record(manifest_path)==pointer['manifest'],'manifest_hash')
    manifest=read(manifest_path);folder=member(data,pointer['attempt_relative'])
    need(len(manifest['files'])<=2000 and sum(r['bytes']for r in manifest['files'].values())<=2*1024**3,'metadata_size')
    for name,r in manifest['files'].items():need(record(member(folder,name))==r,'sealed_metadata_file')
    verdict=read(folder/'result.json');process=read(folder/'native-gate/process/result.json');runtime=read(folder/'runtime.json');recipe=read(folder/'source-protocol.json')
    need(verdict['native_checks_passed']is True and verdict['expected_cases']==description['cases']and verdict.get('selected_test_id')is None and
        process['execution']=='completed'and process['validity']=='valid'and process['returncode']==0 and
        process['all_processes_closed']is True and process['descendants_terminated']is False,'natural_cpp_process')
    need(recipe['kind']==description['kind']and recipe['protocol_id']==description['protocol']and
        recipe['model_calculate_called_by_tests']is False and len(recipe['expected_test_ids'])==description['cases'],'cpp_recipe')
    tree=ET.parse(folder/'native-gate/native.xml');cases=list(tree.iter('testcase'))
    ids=[c.get('classname')+'.'+c.get('name')for c in cases]
    need(sorted(ids)==sorted(recipe['expected_test_ids'])and len(set(ids))==description['cases']and
        all(c.get('status')=='run'and c.get('result')=='completed'for c in cases)and
        not list(tree.iter('failure'))and not list(tree.iter('skipped')),'all_real_cpp_cases')
    source=Path(r'C:\Projects\nmsdk-axone-sdks')/description['root'][:8]
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    need(runtime['source_closure']['root']['head']==description['root']and source_closure(source)==runtime['source_closure']and
        all(r['status']==''for r in runtime['source_closure'].values()),'exact_clean_compiled_source')
    need(recipe==read(source/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols'/description['protocol_file']),
        'compiled_protocol_not_an_arbitrary_same_count_list')
    for r in recipe['source_records']:
        raw=member(source,r['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==r['canonical_lf_bytes']and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],'compiled_source_record')
    base=Path(runtime['executable']['path']).parent.resolve(strict=True)
    allowed=Path(data)/'Runtime'if node=='AQUA3060'else Path(r'C:\Projects\nmsdk-axone-runtimes')
    need(base.is_relative_to(allowed.resolve(strict=True)),'private_runtime_base')
    files=inventory(base);before=read(folder/'runtime-files-before.json');after=read(folder/'runtime-files-after.json')
    need(before==after and files==inventory_values(before),'unchanged_cpp_runtime')
    need(runtime['runtime_fingerprint']==verdict['runtime_fingerprint'],'captured_fingerprint')
    return dict(profile=profile,node=node,root=description['root'],source=source,data=Path(data),metadata_pointer=pointer_path,
        metadata_folder=folder,runtime=runtime,base=base,files=files,recipe=recipe)

def copy_runtime(context,target,git):
    """Copy the admitted bytes once, preserving the captured content fingerprint."""
    from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
    from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
    target=Path(target);need(not target.exists(),'fresh_private_runtime');shutil.copytree(context['base'],target)
    need(inventory(target)==inventory(context['base'])==context['files'],'runtime_copy_bytes')
    manifest=copy.deepcopy(context['runtime'])
    for key in ('executable','app_ini'):
        old=manifest[key];current=file_record(target/Path(old['path']).name)
        need(all(old[k]==current[k]for k in('size','sha256')),'runtime_record_'+key);manifest[key]=current
    manifest['resolved_libraries']=[file_record(target/Path(r['path']).name)for r in manifest['resolved_libraries']]
    manifest.update(loaded_process_files=None,loader_environment=dict(PATH=str(target)+';'+str(Path(git).parent)+r';C:\Windows\System32',QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
    manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
    need(manifest['runtime_fingerprint']==context['runtime']['runtime_fingerprint'],'copy_fingerprint')
    return manifest

def numerical_admission(context,data,admission_reference,seal):
    """Require real sealed serial + ten-worker traces, not a green source test."""
    pointer_path=reference(data,admission_reference)
    pointer=_verified_pointer(data,pointer_path,seal)
    need(pointer['status']['role']=='analysis'and pointer['status']['analysis_complete']is True,'numerical_analysis_pointer')
    value=read(member(data,pointer['attempt_relative'])/'result.json')
    validate_numerical_evidence(context,data,value,seal)
    _verified_pointer(data,pointer_path,seal)
    return value

def _verified_pointer(data,path,seal):
    import contextlib,io
    from types import SimpleNamespace
    with contextlib.redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=Path(data),archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
        verify_pointer=path,maximum_bytes=4*1024**3,maximum_files=20000))
    return read(path)

ROLE_RECOVERY_LABELS=frozenset(('qc-b80d969b-n15-serial-01','qc-b80d969b-n08-serial-01',
    'qc-b80d969b-n14-serial-01','qc-63e99adf-n15-serial-01'))
ROLE_RECOVERY_PROOF='Dispatch/QualifiedRuntimeControl/native-role-recovery-v1.json'

def control_native_pointer(data,label):
    """Four immutable malformed seals have explicit successors, never replacements."""
    standard='Seals/'+label+'/pointer.archive.json'
    if label not in ROLE_RECOVERY_LABELS:return Path(data)/standard
    proof=read(member(data,ROLE_RECOVERY_PROOF))
    need(proof.get('kind')=='axone_qualified_control_native_role_recovery'and proof.get('complete')is True and
        proof.get('models_executed')is False and set(proof.get('cases',{}))==ROLE_RECOVERY_LABELS,'role_recovery_scope')
    row=proof['cases'][label];old=reference(data,row['original_pointer']);new=reference(data,row['corrected_pointer'])
    need(row['original_pointer']['archive_relative']==standard and
        row['corrected_pointer']['archive_relative']=='Seals/'+label+'-native-role-v2/pointer.archive.json','role_recovery_fixed_paths')
    left=read(old);right=read(new)
    need(left['attempt_relative']==right['attempt_relative']=='NativeChecks/'+label and
        left['file_count']==right['file_count']and left['total_bytes']==right['total_bytes'],'role_recovery_same_attempt')
    lm=read(member(data,left['manifest_relative']));rm=read(member(data,right['manifest_relative']))
    need(record(member(data,left['manifest_relative']))==left['manifest']and
        record(member(data,right['manifest_relative']))==right['manifest']and lm['files']==rm['files'],'role_recovery_same_inventory')
    before=dict(left['status']);need(before.pop('role')=='serial'and right['status']==dict(before,role='native'),'role_recovery_only_archive_role')
    return new

def validate_numerical_evidence(context,data,value,seal):
    """Re-read all 22 real pointers before a new admission can be sealed."""
    need(value['kind']=='axone_qualified_runtime_numerical_admission'and value['analysis_complete']is True and
        value['compiled_root_commit']==context['root']and value['execution_node']==context['node']and
        value['runtime_fingerprint']==context['runtime']['runtime_fingerprint']and value['samples_per_window']==30001 and
        value['serial_windows']==9 and value['parallel_windows']==90 and len(value['cases'])==11,'one_plus_ten_numerical_scope')
    cases=value['cases'];need([r['role']for r in cases]==['serial']+['parallel']*10 and
        len({r['native_pointer']['archive_relative']for r in cases})==len({r['analysis_pointer']['archive_relative']for r in cases})==11,'unique_one_plus_ten_outputs')
    starts=[];ends=[]
    expected='P5LocalM4/AxoneLocalM4Study.MeasuresEveryLocalEventAndExportsTheFinalFrozenGraph/aligned_teacher_frozen'
    tag={'AQUA3060':'n15','MINIPC':'n08','RYZEN7-5825U':'n14'}[context['node']]
    for ordinal,row in enumerate(cases):
        label='qc-'+context['root'][:8]+'-'+tag+'-'+('serial'if ordinal==0 else'p'+str(ordinal-1).zfill(2))+'-01'
        need(row['native_pointer']['archive_relative']==control_native_pointer(data,label).relative_to(data).as_posix()and
            row['analysis_pointer']['archive_relative']=='Seals/'+label+'-analysis-01/pointer.archive.json','fixed_control_pointer_identity')
        native_pointer=_verified_pointer(data,reference(data,row['native_pointer']),seal);reader_pointer=_verified_pointer(data,reference(data,row['analysis_pointer']),seal)
        status=native_pointer['status'];p=status['process_evidence']
        need(status['native_checks_passed']is True and status['process_closure']=='bound_windows_job_closed'and
            p['runtime_provenance']=='loaded_files_captured'and p['cooperative_capture']=='completed'and reader_pointer['status']['analysis_complete']is True,'captured_physical_case')
        native=member(data,native_pointer['attempt_relative']);actual=read(native/'result.json');rt=read(native/'runtime.json');job=read(native/'native-gate/process/result.json')
        reader=read(member(data,reader_pointer['attempt_relative'])/'result.json')
        need(actual['kind']=='axone_qualified_runtime_physical_control'and actual['plasticity_enabled']is False and
            actual['scientific_matrix_executed']is False and actual['models_executed']is True and
            actual['selected_test_id']==expected and actual['expected_cases']==1 and actual['execution_node']==context['node']and
            rt['runtime_fingerprint']==context['runtime']['runtime_fingerprint']and rt['source_closure']['root']['head']==context['root']and
            job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']is True and
            job['descendants_terminated']is False,'natural_physical_control')
        need(reader['kind']=='axone_local_feedback_m4_control_analysis'and reader['analysis_complete']is True and reader['windows']==9 and reader['samples_per_window']==30001 and
            reader['source_commit']==context['root']and reader['native_manifest_sha256']==native_pointer['manifest']['sha256']and
            reader['baseline_manifest_sha256']=='688a2471bab154982bf51297639f981c43f3dae915ae1b9d386ed1baec444eb9'and
            len(reader['trace_pairs'])==9 and all(pair[key]['bytewise_equal']is True and pair[key]['rows']==30001
                for pair in reader['trace_pairs']for key in('trace','feedback_trace')),'every_physical_and_feedback_sample_equal')
        if row['role']=='parallel':
            starts.append(int(job['process_times']['creation_filetime']));ends.append(int(job['process_times']['exit_filetime']))
    overlap=(min(ends)-max(starts))/10000000
    need(overlap>0 and abs(overlap-value['common_ten_process_overlap_seconds'])<=1e-6,'real_ten_process_common_overlap')
    return value
