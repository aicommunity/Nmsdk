"""Archive contract for fixed-header672 single-window numerical control only."""
import hashlib
import json
from pathlib import Path

ROOT='8dc6f56843b4e85e037d7a012ec42aceb388338d'
FP='19fa69a30096b99af663f8c686b3c3a08418d44a0cf294468e25bc784c35d1f0'
KEY='ec01490ea36026e1a00bdf6ce80ecf39bbf1d01244e651248b4e6d2ab9baa1eb'
ID='AxoneP8PeerNumericalControl.ImportsAcceptedFrozenModelAndCapturesFirstTargetWithoutTraining'
ATTEMPT='p8-fixed-numeric672-n15-span25-r01-01'
GIB=1024**3


def need(value,reason):
    if not value:raise ValueError('p8_fixed_numerical_archive_'+reason)


def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and not path.is_junction() and 0<path.stat().st_size<=1024**2,'bounded_regular_metadata')
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path);before=path.stat();need(not path.is_symlink() and not path.is_junction(),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'immutable_file')
    return dict(bytes=before.st_size,sha256=sha)


def natural(row):
    return (row['execution']=='completed' and row['validity']=='valid' and type(row['returncode']) is int and row['returncode']==0 and
        row['all_processes_closed'] is True and row['descendants_terminated'] is False)


def actor(directory,pid,created,job,memory,processes,wall):
    closed,identity,request=[read(directory/n) for n in ('result.json','owned-process.json','request.json')]
    need(natural(closed) and identity['pid']==pid and identity['creation_filetime']==closed['process_times']['creation_filetime']==created and
        identity['job_name']==request['job_name']==closed['job_name']==job and identity['suspended_until_limits_applied'] is True,'exact_closed_actor')
    need(request['memory_bytes']==memory and request['maximum_processes']==processes and request['maximum_wall_seconds']==wall,'bounded_request')
    for name in ('limits-before-exec.json','limits-after.json'):
        limits=read(directory/name);need(limits['flags']==8712 and limits['memory_bytes']==memory and
            limits['maximum_processes']==processes and limits['peak_job_memory_bytes']<=memory,'actual_kernel_limits')
    return closed,identity,request


def terminal(attempt):
    attempt=Path(attempt);envelope=read(attempt/'result.json');proof=read(attempt/'verification.json')
    need(envelope['kind']=='axone_P8_fixed_header_numerical_case' and envelope['schema_version']==1 and envelope['attempt_id']==ATTEMPT and
        envelope['execution_node']=='AQUA3060' and envelope['origin']==str(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews')/ATTEMPT),'explicit_original_scope')
    need(proof['complete'] is proof['finished'] is proof['Native_executed'] is proof['first_claim_consumed'] is True and
        all(proof[k] is False for k in ('Train_executed','Cal_executed','numerical_equivalence_attested','scientific_dispatch_admitted','full_P8_accepted')) and
        proof['producer_root']==ROOT and proof['runtime_fingerprint']==FP,'closed_control_not_full_science')
    parent,_,_=actor(attempt/'controller',16156,'134415012294948669',r'Local\AxoneWorker-fffa095f-0904-4549-8162-f66bea7147bc',4*GIB,16,5400)
    native,identity,request=actor(attempt/'native-gate/process',17564,'134415012448223804',r'Local\TimeLearner-2569f3e5-8d2f-4222-bfc8-27cf3f09988c',2*GIB,8,3600)
    need(native==proof['native_process'] and native['cooperative_capture']=='completed' and native['runtime_provenance']=='loaded_files_captured','actual_captured_native')
    source=read(attempt/'execution-context/source.json');need(source['root_commit']==ROOT and source['bin_commit']==proof['producer_bin']=='75d0c9777af6ef5c519aa04e9114e6436482470d' and len(source['files'])==5,'actual_source_descriptor')
    for row in source['files']:need(record(attempt/'execution-context'/row['name'])=={k:row[k] for k in ('bytes','sha256')},'actual_source_member')
    config=read(attempt/'execution-context/configuration.json');need(record(attempt/'execution-context/configuration.json')==dict(bytes=7400,
        sha256='11beefe2f2e1f2a123f73c9c7fae6a7dad67804b9008cdd4a102052107ae0761'),'exact_published_config')
    claim=read(attempt/'first-native-claim.json');specification=read(attempt/'gate-specification.json');runtime=read(attempt/'execution-context/runtime.json')
    need(runtime['runtime_fingerprint']==FP and request['runtime']==runtime and identity['runtime_fingerprint']==FP and
        claim['producer_root']==ROOT and claim['producer_bin']==source['bin_commit'] and claim['runtime_fingerprint']==FP and
        claim['physical_execution_sha256']==config['physical_execution_sha256']==KEY and claim['private_inputs']==specification['data_inputs'],'exact_execution_identity')
    need(hashlib.sha256(json.dumps(claim['physical_definition'],sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()==KEY,'physical_identity_content')
    need(specification['expected_test_ids']==[ID] and specification['schema_version']==8 and specification['maximum_wall_seconds']==3600 and
        specification['process_limits']==dict(memory_bytes=2*GIB,maximum_processes=8) and specification['cooperative_runtime_capture'] is True and
        specification['artifact_directories']=={} and len(specification['data_inputs'])==5,'one_window_gate')
    gate=read(attempt/'native-gate/result.json');need(gate==proof['gate'] and gate['assertion_status']=='passed' and gate['validity']=='valid','passing_gate')
    before=read(attempt/'native-gate/data-inputs-before.json');after=read(attempt/'native-gate/data-inputs-after.json')
    need(before==after and before['source_bytes_unchanged'] is before['staged_bytes_unchanged'] is True,'unchanged_original_and_staged_inputs')
    for row in specification['data_inputs']:
        rel=Path(row['path']).relative_to(Path(envelope['origin']))
        need(record(attempt/rel)=={k:row[k] for k in ('bytes','sha256')} and record(attempt/'native-gate/native-inputs'/row['name'])=={k:row[k] for k in ('bytes','sha256')},'copied_private_and_native_inputs')
    for row in [runtime['executable'],runtime['app_ini'],*runtime['resolved_libraries'],*runtime['runtime_auxiliary_files'].values()]:
        need(record(attempt/'runtime'/Path(row['path']).name)==dict(bytes=row['size'],sha256=row['sha256']),'retained_runtime_asset')
    ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=17564,creation_filetime=identity['creation_filetime'])
    process=attempt/'native-gate/process';need(read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),'late_capture_handshake')
    mappings=read(process/'loaded-files.json');need(len(mappings)==native['observed_module_files'] and read(process/'partial-loaded-files.json')==mappings and
        all(row in mappings for row in read(process/'boundary-loaded-files.json')),'observed_loaded_files')
    return dict(role='native',process_closure='bound_windows_job_closed',complete=True,validity='valid',assertion_status='passed',
        execution_node='AQUA3060',execution_scope='P8_fixed_header_first_target_numerical_control',models_executed=True,
        Train_executed=False,Cal_executed=False,whole_scientific_Test_replayed=False,numerical_equivalence_attested=False,
        scientific_dispatch_admitted=False,full_P8_accepted=False,scientific_verdict=None)