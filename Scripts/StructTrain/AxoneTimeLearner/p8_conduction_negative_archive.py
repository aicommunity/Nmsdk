"""Archive only the closed740 cleanup refusal; retained traces are separate evidence."""
import hashlib
import json
from pathlib import Path

ROOT='3dcd8cc0613aa16e397292505e6414c902afe50d'
FP='817c45f293d1627be17c6b7eeacaa7da3c3c43e88dd55f93ca7332e6bd4e6e7e'
KEY='e87144a88974de52b9f8ccd2d683ece5e587c65d4a780f9bfb20d5d6005d4197'
ID='AxoneP8ConductionPassive.CapturesFirstReferenceWithPassiveIntermediateSites'
ATTEMPT='p8-conduction740-n15-span50-r01-hetero-teacher-plastic-d1-01'
GIB=1024**3


def need(value,reason):
    if not value:raise ValueError('p8_conduction_negative_archive_'+reason)


def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and not path.is_junction() and 0<path.stat().st_size<=1024**2,'bounded_regular_metadata')
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path);before=path.stat();need(not path.is_symlink() and not path.is_junction(),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'immutable_file')
    return dict(bytes=before.st_size,sha256=sha)


def natural(row):
    return (row['execution']=='process_error' and row['validity']=='valid' and type(row['returncode']) is int and row['returncode']==1 and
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
    need(envelope['kind']=='axone_P8_passive_conduction_D1_negative_case' and envelope['schema_version']==1 and envelope['attempt_id']==ATTEMPT and
        envelope['execution_node']=='AQUA3060' and envelope['origin']==str(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p8-conduction740-first-reference-01')),'explicit_original_scope')
    need(proof['complete'] is False and proof['finished'] is proof['Native_executed'] is proof['first_claim_consumed'] is True and
        all(proof[k] is False for k in ('full_training_executed','Cal_executed','Test_executed','numerical_equivalence_attested','causal_localization_attested','full_P8_accepted')) and
        read(attempt/'first-native-claim.json')['producer_root']==ROOT and read(attempt/'first-native-claim.json')['runtime_fingerprint']==FP,'closed_control_not_full_science')
    parent,_,_=actor(attempt/'controller',7748,'134415289060772133',r'Local\AxoneWorker-6eaa81a7-0e37-41b2-ab5a-0ca038da3da5',4*GIB,32,5400)
    native,identity,request=actor(attempt/'native-gate/process',18332,'134415289553898288',r'Local\TimeLearner-42fcbc8f-35c9-4476-92ed-279ed4a57ddd',2*GIB,16,3600)
    need(native==proof['native_process'] and native['cooperative_capture']=='completed' and native['runtime_provenance']=='loaded_files_captured','actual_captured_native')
    source=read(attempt/'execution-context/source.json');need(source['root_commit']==ROOT and source['bin_commit']==read(attempt/'first-native-claim.json')['producer_bin']=='b68bb78daa3c1e8e79f3b118f29a62596361862f' and len(source['files'])==5,'actual_source_descriptor')
    for row in source['files']:need(record(attempt/'execution-context'/row['name'])=={k:row[k] for k in ('bytes','sha256')},'actual_source_member')
    config=read(attempt/'execution-context/configuration.json');need(record(attempt/'execution-context/configuration.json')==dict(bytes=5835,
        sha256='d6a927ba1b96cd932c93a25c6716e7afa3b1a7037ae6cf246dbc8d50b0c37183'),'exact_published_config')
    claim=read(attempt/'first-native-claim.json');specification=read(attempt/'gate-specification.json');runtime=read(attempt/'execution-context/runtime.json')
    need(runtime['runtime_fingerprint']==FP and request['runtime']==runtime and identity['runtime_fingerprint']==FP and
        claim['producer_root']==ROOT and claim['producer_bin']==source['bin_commit'] and claim['runtime_fingerprint']==FP and
        claim['physical_execution_sha256']==config['physical_execution_sha256']==KEY and claim['private_inputs']==specification['data_inputs'],'exact_execution_identity')
    need(hashlib.sha256(json.dumps(claim['physical_definition'],sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()==KEY,'physical_identity_content')
    need(claim['physical_definition']==config['physical_definition'] and
        claim['configuration']==dict(bytes=5835,sha256='d6a927ba1b96cd932c93a25c6716e7afa3b1a7037ae6cf246dbc8d50b0c37183') and
        all(claim[k] is False for k in ('original_scientific_claim_reused','automatic_retry_allowed','full_training_allowed','Cal_allowed','Test_allowed')),
        'new_D1_claim_not_original_training_claim')
    need(specification['expected_test_ids']==[ID] and specification['schema_version']==8 and specification['maximum_wall_seconds']==3600 and
        specification['process_limits']==dict(memory_bytes=2*GIB,maximum_processes=16) and specification['cooperative_runtime_capture'] is True and
        specification['artifact_directories']=={} and len(specification['data_inputs'])==3,'one_window_gate')
    gate=read(attempt/'native-gate/result.json');need(gate==proof['gate'] and gate['assertion_status']=='failed' and gate['validity']=='valid','passing_gate')
    before=read(attempt/'native-gate/data-inputs-before.json');after=read(attempt/'native-gate/data-inputs-after.json')
    need(all(row['source_bytes_unchanged'] is row['staged_bytes_unchanged'] is True for row in (before,after)),'unchanged_original_and_staged_inputs')
    for row in specification['data_inputs']:
        rel=Path(row['path']).relative_to(Path(envelope['origin']))
        need(record(attempt/rel)=={k:row[k] for k in ('bytes','sha256')} and record(attempt/'native-gate/native-inputs'/row['name'])=={k:row[k] for k in ('bytes','sha256')},'copied_private_and_native_inputs')
    for row in [runtime['executable'],runtime['app_ini'],*runtime['resolved_libraries'],*runtime['runtime_auxiliary_files'].values()]:
        need(record(attempt/'runtime'/Path(row['path']).name)==dict(bytes=row['size'],sha256=row['sha256']),'retained_runtime_asset')
    ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=18332,creation_filetime=identity['creation_filetime'])
    process=attempt/'native-gate/process';need(read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),'late_capture_handshake')
    mappings=read(process/'loaded-files.json');need(len(mappings)==native['observed_module_files'] and read(process/'partial-loaded-files.json')==mappings and
        all(row in mappings for row in read(process/'boundary-loaded-files.json')),'observed_loaded_files')
    summary=read(attempt/'native-gate/native/P8ConductionPassiveDiagnostic/study.json')
    need(summary['kind']=='axone_p8_conduction_passive_diagnostic' and summary['schema_version']==1 and
        summary['complete'] is False and summary['models_executed'] is True and summary['reason']=='invalid_axone_arbor_source: explicit quiescent Reset required' and
        summary['local_plasticity_presentations']==0 and
        all(summary[k] is False for k in ('full_Train_executed','Cal_executed','Test_executed','causal_localization_attested',
            'baseline_numerical_equivalence_attested','source_packet_rewritten','original_scientific_claim_reused','scientific_P8_complete')),
        'one_passive_reference_capture_not_full_training_or_numerical_proof')
    return dict(role='native',process_closure='bound_windows_job_closed',complete=True,validity='valid',assertion_status='failed',execution='process_error',whole_D1_execution_accepted=False,cleanup_accepted=False,
        execution_node='AQUA3060',execution_scope='P8_passive_conduction_D1_first_reference_only',models_executed=True,
        full_training_executed=False,Cal_executed=False,Test_executed=False,numerical_equivalence_attested=False,
        scientific_dispatch_admitted=False,causal_localization_attested=False,full_P8_accepted=False,scientific_verdict=None)
