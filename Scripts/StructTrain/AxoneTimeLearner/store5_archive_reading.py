"""Read the one sealed Store417 attempt without model execution or replay.

Ten archive/capacity primitives are reused unchanged from qualified416.
Store5 source/claim/artifact/lifecycle and exact source-waveform binding are new.
"""
from contextlib import closing
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sqlite3
import xml.etree.ElementTree as ET

from Scripts.StructTrain.AxoneTimeLearner.durable_store_case_reading import (
    EXPECTED, REOPEN, PARTIAL, audit_cases, values)
from Scripts.StructTrain.AxoneTimeLearner.readiness21_closed_reading import capture_binding, junit_reading
from Scripts.StructTrain.AxoneTimeLearner.scoped_native_process_reading import audit_process_binding
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity, digest_json

NATIVE_ROOT = '3c054b1aa13182a8afb0d99f3c4603c349a8d5a6'
NATIVE_BIN = '257904947421d89ebac1c98b03de223c5885d1f6'

def need(value, reason):
    if not value:
        raise ValueError('native23_archive_'+reason)


def private(path):
    value = Path(path).absolute()
    need(all(not p.is_symlink() and not p.is_junction() for p in (value,*value.parents)), 'reparse_path')
    return value.resolve(strict=True)


def record(path):
    path = private(path);before = path.stat()
    with path.open('rb') as stream:
        sha = hashlib.file_digest(stream,'sha256').hexdigest()
    after = path.stat()
    need((before.st_size,before.st_mtime_ns,before.st_ino)==
         (after.st_size,after.st_mtime_ns,after.st_ino), 'file_changed_while_reading')
    return dict(bytes=after.st_size,sha256=sha)


def read(path,maximum=64*1024**2):
    path = private(path)
    need(0 < path.stat().st_size <= maximum, 'json_size')
    def pairs(rows):
        result = {}
        for key,value in rows:
            need(key not in result, 'duplicate_json_key')
            result[key] = value
        return result
    def constant(value):
        raise ValueError('native23_archive_nonfinite_json_'+value)
    return json.loads(path.read_bytes(),object_pairs_hook=pairs,parse_constant=constant)


def bound(ref,maximum=64*1024**2):
    need(type(ref) is dict and set(ref)=={'path','bytes','sha256'} and
         record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}, 'bound_file')
    return read(ref['path'],maximum)


def member(root,name):
    need(type(name) is str and name and '\\' not in name and ':' not in name and '\0' not in name and
         all(p not in ('','.','..') for p in name.split('/')) and not PurePosixPath(name).is_absolute(), 'member_path')
    root = private(root);value = private(root/name)
    need(value.is_relative_to(root) and value!=root, 'member_escape')
    return value


def snapshot(data_root,policy,pointer_ref):
    """Independently hash every actual file; no status promotion or new seal."""
    root = private(data_root)
    attempt = policy['attempt_id']
    need(type(attempt) is str and re.fullmatch('[a-z][a-z0-9-]{1,95}',attempt), 'attempt_id')
    expected_pointer = member(root,'Seals/'+attempt+'/pointer.archive.json')
    need(private(pointer_ref['path'])==expected_pointer, 'pointer_location')
    pointer = bound(pointer_ref)
    marker = read(root/'archive.root.json')
    need(marker['kind']=='nmsdk_axone_timelearner_data_root' and marker['schema_version']==1 and
         marker['archive_id']==policy['archive_id'] and marker['volume_serial']==policy['volume_serial'] and
         marker['computer']=='AQUA3060' and marker['file_system']=='NTFS' and
         private(marker['authoritative_root'])==root, 'marker_identity')
    need(pointer['kind']=='axone_server15_archive_pointer' and pointer['schema_version']==1 and
         pointer['archive_id']==policy['archive_id'] and pointer['volume_serial']==policy['volume_serial'] and
         pointer['computer']=='AQUA3060' and private(pointer['authoritative_root'])==root and
         pointer['attempt_relative']=='NativeChecks/'+attempt and
         pointer['manifest_relative']=='Seals/'+attempt+'/manifest.json' and
         pointer['integrity']=='two_equal_full_inventories' and pointer['scientific_verdict'] is None,
         'pointer_identity')
    manifest_path = member(root,pointer['manifest_relative'])
    need(record(manifest_path)==pointer['manifest'], 'manifest_bytes')
    manifest = read(manifest_path)
    need(manifest['kind']=='axone_server15_attempt_manifest' and manifest['schema_version']==1 and
         manifest['archive_id']==policy['archive_id'] and manifest['volume_serial']==policy['volume_serial'] and
         manifest['marker']==record(root/'archive.root.json') and
         manifest['attempt_relative']==pointer['attempt_relative'] and manifest['status']==pointer['status'],
         'manifest_identity')
    need(pointer['status']['role']=='native' and
         pointer['status']['process_closure'] in ('bound_windows_job_closed','not_started'), 'sealed_closed_scope')
    path = member(root,pointer['attempt_relative'])
    files,total = {},0
    for file in sorted(path.rglob('*')):
        private(file)
        if not file.is_file():continue
        need(len(files)<policy['maximum_archive_files'] and
             total+file.stat().st_size<=policy['maximum_archive_bytes'], 'inventory_budget')
        value = record(file);total+=value['bytes']
        need(total<=policy['maximum_archive_bytes'], 'inventory_budget')
        files[file.relative_to(path).as_posix()] = value
    need(files and files==manifest['files'] and
         len(files)==manifest['file_count']==pointer['file_count'] and
         total==manifest['total_bytes']==pointer['total_bytes'], 'full_inventory')
    return dict(pointer=pointer,files=files,total_bytes=total,attempt=path,
                marker_record=record(root/'archive.root.json'),pointer_record=record(expected_pointer),
                actual_volume_checked_by_this_component=False)


def allocation(data_root,policy,pointer,ticket_ref):
    """Use SQLite mode=ro/query_only; compare this allocation, not changing peers."""
    root = private(data_root);registry = private(policy['capacity_registry'])
    expected_ticket = member(root,'Reservations/MainDisk/'+policy['attempt_id']+'.json')
    need(private(ticket_ref['path'])==expected_ticket, 'ticket_location')
    ticket = bound(ticket_ref,1024**2)
    capability = read(registry/'capability.json',1024**2)
    need(capability['kind']=='axone_main_disk_capability' and capability['schema_version']==1 and
         capability['storage_id']==policy['archive_id'] and capability['volume_serial']==policy['volume_serial'] and
         private(capability['disk_root'])==root, 'capacity_identity')
    need(ticket['kind']=='axone_main_disk_reservation' and ticket['schema_version']==1 and
         ticket['attempt_id']==policy['attempt_id'] and ticket['case_id']==policy['case_id'] and
         ticket['root_commit']==policy['compiled_base_root'] and
         ticket.get('purpose','native')=='native' and ticket['pool_id']==capability['pool_id'] and
         ticket['storage_id']==policy['archive_id'] and ticket['volume_serial']==policy['volume_serial'] and
         ticket['reserved_bytes']==policy['reserved_bytes'] and private(ticket['disk_root'])==root and
         private(ticket['registry_directory'])==registry, 'ticket_identity')
    database = private(registry/'capacity.sqlite3')
    with closing(sqlite3.connect(database.as_uri()+'?mode=ro',uri=True,timeout=10,isolation_level=None)) as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
        persisted = db.execute('SELECT value FROM metadata WHERE key=?',('capability',)).fetchone()
        need(persisted is not None and json.loads(persisted['value'])==capability, 'capacity_metadata')
        raw = db.execute('SELECT * FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
        need(raw is not None, 'missing_allocation')
        row = dict(raw)
        need(row['state']=='committed' and row['attempt_id']==ticket['attempt_id'] and
             row['case_id']==ticket['case_id'] and row['root_commit']==ticket['root_commit'] and
             row['owner_nonce']==ticket['owner_nonce'] and private(row['ticket_path'])==expected_ticket and
             json.loads(row['ticket_record'])==record(expected_ticket) and
             row['requested']==ticket['reserved_bytes'] and row['actual']==pointer['total_bytes'] and
             json.loads(row['closure_record'])==pointer, 'committed_allocation_binding')
        reserved = db.execute("SELECT COALESCE(SUM(requested),0) FROM allocations WHERE state='reserved'").fetchone()[0]
        committed = db.execute("SELECT COALESCE(SUM(actual),0) FROM allocations WHERE state='committed'").fetchone()[0]
        db.execute('ROLLBACK')
    need(row['actual']<=row['requested'] and reserved+committed<=capability['capacity_bytes'], 'capacity_exceeded')
    return dict(complete=True,token=ticket['token'],state='committed',actual_bytes=row['actual'],
                requested_bytes=row['requested'],ticket_record=record(expected_ticket),
                pointer=pointer,registry_read_only=True,capacity_registry_changed_by_reader=False,
                current_quantities=dict(reserved_bytes=reserved,committed_bytes=committed,
                                        capacity_bytes=capability['capacity_bytes']))


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
            job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def loaded_bytes(records):
    files = {}
    for key in ('boundary','loaded'):
        rows = records[key]
        need(type(rows) is list and 0 < len(rows)<=512, 'loaded_snapshot_roster')
        observed = set()
        for row in rows:
            path = str(private(row['path'])).casefold()
            need(path not in observed, 'duplicate_loaded_path');observed.add(path)
            value = dict(bytes=row['size'],sha256=row['sha256'])
            need(path not in files or files[path]==value, 'loaded_snapshot_disagreement')
            need(record(row['path'])==value, 'current_loaded_file_changed')
            files[path] = value
    return dict(complete=True,current_files_rehashed=len(files),lifetime_loader_closure_attested=False)


def declaration(policy):
    need(policy['kind'] == 'axone_durable_store_first_actual_native_protocol' and
         policy['schema_version'] == 1 and policy['first_actual_store5'] is True and
         policy['attempt_id'] == 'durable-store5-d497-112ae76f-n15-01' and
         policy['case_id'] == 'durable_store5_first_actual' and
         policy['expected_test_ids'] == list(EXPECTED) and
         policy['test_groups'] == dict(declaration=list(EXPECTED[:3]),durable_observation=list(EXPECTED[3:])),
         'store5_exact_declaration')
    need(policy['native_limits'] == dict(memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=28800) and
         policy['compiled_base_root'] == '686dbaf1267f2844f9eab939038617f0e9f7ae5c' and
         policy['compiled_test_root'] == '112ae76f7060d37495817857adb3788f85b68e6f' and
         policy['compiled_test_pulse'] == 'd49712ed16573205f2a53e7b7af88312f5d8dd46' and
         policy['compiled_test_bin'] == 'd7d12a1a74c652fad040ebfeba642381ce338b38', 'store5_compiled_design')
    need(policy['automatic_native_retry_allowed'] is False and policy['full_P8_accepted'] is False and
         policy['potential_units'] == 'arbitrary_model_units', 'store5_retained_scope')
    return list(EXPECTED)


def execution_sources(attempt,policy,git_blob,gitlink):
    own = read(attempt/'execution-source-source.json',1024**2)
    need(own['root_commit'] == NATIVE_ROOT and own['bin_commit'] == NATIVE_BIN and
         gitlink(NATIVE_ROOT,'Bin') == NATIVE_BIN, 'store5_original_source')
    entry = attempt/'execution-source-run-store-native417.py'
    need(record(entry) == own['entry_record'] and
         entry.read_bytes() == git_blob('',NATIVE_ROOT,own['workspace_path']), 'store5_controller_blob')
    need(record(attempt/'execution-source-protocol.json') == own['policy_record'] and
         (attempt/'execution-source-protocol.json').read_bytes() ==
         git_blob('Bin',NATIVE_BIN,own['policy_workspace_path']) and
         read(attempt/'execution-source-protocol.json') == policy == read(attempt/'source-protocol.json'),
         'store5_policy_blob')
    archived = {'run-store-native417.py','native_test_extension.py','archive_sealer.py','runtime_backend_binding.py'}
    metadata_only = {'launch-store417-preflight.py','Register-AxoneOwnedPipeline.ps1'}
    need({r['name'] for r in own['files']} == archived|metadata_only, 'store5_source_roster')
    for row in own['files']:
        need(Path(row['name']).name == row['name'], 'store5_source_name')
        raw = git_blob('',NATIVE_ROOT,row['workspace_path'])
        need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()) ==
             {k:row[k] for k in ('bytes','sha256')}, 'store5_helper_git_record')
        if row['name'] in archived:
            path = attempt/('execution-source-'+row['name'])
            need(record(path) == {k:row[k] for k in ('bytes','sha256')} and path.read_bytes() == raw,
                 'store5_archived_helper_blob')
    return dict(complete=True,root=NATIVE_ROOT,bin=NATIVE_BIN,original_source_blobs_checked=7,
                archived_source_files_checked=4,metadata_only_files_claimed_as_archived=False)


def closed_owner(attempt,owner_ref,policy,pointer_ref):
    owner = bound(owner_ref,1024**2)
    need(owner['kind'] == 'axone_store_native417_owner' and owner['finished'] is True and
         owner['preflight_only'] is False and owner['full_P8_accepted'] is False, 'store5_owner_scope')
    job = owner['owned_job']
    need(job['all_processes_closed'] is True and
         job['process_times']['creation_filetime'] == '134412587114541147' and
         read(attempt/'whole-worker-job.json') == job and
         owner['verification'] == dict(path=str(attempt/'result.json'),**record(attempt/'result.json')),
         'store5_original_worker')
    need(natural(owner['seal_job']), 'store5_natural_sealer')
    proof = bound(owner['seal_verification'],1024**2)
    need(proof['finished'] is True and proof['complete'] is True and proof['archive_fully_verified'] is True and
         proof['pointer'] == pointer_ref, 'store5_sealed_pointer')
    document = read(attempt/'result.json',1024**2)
    need(document['finished'] is True and owner['native_checks_passed'] is document['native_checks_passed'] and
         owner['models_executed'] is document['models_executed'] and owner['quantity_settled'] is True and
         not owner['capacity_settlement']['exceeded_reservation'] and
         not owner['capacity_settlement']['over_capacity'], 'store5_original_outcome_or_quantity')
    return owner,document


def claim_binding(attempt,policy,permanent_claim,document):
    path = attempt/'first-native-claim.json'
    need(record(permanent_claim) == record(path) == document['first_native_claim_record'], 'store5_claim_bytes')
    claim = read(path,1024**2)
    need(claim['kind'] == 'axone_durable_store_first_actual_native_claim' and claim['schema_version'] == 1 and
         claim['attempt_id'] == policy['attempt_id'] and claim['case_id'] == policy['case_id'] and
         claim['producer_root'] == document['producer_root'] == NATIVE_ROOT and
         claim['automatic_native_retry_allowed'] is False and claim['potential_units'] == 'arbitrary_model_units',
         'store5_claim_scope')
    for key in ('compiled_base_root','compiled_test_root','compiled_test_pulse','compiled_test_bin',
                'runtime_manifest','runtime_fingerprint','artifact_proof','expected_test_ids','test_groups','native_limits'):
        need(claim[key] == policy[key], 'store5_claim_'+key)
    need(claim['policy_record'] == document['policy_record'] == record(attempt/'execution-source-protocol.json') and
         claim['capacity_admission'] == document['capacity_admission'], 'store5_claim_execution')
    ticket = document['capacity_ticket']
    need(bound(ticket,1024**2) == claim['capacity_admission']['ticket'] and
         {k:ticket[k] for k in ('bytes','sha256')} == claim['capacity_admission']['ticket_record'], 'store5_claim_ticket')
    return claim


def artifact_binding(policy):
    owner = bound(policy['artifact_owner'],1024**2)
    proof = bound(policy['artifact_proof'],1024**2)
    need(owner['finished'] is True and owner['complete'] is True and natural(owner['owned_job']) and
         owner['verification'] == policy['artifact_proof'], 'store5_artifact_closed_owner')
    need(proof['kind'] == 'axone_closed_store_runtime_artifact_admission' and proof['complete'] is True and
         proof['physical_inputs_rechecked'] is True and proof['base_sdk_unchanged'] is True and
         proof['backend_contract_checked'] is True and proof['runtime_manifest'] == policy['runtime_manifest'] and
         proof['runtime_fingerprint'] == policy['runtime_fingerprint'] and
         proof['required_linked_ids'] == policy['expected_test_ids'], 'store5_artifact_binding')
    for key in ('compiled_base_root','compiled_test_root','compiled_test_pulse','compiled_test_bin'):
        need(proof[key] == policy[key], 'store5_artifact_'+key)
    for key in ('compiler_executed','executable_invoked','models_executed','test_bodies_executed',
                'native_execution_allowed','first_native_claim_created','full_P8_accepted','successful_compiler_repeated'):
        need(proof[key] is False, 'store5_artifact_scope')
    build_owner = bound(proof['build_owner'],1024**2)
    build = bound(proof['build_proof'],1024**2)
    need(build_owner['finished'] is True and build_owner['complete'] is True and natural(build_owner['owned_job']) and
         build_owner['verification'] == proof['build_proof'] and
         build['kind'] == 'axone_durable_arbor_observation_scoped_build' and
         build['producer_root'] == policy['compiled_test_root'] and
         build['pulse_commit'] == policy['compiled_test_pulse'] and build['bin_commit'] == policy['compiled_test_bin'],
         'store5_build_origin')
    for key in ('complete','new_joint_calibration_object_compiled','new_observation_store_object_compiled',
                'changed_native_probe_TU_compiled','new_executable_linked','base_tracked_source_closure_unchanged',
                'carried_inputs_unchanged','consumed_headers_rechecked'):
        need(build[key] is True, 'store5_build_incomplete')
    for key in ('models_executed','test_bodies_executed','training_performed','calibration_performed','full_P8_accepted'):
        need(build[key] is False, 'store5_build_scope')
    for name in ('linked-inventory.json','materialized-source.json','consumed-header-inputs.json'):
        ref = proof['artifacts'][name]
        need(record(ref['path']) == {k:ref[k] for k in ('bytes','sha256')}, 'store5_artifact_reference')
    return dict(complete=True,accepted_build394_and_runtime397_reused=True,
                old_compiler_and_header_audits_repeated=False,runtime_fingerprint=policy['runtime_fingerprint'])


def junit_cases(path):
    need(not path.exists() or path.stat().st_size <= 64*1024**2, 'store5_junit_bound')
    result = {}
    try:
        for case in ET.parse(path).getroot().iter('testcase'):
            need(sum(map(len,result.values())) < 128, 'store5_junit_case_bound')
            name = case.get('classname','')+'.'+case.get('name','')
            row = dict(status=case.get('status'),result=case.get('result'),
                failures=[item.text or '' for item in case.findall('failure')],
                errors=[item.text or '' for item in case.findall('error')],skipped=case.find('skipped') is not None)
            row['finished'] = row['status'] == 'run' and row['result'] == 'completed' and not row['skipped']
            row['passed'] = row['finished'] and not row['failures'] and not row['errors']
            result.setdefault(name,[]).append(row)
        error = None
    except (OSError,ET.ParseError) as failure:
        error = str(failure)
    return dict(rows=result,parse_error=error,observed=sum(map(len,result.values())),
        missing=sorted(set(EXPECTED)-set(result)),unexpected=sorted(set(result)-set(EXPECTED)),
        duplicates=sorted(name for name,rows in result.items() if len(rows) != 1))


def audit_lifecycle(policy,records,*,witness,gate_directory,source_root,junit_path):
    expected = declaration(policy)
    runtime = records['runtime']
    projected = runtime_content_identity(runtime)
    need(runtime['runtime_identity'] == projected and
         runtime['runtime_fingerprint'] == digest_json(projected) == policy['runtime_fingerprint'] and
         runtime['source_closure']['root']['head'] == policy['compiled_base_root'], 'store5_runtime_identity')
    need(witness['kind'] == 'axone_independent_native_kernel_witness' and witness['schema_version'] == 1 and
         witness['attempt_id'] == policy['attempt_id'] and witness['runtime_fingerprint'] == policy['runtime_fingerprint'] and
         witness['observed_from_live_kernel_handle'] is True and witness['requested_access'] == 0x101000 and
         witness['process_owned_by_observer'] is False and witness['models_executed_by_observer'] is False and
         witness['native_repeated'] is False and witness['full_P8_accepted'] is False, 'store5_external_kernel_witness')
    process,identity = records['process'],records['identity']
    need(bound(witness['native_identity_record'],1024**2) == identity and
         private(witness['native_identity_record']['path']) == private(Path(gate_directory)/'process/owned-process.json'),
         'store5_witness_identity_record')
    binding = audit_process_binding(process,identity,records['request'],records['specification'],runtime,
        expected_test_ids=expected,expected_pid=witness['pid'],expected_creation_filetime=witness['creation_filetime'],
        gate_directory=gate_directory,source_root=source_root,runtime_manifest_path=policy['runtime_manifest']['path'],
        native_limits=policy['native_limits'])
    need(witness['declared_job_name'] == identity['job_name'], 'store5_witness_job')
    for limits in (records['limits_before'],records['limits_after']):
        need({key:limits[key] for key in ('flags','memory_bytes','maximum_processes')} ==
             dict(flags=0x2000|0x200|0x8,memory_bytes=6*1024**3,maximum_processes=16), 'store5_actual_job_limits')
    capture = capture_binding(process,identity,records['ready'],records['ack'],records['boundary'],records['loaded'],runtime)
    junit = junit_reading(junit_path,expected,audit_junit)
    document = records['document']
    need(document['kind'] == 'axone_server15_native_gate' and document['finished'] is True and
         document['expected_cases'] == 5 and document['selected_test_id'] is None and document['partition'] == 'all' and
         document['execution_node'] == 'AQUA3060' and document['native_launch_consumed'] is True and
         document['first_actual_store5'] is True and document['full_P8_accepted'] is False and
         document['native_process'] == process and document['runtime_fingerprint'] == runtime['runtime_fingerprint'],
         'store5_terminal_scope')
    consistent = None
    if junit['complete']:
        need(document.get('gate',{}).get('inventory') == junit['inventory'], 'store5_producer_junit')
        passed = junit['all_tests_passed']
        consistent = ((process['execution'],process['returncode']) == ('completed',0) if passed else
                      (process['execution'],process['returncode']) == ('process_error',1))
        need(document['native_checks_passed'] is passed, 'store5_original_assertion_status')
    return dict(complete=True,process_binding=binding,capture=capture,junit=junit,
        execution_junit_consistent=consistent,original_native_checks_passed=document['native_checks_passed'],
        original_models_executed=document['models_executed'],
        engineering_process_accepted=bool(document['complete'] and junit['complete'] and
            junit['all_tests_passed'] and consistent),full_P8_accepted=False)


def source_waveform(joint,native):
    """Reconstruct complete/censored source pulse extents from all native frames."""
    samples = joint['samples']
    need(type(samples) is int and 1 <= samples <= 1000001 and type(native) is list and native,
         'store5_source_frame_roster')
    reconstructed = None
    for value in native:
        frames = value['samples']
        need(type(frames) is list and len(frames) == samples, 'store5_source_frame_count')
        events, active = [],None
        for tick, frame in enumerate(frames):
            signal = frame['stimulus']
            need(type(signal) in (int,float) and signal in (0.,1.), 'store5_source_amplitude')
            if signal > .5 and active is None:
                active = dict(onset_tick=tick,end_tick=None,peak=1.,right_censored=False)
            elif signal <= .5 and active is not None:
                active['end_tick'] = tick;events.append(active);active = None
        if active is not None:
            active.update(end_tick=samples,right_censored=True);events.append(active)
        need(events == joint['source_events'] and (reconstructed is None or reconstructed == events),
             'store5_source_event_waveform_disagreement')
        reconstructed = events
    return dict(complete=True,samples_per_receiver=samples,receivers=len(native),
                all_source_frames_read=True,pulse_extents_and_censoring_reconstructed=True,
                source_events=len(reconstructed),models_executed=False)


def case_reading(native_root,file_names,junit):
    result = audit_cases(native_root,file_names,junit)
    for row in result['cases']:
        if not row['available_evidence_reading_complete'] or row['test_id'] not in (REOPEN,PARTIAL):
            continue
        folder = Path(native_root)/'AxoneNativeProbe'/row['test_id'].split('.')[1]
        reading = row['reading']
        if row['test_id'] == REOPEN:
            root = folder/'primary-store'
            refs = [window['reference'] for window in reading['window_audits']]
        else:
            root = folder/'partial-store';refs = [reading['window']['reference']]
        try:
            waveforms = []
            for ref in refs:
                packet = values(root,ref)
                waveforms.append(source_waveform(packet[0],[r['native'] for r in packet[1:]]))
            row['source_waveform_reading'] = dict(complete=True,windows=waveforms)
        except (ValueError,TypeError,KeyError,OSError) as error:
            row.update(available_evidence_reading_complete=False,
                       source_waveform_reading=dict(complete=False,error=type(error).__name__+': '+str(error)))
    result['available_evidence_reading_complete'] = (not result['unassigned_artifacts'] and
        all(row['available_evidence_reading_complete'] for row in result['cases']))
    result['all_case_expectations_met'] = (result['available_evidence_reading_complete'] and
                                         result['original_cpp_assertions_all_passed'])
    return result


def read_closed_bundle(data_root,policy,*,owner_ref,pointer_ref,permanent_claim,witness_ref,
                       source_root,git_blob,gitlink,verify_runtime,source_closure,root_identity):
    declaration(policy)
    root_identity(data_root,policy['archive_id'])
    first = snapshot(data_root,policy,pointer_ref);attempt = first['attempt']
    owner,document = closed_owner(attempt,owner_ref,policy,pointer_ref)
    sources = execution_sources(attempt,policy,git_blob,gitlink)
    artifacts = artifact_binding(policy)
    claim_binding(attempt,policy,permanent_claim,document)
    original_owner_record = record(owner_ref['path'])
    quantity_before = allocation(data_root,policy,first['pointer'],document['capacity_ticket'])
    runtime = bound(policy['runtime_manifest'],1024**2)
    verify_runtime(runtime)
    need(source_closure(source_root) == runtime['source_closure'], 'store5_sdk_closure')
    backend = runtime['windows_backend']
    need(private(backend['path']) == private(Path(source_root)/'Scripts/StructTrain/TimeLearner/windows_process.py') and
         record(backend['path']) == dict(bytes=backend['size'],sha256=backend['sha256']) and
         runtime['build_flags']['windows_backend_sha256'] == backend['sha256'], 'store5_physical_backend')
    gate = attempt/'native-gate';process_dir = gate/'process'
    need(read(gate/'runtime.json') == runtime and
         read(attempt/'gate-specification.json') == read(gate/'specification.json'), 'store5_gate_runtime')
    records = dict(runtime=runtime,document=document,specification=read(gate/'specification.json'))
    for key,name in dict(process='result.json',identity='owned-process.json',request='request.json',
            limits_before='limits-before-exec.json',limits_after='limits-after.json',
            ready='capture-ready.json',ack='capture-ack.json',
            boundary='boundary-loaded-files.json',loaded='loaded-files.json').items():
        try:records[key] = read(process_dir/name)
        except (OSError,ValueError) as error:records[key] = dict(reading_error=str(error))
    witness = bound(witness_ref,1024**2)
    try:loaded = loaded_bytes(records)
    except (ValueError,TypeError,KeyError,OSError) as error:
        loaded = dict(complete=False,error=type(error).__name__+': '+str(error))
    try:
        lifecycle = audit_lifecycle(policy,records,witness=witness,gate_directory=str(gate),
                                   source_root=str(source_root),junit_path=gate/'native.xml')
    except (ValueError,TypeError,KeyError,OSError) as error:
        lifecycle = dict(complete=False,error=type(error).__name__+': '+str(error),engineering_process_accepted=False)
    prefix = 'native-gate/native/'
    names = [name[len(prefix):] for name in first['files'] if name.startswith(prefix)]
    cases = case_reading(gate/'native',names,junit_cases(gate/'native.xml'))
    quantity_after = allocation(data_root,policy,first['pointer'],document['capacity_ticket'])
    need({k:v for k,v in quantity_before.items() if k != 'current_quantities'} ==
         {k:v for k,v in quantity_after.items() if k != 'current_quantities'}, 'store5_allocation_changed')
    second = snapshot(data_root,policy,pointer_ref)
    need(first == second and record(owner_ref['path']) == original_owner_record, 'store5_archive_or_owner_changed')
    root_identity(data_root,policy['archive_id'])
    need(source_closure(source_root) == runtime['source_closure'], 'store5_sdk_changed_during_reading')
    accepted = bool(owner['complete'] and document['complete'] and loaded['complete'] and
                    lifecycle.get('engineering_process_accepted') and cases['all_case_expectations_met'])
    return dict(complete=True,independent_reading_complete=True,engineering_gate_accepted=accepted,
        lifecycle=lifecycle,cases=cases,original_source_binding=sources,artifact_binding=artifacts,
        quantity_before=quantity_before,quantity_after=quantity_after,files_read=len(first['files']),
        bytes_read=first['total_bytes'],two_full_inventories_equal=True,
        original_native_checks_passed=document['native_checks_passed'],original_models_executed=document['models_executed'],
        original_negative_and_partial_outcomes_preserved=True,models_executed_by_reader=False,
        runtime_physical_bytes_verified=True,actual_volume_checked=True,current_loaded_module_reading=loaded,
        terminal_waveforms_reconstructed=False,classification_evaluated=False,full_P8_accepted=False)
