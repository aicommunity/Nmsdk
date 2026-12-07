from pathlib import Path
import os, sys, json, subprocess, shutil, hashlib, traceback
sys.dont_write_bytecode = True
C = Path(__file__).resolve().parent
q = json.loads((C/'request.json').read_bytes())
B, A, H = map(Path, (q['base'], q['actor'], q['home_output']))
O = B/'readbacks'/q['job_id']
assert not O.exists() and not H.exists()
O.mkdir(); H.mkdir(parents=True)
log = (O/'worker.log').open('x', encoding='utf8', buffering=1)
sys.stdout = sys.stderr = log
sys.path.insert(0, str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store_data2, resolve
from Scripts.StructTrain.TimeLearner.contained_process import inspect
pool = disk = data = lease = dl = vl = None

def require(value, reason):
    if not value:
        raise ValueError(reason)

def write(name, value):
    return write_json_record(O/name, value, output_root=O)

try:
    require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'], 'H1_Linux_archive_worker_changed')
    native = Path(q['native_output'])
    require(inspect(native/'gate/process/contained')['all_processes_closed'], 'H1_Linux_native_still_live')
    terminal = json.loads(Path(q['native_terminal']).read_bytes())
    require(terminal['execution'] == 'completed' and terminal['validity'] == 'valid' and
            terminal['native_tests'] == 12 and terminal['reader'] ==
            dict(testsRun=4, errors=0, failures=0, skipped=0), 'H1_Linux_acceptance_not_passed')
    require(shutil.disk_usage(H).free >= 33*1024**3, 'H1_Linux_archive_home_admission')
    require(shutil.disk_usage(B).free >= 8*1024**3+4*1024**2, 'H1_Linux_archive_data_admission')
    before = _source_snapshot(A, q['actor_commit'])
    sources = [Path(p) for p in q['source_trees'].values()]
    write('owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
                             boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))
    pool = Reservations.open_existing(B/'resource-reservations.sqlite3')
    disk = Reservations.open_existing(B/'resource-reservations-cadence-os.sqlite3')
    data = Reservations.open_existing(B/'Data2-gallery-volume-20261201.sqlite3')
    reads = sources+[Path(p).parent for p in q['single_files'].values()]
    lease = pool.reserve(q['job_id'], coalesce_resource_requests([dict(path=str(p), access=a) for p, a in
        [(A, 'read'), (C, 'read'), (O, 'write')]+[(p, 'read') for p in reads]]), ttl_seconds=1800,
        demands=dict(slots=1, memory_bytes=2*1024**3, disk_bytes=4*1024**2))
    dl = disk.reserve(q['job_id'], [dict(path=str(H), access='write')], ttl_seconds=1800,
                      demands=dict(disk_bytes=1024**3))
    D = Path(q['data_root'])
    vl = data.reserve(q['job_id'], [dict(path=str(D/'archive'), access='write')], ttl_seconds=1800,
                      demands=dict(disk_bytes=256*1024**2))
    write('reservations.json', dict(main=lease, home=dl, shared=vl))
    files, original, aliases, heads = {}, {}, {}, {}

    def add(name, path):
        require(path.is_file() and not path.is_symlink() and name not in files,
                'H1_Linux_archive_invalid_source:'+str(path))
        files[name] = path
        original[str(path)] = file_record(path)

    for label, root in q['source_trees'].items():
        root = Path(root)
        require(root.is_dir(), 'H1_Linux_archive_missing_tree:'+label)
        for folder, children, names in os.walk(root, followlinks=False):
            children[:] = [n for n in children if n != '.git']
            require(not any((Path(folder)/n).is_symlink() for n in children), 'H1_Linux_archive_directory_alias')
            for name in names:
                if name == '.git':
                    continue
                p = Path(folder)/name
                key = label+'/'+p.relative_to(root).as_posix()
                if p.is_symlink():
                    require(q['permitted_symlinks'].get(str(p)) == os.readlink(p), 'H1_Linux_unexpected_file_alias')
                    target = p.resolve(strict=True)
                    require(target.is_relative_to(root) and target.is_file() and not target.is_symlink(),
                            'H1_Linux_alias_target_outside_source')
                    aliases[key] = dict(source=str(p), original_link=os.readlink(p), target=file_record(target),
                                        policy='Target bytes retained under original regular name; source symlink metadata retained here')
                else:
                    add(key, p)
    require(len(aliases) == len(q['permitted_symlinks']), 'H1_Linux_alias_inventory_changed')
    for label, path in q['single_files'].items():
        add(label, Path(path))
    for label, root in q['control_trees'].items():
        heads[label] = subprocess.check_output(['git', '-C', root, 'rev-parse', 'HEAD'], text=True).strip()
        path = H/(label+'.bundle')
        subprocess.run(['git', '-C', root, 'bundle', 'create', str(path), 'HEAD'], check=True,
                       capture_output=True, timeout=60)
        add('control-git/'+path.name, path)
    write_json_record(H/'alias-metadata.json', aliases, output_root=H)
    add('archive-adapter/alias-metadata.json', H/'alias-metadata.json')
    require(sum(v['size'] for v in original.values()) <= 512*1024**2, 'H1_Linux_archive_input_bound')
    bundle = create_native_bundle(files, H/'primary', dictionary_bytes=8*1024**2, deduplicate_content=True)
    require(all(file_record(Path(p)) == r for p, r in original.items()), 'H1_Linux_archive_source_changed')
    require(all(os.readlink(Path(r['source'])) == r['original_link'] for r in aliases.values()),
            'H1_Linux_archive_alias_changed')
    objects = {name:store_data2(H/'primary'/name, D) for name in ('bundle.json', 'primary.tar.xz')}
    for reference in objects.values():
        resolve(reference, data_root=D)
    catalogue = dict(kind='timelearner_bounded_H1_Linux_native12_reader4_primary', schema_version=1,
        objects=objects, members=len(bundle['members']), expanded_bytes=bundle['expanded_bytes'],
        control_git=heads, source_commit=q['actor_commit'], native_tests=12, actual_corpus_reader_tests=4,
        source_symlink_metadata=aliases, source_trees=q['source_trees'],
        runtime_binary_bytes_included=False, runtime_hashes_and_loaded_maps_included=True,
        scientific_Train_added=False, scientific_verdict=None)
    write('catalogue.json', catalogue)
    reference = store_data2(O/'catalogue.json', D)
    destination = D/'archive/experiments/2026-12-03/M40-H1-native12-reader4-primary-20261203.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('xb') as f:
        f.write((O/'catalogue.json').read_bytes())
    require(file_record(destination)['sha256'] == reference['sha256'], 'H1_Linux_named_catalogue_changed')
    require(_source_snapshot(A, q['actor_commit']) == before, 'H1_Linux_archive_actor_changed')
    write('terminal.json', dict(execution='completed', validity='valid', catalogue=reference, objects=objects,
        members=len(bundle['members']), expanded_bytes=bundle['expanded_bytes'],
        compressed_bytes=(H/'primary/primary.tar.xz').stat().st_size, symlink_metadata_retained=len(aliases),
        new_Native_calls=0, source_files_deleted=False, scientific_verdict=None))
except BaseException as error:
    write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(), no_automatic_Native_retry=True,
                              new_Native_calls=0, source_files_deleted=False))
    raise
finally:
    if vl is not None:
        data.release(vl['token'], note='H1 Linux acceptance archive publication ended')
    if dl is not None:
        disk.release(dl['token'], note='H1 Linux acceptance archive output ended')
    if lease is not None:
        pool.release(lease['token'], note='H1 Linux acceptance archive ended; no scientific Train added')
