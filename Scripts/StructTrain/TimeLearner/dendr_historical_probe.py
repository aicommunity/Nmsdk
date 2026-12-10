"""One fresh 24-window pass on a preserved terminal model.

No Train, search, threshold edit, frequency change or automatic retry occurs.
The original complete package is retained separately from its physical DATA.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import time
import traceback
import unittest

BASE = Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work')
HOST = Path('/media/user/Data/TimeLearnerRefactor')
PRIMARY = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB = 1024**3


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def run(controls):
    controls = Path(controls).resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    global BASE, HOST
    elder = q['schema_version'] == 2
    worker4 = q['schema_version'] in (3, 4)
    if elder:
        BASE = Path('/home/user/dendr-timelearner2'); HOST = Path('/home/user/timelearner-refactor')
    elif worker4:
        BASE = Path('/home/user/dendr-timelearner2'); HOST = Path('/home/user/Nmsdk-experiments')
    assert sys.platform == 'linux' and controls.parent == BASE/'controls'
    assert q['kind'] == 'dendr_timelearner2_historical_probe' and q['schema_version'] in range(1, 9)
    if worker4:assert q['worker_host'] == 'Worker4'
    if q['schema_version'] >= 5:assert q['worker_host'] == 'M40'
    assert q['job_id'] == controls.name and q['unit'] == 'dendr-timelearner2-'+controls.name
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    build_id = 'worker4-console-reuse-20261207-a1' if worker4 else ('elder-console-20261207-a1' if elder else 'postrestore-console-20261207-a1')
    sdk = BASE/'sdk'/('historical-python-support-20261207-a1' if worker4 else build_id)
    sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record, applied_loader_environment
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.contained_runner import execute
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
    from Scripts.StructTrain.TimeLearner.operational_diagnostics import permits_positive_audit
    context = ArchiveContext(PRIMARY, 'dendr-timelearner2', q['archive_id'], q['storage_id'], 'primary'); context.checked()
    runtime_path = BASE/'readbacks'/build_id/'NeuroModelerConsole-runtime.json'
    runtime = load(runtime_path); before = source_closure(sdk)
    require(before == runtime['source_closure'], 'historical_probe_source_runtime_mismatch'); verify_runtime(runtime)
    if worker4:
        gate = load(resolve(q['runtime_admission'], context))
        require(gate['kind'] == 'dendr_timelearner2_worker4_runtime_admission' and gate['validity'] == 'valid' and
            gate['runtime_fingerprint'] == runtime['runtime_fingerprint'] and gate['actual_native_model_ticks'] == 0 and
            gate['actual_loaded_files_and_whole_group_checked'], 'historical_probe_worker4_runtime_not_admitted')
    output = BASE/'readbacks'/q['job_id']; require(not output.exists(), 'historical_probe_new_output')
    require(shutil.disk_usage(BASE).free >= (20 if elder or worker4 else 68)*GIB, 'historical_probe_initial_space')
    output.mkdir(); registry = Reservations.open_existing(HOST/'resource-reservations.sqlite3'); lease = None
    source_case = 'asymrm_c1nf' if q['schema_version'] in (2, 3, 5, 7) else 'tau_h0_cquarter'
    case = output/'cases'/source_case; last = [0.]
    def monitor(state=None):
        if time.monotonic()-last[0] < 10:return
        require(shutil.disk_usage(BASE).free >= (16 if elder or worker4 else 64)*GIB, 'historical_probe_disk_floor')
        if lease:registry.heartbeat(lease['token'], ttl_seconds=25200)
        last[0] = time.monotonic()
    try:
        lease = registry.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (sdk, 'read'), (runtime_path.parent, 'read'), (output, 'write'))],
            ttl_seconds=25200, demands=dict(slots=1, memory_bytes=12*GIB, disk_bytes=4*GIB))
        write(output/'reservation.json', lease)
        reader_path = controls/'dendr_postrestore.py'
        require(file_record(reader_path)['sha256'] == q['reader_sha256'], 'historical_probe_reader_changed')
        name = 'Scripts.StructTrain.TimeLearner.dendr_postrestore'
        spec = importlib.util.spec_from_file_location(name, reader_path); reader = importlib.util.module_from_spec(spec)
        sys.modules[name] = reader; spec.loader.exec_module(reader)
        test_path = controls/'test_dendr_postrestore.py'
        require(file_record(test_path)['sha256'] == q['test_sha256'], 'historical_probe_tests_changed')
        import Scripts.StructTrain.TimeLearner.tests
        spec = importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.tests.test_dendr_postrestore', test_path)
        tests = importlib.util.module_from_spec(spec); spec.loader.exec_module(tests)
        with (output/'criterion-tests.txt').open('x') as stream:
            tested = unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        require(tested.testsRun == 4 and tested.wasSuccessful() and not tested.skipped, 'historical_probe_criterion_regression_failed')
        write(output/'criterion-tests.json', dict(tests=4, failures=0, errors=0, skipped=0, synthetic_only=True))
        restoration = load(resolve(q['restoration'], context))
        require(restoration['validity'] == 'valid' and restoration['kind'] == 'dendr_timelearner2_historical_restore_result',
                'historical_probe_original_restoration_missing')
        row = restoration['physical_cases'][source_case]; record = q['physical_model']
        require((row['file']['size'], row['file']['sha256']) == (record['bytes'], record['sha256']), 'historical_probe_source_not_restored')
        physical = load(resolve(record, context))
        expected = {1:'06123438ecd7c626c32fb89fdb5d59fe65beae8815fcf1c5a2c085ed4b6a2a11',
            2:'e8bfbd37a29fae8e3731e455473d926947d0ca8682a03625e2b256eaab603c4a',
            3:'c5d269a977814d9a200c4a40d64e06ac4c988e800d1444d586a55d4d047904e7',
            4:'dcaae72e34416846ffe52164a47c6e440737da7ab9c6f2abef988a5c4b937eb3',
            5:'f9efc2e139d651bb3980bca432fa901ee4bfb91fdf7deb385d7d255fd54f3b1c',
            6:'46d65cf4e06a4202c6a0a47663fbf5cd8959fa0e01cfe18f407142eb4e850adc',
            7:'a75b16a7fefb102505457b1d1ef6e8c50baea9a7cf2b4af939d77c1bd3f93d04',
            8:'d8f99bc81cfc58a0e0ed2e5bbb6bdf321d0216f534e59b5eb154a794b1be5d98'}[q['schema_version']]
        require(physical['source_boundary'] == row['source_boundary'] and physical['model_revision'] == expected and
            physical['configuration']['model']['frequency_hz'] == 2000, 'historical_probe_wrong_preserved_model')
        job = reader.make_job(physical, q['job_id'], passes=1)
        (output/'input').mkdir(); job_path = output/'input/job.json'; write(job_path, job)
        write(output/'source-provenance.json', dict(restoration=q['restoration'], physical_model=record,
            original_source=row['original_source'], actual_source_boundary=row['source_boundary'],
            measurement_passes=1, maximum_physical_windows=24, source_history_reaudit_complete=False))
        case.mkdir(parents=True); write(case/'cli.json', inspect_native_cli(runtime, ['probe']))
        with applied_loader_environment(runtime):
            process = execute(runtime, ['--app-ini', runtime['app_ini']['path'], '--timelearner-probe', str(job_path),
                '--timelearner-output', str(case/'native')], Path(runtime['executable']['path']).parent, case/'process',
                maximum_wall_seconds=job['maximum_wall_seconds'], memory_bytes=8*GIB, tasks=128,
                cooperative_capture=True, monitor=monitor)
        require(process['execution'] == 'completed' and process['runtime_provenance'] == 'loaded_files_captured' and
                process['ownership_scope'] == 'bound_cgroup' and process['all_processes_closed'] and
                permits_positive_audit(case/'process', process.get('operational_diagnostics')), 'historical_probe_native_process_not_verified')
        result = reader.audit(case/'native', job); require(result['physical_windows'] == 24, 'historical_probe_window_budget')
        write(case/'independent-postrestore.json', result)
        require(source_closure(sdk) == before, 'historical_probe_sdk_changed'); verify_runtime(runtime)
        write(output/'terminal.json', dict(kind='dendr_timelearner2_historical_probe_result', schema_version=1,
            execution='completed', validity='valid', physical_windows=24, cases=[str(case)], criteria=result['criteria'],
            actual_frequency_hz=2000, actual_model_revision=physical['model_revision'], original_model_changed=False,
            fresh_two_pass_convergence=False, source_history_reaudit_complete=False,
            primary_publication='pending', scientific_trains=0, scientific_verdict=None))
    except BaseException as error:
        write(output/'failure.json', dict(error=str(error), traceback=traceback.format_exc(), scientific_verdict=None)); raise
    finally:
        contained = case/'process/contained'; closed = not (contained/'request.json').exists(); cases = []
        if not closed:
            state = inspect(contained); closed = state['all_processes_closed']; cases.append(dict(output=str(case), state=state))
        write(output/'native-closures.json', dict(all_processes_closed=closed, cases=cases))
        if lease and closed:registry.release(lease['token'], note='Historical fresh pass group and independent reader closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)
