"""Qualify actual P7 scientific actors without models, claims or reservations."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import traceback
import unittest

sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
VIEW = C.parent/'nmsdk-axone-sdks/4683d09e-p7read-01'
OWN = C/'p7-scientific-operations475-source-01'
OUT = D/'Reviews/p7-scientific-operations475-01'
JOB = C/'p7-scientific-operations475-job-01'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path);module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module;spec.loader.exec_module(module);return module


def namespace_snapshot(operations):
    names = []
    for subdirectory in ('NativeChecks', 'Experiments', 'Runtime', 'GroupWorkers'):
        directory = D/subdirectory
        if directory.exists():
            names.extend(str(p) for p in directory.glob('p7g-'+operations.ROOT[:8]+'-*'))
            names.extend(str(p) for p in directory.glob('p7m-'+operations.ROOT[:8]+'-*'))
    import robustness_primary_claim as claims
    rows = []
    if claims.REGISTRY.exists():
        for path in sorted(claims.REGISTRY.rglob('*')):
            if path.is_file():rows.append(operations.record(path))
    operations.need(len(names) <= 100000 and len(rows) <= 100000, 'bounded_existing_namespace')
    raw = json.dumps(dict(names=sorted(names), claims=rows), sort_keys=True, separators=(',', ':')).encode()
    return dict(named_scientific_outputs=len(names), primary_claim_files=len(rows), sha256=hashlib.sha256(raw).hexdigest())


def worker():
    sys.path[:0] = [str(OWN), str(VIEW), str(VIEW/'Scripts/StructTrain/AxoneTimeLearner')]
    operations = load('p7_scientific_operations', OWN/'p7_scientific_operations.py')
    state = dict(complete=False, finished=False, models_executed=False, compiler_executed=False,
                 scientific_P7_admitted=False, runtime_execution_authorized=False,
                 actual_actor_probes_completed=0, actual_parent_kernel_probe_passed=False)
    try:
        operations.need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
        x = operations.source_binding()
        operations.need(Path(__file__).read_bytes() == (OWN/Path(__file__).name).read_bytes(), 'actual_qualification_entry')
        operations.need(x.policy['limits'] == dict(memory_bytes=3*operations.GIB, maximum_processes=16, maximum_wall_seconds=3600),
                        'actual_qualification_limits')
        for row in x.source['files']:ast.parse((OWN/row['name']).read_bytes())
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        source_before = source_closure(VIEW);before = namespace_snapshot(operations)
        tests = load('P7_scientific475_actual_tests', OWN/'test_p7_scientific_operations.py')
        tests.ACTUAL = x;tests.OUTPUT = OUT
        with (OUT/'source-tests.log').open('x', encoding='utf-8') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        counts = dict(tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
        state.update(source_tests=counts, actual_actor_probes_completed=len(tests.PROBES),
                     actual_parent_kernel_probe_passed=tests.PARENT_PROBE_PASSED,
                     actual_actor_probes=tests.PROBES)
        operations.need(counts == dict(tests_run=4, failures=0, errors=0, skipped=0) and
                        set(tests.PROBES) == set(operations.ACTORS) and tests.PARENT_PROBE_PASSED is True,
                        'four_affected_operational_source_checks')
        operations.unchanged(x)
        operations.need(source_closure(VIEW) == source_before and namespace_snapshot(operations) == before,
                        'no_scientific_outputs_claims_or_source_changes')
        state.update(complete=True, producer_root=x.source['root_commit'], producer_bin=x.source['bin_commit'],
                     operational_binding=x.binding, scientific_namespace_unchanged=before,
                     all16740_declared_paths_preserved=True, full_runtime_authority_not_created=True,
                     old_suites_repeated=False, original_models_replayed=False)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;operations.save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    if sys.argv[1:]:raise ValueError('explicit_source_qualification_only')
    OUT.mkdir(exist_ok=False);sys.path.insert(0, str(VIEW))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=JOB,
                     memory_bytes=3*1024**3, maximum_processes=16, maximum_wall_seconds=3600) as owned:
        closed = owned.wait()
    operations = load('P7_scientific475_result_writer', OWN/'p7_scientific_operations.py')
    operations.save(OUT/'owner.json', closed)
    return 0 if operations.natural(closed) else 1


if __name__ == '__main__':raise SystemExit(main())
