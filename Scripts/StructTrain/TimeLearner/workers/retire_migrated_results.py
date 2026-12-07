"""Storage-only worker; its launcher supplies Main admission and source bindings.

Run with a JSON specification path. The specification names an immutable actor,
archive, catalogue, exact allowed/protected roots and a preflight tracked-file list.
It does not run models, change Git worktrees or recursively remove directories.
"""
from pathlib import Path
import json
import os
import shutil
import sys
import threading
import traceback


def main(spec):
    actor = Path(spec['actor'])
    output = Path(spec['output'])
    archive = Path(spec['archive'])
    sys.path.insert(0, str(actor))
    from Scripts.StructTrain.TimeLearner import external_archive as ar
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.migrated_source_retirement import retire_members

    stop = threading.Event()
    lease = None
    registry = None
    heartbeat = None
    volume_leases = []
    allowed = [Path(p) for p in spec['allowed_roots']]
    protected = [Path(p) for p in spec['protected_roots']]
    tracked = {os.path.normcase(os.path.abspath(p)) for p in
               json.loads((output / 'tracked-files.json').read_bytes())}
    preserved = frozenset(spec['preserved_sources'])
    try:
        if os.name != 'nt':
            from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
            registry = Reservations.open_existing(Path(spec['base']) / 'resource-reservations.sqlite3')
            resources = [dict(path=str(p), access='write' if p.stat().st_dev == registry.disk_device
                              else 'read') for p in allowed]
            resources += [dict(path=str(output), access='write'),
                          dict(path=str(archive), access='read'), dict(path=str(actor), access='read')]
            lease = registry.reserve(spec['job'], resources, ttl_seconds=1200,
                                     demands=dict(slots=1, memory_bytes=spec.get('memory_bytes', 2 * 1024**3),
                                                  disk_bytes=1024**3))
            volumes = {}
            for p in allowed:
                if p.stat().st_dev != registry.disk_device:
                    volumes.setdefault(p.stat().st_dev, []).append(p)
            for device, paths in volumes.items():
                volume_root = Path(os.path.commonpath(paths))
                volume = Reservations(output / ('volume-' + str(device) + '.sqlite3'),
                                      capacity=dict(disk_bytes=8 * 1024**2), disk_root=volume_root)
                held = volume.reserve(spec['job'] + '-volume-' + str(device),
                                      [dict(path=str(p), access='write') for p in paths],
                                      ttl_seconds=1200, demands=dict(disk_bytes=1024**2))
                volume_leases.append((volume, held))
            def beat():
                while not stop.wait(10):
                    registry.heartbeat(lease['token'], ttl_seconds=1200)
                    for volume, held in volume_leases:
                        volume.heartbeat(held['token'], ttl_seconds=1200)
            heartbeat = threading.Thread(target=beat, daemon=True)
            heartbeat.start()

        # A SHA-verified primary package is mandatory even if its metadata is valid.
        verified = set()
        total = dict(cases=0, deleted_files=0, deleted_bytes=0, missing=0, retained={})
        catalogue = json.loads(Path(spec['catalogue']).read_bytes())
        (output / 'cases').mkdir(exist_ok=False)
        for i, case in enumerate(catalogue['cases']):
            receipt = output / 'cases' / ('case-' + str(i) + '.json')
            if receipt.exists():
                raise RuntimeError('fresh output required; inspect previous journal before retry')
            for ref in case['package_files'].values():
                if ref['sha256'] not in verified:
                    ar.resolve(ref, archive)
                    verified.add(ref['sha256'])
            index = json.loads(ar.resolve(case['package_files']['bundle/bundle.json'], archive).read_bytes())
            free = shutil.disk_usage(Path(spec['base'])).free
            if free < spec['disk_floor_bytes']:
                raise RuntimeError('source disk free-space floor reached')
            roots = case['original_source_roots']
            members = index['members']
            links = case.get('filesystem_links', {})
            if 'original-paths.json' in case['package_files']:
                mapping = json.loads(ar.resolve(case['package_files']['original-paths.json'], archive).read_bytes())
                roots, members, links = {}, {}, {}
                for j, (name, selected) in enumerate(mapping['selected'].items()):
                    # Checkpointed SQLite copies are historical snapshots, not the live DB.
                    if selected.get('representation') == 'metadata_only':
                        continue
                    p = Path(selected['original'])
                    if p.suffix.lower() in ('.sqlite3', '.sqlite', '.db') or p.name.endswith(('-wal', '-shm')):
                        continue
                    label = 'selected-' + str(j)
                    roots[label] = str(p.parent)
                    member = label + '/' + p.name
                    members[member] = index['members'][name]
                    if selected.get('original_link_target') is not None:
                        links[member] = dict(target=selected['original_link_target'])
            norm = lambda p: os.path.normcase(os.path.abspath(p)).removeprefix('\\\\?\\')
            result = retire_members(
                roots=roots, members=members, allowed_roots=allowed,
                protected_roots=protected, preserved_sources=preserved,
                external_source_exemptions=frozenset(spec.get('external_source_exemptions', [])),
                filesystem_links=links,
                clear_readonly=spec.get('clear_readonly', False),
                is_tracked=lambda p: norm(p) in tracked,
                keep=lambda p: any(s.lower().startswith('axone') or 'nmsdk-axone' in s.lower()
                                   for s in p.parts),
                journal=output / 'journals' / ('case-' + str(i) + '.jsonl'))
            result.update(case=case['case'], original_source_roots=roots,
                          package_files=case['package_files'])
            write_json_record(receipt, result, output_root=output)
            total['cases'] += 1
            for key in ('deleted_files', 'deleted_bytes', 'missing'):
                total[key] += result[key]
            for key, n in result['retained'].items():
                total['retained'][key] = total['retained'].get(key, 0) + n
            if (i + 1) % 25 == 0:
                print(json.dumps(dict(host=spec['host'], **total)), flush=True)
        total.update(kind='TimeLearner_migrated_source_retirement', schema_version=1,
                     host=spec['host'], catalogue=spec['catalogue'],
                     unique_verified_package_objects=len(verified),
                     source_history_commit=spec['source_history_commit'],
                     free_bytes_after=shutil.disk_usage(Path(spec['base'])).free,
                     recursive_delete_used=False, native_experiments_run=False)
        write_json_record(output / 'result.json', total, output_root=output)
        print(json.dumps(total), flush=True)
    except BaseException as exc:
        write_json_record(output / 'failure.json',
                          dict(error=repr(exc), traceback=traceback.format_exc(),
                               partial_deletions_must_be_read_from_journals=True), output_root=output)
        raise
    finally:
        stop.set()
        if heartbeat:
            heartbeat.join(15)
        if lease:
            for volume, held in reversed(volume_leases):
                volume.release(held['token'], note='Verified external-volume source retirement closed')
            registry.release(lease['token'], note='Verified source retirement worker closed')


if __name__ == '__main__':
    main(json.loads(Path(sys.argv[1]).read_bytes()))
