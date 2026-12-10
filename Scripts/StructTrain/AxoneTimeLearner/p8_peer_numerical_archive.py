"""Strict .15 archive contract for the single closed peer537 control.

This is neither the old P6 contract nor evidence of .15 Native execution.
Scientific numerical equivalence is evaluated separately after archiving.
"""
import hashlib
import json
from pathlib import Path

MIB,GIB=1024**2,1024**3
SOURCE537='bc94a73952b3cf5e843614fc23894b766bf3cf7f'
BIN537='e3f48d51590a06c8814d83710da60085a0ef3f04'
SOURCE538='9e4f616b82a401b4fef1cffcc29f82805213bdd6'
BIN538='13a213e7eb0c74c08ffd91835ad30672cda3dcf7'
FP='cb47f8bd8284d0caa4bdee910d8376e772e2faf8ed5ce9516aad489bd052c439'
KEY='54e78ef785e8a41dee9f0745cef50507c7ec3b7a22a732730553ef94a047668f'
ID='AxoneP8PeerNumericalControl.ImportsAcceptedFrozenModelAndCapturesFirstTargetWithoutTraining'


def need(condition,reason):
    if not condition:raise ValueError('p8_peer_numerical_archive_'+reason)


def read(path):
    need(Path(path).is_file() and 0<Path(path).stat().st_size<=MIB,'bounded_metadata')
    return json.loads(Path(path).read_bytes())


def record(path):
    path=Path(path);before=path.stat();need(not path.is_symlink() and not path.is_junction(),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==
        (after.st_ino,after.st_size,after.st_mtime_ns),'immutable_file');return dict(bytes=before.st_size,sha256=sha)


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and
        job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def member(root,name):
    path=Path(name);need(not path.is_absolute() and not path.drive and '..' not in path.parts,'relative_member')
    target=root/path;need(target.resolve(strict=True).is_relative_to(root.resolve(strict=True)),'private_member');return target


def actor(directory,pid,created,exited,job,*,memory,processes,wall):
    closed,identity,request=[read(directory/n) for n in ('result.json','owned-process.json','request.json')]
    need(natural(closed) and identity['pid']==pid and identity['creation_filetime']==closed['process_times']['creation_filetime']==created and
        closed['process_times']['exit_filetime']==exited and identity['job_name']==request['job_name']==closed['job_name']==job and
        identity['suspended_until_limits_applied'] is True,'exact_closed_peer_actor')
    need(request['memory_bytes']==memory and request['maximum_processes']==processes and request['maximum_wall_seconds']==wall,'exact_peer_request')
    for name in ('limits-before-exec.json','limits-after.json'):
        value=read(directory/name);need(value['flags']==8712 and value['memory_bytes']==memory and
            value['maximum_processes']==processes and value['peak_job_memory_bytes']<=memory,'peer_kernel_limits')
    return closed,identity,request


def terminal(attempt):
    attempt=Path(attempt);document=read(attempt/'result.json');transport=read(attempt/'peer-transport538.json')
    need(document['kind']=='axone_windows_peer_p8_numerical_control_native_gate' and document['schema_version']==1 and
        document['execution_node']=='RYZEN7-5825U' and document['execution_scope']=='P8_peer_first_target_numerical_control' and
        document['expected_cases']==1 and document['selected_test_id']==ID and document['producer_root']==SOURCE537 and
        document['producer_bin']==BIN537 and document['runtime_fingerprint']==FP and
        document['complete'] is document['finished'] is document['native_checks_passed'] is document['native_launch_consumed'] is
        document['models_executed'] is True,'exact_successful_control_scope')
    for key in ('Train_executed','Cal_executed','threshold_selected','compiler_executed','whole_scientific_Test_replayed',
        'numerical_equivalence_attested','scientific_dispatch_admitted','full_P8_accepted'):
        need(document[key] is False,'no_unearned_scope_'+key)
    need(record(attempt/'result.json')==dict(bytes=7871,sha256='001c9eecc18313071dd6e480f62a8cb0d46881b755db70bd5bfe581388ff4f32') and
        record(attempt/'peer-transport538.json')==dict(bytes=34676,sha256='92d35f1cdd47208fbdef00bd1bd61c23bf82ea5f238275d97606ad29fe8ed412'),
        'actual_closed_original_and_transport_bytes')
    need(transport['complete'] is True and transport['producer_root']==SOURCE538 and transport['producer_bin']==BIN538 and
        transport['execution_node']=='RYZEN7-5825U' and transport['authoritative_destination']==str(attempt) and
        transport['runtime_fingerprint']==FP and len(transport['files'])==130 and transport['total_origin_bytes']==45184756 and
        transport['peer_mappings_verified_on_actual_peer'] is True and transport['Native_replayed'] is False,'actual_peer_transport_scope')
    for name,value in transport['files'].items():need(record(member(attempt,name))==value,'every_transported_origin_file')
    publication=attempt/'publication538';closed_publication=read(publication/'closed-publication.json')
    need(record(publication/'closed-publication.json')==dict(bytes=12969,
        sha256='01c54b905d78aa71ae71de88bd776b76ff7759dcea1dacd1e1e4954630d65309') and
        closed_publication['complete'] is True and closed_publication['producer_root']==SOURCE538 and closed_publication['producer_bin']==BIN538 and
        closed_publication['origin_node']=='RYZEN7-5825U' and closed_publication['Native_executed'] is
        closed_publication['models_executed'] is False,'whole_closed_publication')
    for name,value in closed_publication['files'].items():need(record(member(publication,name))==value,'every_closed_publication_receipt')
    owner,_,_=actor(attempt/'owned-job',1140,'134414156533471474','134414160331623994',
        'Local\\AxoneWorker-eddffd31-67fc-4474-b2e3-f4c607b82286',memory=4*GIB,processes=16,wall=5400)
    native,identity,request=actor(attempt/'native-gate/process',7312,'134414156670663827','134414160246770322',
        'Local\\TimeLearner-70a3691c-b790-4bae-ae13-2194093686eb',memory=2*GIB,processes=8,wall=3600)
    publisher,_,_=actor(publication/'owned-job',21000,'134414162403087260','134414162553352505',
        'Local\\AxoneWorker-c60bf19a-76fc-4fe3-8255-2a9f9b81f340',memory=2*GIB,processes=16,wall=1800)
    need(owner==read(attempt/'owner.json')==transport['actual_closed_owner'] and
        native==document['native_process']==transport['actual_closed_Native'] and
        publisher==read(publication/'owner.json')==closed_publication['actual_closed_publication_worker'] and
        read(publication/'verification.json')['complete'] is True,'actual_closed_results_not_cross_host_PID_queries')
    manifest=read(attempt/'runtime.json');need(manifest['runtime_fingerprint']==FP and request['runtime']==manifest,'same_actual_control_runtime')
    specification=read(attempt/'gate-specification.json');claim=read(attempt/'first-native-claim.json')
    need(record(attempt/'first-native-claim.json')==dict(bytes=7914,sha256='4fa212f81dce2304c13beb247f5f6bd773a60e96e5c30975c0870dcded6db684') and
        claim['producer_root']==SOURCE537 and claim['producer_bin']==BIN537 and claim['runtime_fingerprint']==FP and
        claim['physical_execution_sha256']==document['physical_execution_sha256']==KEY and claim['native_ID']==ID and
        claim['private_data_inputs']==specification['data_inputs'] and len(specification['data_inputs'])==5,'one_exact_physical_claim')
    physical=claim['physical_definition'];need(hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()==KEY,
        'physical_key_content')
    need(specification['schema_version']==8 and specification['expected_test_ids']==[ID] and specification['maximum_wall_seconds']==3600 and
        specification['process_limits']==dict(memory_bytes=2*GIB,maximum_processes=8) and
        specification['cooperative_runtime_capture'] is True and specification['artifact_directories']=={},'actual_single_window_gate')
    gate=read(attempt/'native-gate/result.json');need(gate==document['gate'] and gate['validity']=='valid' and gate['assertion_status']=='passed' and
        native['cooperative_capture']=='completed' and native['runtime_provenance']=='loaded_files_captured','actual_captured_passing_gate')
    ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=7312,creation_filetime=identity['creation_filetime'])
    process=attempt/'native-gate/process';need(read(process/'capture-ready.json')==ready and
        read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),'late_bound_handshake')
    mappings=read(process/'loaded-files.json');need(len(mappings)==native['observed_module_files']==47 and
        read(process/'partial-loaded-files.json')==mappings and all(v in mappings for v in read(process/'boundary-loaded-files.json')),
        'actual_peer_observed_mapping_set')
    for row in [manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]:
        need(record(attempt/'runtime'/Path(row['path']).name)==dict(bytes=row['size'],sha256=row['sha256']),'copied_actual_private_runtime_bytes')
    before=read(attempt/'native-gate/data-inputs-before.json');after=read(attempt/'native-gate/data-inputs-after.json')
    need(before==after and before['source_bytes_unchanged'] is before['staged_bytes_unchanged'] is True,'original_and_staged_inputs_unchanged')
    origin=Path(transport['origin'])
    for row in specification['data_inputs']:
        relative=Path(row['path']).relative_to(origin);need(record(attempt/relative)=={k:row[k] for k in ('bytes','sha256')} and
            record(attempt/'native-gate/native-inputs'/row['name'])=={k:row[k] for k in ('bytes','sha256')},'actual_relocated_private_and_staged_inputs')
    context=attempt/'execution-context';source=read(context/'source.json')
    need(source['root_commit']==SOURCE537 and source['bin_commit']==BIN537 and len(source['files'])==4,'archived_execution_source')
    for row in source['files']:need(record(context/row['name'])=={k:row[k] for k in ('bytes','sha256')},'archived_executed_source_bytes')
    need(record(context/'configuration.json')==dict(bytes=7405,sha256='71e9a97eb06744e96fbcf71f8a8c3a4cbc8158faea1cba046a6c23724cfdf8a8'),
        'exact_published_configuration')
    return dict(role='native',process_closure='bound_windows_job_closed',process_evidence={k:native[k] for k in
        ('execution','validity','runtime_provenance','cooperative_capture')},complete=True,validity='valid',assertion_status='passed',
        native_checks_passed=True,execution_node='RYZEN7-5825U',execution_scope='P8_peer_first_target_numerical_control',models_executed=True,
        Train_executed=False,Cal_executed=False,whole_scientific_Test_replayed=False,numerical_equivalence_attested=False,
        scientific_dispatch_admitted=False,full_P8_accepted=False,scientific_verdict=None)
