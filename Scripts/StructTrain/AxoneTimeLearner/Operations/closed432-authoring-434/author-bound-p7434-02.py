"""Author the complete P7 matrix from closed432 using qualified components.

Original407/410 remain negative. This job writes source configurations only;
its later compute derivative/build require their own explicit successor gates.
"""
import ast
import importlib.util
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'bound-p7-author434-source-02'
OWNER = C/'bound-p7-author434-owner-02'
OUT = D/'Reviews/bound-p7-author434-02'
PROJECTION = Path(r'C:\Projects\axp7-bind434-02')
REGISTRY = C/'bound-p7-capacity434-02'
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
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref):
    assert record(ref['path']) == {k: ref[k] for k in ('bytes', 'sha256')}
    return read(ref['path'])


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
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
    assert policy['kind'] == 'axone_closed432_full_P7_authoring_protocol' and policy['schema_version'] == 1
    assert policy['actual_authoring_allowed'] and not policy['compiler_allowed'] and not policy['models_allowed']
    assert policy['limits'] == dict(memory_bytes=2*1024**3, maximum_processes=16, maximum_wall_seconds=172800)
    old = policy['legacy_source_qualification']
    old_owner, old_proof = bound(old['owner']), bound(old['proof'])
    assert old_owner['complete'] and natural(old_owner['owned_job']) and old_proof['complete']
    assert old_proof['source_tests'] == dict(tests_run=11, failures=0, errors=0, skipped=0)
    for name, ref in old['source_records'].items(): assert record(OWN/name) == ref
    current = policy['route_qualification']
    owner, proof = bound(current['owner']), bound(current['proof'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and proof['complete']
    assert owner['verification'] == current['proof']
    assert proof['source_tests'] == dict(tests_run=13, failures=0, errors=0, skipped=0)
    assert proof['actual_closed432_metadata_handoff'] and proof['parent_count'] == 310
    delta = bound(proof['production_delta'])
    assert delta['current_root'] == current['producer_root'] and delta['complete']
    assert delta['changed_production_paths'] == ['M\tScripts/StructTrain/AxoneTimeLearner/bound_p7_authoring.py']
    assert proof['unchanged_declared_cpp_files'] == 9 and proof['unchanged_other_declared_python_files'] == 66
    assert record(OWN/'qualified_compile394.py') == policy['qualified_materializer']['record']
    assert (OWN/'qualified_compile394.py').read_bytes() == git(GIT, CACHE, 'show',
        policy['qualified_materializer']['commit']+':'+policy['qualified_materializer']['workspace_path'])
    failed=bound(policy['failed_source01']['owner']);failure=bound(policy['failed_source01']['proof'])
    assert failed['finished'] and not failed['complete'] and failure['finished'] and not failure['complete']
    job=failed['owned_job'];assert job['execution']=='process_error' and job['returncode']==1 and job['validity']=='valid'
    assert job['all_processes_closed'] and not job['descendants_terminated']
    assert job['process_times']['creation_filetime']=='134412899828942571'
    assert 'CalledProcessError' in failure['error'] and 'git' in failure['error']
    assert failure['models_executed'] is False and failure['compiler_executed'] is False
    packet=own['packet_verification'];assert record(OWN/packet['name'])=={k:packet[k] for k in ('bytes','sha256')}
    checked=read(OWN/packet['name'])
    assert checked['kind']=='axone_isolated_git_source_packet_verification' and checked['complete']
    assert not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert len(checked['checks'])>=4
    assert any(row['repository_path']=='' and row['commit']==own['root_commit'] for row in checked['checks'])
    assert any(row['repository_path']=='Bin' and row['commit']==own['bin_commit'] for row in checked['checks'])
    assert all(row['all_selected_objects_present'] and not row['alternates_or_remotes_used'] for row in checked['checks'])
    return own, policy, delta


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False, compiler_executed=False, models_executed=False,
        scientific_P7_admitted=False, training_performed=False, original407_repeated=False,
        original410_repeated=False, old_source_suites_repeated=False)
    try:
        own, policy, delta = declaration(); before = source_closure(SDK)
        assert before['root']['head'] == policy['compiled_base_root']
        assert all(before[name]['head'] == commit for name, commit in policy['compiled_submodule_heads'].items())
        controller = load('author434_qualified407_functions', OWN/'author-bound-p7407.py')
        load('owned_compiler_auxiliaries', OWN/'owned_compiler_auxiliaries.py')
        materializer = load('author434_qualified394_blobs', OWN/'qualified_compile394.py')
        materializer.OUT = OUT
        controller.materialize = materializer.materialize
        source = OWN/'source'; inventory = controller.snapshot(own, source)
        save(OUT/'source-files.json', inventory, maximum=32*1024**2)
        for name, rows in delta['records'].items():
            assert record(source/name) == rows['current'], 'qualified_production_dependency_changed:'+name
        assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Scripts/StructTrain/TimeLearner').decode().strip() == delta['unchanged_TimeLearner_scripts_tree']
        controller.pin_source(source)
        # Keep the exact helper used in the accepted407 CPP bridge qualification.
        load('native_extension_sources', OWN/'native_extension_sources.py')
        bridge_policy = dict(policy, authoring_root_commit=own['root_commit'], authoring_bin_commit=own['bin_commit'])
        bridge = controller.cpp_bridge(source, bridge_policy); save(OUT/'cpp-source-bridge.json', bridge)
        import bound_p7_authoring as authoring
        import bind_robustness_batches as bindings
        import p7_authoring_pipeline as pipeline
        import robustness_native_contract as native
        from main_capacity import DiskCapacity
        assert authoring.CLOSED432_RECORD == policy['catalogue_publication']
        seal = load('author434_actual_seal', source/controller.SCRIPTS/'Seal-Server15Attempt.py')
        data, marker, unused = seal.root_identity(D, bindings.h.ARCHIVE); assert data == D
        gate = authoring.open_catalogue(policy['catalogue_publication'], data, seal)
        request = gate['request']; assert request == bound(policy['qualified_parent_request'])
        save(OUT/'parent-request.json', request)
        assert not REGISTRY.exists() and shutil.disk_usage(D).free >= 1088*1024**3
        capacity = DiskCapacity.create(REGISTRY, D, bindings.h.ARCHIVE, marker['volume_serial'], 1024**4)
        capacity_ref = record(REGISTRY/'capability.json')
        capacity_policy = dict(registry_directory=str(REGISTRY), capability_record=capacity_ref)
        external = [dict(name=name, path=str(path), **record(path)) for name, path in
            (('archive_marker', D/'archive.root.json'), ('P7_capacity_policy', REGISTRY/'capability.json'))]
        inputs = bindings.source_inputs(source)
        codec = load('author434_codec', source/controller.SCRIPTS/'Analyze-Server15CanonicalStudy.py')
        reader = load('author434_reader', source/controller.SCRIPTS/'Analyze-Server15RobustnessBatch.py')
        request_record = record(OUT/'parent-request.json')
        def recheck():
            controller.snapshot_unchanged(source, inventory)
            assert record(OUT/'parent-request.json') == request_record
            assert record(REGISTRY/'capability.json') == capacity_ref and source_closure(SDK) == before
            assert bindings.source_inputs(source) == inputs
            authoring.unchanged(gate)
        files = pipeline.prepare(data=data, request=request, inputs=inputs, seal=seal, codec=codec, reader=reader,
            scientific_load=lambda name: (source/name).read_bytes(),
            shared_records=[native.canonical_record(name, (source/name).read_bytes()) for name in native.OWN],
            root_commit=own['root_commit'], bin_commit=own['bin_commit'], capacity_policy=capacity_policy,
            external_inputs=external, source_recheck=recheck)
        projection = pipeline.write_projection(files, PROJECTION)
        save(OUT/'projection-files.json', projection, maximum=32*1024**2)
        recheck()
        state.update(complete=True, producer_root=own['root_commit'], bin_commit=own['bin_commit'],
            source_snapshot=str(source), projection_directory=str(PROJECTION), configuration_files=35601,
            parent_count=310, scientific_cases=16740, group_count=1674, complete_numeric_parents=300,
            partial_numeric_parents=10, p6_full_numeric_completion=False, control_aliases=11,
            projection_inventory=dict(path=str(OUT/'projection-files.json'), **record(OUT/'projection-files.json')),
            capacity_policy=capacity_policy, actual_publication=policy['catalogue_publication'], compiled_sdk_unchanged=True,
            qualified_materializer_reused=True, qualified_dependency_delta_rechecked=True,
            configuration_source_bytes=projection['source_bytes'], source_snapshot_bytes=sum(r['bytes'] for family in inventory.values() for r in family.values()))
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
                output=C/'bound-p7-author434-job-02', **read(OWN/'protocol.json')['limits']) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    if state['complete']:
        save(OUT/'publication.json', dict(kind='axone_closed_full_P7_authoring_publication', complete=True,
            owner=dict(path=str(OWNER/'result.json'), **record(OWNER/'result.json')), verification=state['verification'],
            models_executed=False, compiler_executed=False, scientific_P7_admitted=False))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
