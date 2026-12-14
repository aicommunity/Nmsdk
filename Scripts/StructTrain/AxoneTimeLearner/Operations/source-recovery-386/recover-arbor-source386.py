"""Fill missing Git object metadata and verify exact frozen source archives.

No checkout/reset/config changes, compiler, EXE, model, Train or Native. Git
objects are additive; original380 outputs/controllers/SDK files stay immutable.
Only declared trees/attributes/scoped source objects are transported, not an
unscoped scientific blob history. Execute on .15 in its own bounded worker.
"""
import hashlib
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tarfile
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'arbor-source386-recovery-source-01'
OWNER = C/'arbor-source386-recovery-owner-01'
OUT = D/'Reviews/arbor-source386-recovery-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
                  PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import files, git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory

ROLES = {
    'root': ('', '9475c9f5406d809cd0c29889cdd97baacafb2674', ['Tests/Integration'], 219),
    'pulse': ('Libraries/Nmsdk-PulseLib', '7e24d4f51883000d89be211dd0a5af9cdea19ef5',
              ['Core/TimeLearner/AxoneArborThresholdCalibration.cpp',
               'Core/TimeLearner/AxoneArborThresholdCalibration.h'], 2),
    'bin': ('Bin', '27ff560bdefb4a0a8a59b607efb66f64ffefc3c3',
            ['Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/receiver-activity-controls-v1'], 4)
}


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def basename(value):
    assert type(value) is str and re.fullmatch(r'[a-z0-9][a-z0-9.-]*', value)
    return value


def validate_asset(ref, maximum):
    path = OWN/basename(ref['file'])
    assert 0 < ref['bytes'] <= maximum
    assert record(path) == {key: ref[key] for key in ('bytes', 'sha256')}
    return path


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']
        assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']),
                                   'index-pack', '--stdin'], stdin=stream,
                                  capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    assert Path(__file__).read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        path = OWN/row['name']
        assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show',
        own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_scoped_git_metadata_recovery_protocol' and policy['schema_version'] == 1
    assert policy['metadata_only'] is True
    assert all(policy[key] is False for key in ('compiler_execution_allowed', 'models_allowed', 'native_execution_allowed'))
    assert policy['worker_limits'] == dict(memory_bytes=512*1024**2, maximum_processes=16, maximum_wall_seconds=1800)
    assert policy['minimum_available_physical_bytes'] == 2*1024**3 and policy['source_files_to_verify'] == 225
    manifest = read(OWN/'recovery-manifest.json')
    assert manifest['kind'] == 'axone_scoped_git_metadata_object_recovery' and manifest['schema_version'] == 1
    assert manifest['pack_uses_recursive_history'] is False and manifest['unscoped_scientific_blob_payload'] is False
    assert manifest['server_imported'] is False  # Immutable preparation status.
    assert manifest['roles'] == policy['roles']
    assert manifest['known_missing_tree'] == policy['missing_tree'] == 'cad850fc372b2d553a80266ad2f26008f21bf8f7'
    assert {row['role'] for row in manifest['roles']} == set(ROLES) and len(manifest['roles']) == 3
    return own, manifest


def object_types(repository, oids):
    done = subprocess.run([str(GIT), '-C', str(repository), '--work-tree='+str(repository),
                           'cat-file', '--batch-check=%(objectname) %(objecttype)'],
                          input=('\n'.join(oids)+'\n').encode('ascii'), capture_output=True, creationflags=0x08000000)
    assert done.returncode == 0 and len(done.stdout) <= 4*1024**2, done.stderr.decode(errors='replace')
    rows = done.stdout.decode('ascii').splitlines()
    assert len(rows) == len(oids)
    result = {}
    for expected, line in zip(oids, rows):
        parts = line.split()
        assert len(parts) == 2 and parts[0] == expected and parts[1] in ('tree', 'blob', 'commit', 'missing')
        result[expected] = parts[1]
    return result


def cache_head(repository):
    values = {}
    for key, arguments in (('resolved', ['rev-parse', '--verify', 'HEAD']),
                           ('symbolic', ['symbolic-ref', '--quiet', 'HEAD'])):
        done = subprocess.run([str(GIT), '-C', str(repository), '--work-tree='+str(repository), *arguments],
                              capture_output=True, creationflags=0x08000000)
        assert done.returncode in (0, 1, 128) and len(done.stdout) <= 1024
        values[key] = done.stdout.decode('utf-8').strip() if done.returncode == 0 else None
        values[key+'_returncode'] = done.returncode
    # An object cache may have an unborn HEAD. Its exact resolution/symbolic
    # state must be preserved; source archives use explicit frozen commits.
    return values


def archive_scope(repository, commit, scope, label):
    expected = files(GIT, repository, commit, scope)
    assert expected and len(expected) <= 10000
    assert all(row['kind'] == 'blob' and row['mode'] in ('100644', '100755') for row in expected.values())
    archive_path, errors_path = OUT/(label+'.tar'), OUT/(label+'.stderr.log')
    with archive_path.open('xb') as stdout, errors_path.open('xb') as stderr:
        done = subprocess.run([str(GIT), '-C', str(repository), '--work-tree='+str(repository),
                               'archive', '--format=tar', commit, '--', scope], stdout=stdout,
                              stderr=stderr, creationflags=0x08000000)
    # Save the real stderr even if archive is empty: no masked tarfile error.
    assert done.returncode == 0, 'git_archive_failed:'+label+':'+str(done.returncode)
    assert 0 < archive_path.stat().st_size <= 128*1024**2
    observed = set()
    with tarfile.open(archive_path, mode='r:') as archive:
        for member in archive:
            if member.isdir():
                continue
            assert member.isfile() and member.name in expected and member.name not in observed
            assert 0 <= member.size <= 1024**2
            raw = archive.extractfile(member).read()
            assert len(raw) == member.size
            oid = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
            assert oid == expected[member.name]['oid'], 'archive_source_blob_changed:'+member.name
            observed.add(member.name)
    assert observed == set(expected), 'archive_source_namespace_incomplete:'+label
    return dict(scope=scope, source_files=len(expected), raw_git_blob_identities_verified=True,
                archive=dict(path=str(archive_path), **record(archive_path)),
                stderr=dict(path=str(errors_path), **record(errors_path)))


def recover_role(row):
    name = row['role']
    repository_path, commit, scopes, expected_count = ROLES[name]
    assert row['repository_path'] == repository_path and row['compiled_commit'] == commit
    assert row['scoped_source_files'] == expected_count
    repository = CACHE/repository_path
    pack = validate_asset(row['pack'], 128*1024**2)
    listing = validate_asset(row['object_list'], 2*1024**2)
    oids = listing.read_text(encoding='ascii').splitlines()
    assert len(oids) == row['direct_objects'] and 1 <= len(oids) <= 30000
    assert oids == sorted(set(oids)) and all(re.fullmatch(r'[a-f0-9]{40}', oid) for oid in oids)
    assert commit in oids
    head = cache_head(repository)
    before = object_types(repository, oids)
    with pack.open('rb') as stream, (OUT/(name+'-index-pack.stdout.log')).open('xb') as stdout, \
            (OUT/(name+'-index-pack.stderr.log')).open('xb') as stderr:
        done = subprocess.run([str(GIT), '-C', str(repository), '--work-tree='+str(repository),
                               'index-pack', '--stdin'], stdin=stream, stdout=stdout, stderr=stderr,
                              creationflags=0x08000000)
    assert done.returncode == 0, 'object_pack_import_failed:'+name
    after = object_types(repository, oids)
    assert all(kind != 'missing' for kind in after.values()) and after[commit] == 'commit'
    assert cache_head(repository) == head
    observations = [archive_scope(repository, commit, scope, name+'-scope'+str(i)) for i, scope in enumerate(scopes)]
    assert sum(value['source_files'] for value in observations) == expected_count
    assert cache_head(repository) == head
    assert record(pack) == {key: row['pack'][key] for key in ('bytes', 'sha256')}
    return dict(role=name, compiled_commit=commit, cache_head_before=head, cache_head_after=head,
                missing_objects_before=sum(value == 'missing' for value in before.values()),
                missing_objects_after=0, verified_objects=len(oids), scopes=observations,
                scientific_unscoped_blob_history_transported=False)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_scoped_source_object_recovery', complete=False,
                 compiler_executed=False, models_executed=False, native_executed=False,
                 original380_restarted=False, full_P8_accepted=False, repositories=[])
    try:
        state['initial_available_physical_bytes'] = memory()['available_physical_bytes']
        assert state['initial_available_physical_bytes'] >= 2*1024**3, 'wait_for_memory_before_source_recovery'
        own, manifest = declaration()
        for row in manifest['roles']:
            state['repositories'].append(recover_role(row))
            save(OUT/('closed-'+row['role']+'.json'), state['repositories'][-1])
        state.update(complete=True, producer_root=own['root_commit'],
                     cache_heads_unchanged=True, declared_scoped_archives_verified=True,
                     source_files_verified=225, full_repository_blob_closure_claimed=False,
                     first_machine_code_compile_still_required=True)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_scoped_source386_recovery_owner', complete=False, models_executed=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'arbor-source386-recovery-job-01', memory_bytes=512*1024**2,
                         maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
