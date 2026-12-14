"""Full metadata derivative after genuine434 closure; no model replay."""
import ast
import ctypes
import importlib.util
import os
from pathlib import Path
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
OWN = C/'closed-p7-derivative436-source-01'
OWNER = C/'closed-p7-derivative436-owner-01'
OUT = D/'Reviews/closed-p7-derivative436-01'
PROJECTION = Path(r'C:\Projects\axp7-compute436-01')
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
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
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref):
    assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}
    return read(ref['path'])


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    packet = own['packet_verification']; assert record(OWN/packet['name']) == {k: packet[k] for k in ('bytes', 'sha256')}
    verified = read(OWN/packet['name'])
    assert verified['complete'] and not verified['project_code_or_tests_executed'] and not verified['builds_or_models_executed']
    assert all(r['all_selected_objects_present'] and not r['alternates_or_remotes_used'] for r in verified['checks'])
    assert any(r['repository_path'] == '' and r['commit'] == own['root_commit'] for r in verified['checks'])
    assert any(r['repository_path'] == 'Bin' and r['commit'] == own['bin_commit'] for r in verified['checks'])
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {k: row[k] for k in ('bytes', 'sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', row.get('source_commit', own['root_commit'])+':'+row['workspace_path'])
        if path.suffix == '.py': ast.parse(path.read_bytes(), filename=str(path))
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_closed434_full_P7_derivative_protocol' and policy['schema_version'] == 1
    assert policy['actual_derivative_allowed'] and not policy['compiler_allowed'] and not policy['models_allowed']
    assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=172800)
    old = policy['legacy_source_qualification']
    old_owner, old_proof = bound(old['owner']), bound(old['proof'])
    assert old_owner['complete'] and natural(old_owner['owned_job']) and old_proof['complete']
    assert old_proof['source_tests'] == dict(tests_run=11, failures=0, errors=0, skipped=0)
    for name, ref in old['source_records'].items(): assert record(OWN/name) == ref
    current = policy['successor_qualification']
    owner, proof = bound(current['owner']), bound(current['proof'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and proof['complete']
    assert owner['verification'] == current['proof']
    assert proof['source_tests'] == dict(tests_run=20, failures=0, errors=0, skipped=0)
    assert proof['actual_closed432_compute_handoff'] and proof['parent_count'] == 310
    assert not proof['actual434_closed_projection_admitted'] and not proof['p6_full_numeric_completion']
    delta = bound(proof['production_delta']); assert delta['complete'] and delta['current_root'] == current['producer_root']
    assert delta['unchanged_declared_cpp_files'] == 9 and delta['unchanged_declared_python_files'] == 65
    assert record(OWN/'qualified_compile394.py') == policy['qualified_materializer']['record']
    assert (OWN/'qualified_compile394.py').read_bytes() == git(GIT, CACHE, 'show',
        policy['qualified_materializer']['commit']+':'+policy['qualified_materializer']['workspace_path'])
    return own, policy, delta


def wait_author434():
    """Retain the actual publisher query handle; never restart or adopt it."""
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    import accounted_parent_publication as publication
    path = D/'Reviews/bound-p7-author434-02/publication.json'
    if path.is_file(): return path
    windows = _Windows(); kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    handle, identity = publication.open_original(windows, kernel, 10552, '134412908099472341')
    save(OUT/'waiting-source-authority.json', dict(kind='axone_query_only_source_authority',
        original_authority=identity, publication_path=str(path), terminate_access_requested=False,
        source_repeated=False, models_executed=False))
    try:
        while not path.is_file():
            state = windows.wait(handle, 1000); assert state in (0, 258)
            if state == 0:
                deadline = time.monotonic()+300
                while not path.is_file() and time.monotonic() < deadline: time.sleep(.5)
                assert path.is_file(), 'closed434_did_not_publish_full_source_projection'
                break
    finally:
        windows.close(handle)
    return path


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False,
        training_performed=False, scientific_P7_admitted=False, original407_repeated=False,
        original410_repeated=False, source_author434_repeated=False, old_source_suites_repeated=False)
    try:
        own, policy, delta = declaration(); before = source_closure(SDK)
        assert before['root']['head'] == policy['compiled_base_root']
        assert all(before[name]['head'] == commit for name, commit in policy['compiled_submodule_heads'].items())
        controller = load('derivative436_qualified407_functions', OWN/'author-bound-p7407.py')
        load('owned_compiler_auxiliaries', OWN/'owned_compiler_auxiliaries.py')
        materializer = load('derivative436_qualified394_blobs', OWN/'qualified_compile394.py')
        materializer.OUT = OUT; controller.materialize = materializer.materialize
        source = OWN/'source'; inventory = controller.snapshot(own, source)
        save(OUT/'source-files.json', inventory, maximum=32*1024**2)
        for name, rows in delta['records'].items(): assert record(source/name) == rows['current']
        assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Scripts/StructTrain/TimeLearner').decode().strip() == delta['unchanged_TimeLearner_scripts_tree']
        controller.pin_source(source)
        load('native_extension_sources', OWN/'native_extension_sources.py')
        bridge_policy = dict(policy, authoring_root_commit=own['root_commit'], authoring_bin_commit=own['bin_commit'])
        save(OUT/'cpp-source-bridge.json', controller.cpp_bridge(source, bridge_policy))
        import closed_p7_projection as closed
        import accounted_compute_handoff as compute
        import bound_p7_authoring as authoring
        import p7_authoring_pipeline as pipeline
        import bind_robustness_batches as bindings
        publication_path = wait_author434()
        publication_ref = dict(path=str(publication_path), **record(publication_path))
        assert publication_path == Path(str(closed.CLOSED434))
        gate = closed.closed_authoring(publication_ref, lambda ref: authoring.read_reference(ref, maximum=32*1024**2))
        assert gate['source_authoring_route'] == closed.CLOSED434_ROUTE
        seal = load('derivative436_actual_seal', source/controller.SCRIPTS/'Seal-Server15Attempt.py')
        data, marker, unused = seal.root_identity(D, bindings.h.ARCHIVE); assert data == D
        original_root = Path(gate['projection_directory'])
        assert original_root.is_dir() and not original_root.is_symlink() and not original_root.is_junction()

        def original_path(name):
            path = original_root/closed.member(name)
            for item in (path, *path.parents):
                assert not item.is_symlink() and not item.is_junction(), 'source_reparse_member'
                if item == original_root: break
            assert path.is_file() and 0 < path.stat().st_size <= 1024**2
            return path

        def catalogue(publication):
            assert publication == authoring.CLOSED432_RECORD
            documents = authoring.publication_documents(publication)
            specification = compute.declaration(read(source/compute.PRED), documents['reference'], publication)
            accepted = bound(policy['successor_qualification']['proof'])
            assert specification == bound(accepted['actual_predecessor'])
            return dict(specification=specification, handoff=compute.readback(data, specification, seal))

        def construct(original, boundary):
            return compute.rebind_metadata(original, lambda name: (source/name).read_bytes(), boundary['specification'])

        def recheck(actual_gate, old_inventory, boundary):
            for ref in actual_gate['records']:
                assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}, 'closed_source_document_changed'
            assert compute.changed(dict(P4_terminal_readback=boundary['handoff'])) is None
            controller.snapshot_unchanged(source, inventory)
            assert source_closure(SDK) == before
            observed = set()
            for path in original_root.rglob('*'):
                assert not path.is_symlink() and not path.is_junction(), 'source_reparse_member'
                if path.is_file(): observed.add(path.relative_to(original_root).as_posix())
                else: assert path.is_dir()
            assert observed == set(old_inventory['files']), 'source_projection_extra_or_missing_member'
            for name, ref in old_inventory['files'].items(): assert record(original_path(name)) == ref

        def write(files, extra, summary):
            assert set(extra) == {compute.PRED} and not PROJECTION.exists()
            generated = pipeline.write_projection(files, PROJECTION)
            path = PROJECTION/compute.PRED; path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream: stream.write(extra[compute.PRED])
            predecessor = dict(workspace_path=compute.PRED, **record(path))
            assert predecessor == summary['source_predecessor_record']
            refs = dict(generated['files']); refs[compute.PRED] = record(path)
            assert len(refs) == 35602
            output = dict(kind='axone_full_P7_compute_derivative_projection', schema_version=2,
                files=refs, configuration_files=len(refs), source_bytes=sum(row['bytes'] for row in refs.values()),
                source_authoring_publication=publication_ref, catalogue_publication=authoring.CLOSED432_RECORD,
                source_authoring_route=closed.CLOSED434_ROUTE, derivative_summary=summary,
                scientific_P7_admitted=False, models_executed=False, compiler_executed=False)
            inventory_path = OUT/'derivative-files.json'; save(inventory_path, output, maximum=32*1024**2)
            for name, ref in refs.items(): assert record(PROJECTION/name) == ref
            return dict(projection_directory=str(PROJECTION), configuration_files=35602,
                inventory=dict(path=str(inventory_path), **record(inventory_path)), predecessor_record=predecessor,
                configuration_source_bytes=output['source_bytes'])

        result = closed.prepare(publication_ref,
            bound=lambda ref: authoring.read_reference(ref, maximum=32*1024**2),
            load_original=lambda name: original_path(name).read_bytes(), closed_catalogue=catalogue,
            construct=construct, recheck=recheck, write=write)
        save(OUT/'derivative-summary.json', result['derivative_summary'])
        state.update(complete=True, producer_root=own['root_commit'], bin_commit=own['bin_commit'],
            source_authoring_publication=publication_ref, source_authoring_route=closed.CLOSED434_ROUTE,
            catalogue_publication=authoring.CLOSED432_RECORD, source_authoring_projection_unchanged=True,
            full35601_source_files_read_back=True, output=result['output'], scientific_files_unchanged=33858,
            scientific_conditions_unchanged=16740, parent_bindings_unchanged=310, partial_numeric_parents=10,
            p6_full_numeric_completion=False, control_aliases=11, compiled_sdk_unchanged=True,
            source_only_derivative=True, publication_to_Git_still_required=True, actual_full_bound_build_executed=False,
            source_snapshot_bytes=sum(r['bytes'] for family in inventory.values() for r in family.values()))
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True; save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                output=C/'closed-p7-derivative436-job-01', **read(OWN/'protocol.json')['limits']) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    if state['complete']:
        save(OUT/'publication.json', dict(kind='axone_closed_full_P7_compute_derivative_publication', complete=True,
            owner=dict(path=str(OWNER/'result.json'), **record(OWNER/'result.json')), verification=state['verification'],
            models_executed=False, compiler_executed=False, scientific_P7_admitted=False))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
