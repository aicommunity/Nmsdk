"""Read a sealed Native23 archive and its committed allocation without writes.

No allocation, settlement, process creation or model execution. The caller must
bind the reading recipe to Git, supply a separately observed kernel witness,
and verify the actual NTFS volume with the standard archive root check.
"""
from contextlib import closing
import csv
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import sqlite3

from Scripts.StructTrain.AxoneTimeLearner.native23_closed_composition import (
    audit_cases, audit_lifecycle, declaration, junit_cases)

NATIVE_ROOT = '4bb03dcdf36b257132849efe243b4d8bed7d0dc0'
NATIVE_BIN = 'f8c2b8245a474329072d585e41d74a61eed0877d'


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


def execution_sources(attempt,policy,git_blob,gitlink):
    """Compare archived source bytes to the actual original Git objects."""
    own = read(attempt/'execution-source-source.json',1024**2)
    need(own['root_commit']==NATIVE_ROOT and own['bin_commit']==NATIVE_BIN and
         gitlink(NATIVE_ROOT,'Bin')==NATIVE_BIN, 'original_control_source')
    entry = attempt/'execution-source-run-arbor-native396.py'
    need(record(entry)==own['entry_record'] and
         entry.read_bytes()==git_blob('',NATIVE_ROOT,own['workspace_path']), 'original_controller_blob')
    need(record(attempt/'execution-source-protocol.json')==own['policy_record'] and
         (attempt/'execution-source-protocol.json').read_bytes()==git_blob('Bin',NATIVE_BIN,own['policy_workspace_path']) and
         read(attempt/'execution-source-protocol.json')==policy and
         read(attempt/'source-protocol.json')==policy, 'original_policy_blob')
    archived = {'run-arbor-native396.py','native_test_extension.py','archive_sealer.py','runtime_backend_binding.py'}
    metadata_only = {'launch-native396-preflight.py','Register-AxoneOwnedPipeline.ps1'}
    need({r['name'] for r in own['files']}==archived|metadata_only, 'original_helper_roster')
    count = 0
    for row in own['files']:
        need(type(row['name']) is str and Path(row['name']).name==row['name'], 'original_source_name')
        raw = git_blob('',NATIVE_ROOT,row['workspace_path'])
        need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==
             {k:row[k] for k in ('bytes','sha256')}, 'original_helper_git_record')
        if row['name'] in archived:
            file = attempt/('execution-source-'+row['name'])
            need(record(file)=={k:row[k] for k in ('bytes','sha256')} and file.read_bytes()==raw, 'original_helper_blob')
        count+=1
    need(count==6, 'original_helper_count')
    return dict(complete=True,root=NATIVE_ROOT,bin=NATIVE_BIN,original_source_blobs_checked=count+1,
                archived_source_files_checked=4,git_metadata_only_source_files=sorted(metadata_only),
                metadata_only_files_claimed_as_archived=False)


def closed_owner(attempt,owner_ref,policy,pointer_ref):
    owner = bound(owner_ref,1024**2)
    need(owner['kind']=='axone_arbor_native396_owner' and owner['finished'] is True and
         owner['preflight_only'] is False and owner['full_P8_accepted'] is False, 'original_owner_scope')
    job = owner['owned_job']
    need(job['all_processes_closed'] is True and read(attempt/'whole-worker-job.json')==job and
         owner['verification']==dict(path=str(attempt/'result.json'),**record(attempt/'result.json')),
         'original_closed_worker')
    need(owner['seal_job']['all_processes_closed'] is True and owner['seal_job']['execution']=='completed' and
         owner['seal_job']['validity']=='valid' and owner['seal_job']['returncode']==0 and
         owner['seal_job']['descendants_terminated'] is False, 'closed_sealer')
    proof = bound(owner['seal_verification'],1024**2)
    need(proof['finished'] is True and proof['complete'] is True and proof['archive_fully_verified'] is True and
         proof['pointer']==pointer_ref, 'original_seal_pointer')
    document = read(attempt/'result.json',1024**2)
    need(document['finished'] is True and owner['native_checks_passed']==document['native_checks_passed'] and
         owner['models_executed'] is document['models_executed'], 'original_outcomes')
    need(owner['quantity_settled'] is True and not owner['capacity_settlement']['exceeded_reservation'] and
         not owner['capacity_settlement']['over_capacity'], 'original_quantity_receipt')
    return owner,document


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
            job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def artifact_binding(policy):
    """Use accepted closed build proofs; do not recompile or repeat header audits."""
    owner = bound(policy['artifact_owner'],1024**2)
    proof = bound(policy['artifact_proof'],1024**2)
    need(owner['finished'] is True and owner['complete'] is True and natural(owner['owned_job']) and
         owner['verification']==policy['artifact_proof'], 'artifact_closed_owner')
    need(proof['kind']=='axone_backend_bound_arbor_runtime_admission' and proof['complete'] is True and
         proof['physical_inputs_rechecked'] is True and proof['base_sdk_unchanged'] is True and
         proof['metadata_only_projection'] is True and proof['backend_contract_checked'] is True and
         proof['runtime_manifest']==policy['runtime_manifest'] and
         proof['runtime_fingerprint']==policy['runtime_fingerprint'] and
         proof['required_linked_ids']==policy['expected_test_ids'], 'artifact_proof_binding')
    for key in ('compiled_base_root','compiled_test_root','compiled_test_pulse','compiled_test_bin'):
        need(proof[key]==policy[key], 'artifact_'+key)
    for key in ('compiler_executed','executable_invoked','models_executed','test_bodies_executed',
                'native_execution_allowed','first_native_claim_created','full_P8_accepted'):
        need(proof[key] is False, 'artifact_metadata_scope')
    original = bound(proof['original_artifact_proof'],1024**2)
    need(original['kind']=='axone_closed_arbor_runtime_artifact_admission' and original['complete'] is True and
         original['build_owner']==proof['build_owner'] and original['artifacts']==proof['artifacts'],
         'original_artifact_binding')
    build_owner = bound(proof['build_owner'],1024**2)
    need(build_owner['finished'] is True and build_owner['complete'] is True and natural(build_owner['owned_job']) and
         build_owner['verification']==proof['artifacts']['verification.json'], 'build_closed_owner')
    build = bound(build_owner['verification'],1024**2)
    need(build['producer_root']==policy['compiled_test_root'] and build['pulse_commit']==policy['compiled_test_pulse'] and
         build['bin_commit']==policy['compiled_test_bin'] and build['compiled_base_root']==policy['compiled_base_root'],
         'build_compiled_origin')
    for key in ('complete','new_joint_calibration_object_compiled','changed_native_probe_TU_compiled',
                'new_executable_linked','base_tracked_source_closure_unchanged','carried_inputs_unchanged','consumed_headers_rechecked'):
        need(build[key] is True, 'build_proof_incomplete')
    for key in ('models_executed','test_bodies_executed','training_performed','calibration_performed','full_P8_accepted'):
        need(build[key] is False, 'build_metadata_scope')
    for name in ('linked-inventory.json','materialized-source.json','consumed-header-inputs.json'):
        ref = proof['artifacts'][name]
        need(record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}, 'artifact_reference_changed')
    negative = bound(policy['negative391_proof'],1024**2)
    need(proof['negative391_proof']==policy['negative391_proof'] and negative['complete'] is True and
         negative['native_child_not_created'] is True and negative['original_claim_preserved'] is True,
         'negative_original_preserved')
    return dict(complete=True,accepted_build_reused=True,compiler_executed=False,
                old_build_source_and_header_audits_repeated=False,
                compiled_test_root=policy['compiled_test_root'],compiled_test_pulse=policy['compiled_test_pulse'],
                runtime_fingerprint=policy['runtime_fingerprint'])


def claim_binding(attempt,policy,permanent_claim,document):
    duplicate = attempt/'first-native-claim.json'
    need(record(permanent_claim)==record(duplicate)==document['first_native_claim_record'], 'permanent_claim_bytes')
    claim = read(duplicate,1024**2)
    need(claim['kind']=='axone_joint_calibration_own_feedback_first_actual_native_claim' and claim['schema_version']==1 and
         claim['attempt_id']==policy['attempt_id'] and claim['case_id']==policy['case_id'] and
         claim['producer_root']==document['producer_root']==NATIVE_ROOT and
         claim['automatic_native_retry_allowed'] is False and claim['potential_units']=='arbitrary_model_units', 'claim_scope')
    for key in ('compiled_base_root','compiled_test_root','compiled_test_pulse','compiled_test_bin',
                'runtime_manifest','runtime_fingerprint','artifact_proof','expected_test_ids','test_groups','native_limits'):
        need(claim[key]==policy[key], 'claim_'+key)
    need(claim['policy_record']==document['policy_record']==record(attempt/'execution-source-protocol.json') and
         claim['capacity_admission']==document['capacity_admission'], 'claim_execution_binding')
    ticket = document['capacity_ticket']
    need(bound(ticket,1024**2)==claim['capacity_admission']['ticket'] and
         {k:ticket[k] for k in ('bytes','sha256')}==claim['capacity_admission']['ticket_record'], 'claim_ticket')
    return claim


def csv_rows(path):
    need(0 < private(path).stat().st_size<=1024**2, 'csv_budget')
    rows = []
    with Path(path).open(encoding='utf-8-sig',newline='') as stream:
        for row in csv.reader(stream):
            need(len(rows)<601 and 3<=len(row)<=15, 'bounded_csv')
            values = [float(value) for value in row]
            need(all(math.isfinite(value) for value in values), 'finite_csv')
            rows.append(values)
    need(len(rows)==601, 'complete_csv')
    return rows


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


def read_closed_bundle(data_root,policy,*,owner_ref,pointer_ref,permanent_claim,witness_ref,
                       source_root,git_blob,gitlink,verify_runtime,source_closure,root_identity,
                       case_directory_layout='declared_suite',native_runtime_profile=False,unbound_cal_tree=False):
    """Operational read: two full inventories, read-only quantity, all23 cases.

    root_identity is the standard server15 volume check, never a JSON flag.
    Dependencies must come from the Git-bound reading source. No source parser
    or metadata check here authorizes repeating a Native or creating a claim.
    """
    declaration(policy)
    need(case_directory_layout in ('declared_suite','inherited_axone_native_probe'), 'declared_case_directory_layout')
    need(type(native_runtime_profile) is bool and
         (not native_runtime_profile or case_directory_layout=='inherited_axone_native_probe'), 'native_runtime_profile')
    need(type(unbound_cal_tree) is bool and (not unbound_cal_tree or native_runtime_profile), 'unbound_cal_tree_scope')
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
    need(source_closure(source_root)==runtime['source_closure'], 'compiled_sdk_closure')
    backend = runtime['windows_backend']
    need(private(backend['path'])==private(Path(source_root)/'Scripts/StructTrain/TimeLearner/windows_process.py') and
         record(backend['path'])==dict(bytes=backend['size'],sha256=backend['sha256']) and
         runtime['build_flags']['windows_backend_sha256']==backend['sha256'], 'physical_backend')
    gate = attempt/'native-gate';process_dir = gate/'process'
    need(read(gate/'runtime.json')==runtime and read(attempt/'gate-specification.json')==read(gate/'specification.json'),
         'gate_runtime_specification')
    records = dict(runtime=runtime,document=document,specification=read(gate/'specification.json'))
    for key,name in dict(process='result.json',identity='owned-process.json',request='request.json',
                         limits_before='limits-before-exec.json',limits_after='limits-after.json',
                         ready='capture-ready.json',ack='capture-ack.json',
                         boundary='boundary-loaded-files.json',loaded='loaded-files.json').items():
        try:records[key] = read(process_dir/name)
        except (OSError,ValueError) as error:records[key] = dict(reading_error=str(error))
    witness = bound(witness_ref,1024**2)
    try:
        loaded = loaded_bytes(records)
    except (ValueError,TypeError,KeyError,OSError) as error:
        loaded = dict(complete=False,error=type(error).__name__+': '+str(error))
    try:
        lifecycle = audit_lifecycle(policy,records,witness=witness,gate_directory=str(gate),
                                   source_root=str(source_root),junit_path=gate/'native.xml')
    except (ValueError,TypeError,KeyError,OSError) as error:
        lifecycle = dict(complete=False,error=type(error).__name__+': '+str(error),engineering_process_accepted=False)
    prefix = 'native-gate/native/'
    names = [name[len(prefix):] for name in first['files'] if name.startswith(prefix)]
    native = gate/'native'
    case_reader = audit_cases
    if case_directory_layout == 'inherited_axone_native_probe':
        from Scripts.StructTrain.AxoneTimeLearner.native23_recorded_layout import audit_recorded_cases
        case_reader = audit_recorded_cases
    options = dict(native_runtime_profile=True) if native_runtime_profile else {}
    if unbound_cal_tree:options['unbound_cal_tree'] = True
    cases = case_reader(policy,names,lambda name:read(member(native,name)),
                        lambda name:csv_rows(member(native,name)),junit_cases(gate/'native.xml'),**options)
    quantity_after = allocation(data_root,policy,first['pointer'],document['capacity_ticket'])
    # Other allocations may advance meanwhile; this immutable completed row may not.
    need({k:v for k,v in quantity_before.items() if k!='current_quantities'}==
         {k:v for k,v in quantity_after.items() if k!='current_quantities'}, 'allocation_changed')
    second = snapshot(data_root,policy,pointer_ref)
    need(first==second and record(owner_ref['path'])==original_owner_record, 'archive_or_owner_changed')
    root_identity(data_root,policy['archive_id'])
    need(source_closure(source_root)==runtime['source_closure'], 'sdk_changed_during_reading')
    accepted = bool(owner['complete'] and document['complete'] and loaded['complete'] and lifecycle.get('engineering_process_accepted') and
                    cases['all_case_expectations_met'])
    return dict(complete=True,independent_reading_complete=True,engineering_gate_accepted=accepted,
                lifecycle=lifecycle,cases=cases,original_source_binding=sources,artifact_binding=artifacts,
                quantity_before=quantity_before,quantity_after=quantity_after,
                files_read=len(first['files']),bytes_read=first['total_bytes'],two_full_inventories_equal=True,
                original_native_checks_passed=document['native_checks_passed'],original_models_executed=document['models_executed'],
                original_negative_and_partial_outcomes_preserved=True,models_executed_by_reader=False,
                runtime_physical_bytes_verified=True,actual_volume_checked=True,
                current_loaded_module_reading=loaded,
                full_P8_accepted=False,classification_evaluated=False)
