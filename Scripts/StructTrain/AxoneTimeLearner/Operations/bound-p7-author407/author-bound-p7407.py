"""One owned full P7 source-authoring job after the genuine375 publication."""
import importlib.util
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'bound-p7-author407-source-01'
OWNER = C/'bound-p7-author407-owner-01'
OUT = D/'Reviews/bound-p7-author407-01'
PROJECTION = Path(r'C:\Projects\axp7-bind407-01')
REGISTRY = C/'bound-p7-capacity407-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import git, read, record, save, materialize
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure

SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
CPP_PATHS = ('Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
    *['Tests/Integration/Support/'+name for name in ('AxoneRobustnessWindow.inc', 'AxoneRobustnessWindowPlan.h',
       'AxoneRetainedP7ParentPlan.h', 'AxoneAccountedParentReference.h', 'AxoneAccountedParentCatalogPlan.h',
       'AxoneRetainedPostCalImportPlan.h', 'AxoneRetainedPostCalP7ParentPlan.h', 'AxoneStudyArtifacts.h')])
PINNED = ('main_evaluation_lineage', 'main_canonical_phase', 'distributed_main_completion',
          'retained_p7_parent', 'retained_postcal_p7_parent', 'bind_robustness_batches',
          'accounted_parent_catalog', 'accounted_parent_publication', 'robustness_batches',
          'robustness_execution_plan', 'robustness_window_reader', 'robustness_batch_reader',
          'robustness_native_contract', 'robustness_runtime_projection', 'robustness_group_plan',
          'robustness_window_control', 'bound_p7_authoring', 'p7_authoring_pipeline')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def import_packs(own, directory):
    for package in own['packs']:
        path = directory/package['name']
        assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                                  stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')


def snapshot(own, output):
    """Materialize exact published authoring dependencies, not a fake Git SDK."""
    assert not output.exists(); output.mkdir()
    root = {}
    for scope in ('Scripts/StructTrain/AxoneTimeLearner', 'Scripts/StructTrain/TimeLearner', *CPP_PATHS):
        observed = materialize(GIT, CACHE, own['root_commit'], scope, output)
        assert not set(root).intersection(observed)
        root.update(observed)
    bin_files = {}
    for scope in (BASE+'P6', BASE+'P7'):
        observed = materialize(GIT, CACHE/'Bin', own['bin_commit'], scope, output/'Bin')
        assert not set(bin_files).intersection(observed)
        bin_files.update(observed)
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert sum(row['bytes'] for row in [*root.values(), *bin_files.values()]) <= 256*1024**2
    return dict(root=root, Bin=bin_files)


def snapshot_unchanged(source, inventory):
    for family, rows in inventory.items():
        folder = source if family == 'root' else source/'Bin'
        for name, ref in rows.items():
            assert record(folder/name) == ref, 'immutable_authoring_snapshot_changed'


def pin_source(source):
    sys.path[:0] = [str(source/SCRIPTS), str(source), str(SDK)]
    for name in PINNED:
        load(name, source/SCRIPTS/(name+'.py'))
    for name in PINNED:
        assert Path(sys.modules[name].__file__) == source/SCRIPTS/(name+'.py')


def cpp_bridge(source, policy):
    import p7_authoring_pipeline as pipeline
    import robustness_native_contract as native
    accepted = policy['frozen_test_source']
    for key in ('accepted_owner', 'accepted_proof', 'accepted_inventory'):
        ref = accepted[key]
        assert record(ref['path']) == {field: ref[field] for field in ('bytes', 'sha256')}
    import native_extension_sources
    own = dict(root_commit=policy['authoring_root_commit'], bin_commit=policy['authoring_bin_commit'])
    selected = native_extension_sources.select(own, dict(frozen_test_source=accepted, bound_p7_listing={}),
        bound=lambda ref: read(ref['path'], 8*1024**2),
        tree=lambda commit, scope: git(GIT, CACHE, 'rev-parse', commit+':'+scope).decode().strip(),
        gitlink=lambda commit, name: git(GIT, CACHE, 'rev-parse', commit+':'+name).decode().strip())
    return pipeline.cpp_equivalence(lambda name: (source/name).read_bytes(),
        lambda name: git(GIT, CACHE, 'show', selected['cpp_root_commit']+':'+name),
        [name for name in native.OWN if name.startswith('Tests/')], selected['expected_cpp_files'])


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    import_packs(own, OWN)
    for row in own['files']:
        assert record(OWN/row['name']) == {key: row[key] for key in ('bytes', 'sha256')}
        assert (OWN/row['name']).read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_full_P7_authoring_controller' and policy['schema_version'] == 1
    assert policy['actual_authoring_allowed'] is True and not policy['compiler_allowed'] and not policy['models_allowed']
    assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=172800)
    qualification = policy['qualification']
    for key in ('owner', 'proof'):
        ref = qualification[key]; assert record(ref['path']) == {field: ref[field] for field in ('bytes', 'sha256')}
    closed = read(qualification['owner']['path']); proof = read(qualification['proof']['path'])
    assert closed['complete'] and natural(closed['owned_job']) and proof['complete']
    assert proof['source_tests'] == dict(tests_run=11, failures=0, errors=0, skipped=0)
    assert proof['actual_cpp_bridge_files'] == 9 and proof['actual_source_snapshot_materialized']
    for name, ref in qualification['source_records'].items(): assert record(OWN/name) == ref
    return own, policy


def wait_publication():
    # Wait read-only on the original publisher, never adopt/restart its process.
    import ctypes
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    import accounted_parent_publication as publication
    path = D/'Reviews/accounted-publication375-01/publication.json'
    if path.is_file(): return path
    windows = _Windows(); kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    handle, identity = publication.open_original(windows, kernel, 14376, '134411986918572284')
    try:
        while not path.is_file():
            state = windows.wait(handle, 1000)
            assert state in (0, 258)
            if state == 0:
                # The final marker follows the worker/owner closeout.
                deadline = time.monotonic()+300
                while not path.is_file() and time.monotonic() < deadline: time.sleep(.5)
                assert path.is_file(), 'closed375_did_not_publish_complete_catalogue'
                break
    finally: windows.close(handle)
    return path


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False,
                 scientific_P7_admitted=False, training_performed=False)
    try:
        own, policy = declaration(); before = source_closure(SDK)
        source = OWN/'source'; inventory = snapshot(own, source)
        pin_source(source)
        policy = dict(policy, authoring_root_commit=own['root_commit'], authoring_bin_commit=own['bin_commit'])
        bridge = cpp_bridge(source, policy); save(OUT/'cpp-source-bridge.json', bridge)
        import bound_p7_authoring as authoring
        import bind_robustness_batches as bindings
        import p7_authoring_pipeline as pipeline
        import robustness_native_contract as native
        from main_capacity import DiskCapacity
        publication_path = wait_publication()
        publication_ref = dict(path=str(publication_path), **record(publication_path))
        seal = load('author407_actual_seal', source/SCRIPTS/'Seal-Server15Attempt.py')
        data, marker, unused = seal.root_identity(D, bindings.h.ARCHIVE); assert data == D
        gate = authoring.open_catalogue(publication_ref, data, seal)
        request = gate['request']; save(OUT/'parent-request.json', request)
        assert not REGISTRY.exists() and shutil.disk_usage(D).free >= 1088*1024**3
        capacity = DiskCapacity.create(REGISTRY, D, bindings.h.ARCHIVE, marker['volume_serial'], 1024**4)
        capacity_ref = record(REGISTRY/'capability.json')
        capacity_policy = dict(registry_directory=str(REGISTRY), capability_record=capacity_ref)
        external = [dict(name=name, path=str(path), **record(path)) for name, path in
                    (('archive_marker', D/'archive.root.json'), ('P7_capacity_policy', REGISTRY/'capability.json'))]
        inputs = bindings.source_inputs(source)
        codec = load('author407_codec', source/SCRIPTS/'Analyze-Server15CanonicalStudy.py')
        reader = load('author407_reader', source/SCRIPTS/'Analyze-Server15RobustnessBatch.py')
        request_record = record(OUT/'parent-request.json')
        def recheck():
            snapshot_unchanged(source, inventory)
            assert record(OUT/'parent-request.json') == request_record
            assert record(REGISTRY/'capability.json') == capacity_ref and source_closure(SDK) == before
            assert bindings.source_inputs(source) == inputs
        files = pipeline.prepare(data=data, request=request, inputs=inputs, seal=seal, codec=codec, reader=reader,
            scientific_load=lambda name: (source/name).read_bytes(),
            shared_records=[native.canonical_record(name, (source/name).read_bytes()) for name in native.OWN],
            root_commit=own['root_commit'], bin_commit=own['bin_commit'], capacity_policy=capacity_policy,
            external_inputs=external, source_recheck=recheck)
        projection = pipeline.write_projection(files, PROJECTION)
        save(OUT/'projection-files.json', projection, maximum=32*1024**2)
        save(OUT/'source-files.json', inventory, maximum=32*1024**2)
        recheck()
        state.update(complete=True, producer_root=own['root_commit'], bin_commit=own['bin_commit'],
            source_snapshot=str(source), projection_directory=str(PROJECTION), configuration_files=35601,
            parent_count=310, scientific_cases=16740, group_count=1674, complete_numeric_parents=300,
            partial_numeric_parents=10, p6_full_numeric_completion=False, control_aliases=11,
            projection_inventory=dict(path=str(OUT/'projection-files.json'), **record(OUT/'projection-files.json')),
            capacity_policy=capacity_policy, actual_publication=publication_ref, compiled_sdk_unchanged=True)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'bound-p7-author407-job-01', memory_bytes=2*1024**3,
                         maximum_processes=16, maximum_wall_seconds=172800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    if state['complete']:
        save(OUT/'publication.json', dict(kind='axone_closed_full_P7_authoring_publication', complete=True,
            owner=dict(path=str(OWNER/'result.json'), **record(OWNER/'result.json')), verification=state['verification'],
            models_executed=False, compiler_executed=False, scientific_P7_admitted=False))
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
