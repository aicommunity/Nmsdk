"""One metadata-only408 derivative after the genuine original407 closes."""
import importlib.util
import os
from pathlib import Path
import socket
import sys
import time
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'closed-p7-derivative410-source-01'
OWNER = C/'closed-p7-derivative410-owner-01'
OUT = D/'Reviews/closed-p7-derivative410-01'
PROJECTION = Path(r'C:\Projects\axp7-compute410-01')
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    controller = load('derivative410_snapshot407', OWN/'author-bound-p7407.py')
    controller.import_packs(own, OWN)
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_closed_full_P7_derivative_controller' and policy['schema_version'] == 1
    assert policy['actual_derivative_allowed'] is True and not policy['compiler_allowed'] and not policy['models_allowed']
    assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=172800)
    qualification = policy['qualification']
    for key in ('owner', 'proof'):
        ref = qualification[key]; assert record(ref['path']) == {field: ref[field] for field in ('bytes', 'sha256')}
    closed = read(qualification['owner']['path']); proof = read(qualification['proof']['path'])
    assert closed['complete'] and closed['finished'] and natural(closed['owned_job']) and proof['complete']
    assert closed['verification'] == qualification['proof']
    assert proof['source_tests'] == dict(tests_run=15, failures=0, errors=0, skipped=0)
    assert proof['original407_final_marker_checked_without_projection_read']
    for name, ref in qualification['source_records'].items(): assert record(OWN/name) == ref
    for scope, expected in proof['qualified_snapshot_trees'].items():
        assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':'+scope).decode().strip() == expected
    prior = policy['compute_qualification']
    for key in ('owner', 'proof'):
        ref = prior[key]; assert record(ref['path']) == {field: ref[field] for field in ('bytes', 'sha256')}
    prior_owner, prior_proof = read(prior['owner']['path']), read(prior['proof']['path'])
    assert prior_owner['complete'] and prior_owner['finished'] and natural(prior_owner['owned_job'])
    assert prior_owner['verification'] == prior['proof'] and prior_proof['complete']
    assert prior_proof['source_tests'] == dict(tests_run=16, failures=0, errors=0, skipped=0)
    path = 'Scripts/StructTrain/AxoneTimeLearner/accounted_compute_handoff.py'
    assert git(GIT, CACHE, 'show', own['root_commit']+':'+path) == git(
        GIT, CACHE, 'show', 'e296e13ce5870207b97ebee7cfe43519cea2538e:'+path)
    return own, policy, controller


def wait_original407():
    """Query original parent by retained kernel identity; never restart or adopt."""
    import ctypes
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    import accounted_parent_publication as publication
    path = D/'Reviews/bound-p7-author407-01/publication.json'
    if path.is_file(): return path
    windows = _Windows(); kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    handle, unused = publication.open_original(windows, kernel, 12176, '134412462280178717')
    try:
        while not path.is_file():
            state = windows.wait(handle, 1000); assert state in (0, 258)
            if state == 0:
                deadline = time.monotonic()+300
                while not path.is_file() and time.monotonic() < deadline: time.sleep(.5)
                assert path.is_file(), 'closed407_did_not_publish_full_source_projection'
                break
    finally: windows.close(handle)
    return path


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False,
                 scientific_P7_admitted=False, original407_repeated=False)
    try:
        own, policy, controller = declaration(); before = source_closure(SDK)
        source = OWN/'source'; inventory = controller.snapshot(own, source)
        controller.pin_source(source)
        for name in ('accounted_compute_handoff', 'closed_p7_projection'):
            load(name, source/controller.SCRIPTS/(name+'.py'))
        import closed_p7_projection as closed
        import accounted_compute_handoff as compute
        import bound_p7_authoring as authoring
        import p7_authoring_pipeline as pipeline
        import bind_robustness_batches as bindings
        policy = dict(policy, authoring_root_commit=own['root_commit'], authoring_bin_commit=own['bin_commit'])
        save(OUT/'cpp-source-bridge.json', controller.cpp_bridge(source, policy))
        save(OUT/'source-files.json', inventory, maximum=32*1024**2)
        publication_path = wait_original407()
        publication_ref = dict(path=str(publication_path), **record(publication_path))
        seal = load('derivative410_actual_seal', source/controller.SCRIPTS/'Seal-Server15Attempt.py')
        data, marker, unused = seal.root_identity(D, bindings.h.ARCHIVE); assert data == D
        original_root = Path(str(closed.PROJECTION))
        assert original_root.is_dir() and not original_root.is_symlink() and not original_root.is_junction()

        def original_path(name):
            path = original_root/closed.member(name)
            for item in (path, *path.parents):
                assert not item.is_symlink() and not item.is_junction(), 'original_source_reparse_member'
                if item == original_root: break
            assert path.is_file() and 0 < path.stat().st_size <= 1024**2
            return path

        def catalogue(publication):
            documents = authoring.publication_documents(publication)
            previous = read(source/compute.PRED)
            specification = compute.declaration(previous, documents['reference'], publication)
            handoff = compute.readback(data, specification, seal)
            return dict(specification=specification, handoff=handoff)

        def construct(original, boundary):
            return compute.rebind_metadata(original, lambda name: (source/name).read_bytes(), boundary['specification'])

        def recheck(gate, old_inventory, boundary):
            for ref in gate['records']:
                assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}, 'closed407_document_changed'
            assert compute.changed(dict(P4_terminal_readback=boundary['handoff'])) is None
            controller.snapshot_unchanged(source, inventory)
            assert source_closure(SDK) == before
            observed = set()
            for path in original_root.rglob('*'):
                assert not path.is_symlink() and not path.is_junction(), 'original_source_reparse_member'
                if path.is_file(): observed.add(path.relative_to(original_root).as_posix())
                else: assert path.is_dir()
            assert observed == set(old_inventory['files']), 'original_projection_extra_or_missing_member'
            for name, ref in old_inventory['files'].items():
                assert record(original_path(name)) == ref, 'original407_configuration_changed'

        def write(files, extra, summary):
            assert set(extra) == {compute.PRED} and not PROJECTION.exists()
            generated = pipeline.write_projection(files, PROJECTION)
            path = PROJECTION/compute.PRED; path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream: stream.write(extra[compute.PRED])
            predecessor = dict(workspace_path=compute.PRED, **record(path))
            assert predecessor == summary['source_predecessor_record']
            refs = dict(generated['files']); refs[compute.PRED] = record(path)
            assert len(refs) == 35602
            output = dict(kind='axone_full_P7_compute_derivative_projection', schema_version=1,
                files=refs, configuration_files=len(refs), source_bytes=sum(row['bytes'] for row in refs.values()),
                original407_publication=publication_ref, derivative_summary=summary,
                scientific_P7_admitted=False, models_executed=False, compiler_executed=False)
            inventory_path = OUT/'derivative-files.json'; save(inventory_path, output, maximum=32*1024**2)
            for name, ref in refs.items(): assert record(PROJECTION/name) == ref
            return dict(projection_directory=str(PROJECTION), configuration_files=35602,
                inventory=dict(path=str(inventory_path), **record(inventory_path)), predecessor_record=predecessor)

        result = closed.prepare(publication_ref,
            bound=lambda ref: authoring.read_reference(ref, maximum=32*1024**2),
            load_original=lambda name: original_path(name).read_bytes(), closed_catalogue=catalogue,
            construct=construct, recheck=recheck, write=write)
        save(OUT/'derivative-summary.json', result['derivative_summary'])
        state.update(complete=True, producer_root=own['root_commit'], bin_commit=own['bin_commit'],
            original407_publication=publication_ref, original407_projection_unchanged=True,
            full35601_original_files_read_back=True, output=result['output'],
            scientific_files_unchanged=33858, scientific_conditions_unchanged=16740, parent_bindings_unchanged=310,
            partial_numeric_parents=10, p6_full_numeric_completion=False, control_aliases=11,
            compiled_sdk_unchanged=True, source_only_derivative=True, publication_to_Git_still_required=True,
            actual_full_bound_build_executed=False)
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'closed-p7-derivative410-job-01', memory_bytes=2*1024**3,
                         maximum_processes=16, maximum_wall_seconds=172800) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    if state['complete']:
        save(OUT/'publication.json', dict(kind='axone_closed_full_P7_compute_derivative_publication', complete=True,
            owner=dict(path=str(OWNER/'result.json'), **record(OWNER/'result.json')), verification=state['verification'],
            models_executed=False, compiler_executed=False, scientific_P7_admitted=False))
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
