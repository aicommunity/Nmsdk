"""Qualify and materialize P8 training input bindings on .15; no models."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE = C.parent / 'nmsdk-axone-timelearner'
SDK = C.parent / 'nmsdk-axone-sdks/4683d09e-p7read-01'
OWN = C / 'p8-training486-source-01'
OUT = D / 'Reviews/p8-training-inputs486-01'
JOB = C / 'p8-training-inputs486-job-01'
OLD = D / 'Reviews/evaluation-request443-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB = 1024**2


def need(condition, reason):
    if not condition:
        raise ValueError('P8_training486_' + reason)


def record(path, maximum=MIB):
    path = Path(path)
    before = path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path, *path.parents)) and
         0 <= before.st_size <= maximum, 'bounded_regular_file')
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    after = path.stat()
    need((before.st_ino, before.st_size, before.st_mtime_ns) ==
         (after.st_ino, after.st_size, after.st_mtime_ns), 'changed_during_read')
    return dict(bytes=before.st_size, sha256=digest)


def read(path):
    record(path)
    return json.loads(Path(path).read_bytes())


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def save(path, value):
    raw = encode(value)
    need(len(raw) <= MIB, 'one_file_bound')
    with Path(path).open('xb') as stream:
        stream.write(raw)
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def blob(commit, name, repo=CACHE):
    done = subprocess.run([str(GIT), '-C', str(repo), 'show', commit + ':' + name],
                          capture_output=True, timeout=60, creationflags=0x08000000)
    need(done.returncode == 0 and 0 < len(done.stdout) <= MIB, 'published_git_bytes')
    return done.stdout


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def declaration():
    source, policy = read(OWN / 'source.json'), read(OWN / 'protocol.json')
    need(source['kind'] == 'axone_P8_training_inputs486_source' and len(source['files']) == 5,
         'source_descriptor')
    for row in source['files']:
        path = OWN / row['name']
        need(record(path) == {k: row[k] for k in ('bytes', 'sha256')} and
             path.read_bytes() == blob(source['root_commit'], row['workspace_path']), 'actual_source')
    need(Path(__file__).read_bytes() == (OWN / Path(__file__).name).read_bytes(), 'actual_entry')
    done = subprocess.run([str(GIT), '-C', str(CACHE), 'rev-parse', source['root_commit'] + ':Bin'],
                          capture_output=True, timeout=60, creationflags=0x08000000)
    need(done.returncode == 0 and done.stdout.decode().strip() == source['bin_commit'], 'source_gitlink')
    need((OWN / 'protocol.json').read_bytes() ==
         blob(source['bin_commit'], source['policy_workspace_path'], CACHE / 'Bin'), 'published_policy')
    need(policy == dict(kind='axone_P8_training_inputs486_protocol', schema_version=1,
        input_panels=400, original_P5_profiles=50, training_input_bindings=4000,
        receiver_target_bindings=24800, source_tests=14, spans_ms=[25, 50, 100, 200, 480],
        frequency_hz=20000, M=4, maximum_generated_bytes=128*MIB, maximum_generated_files=4006,
        maximum_input_bytes=32*MIB, models_allowed=False, compiler_allowed=False, native_allowed=False,
        scientific_P8_admitted=False, full_scientific_matrix_declared=False, P7_results_required=False,
        limits=dict(memory_bytes=2*1024**3, maximum_processes=8, maximum_wall_seconds=1800)), 'scope')
    return source, policy


def prepare_inputs(source, panels, binding):
    inventory_path = OLD / 'input-inventory.json'
    need(record(inventory_path) == dict(bytes=188383,
         sha256='0106784a15940edce0a0eb3cce0377d3f8e540919c414bd6d52bc958e941c02d'), 'accepted443_inventory')
    inventory = read(inventory_path)
    need(len(inventory) == 807 and record(OWN / 'p8_common_input_panels.py') == dict(bytes=9396,
         sha256='2c6a2bb5a0025a5590f92c1cf866a4781f94da7f70e1991a1b2cd742b5ae8fa9'), 'accepted_panel_code')
    names = {panels.corpus_path(s) for s in panels.SPANS}
    names |= {panels.PANEL_BASE + panels.identifier(s, n, p, o) + '.json'
              for s in panels.SPANS for n in panels.RECIPIENTS for p in panels.POLICIES for o in range(8)}
    references, paths, total = {}, {}, 0
    inputs = OUT / 'inputs/Bin'
    for name in sorted(names):
        need(name in inventory, 'declared_input')
        original = OLD / 'inputs/Bin' / name
        need(record(original) == inventory[name], 'original_input')
        raw = original.read_bytes()
        target = inputs / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(raw)
        references[name] = record(target)
        paths[name] = target
        total += len(raw)
    for span in panels.SPANS:
        for initial in binding.INITIALS:
            for method in binding.METHODS:
                name = binding.prototype_path(span, initial, method)
                raw = blob(source['bin_commit'], name, CACHE / 'Bin')
                target = inputs / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(raw)
                references[name] = record(target)
                paths[name] = target
                total += len(raw)
    need(len(paths) == 455 and total <= 32*MIB, 'complete_bounded_input_scope')
    save(OUT / 'input-inventory.json', references)
    return paths, references


def worker():
    state = dict(complete=False, finished=False, models_executed=False, compiler_executed=False,
                 native_executed=False, scientific_P8_admitted=False, full_scientific_matrix_declared=False)
    try:
        need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
                          PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
        source, policy = declaration()
        sys.path.insert(0, str(OWN))
        panels = load('p8_common_input_panels', OWN / 'p8_common_input_panels.py')
        binding = load('p8_training_input_bindings', OWN / 'p8_training_input_bindings.py')
        tests = load('test_p8_training_input_bindings', OWN / 'test_p8_training_input_bindings.py')
        paths, references = prepare_inputs(source, panels, binding)
        os.environ['AXONE_P8_TRAINING_INPUT_ROOT'] = str(OUT / 'inputs/Bin')
        log = io.StringIO()
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        raw_log = log.getvalue().encode()
        need(len(raw_log) <= MIB, 'test_log_bound')
        with (OUT / 'new-tests.log').open('xb') as stream:
            stream.write(raw_log)
        state['source_tests'] = dict(tests_run=result.testsRun, failures=len(result.failures),
            errors=len(result.errors), skipped=len(result.skipped))
        need(result.wasSuccessful() and state['source_tests'] == dict(tests_run=14, failures=0, errors=0, skipped=0),
             'new_source_tests')
        need(tests.TrainingInputBindingTests.all_bindings_tested == 4000 and
             tests.TrainingInputBindingTests.all_receiver_targets_tested == 24800, 'all_inputs_tested')
        cache = {name: path.read_bytes() for name, path in paths.items()}
        generated, by_span, total = {}, {s: [] for s in panels.SPANS}, 0
        for name, value in binding.configuration_set(cache.__getitem__):
            need(name not in generated and name.startswith(binding.OUTPUT), 'fresh_config_name')
            target = OUT / 'generated/Bin' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            ref = save(target, value)
            generated[name] = ref
            by_span[value['span_ms']].append(dict(workspace_path=name, **ref))
            total += ref['bytes']
            need(total <= policy['maximum_generated_bytes'], 'whole_output_bound')
        need(len(generated) == 4000 and all(len(rows) == 800 for rows in by_span.values()), 'complete4000')
        # A second generation verifies bytes, not a second model execution.
        seen = set()
        for name, value in binding.configuration_set(cache.__getitem__):
            raw = encode(value)
            need(name in generated and name not in seen and generated[name] ==
                 dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()), 'generation_not_reproducible')
            seen.add(name)
        need(seen == set(generated), 'second_generation_complete')
        shards = []
        for span in panels.SPANS:
            name = binding.OUTPUT + f'index-span{span}.json'
            ref = save(OUT / 'generated/Bin' / name, dict(kind='axone_p8_training_input_binding_span_index',
                schema_version=1, span_ms=span, runtime_execution_allowed=False,
                binding_count=800, bindings=by_span[span]))
            generated[name] = ref
            total += ref['bytes']
            shards.append(dict(workspace_path=name, **ref))
        name = binding.OUTPUT + 'index.json'
        ref = save(OUT / 'generated/Bin' / name, dict(kind='axone_p8_training_input_binding_index',
            schema_version=1, input_panels=400, original_P5_profiles=50, training_input_bindings=4000,
            receiver_target_bindings=24800, runtime_execution_allowed=False, models_executed=False,
            full_scientific_matrix_declared=False, bindings_are_not_experiments=True, span_indexes=shards))
        generated[name] = ref
        total += ref['bytes']
        need(len(generated) == 4006 and total <= policy['maximum_generated_bytes'], 'final_output_bounds')
        for name, path in paths.items():
            need(record(path) == references[name], 'input_changed')
            if not name.startswith(binding.PROTOTYPES):
                need(record(OLD / 'inputs/Bin' / name) == references[name], 'original443_input_changed')
        for name, ref in generated.items():
            need(record(OUT / 'generated/Bin' / name) == ref, 'output_changed')
        need(declaration()[0] == source, 'source_changed')
        manifest_path = OUT / 'generated/Bin' / (binding.OUTPUT + 'index.json')
        state.update(complete=True, producer_root=source['root_commit'], producer_bin=source['bin_commit'],
            input_files=455, input_panels=400, original_P5_profiles=50, training_input_bindings=4000,
            receiver_target_bindings=24800, generated_files=4006, generated_bytes=total,
            source_inputs_unchanged=True, second_generation_byte_identical=True,
            manifest=dict(path=str(manifest_path), **record(manifest_path)))
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT / 'verification.json', state)
    return 0 if state['complete'] else 1


def natural(value):
    return value['execution'] == 'completed' and value['validity'] == 'valid' and value['returncode'] == 0 and \
        value['all_processes_closed'] is True and value['descendants_terminated'] is False


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    need(not sys.argv[1:] and not OUT.exists(), 'fresh_preparation')
    OUT.mkdir()
    sys.path.insert(0, str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api = load('P8_training486_query', OWN / 'bounded_windows_job_membership.py')
    observations = []
    with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=JOB,
        memory_bytes=2*1024**3, maximum_processes=8, maximum_wall_seconds=1800) as job:
        api.install(job, observations)
        closed = job.wait()
    save(OUT / 'outer-membership-query.json', dict(instance_only=True, observations=observations,
        component=record(OWN / 'bounded_windows_job_membership.py'), native_backend_modified=False))
    save(OUT / 'owner.json', closed)
    return 0 if natural(closed) else 1


if __name__ == '__main__':
    raise SystemExit(main())
