from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, traceback

C = Path(__file__).resolve().parent
q = json.loads((C/'request.json').read_bytes())
B, A, D, AR = map(Path, [q[key] for key in ('base', 'actor', 'data', 'archive')])
O = B/'readbacks'/q['job_id']
W = D/'workspaces/acceptance-archive-readers'/q['job_id']
if O.exists() or W.exists():
    raise ValueError('independent_acceptance_reader_output_exists')
O.mkdir(); W.mkdir(parents=True)
log = (O/'worker.log').open('x', encoding='utf8', buffering=1)
sys.stdout = sys.stderr = log
sys.dont_write_bytecode = True
sys.path.insert(0, str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_evidence import require
from Scripts.StructTrain.TimeLearner.runtime import file_record, resolved_libraries, runtime_content_identity, digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.external_archive import resolve, materialize, store_data2, _data_root
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.contained_process import inspect
pool = volume = lease = volume_lease = None
def write(name, value):
    return write_json_record(O/name, value, output_root=O)
def load(path):return json.loads(Path(path).read_bytes())
def guard(_=None):
    require(shutil.disk_usage(B).free >= q['minimum_metadata_free_bytes']
            and _allocated_output_bytes(O) <= q['maximum_local_bytes'], 'acceptance_reader_local_bound')
    require(shutil.disk_usage(D).free >= 32*1024**3
            and _allocated_output_bytes(W) <= 128*1024**2, 'acceptance_reader_shared_bound')
    if lease:pool.heartbeat(lease['token'], ttl_seconds=1800)
    if volume_lease:volume.heartbeat(volume_lease['token'], ttl_seconds=1800)
try:
    require(file_record(C/'worker.py')['sha256'] == q['worker_sha256']
            and file_record(C/'runner.py')['sha256'] == q['runner_sha256'], 'acceptance_reader_code_changed')
    _data_root(D)
    require(shutil.disk_usage(B).free >= q['minimum_metadata_free_bytes']+q['maximum_local_bytes'],
            'acceptance_reader_local_admission')
    before = _source_snapshot(A, q['actor_commit'])
    pool = Reservations.open_existing(B/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(Path(q['data_registry']))
    lease = pool.reserve(q['job_id'], [dict(path=str(p), access=a) for p, a in
        [(A, 'read'), (C, 'read'), (AR, 'read'), (O, 'write')]], ttl_seconds=1800,
        demands=dict(slots=1, memory_bytes=2*1024**3, disk_bytes=q['maximum_local_bytes']))
    volume_lease = volume.reserve(q['job_id'], [dict(path=str(p), access='write') for p in (W, D/'archive')],
        ttl_seconds=1800, demands=dict(disk_bytes=128*1024**2))
    write('reservations.json', dict(main=lease, shared=volume_lease))
    write('owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))
    cases = {}
    for kind, declaration in q['catalogues'].items():
        root = W/kind; root.mkdir()
        catalogue_path = resolve(declaration['reference'], AR, data_root=D)
        catalogue = load(catalogue_path)
        require(catalogue['kind'] == 'timelearner_closed_acceptance_primary'
                and catalogue['source_kind'] == kind, 'acceptance_reader_catalogue_kind')
        source = root/'source'; source.mkdir()
        for name in ('bundle.json', 'primary.tar.xz'):
            materialize(catalogue['objects'][name], source/name, AR, data_root=D)
        restored = root/'restored'
        restored_result = restore_native_bundle(source/'bundle.json', restored)
        require(catalogue['members'] == declaration['members']
                and len(load(source/'bundle.json')['members']) == declaration['members'], 'acceptance_reader_member_count')
        verifier = root/'bundle-verifier'; verifier.mkdir()
        subprocess.run(['git', 'init', '-q', str(verifier)], check=True, capture_output=True)
        for path in (restored/'control-git').iterdir():
            subprocess.run(['git', '-C', str(verifier), 'bundle', 'verify', str(path)],
                           check=True, capture_output=True, timeout=120)
        cases[kind] = dict(restoration=restored_result, catalogue=declaration['reference'],
            members=catalogue['members'], expanded_bytes=catalogue['expanded_bytes'], control_bundles_verified=2)
        if kind == 'active_readers':
            result = load(restored/'readbacks/checks/result.json')
            require(result['testsRun'] == 8 and result['skipped'] == result['errors'] == result['failures'] == 0
                    and len(result['CLI_checks']) == 8, 'acceptance_reader_eight_test_result')
            cases[kind]['original_tests'] = result
        else:
            controls = restored/'controls'; declaration = load(controls/'declaration.json')
            require(declaration['expected_source_records'] == q['expected_source_records'], 'acceptance_reader_declared_record_scope')
            fixtures = O/'fixtures'; fixtures.mkdir()
            packet_members = catalogue['reused_source_packet_members']
            for name, description in declaration['packets'].items():
                repository = fixtures/name; repository.mkdir()
                subprocess.run(['git', 'init', '-q', str(repository)], check=True, capture_output=True)
                for packet in description['packets']:
                    path = (restored/packet_members[packet['path']] if Path(packet['path']).is_absolute()
                            else controls/packet['path'])
                    # These are exclusively restored files, with exact bytes
                    # already pinned by the archive. CIFS attributes may lag;
                    # require two complete matching byte reads, not weaker
                    # checks on immutable original SDKs or archive objects.
                    raw = path.read_bytes()
                    require(len(raw) == packet['bytes'] and hashlib.sha256(raw).hexdigest() == packet['sha256']
                            and path.read_bytes() == raw,
                            'acceptance_reader_source_packet_bytes')
                    subprocess.run(['git', '-C', str(repository), 'index-pack', '--stdin'],
                                   input=raw, check=True, capture_output=True)
            for type_, name, key in [('tree','negative-root.tree','negative_tree_sha1'),
                                      ('commit','negative-root.commit','negative_commit_sha1')]:
                actual = subprocess.check_output(['git', '-C', str(fixtures/'root'), 'hash-object', '-t', type_, '-w', '--stdin'],
                                                  input=(controls/name).read_bytes()).decode().strip()
                require(actual == declaration[key], 'acceptance_reader_negative_object')
            actor = O/'migration-actor'
            local_controls = O/'actor-controls'; local_controls.mkdir()
            inventory = load(source/'bundle.json')['members']
            for name in ('projection.json', 'operator.pack'):
                raw = (controls/name).read_bytes(); expected = inventory['controls/'+name]
                require(len(raw) == expected['bytes'] and hashlib.sha256(raw).hexdigest() == expected['sha256']
                        and (controls/name).read_bytes() == raw, 'acceptance_reader_actor_packet_bytes')
                target = local_controls/name; target.write_bytes(raw)
                require(file_record(target)['sha256'] == expected['sha256'], 'acceptance_reader_local_packet_copy')
            restored_actor = restore_repository(actor, load(local_controls/'projection.json'), local_controls)
            actor_before = _source_snapshot(actor, declaration['target_root'])
            runtime = dict(schema_version=2, source_closure=dict(kind='independent_archived_Git_migration_test',
                actor=declaration['target_root']), executable=file_record(Path(sys.executable)),
                app_ini=file_record(C/'request.json'), compiler=file_record(Path(sys.executable)),
                resolved_libraries=resolved_libraries(Path(sys.executable)), loaded_process_files=None,
                loader_environment={}, build_flags=dict(role='Python/Git acceptance; no model executed'))
            runtime['runtime_identity'] = runtime_content_identity(runtime)
            runtime['runtime_fingerprint'] = digest_json(runtime['runtime_identity'])
            result = execute(runtime, ['-B', str(C/'runner.py'), str(actor), str(controls), str(fixtures), str(O)],
                actor, O/'process', 900, memory_bytes=512*1024**2, tasks=128, monitor=guard)
            require(result['execution'] == 'completed' and result['all_processes_closed'],
                    'acceptance_reader_rebuilt_CLI_execution')
            tests = load(O/'tests.json')
            require(tests['testsRun'] == 1 and tests['skipped'] == tests['errors'] == tests['failures'] == 0,
                    'acceptance_reader_rebuilt_CLI_test')
            require(_source_snapshot(actor, declaration['target_root']) == actor_before,
                    'acceptance_reader_restored_actor_changed')
            cases[kind].update(production_CLI_tests=tests, source_root=restored_actor['commit'],
                reused_packets_reconstructed=len(packet_members),
                rebuilt_positive=file_record(O/('cli/migration-cli-'+str(q['expected_source_records'])+'/positive.json')),
                rebuilt_negative=file_record(O/('cli/migration-cli-'+str(q['expected_source_records'])+'/restored-path-negative.json')))
        guard()
    require(_source_snapshot(A, q['actor_commit']) == before, 'acceptance_reader_bootstrap_actor_changed')
    receipt = dict(kind='timelearner_acceptance_archives_independent_restoration', schema_version=1,
        cases=cases, original_source_paths_required=False, new_Native_calls=0,
        historical_scripts_executed=False, whole_migration_attested=False, scientific_verdict=None)
    write('receipt.json', receipt)
    reference = store_data2(O/'receipt.json', D)
    write('terminal.json', dict(execution='completed', validity='complete_independent_archive_and_rebuilt_declared_CLI',
        receipt=reference, archives=len(q['catalogues']), source_records_verified=q['expected_source_records'], new_Native_calls=0,
        whole_migration_attested=False, scientific_verdict=None))
except BaseException as error:
    write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(), no_automatic_retry=True))
    raise
finally:
    if volume_lease:volume.release(volume_lease['token'], note='Independent acceptance archive restoration ended')
    if lease and (not (O/'process/contained/request.json').exists() or inspect(O/'process/contained')['all_processes_closed']):
        pool.release(lease['token'], note='Independent restored production CLI ended; no old script executed')
