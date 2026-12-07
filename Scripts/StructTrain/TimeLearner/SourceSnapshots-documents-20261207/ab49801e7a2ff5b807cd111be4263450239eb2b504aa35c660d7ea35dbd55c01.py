"""Independently restore a negative cold Train and audit its actual primary.

Only archive DATA and a derived control-Git receiver are read. Runtime binaries
are checked as retained bytes, never imported or executed. Original execution
and closure evidence is retained, not reattested on the reader's host. The
negative training outcome is preserved; successful reading grants no science
or training authority and never manufactures a pipeline run manifest.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import threading
import time
import traceback
import _thread

sys.dont_write_bytecode = True
GIB = 1024**3
BASE = '/media/user/Data/TimeLearnerRefactor'
ARCHIVE = '/media/user/Data/Nmsdk-StructTrainExpArchive'
FIELDS = {'kind','schema_version','job_id','worker_root','actor','actor_commit',
          'worker_sha256','output','source_catalog','expected','memory_bytes',
          'minimum_available_memory_bytes','minimum_free_bytes',
          'maximum_output_bytes','maximum_expanded_bytes','maximum_wall_seconds'}
EXPECTED = {'case_files','case_bytes','controls_commit','job_sha256',
            'execution_file_sha256','execution_semantic_sha256','package_file_sha256',
            'loaded_runtime_files','native_trials','logical_groups','frequency_hz',
            'branch','outcome','window_rejection'}


def require(condition, reason):
    if not condition: raise ValueError(reason)


def load(path): return json.loads(Path(path).read_bytes())


def write(path, value):
    with Path(path).open('x', encoding='utf8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def _hex(value, n):
    return type(value) is str and len(value) == n and all(c in '0123456789abcdef' for c in value)


def _absolute(value):
    return (type(value) is str and value.startswith('/') and
            str(PurePosixPath(value)) == value and '..' not in PurePosixPath(value).parts and
            '\\' not in value and '\0' not in value and value != '/')


def _relative(value):
    return (type(value) is str and value and str(PurePosixPath(value)) == value and
            not value.startswith('/') and '..' not in value.split('/') and
            '\\' not in value and ':' not in value and '\0' not in value and value != '.')


def _record(value):
    return (type(value) is dict and set(value) == {'path','size','sha256'} and
            _absolute(value['path']) and type(value['size']) is int and 0 < value['size'] <= GIB and
            _hex(value['sha256'],64))


def reject_overlap(source, target):
    a, b = PurePosixPath(source), PurePosixPath(target)
    require(a != b and not a.is_relative_to(b) and not b.is_relative_to(a),
            'cold_reader_source_target_overlap')


def validate_request(q):
    require(type(q) is dict and set(q) == FIELDS and
            q['kind'] == 'timelearner_linux_closed_cold_train_reader' and
            type(q['schema_version']) is int and q['schema_version'] == 1,
            'cold_reader_request_schema')
    require(type(q['job_id']) is str and 1 <= len(q['job_id']) <= 100 and
            all(c.isascii() and (c.isalnum() or c in '-_') for c in q['job_id']) and
            q['worker_root'] == BASE and _hex(q['actor_commit'],40) and _hex(q['worker_sha256'],64),
            'cold_reader_request_identity')
    require(_absolute(q['actor']) and PurePosixPath(q['actor']).is_relative_to(PurePosixPath(BASE)) and
            q['output'] == BASE+'/readbacks/'+q['job_id'] and _record(q['source_catalog']) and
            PurePosixPath(q['source_catalog']['path']).is_relative_to(PurePosixPath(ARCHIVE)/'experiments'),
            'cold_reader_owned_paths')
    for source in (ARCHIVE, q['actor'], BASE+'/requests/'+q['job_id']): reject_overlap(source,q['output'])
    e = q['expected']
    require(type(e) is dict and set(e) == EXPECTED and _hex(e['controls_commit'],40) and
            all(_hex(e[k],64) for k in ('job_sha256','execution_file_sha256',
                'execution_semantic_sha256','package_file_sha256')) and
            e['outcome'] == 'invalid_model' and type(e['branch']) is bool and
            type(e['frequency_hz']) is int and e['frequency_hz'] in (2000,20000) and
            e['window_rejection'] == 'candidate_window_outside_declared_envelope',
            'cold_reader_expected_negative_boundary')
    for key, maximum in [('case_files',2048),('case_bytes',GIB),('loaded_runtime_files',256),
                         ('native_trials',10000),('logical_groups',1000)]:
        require(type(e[key]) is int and 0 < e[key] <= maximum,'cold_reader_expected_count:'+key)
    for key in ('memory_bytes','minimum_available_memory_bytes','minimum_free_bytes',
                'maximum_output_bytes','maximum_expanded_bytes','maximum_wall_seconds'):
        require(type(q[key]) is int and q[key] > 0,'cold_reader_integer_budget:'+key)
    require(4*GIB <= q['memory_bytes'] <= 16*GIB and
            q['maximum_expanded_bytes'] >= e['case_bytes'] and
            q['maximum_expanded_bytes']+32*1024**2 <= q['maximum_output_bytes'] <= 4*GIB and
            q['minimum_free_bytes'] >= 16*GIB and q['maximum_wall_seconds'] <= 14400,
            'cold_reader_finite_resource_budget')
    return q


def validate_catalog(catalog, expected):
    require(type(catalog) is dict and catalog.get('kind') == 'timelearner_closed_negative_cold_Train_primary' and
            type(catalog.get('schema_version')) is int and catalog['schema_version'] == 1 and
            catalog['original_outcome'] == expected['outcome'] and catalog['completed_boundary'] is False and
            catalog['raw_native_trials'] == expected['native_trials'] and
            catalog['source_case_files'] == expected['case_files'] and
            catalog['original_controls_commit'] == expected['controls_commit'] and
            _absolute(catalog['source_case']) and _hex(catalog['source_runtime_fingerprint'],64) and
            catalog['all_native_processes_closed'] is True and
            catalog['all_original_case_names_and_bytes_retained'] is True and
            catalog['actual_loaded_runtime_files_retained'] is True and
            catalog['independent_restore_and_audit_complete'] is False and
            catalog['new_Train'] is False and catalog['new_Test'] is False and catalog['scientific_verdict'] is None,
            'cold_reader_actual_catalog_boundary')
    require(type(catalog['objects']) is dict and set(catalog['objects']) == {'bundle.json','primary.tar.xz'} and
            type(catalog['members']) is int and 0 < catalog['members'] <= 10000 and
            type(catalog['expanded_bytes']) is int and 0 < catalog['expanded_bytes'] <= 2*GIB and
            type(catalog['archive_bytes']) is int and 0 < catalog['archive_bytes'] <= GIB,
            'cold_reader_catalog_objects')
    return catalog


def verify_case_inventory(restored, inventory, expected, *, file_record):
    require(type(inventory) is dict and len(inventory) == expected['case_files'],
            'cold_reader_case_inventory_count')
    total = 0; case = Path(restored)/'case'; actual = set()
    for path in case.rglob('*'):
        require(not path.is_symlink() and (path.is_file() or path.is_dir()),'cold_reader_case_alias')
        if path.is_file(): actual.add(path.relative_to(case).as_posix())
    require(actual == set(inventory),'cold_reader_case_file_closure')
    for name,row in inventory.items():
        require(_relative(name) and type(row) is dict and set(row) == {'bytes','sha256'} and
                type(row['bytes']) is int and 0 <= row['bytes'] <= GIB and _hex(row['sha256'],64),
                'cold_reader_case_inventory_record')
        record = file_record(case/name)
        require((record['size'],record['sha256']) == (row['bytes'],row['sha256']),
                'cold_reader_case_bytes_changed')
        total += row['bytes']
    require(total == expected['case_bytes'],'cold_reader_case_inventory_bytes')
    return dict(files=len(inventory),bytes=total)


def verify_runtime_mapping(restored, runtime, loaded, retained, expected, *, file_record):
    """Resolve original absolute-path records exclusively through archived bytes."""
    require(type(loaded) is list and len(loaded) == expected['loaded_runtime_files'] and
            len({r['path'] for r in loaded}) == len(loaded) and type(retained) is dict,
            'cold_reader_loaded_inventory_count_or_duplicates')
    wanted = {}
    for role, rows in [('actual-loaded',loaded),('app-ini',[runtime['app_ini']]),('compiler',[runtime['compiler']])]:
        for index,row in enumerate(rows):
            original = {k:row[k] for k in ('path','size','sha256')}
            require(_record(original),'cold_reader_original_runtime_record')
            name = 'runtime/'+role+'/'+str(index).zfill(3)+'-'+PurePosixPath(row['path']).name
            wanted[name] = original
    require(retained == wanted,'cold_reader_runtime_mapping_changed')
    for name,row in retained.items():
        record = file_record(Path(restored)/name)
        require((record['size'],record['sha256']) == (row['size'],row['sha256']),
                'cold_reader_retained_runtime_bytes_changed')
    require(len(list((Path(restored)/'runtime').rglob('*'))) >= len(wanted), 'cold_reader_runtime_missing')
    actual_names = {p.relative_to(restored).as_posix() for p in (Path(restored)/'runtime').rglob('*') if p.is_file()}
    require(actual_names == set(wanted),'cold_reader_runtime_file_closure')
    observed = {(r['size'],r['sha256']) for r in loaded}
    for row in [runtime['executable'],*runtime['resolved_libraries']]:
        require((row['size'],row['sha256']) in observed,'cold_reader_runtime_reference_not_retained')
    return dict(actual_loaded_files=len(loaded),retained_files=len(wanted),
                original_names_and_loaded_byte_mappings_verified=True,
                original_loader_capture_reattested=False,runtime_executed=False)


def verify_negative_boundary(expected, execution, package, audit):
    require(execution['kind'] == 'timelearner_native_training_execution' and execution['schema_version'] == 6 and
            execution['execution'] == 'completed' and execution['completed_boundary'] is False and
            execution['training_outcome'] == package['training_outcome'] == audit['training_outcome'] == expected['outcome'] and
            package['kind'] == 'timelearner_stopped_state' and package['state_kind'] == 'diagnostic' and
            package['certificate'] is None and audit['completed_boundary'] is False and
            execution['native_execution_counts']['native_trials'] == expected['native_trials'] and
            execution['model_revision'] == package['model_revision'] == audit['training_audit']['model_revision'],
            'cold_reader_negative_boundary_reclassified')
    history = package['historical_state']; archive = history['measurement_archive']; rows = archive['records']
    require(len(rows) == expected['logical_groups'] and
            sum(len(r['raw_trials']) for r in rows) == expected['native_trials'] and
            all(r['purpose'] == 'reference' for r in rows) and
            audit['training_audit']['source_audit']['logical_groups'] == expected['logical_groups'] and
            audit['training_audit']['source_audit']['native_probes'] == expected['native_trials'],
            'cold_reader_full_reference_accounting_changed')
    return dict(outcome=package['training_outcome'],reason=package['reason'],completed_boundary=False,
                model_revision=package['model_revision'],logical_groups=len(rows),native_trials=expected['native_trials'],
                scientific_authority=False,training_certificate_verified=False)


def verify_control_git(restored, output, expected_commit):
    """Fetch only a retained bundle into a new derived receiver, never an SDK."""
    packet = Path(restored)/'original-control-Git/original-controls.bundle'
    target = Path(output)/'original-controls-Git-proof'; target.mkdir(exist_ok=False)
    def git(*args):
        process = subprocess.run(['git','-C',str(target),'-c','gc.auto=0','-c','maintenance.auto=false',*args],
            capture_output=True,timeout=120,env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0'))
        require(process.returncode == 0,'cold_reader_original_control_Git_failed:'+process.stderr.decode(errors='replace')[-800:])
        return process.stdout
    git('init','--quiet'); git('bundle','verify',str(packet))
    heads = git('bundle','list-heads',str(packet)).decode().splitlines()
    require(expected_commit in {line.split()[0] for line in heads},'cold_reader_original_control_commit_missing')
    git('fetch','--no-recurse-submodules',str(packet),expected_commit)
    tracked = set(); controls = Path(restored)/'original-controls'
    for entry in git('ls-tree','-r','-z',expected_commit).split(b'\0'):
        if not entry: continue
        meta,name = entry.split(b'\t',1); mode,kind,oid = meta.decode().split(); name = name.decode()
        require(kind == 'blob' and mode in ('100644','100755') and _relative(name),'cold_reader_control_Git_entry')
        path = controls/name
        require(path.is_file() and not path.is_symlink() and path.read_bytes() == git('cat-file','blob',oid),
                'cold_reader_original_control_tracked_bytes_changed')
        tracked.add(name)
    require(bool(tracked),'cold_reader_empty_original_control_Git')
    archived = {p.relative_to(controls).as_posix() for p in controls.rglob('*') if p.is_file()}
    return dict(commit=expected_commit,tracked_files=len(tracked),all_tracked_bytes_matched=True,
                additional_archived_files_without_Git_claim=sorted(archived-tracked),original_refs_changed=False)


def run(controls):
    controls = Path(controls).resolve(strict=True); q = validate_request(load(controls/'request.json'))
    base,actor,out = Path(q['worker_root']),Path(q['actor']),Path(q['output'])
    require(sys.platform == 'linux' and controls == base/'requests'/q['job_id'] and
            base.resolve(strict=True) == base and not out.exists(),'cold_reader_actual_owned_paths')
    for path in (controls,actor,base,out.parent):
        require(path.resolve(strict=True) == path and not any(p.is_symlink() for p in (path,*path.parents)),
                'cold_reader_input_alias')
    sys.path.insert(0,str(actor)); os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT'] = ARCHIVE
    from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.external_archive import _root,resolve
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,_artifact_records
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.candidate_window_contract import calculate_window
    from Scripts.StructTrain.TimeLearner.candidate_window_binding_evidence import reference_seed
    require(file_record(Path(__file__))['sha256'] == q['worker_sha256'],'cold_reader_worker_changed')
    archive_root = _root(ARCHIVE); catalog_path = Path(q['source_catalog']['path'])
    require(file_record(catalog_path) == q['source_catalog'],'cold_reader_source_catalog_changed')
    source = validate_catalog(load(catalog_path),q['expected']); reject_overlap(source['source_case'],str(out))
    require(source['expanded_bytes'] <= q['maximum_expanded_bytes'],'cold_reader_expansion_budget')
    before = _source_snapshot(actor,q['actor_commit']); out.mkdir()
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    pool = Reservations.open_existing(base/'resource-reservations.sqlite3')
    io = Reservations.open_existing(base/'report-reservations.sqlite3')
    lease = thread = None; done = threading.Event(); errors = []; begun = time.monotonic()
    def guard():
        state = pool.inspect()
        require(not errors and not(out/'cancel.request').exists(),'cold_reader_cancel_or_monitor_failed')
        require(state['available']['memory_bytes'] >= q['memory_bytes'] and
                state['available']['disk_bytes'] >= q['maximum_output_bytes'],'cold_reader_pool_capacity')
        available = int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
        require(available >= q['minimum_available_memory_bytes'] and shutil.disk_usage(base).free >= q['minimum_free_bytes'] and
                _allocated_output_bytes(out) <= q['maximum_output_bytes'] and
                time.monotonic()-begun < q['maximum_wall_seconds'],'cold_reader_resource_guard')
    try:
        write(out/'source-before.json',before); guard()
        require(shutil.disk_usage(base).free >= q['minimum_free_bytes']+q['maximum_output_bytes'],
                'cold_reader_disk_admission')
        lease = io.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in
            [(actor,'read'),(controls,'read'),(archive_root,'read'),(out,'write'),(base/'bounded-primary-io','write')]],ttl_seconds=600)
        write(out/'reservation.json',lease)
        def watch():
            while not done.wait(10):
                try: guard(); io.heartbeat(lease['token'],ttl_seconds=600)
                except BaseException as error: errors.append(str(error)); _thread.interrupt_main(); return
        thread = threading.Thread(target=watch,daemon=True); thread.start()
        packed = out/'packed'; packed.mkdir()
        shutil.copyfile(resolve(source['objects']['bundle.json'],archive_root),packed/'bundle.json')
        require(file_record(packed/'bundle.json')['sha256'] == source['objects']['bundle.json']['sha256'],
                'cold_reader_staged_bundle_changed')
        write(packed/'primary.tar.xz.archive.json',source['objects']['primary.tar.xz'])
        bundle = load(packed/'bundle.json')
        require(bundle['kind'] == 'compact_native_primary' and bundle['schema_version'] == 2 and
                len(bundle['members']) == source['members'] and bundle['expanded_bytes'] == source['expanded_bytes'] and
                bundle['archive_bytes'] == source['archive_bytes'] == source['objects']['primary.tar.xz']['bytes'] and
                bundle['archive_sha256'] == source['objects']['primary.tar.xz']['sha256'],'cold_reader_bundle_catalog_changed')
        restored = out/'restored'; reject_overlap(str(archive_root),str(restored))
        restoration = restore_native_bundle(packed/'bundle.json',restored,compatibility=RETAIN_ALIASES)
        write(out/'restoration.json',restoration)
        def full_inventory():
            actual = set()
            for path in restored.rglob('*'):
                mode = path.lstat().st_mode
                require(stat.S_ISDIR(mode) or stat.S_ISREG(mode),'cold_reader_restored_special_file')
                if stat.S_ISREG(mode):
                    name = path.relative_to(restored).as_posix(); require(name in bundle['members'],'cold_reader_restored_extra_file')
                    record = file_record(path); member = bundle['members'][name]
                    require((record['size'],record['sha256']) == (member['bytes'],member['sha256']),
                            'cold_reader_restored_member_changed'); actual.add(name)
            require(actual == set(bundle['members']),'cold_reader_restored_member_missing')
        full_inventory()
        inventory = load(restored/'collector-proof/source-case-inventory-before.json')
        case = verify_case_inventory(restored,inventory,q['expected'],file_record=file_record)
        collector = load(restored/'collector-control/request.json')
        require(collector['kind'] == source['kind'] and collector['original_controls_commit'] == source['original_controls_commit'] and
                collector['expected_case_files'] == case['files'] and collector['expected_case_bytes'] == case['bytes'] and
                collector['producer_root'] == source['producer_root'] and collector['source_case'] == source['source_case'] and
                file_record(restored/'collector-control/worker.py')['sha256'] == collector['worker_sha256'],
                'cold_reader_original_collector_binding_changed')
        git_proof = verify_control_git(restored,out,q['expected']['controls_commit'])
        write(out/'original-control-Git-proof.json',git_proof)
        original = load(restored/'original-controls/request.json'); name = PurePosixPath(source['source_case']).name
        rows = [r for r in original['cases'] if r['name'] == name]
        require(len(rows) == 1 and _relative(rows[0]['job_file']),'cold_reader_original_case_declaration')
        job = load(restored/'case/job.json')
        require(job == load(restored/'original-controls'/rows[0]['job_file']) and
                job['sha256'] == rows[0]['job_sha256'] == q['expected']['job_sha256'],
                'cold_reader_original_Train_job_changed')
        runtime = load(restored/'case/process/runtime.json')
        require(runtime == load(restored/'case/process/contained/runtime.json') and
                runtime['source_closure'] == source['source_closure'] and
                runtime_content_identity(runtime) == runtime['runtime_identity'] and
                digest_json(runtime['runtime_identity']) == runtime['runtime_fingerprint'] == source['source_runtime_fingerprint'],
                'cold_reader_retained_runtime_identity_changed')
        runtime_proof = verify_runtime_mapping(restored,runtime,load(restored/'case/process/loaded-files.json'),
            load(restored/'collector-proof/retained-runtime.json'),q['expected'],file_record=file_record)
        write(out/'retained-runtime-proof.json',runtime_proof)
        closure = load(restored/'collector-proof/native-closure-before.json')
        binding = load(restored/'case/process/contained/owned-unit.json')
        process = load(restored/'case/process/result.json')
        original_request = load(restored/'case/process/request.json')
        contained_request = load(restored/'case/process/contained/request.json')
        whole_closure = load(restored/'case/process/whole-group-closure.json')
        arguments = ['--app-ini',runtime['app_ini']['path'],'--timelearner-train',
            source['source_case']+'/job.json','--timelearner-output',source['source_case']+'/native']
        require(binding['sha256'] == digest_json({k:v for k,v in binding.items() if k != 'sha256'}) and
                contained_request['sha256'] == digest_json({k:v for k,v in contained_request.items() if k != 'sha256'}) and
                binding['request_sha256'] == contained_request['sha256'] and binding['unit'] == contained_request['unit'] and
                contained_request['runtime_fingerprint'] == runtime['runtime_fingerprint'] and
                contained_request['executable'] == runtime['executable']['path'] and
                original_request['arguments'] == arguments and original_request['cooperative_capture'] is True and
                contained_request['arguments'] == arguments+['--timelearner-capture-directory',source['source_case']+'/process'],
                'cold_reader_retained_native_request_changed')
        require(closure['all_processes_closed'] is True and closure['binding'] == collector['closed_binding'] == binding and
                whole_closure['binding'] == binding and whole_closure['all_processes_closed'] is True and
                process['execution'] == 'completed' and process['all_processes_closed'] is True and
                process['runtime_provenance'] == 'loaded_files_captured' and
                process['runtime_fingerprint'] == runtime['runtime_fingerprint'], 'cold_reader_original_execution_receipts_changed')
        native = restored/'case/native'; execution = load(native/'execution.json')
        expected = q['expected']
        require(file_record(native/'execution.json')['sha256'] == expected['execution_file_sha256'] and
                execution['sha256'] == collector['execution_semantic_sha256'] == expected['execution_semantic_sha256'] and
                execution['package_path'] == 'train_stopped_state.json' and
                file_record(native/'train_stopped_state.json')['sha256'] == collector['package_file_sha256'] == expected['package_file_sha256'],
                'cold_reader_original_package_or_execution_changed')
        require(job['configuration']['model']['frequency_hz'] == expected['frequency_hz'] and
                job['configuration']['model']['branch'] is expected['branch'],'cold_reader_actual_clock_or_topology_changed')
        metadata_names = collector['immutable_metadata']
        require(type(metadata_names) is list and len(metadata_names) == len(set(metadata_names)) and
                all(_relative(n) and '/' not in n for n in metadata_names) and
                {p.name for p in (restored/'original-case-metadata').iterdir() if p.is_file()} == set(metadata_names),
                'cold_reader_original_metadata_closure_changed')
        case_closed = load(restored/'original-case-metadata'/(name+'-closed.json'))
        require(case_closed['case'] == name and case_closed['native_execution'] == execution and
                case_closed['actual_Train_initial_graph_verified'] is True and
                case_closed['runtime_provenance'] == 'loaded_files_captured' and
                case_closed['validity'] == 'pending_full_primary_audit', 'cold_reader_original_closed_case_binding_changed')
        guard(); audit = audit_execution('train',native,job)
        write(out/'production-training-audit.json',audit)
        package = load(native/'train_stopped_state.json')
        outcome = verify_negative_boundary(expected,execution,package,audit)
        summary = load(native/'train_stopped_summary.json'); history = summary.get('historical_summary',summary)
        require(history['applied_edits'] == 0 and history['model_epoch'] == 0,'cold_reader_unexpected_search_or_edits')
        historical = package['historical_state']; archive = historical['measurement_archive']
        policy = job['configuration']['composite_measurement']['candidate_window_policy']; diagnostics = []
        for group in archive['records']:
            require(group['measurement'] is not None,'cold_reader_reference_measurement_missing')
            seed = reference_seed(group,archive['source_binding'],historical['protocol'])
            require(seed['initial_parameters'] == history['actual_parameters'],'cold_reader_window_seed_changed')
            candidate = dict(grid=seed['grid'],declared_maximum_samples=job['configuration']['maximum_samples'],
                parameters=history['actual_parameters'],capacitance=seed['initial_capacitance'])
            try: calculate_window(policy,seed,candidate)
            except ValueError as error: rejection = str(error)
            else: rejection = None
            require(rejection == expected['window_rejection'],'cold_reader_expected_window_defect_not_reproduced')
            diagnostics.append(dict(input_index=group['logical_request']['input_index'],rejection=rejection,
                actual_peak=group['measurement']['actual_peak'],diagnostic_only=True,native_seed_replay_attested=False))
        require(len(diagnostics) == expected['logical_groups'] and
                len({r['input_index'] for r in diagnostics}) == len(diagnostics),'cold_reader_reference_group_inventory')
        write(out/'window-defect-diagnostics.json',diagnostics)
        _artifact_records(native,execution); full_inventory(); guard()
        require(file_record(catalog_path) == q['source_catalog'] and _source_snapshot(actor,q['actor_commit']) == before,
                'cold_reader_source_changed')
        report = dict(kind='timelearner_closed_cold_Train_independent_reader',schema_version=1,
            source_catalog=q['source_catalog'],objects=source['objects'],restoration=restoration,
            archive_members_verified=len(bundle['members']),case_inventory=case,original_controls=git_proof,
            retained_runtime=runtime_proof,training_outcome=outcome['outcome'],training_boundary=outcome,window_diagnostics=diagnostics,
            full_production_primary_audit_complete=True,original_outcome_unchanged=True,
            collector_control_commit_declared=source['collector_control_commit'],collector_control_Git_independently_verified=False,
            source_native_execution_reattested=False,source_native_ownership_reattested=False,
            native_execution_verified=False,live_authority_restored=False,scientific_authority=False,
            training_certificate_verified=False,pipeline_run_manifest_created=False,new_Train=False,new_Test=False,scientific_verdict=None)
        write(out/'report.json',report); write(out/'source-after.json',before)
        write(out/'terminal.json',dict(execution='completed',validity='all_archived_bytes_and_negative_training_primary_verified',
            report=file_record(out/'report.json'),restored=str(restored),original_outcome=outcome['outcome'],
            completed_training=False,scientific_authority=False,new_Train=False,new_Test=False,scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json',dict(reason=str(error),traceback=traceback.format_exc(),monitor_errors=errors,
            new_Train=False,new_Test=False,scientific_authority=False)); raise
    finally:
        done.set()
        if thread is not None: thread.join(15)
        if lease is not None: io.release(lease['token'],note='Independent archive reader and monitor closed; no model process was launched')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--controls',type=Path,required=True)
    run(parser.parse_args().controls)
