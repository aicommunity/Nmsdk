"""Restore and rescore a closed external cadence catalogue with a host lease.

No Console is started. Classification, actual event timing, archive integrity
and original process authority remain separate claims. Large restoration and
prepared figures sources stay in an explicitly bounded local derived cache.
"""
from pathlib import Path
import _thread
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import traceback


def load(path):
    return json.loads(Path(path).read_bytes())


def require(value, reason):
    if not value:
        raise ValueError(reason)


def run(request):
    request = Path(request).resolve(strict=True)
    C = request.parent
    q = load(request)
    B, A = Path(q['base']), Path(q['actor'])
    O = B/'readbacks'/q['job_id']
    require(sys.platform == 'linux' and B in (
        Path('/home/user/Nmsdk-experiments'),
        Path('/media/user/Data/TimeLearnerRefactor')) and
        B.resolve(strict=True) == B and C == B/'requests'/q['job_id'] and
        A.is_relative_to(B) and not O.exists() and
        q['kind'] == 'timelearner_closed_catalogue_independent_reader' and
        type(q['schema_version']) is int and q['schema_version'] == 1,
        'catalogue_reader_owned_scope')
    sys.path.insert(0, str(A))
    from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
    from Scripts.StructTrain.TimeLearner.external_archive import _data_root, resolve
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.linux_data2_cadence_gallery import catalogue_cases
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes, _source_snapshot
    from Scripts.StructTrain.TimeLearner.portable_primary import RETAIN_ALIASES, restore_native_bundle
    from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing

    require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'] and
        file_record(Path(__file__).resolve()) == q['reader_module'],
        'catalogue_reader_code_binding_changed')
    require(q['unit'] == 'timelearner-'+q['job_id'] and
        q['memory_bytes'] == 4*1024**3 and q['maximum_output_bytes'] == 16*1024**3 and
        q['minimum_free_bytes'] >= 32*1024**3 and
        q['restoration_compatibility'] == RETAIN_ALIASES,
        'catalogue_reader_explicit_limits_or_compatibility')
    group = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':', 2)[-1].lstrip('/')
    require((group/'memory.max').read_text().strip() == str(q['memory_bytes']) and
        (group/'memory.swap.max').read_text().strip() == '0',
        'catalogue_reader_actual_kernel_limits')
    data = _data_root(q['data_root'])
    nas = Path(q['archive_root'])
    require(file_record(nas/'archive.root.json')['sha256'] == q['archive_marker_sha256'],
        'catalogue_reader_archive_identity')
    catalogue_path = resolve(q['catalogue'], nas)
    require(catalogue_path.read_bytes() == (nas/q['catalogue_relative_path']).read_bytes(),
        'catalogue_reader_catalogue_alias_changed')
    catalogue = load(catalogue_path)
    rows = catalogue_cases(catalogue)
    require([r['phase'] for r in rows] == q['expected_case_ids'],
        'catalogue_reader_exact_declared_case_set')
    pool = Reservations.open_existing(B/'resource-reservations.sqlite3')
    capacity = pool.inspect()['capacity']
    require(q['memory_bytes'] <= capacity['memory_bytes'] and
        q['maximum_output_bytes'] <= capacity['disk_bytes'] and capacity['slots'] >= 1 and
        shutil.disk_usage(B).free >= q['minimum_free_bytes']+q['maximum_output_bytes'],
        'catalogue_reader_capacity_or_disk_admission')
    O.mkdir()

    def write(path, value):
        return write_json_record(path, value, output_root=O)

    write(O/'owner.json', dict(pid=os.getpid(),
        start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
        executable=str(Path(sys.executable).resolve(strict=True)), unit=q['unit']))
    log = (O/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log
    before = _source_snapshot(A, q['actor_commit'])
    done = threading.Event()
    failures = []
    lease = thread = None
    previous = os.environ.get('NMSDK_STRUCTTRAIN_DATA_ROOT')
    os.environ['NMSDK_STRUCTTRAIN_DATA_ROOT'] = str(data)

    def guard():
        require(not failures and not (C/'cancel.request').exists(),
            'catalogue_reader_cancel_or_monitor_failure')
        require(shutil.disk_usage(B).free >= q['minimum_free_bytes'] and
            _allocated_output_bytes(O) <= q['maximum_output_bytes'],
            'catalogue_reader_output_limit_or_disk_floor')

    try:
        lease = pool.reserve(q['job_id'], [dict(path=str(p), access=a) for p, a in (
            (A, 'read'), (C, 'read'), (O, 'write'), (data, 'read'), (nas, 'read'))],
            ttl_seconds=1200, demands=dict(slots=1, memory_bytes=q['memory_bytes'],
                disk_bytes=q['maximum_output_bytes']))
        write(O/'reservation.json', lease)

        def watch():
            while not done.wait(5):
                try:
                    pool.heartbeat(lease['token'], ttl_seconds=1200)
                    guard()
                except BaseException as error:
                    failures.append(repr(error))
                    _thread.interrupt_main()
                    return

        thread = threading.Thread(target=watch, daemon=True)
        thread.start()
        package = O/'package'
        package.mkdir()
        for name in ('primary.tar.xz', 'bundle.json'):
            reference = catalogue['objects'][name]
            resolve(reference, data_root=data)
            write(package/(name+'.archive.json'), reference)
        bundle_path = resolve(catalogue['objects']['bundle.json'], data_root=data)
        bundle = load(bundle_path)
        require(bundle['expanded_bytes']+2*1024**3 <= q['maximum_output_bytes'],
            'catalogue_reader_expanded_and_prepared_budget')
        restoration = restore_native_bundle(package/'bundle.json', O/'restored',
            compatibility=q['restoration_compatibility'])
        require(restoration['archive_members_verified'] == catalogue['logical_members'],
            'catalogue_reader_complete_restoration')
        write(O/'restoration.json', restoration)
        cases = []
        group_id = 'model-'+catalogue['model_revision'][:16]
        profiles = set()
        for row in rows:
            native = O/'restored'/row['native_member_prefix']
            model = load(native/'job.json')['source_model_data']
            profile = model['configuration']['model']
            require(type(profile['branch']) is bool and profile['normalization'] in ('N0', 'N1'),
                'catalogue_reader_effective_model_profile')
            topology = 'Branch' if profile['branch'] else 'Classic'
            normalization = 'Ns' if profile['normalization'] == 'N0' else 'Rs'
            profiles.add((topology, normalization))
            cases.append(dict(id=row['phase'], scale_group=group_id, title_mode='pattern',
                native_directory=str(native), bundle=file_record(bundle_path),
                primary=catalogue['objects']['primary.tar.xz'],
                primary_member_prefix=row['native_member_prefix'],
                source_catalog=dict(relative_path=q['catalogue_relative_path'],
                    bytes=q['catalogue']['bytes'], sha256=q['catalogue']['sha256']),
                context_title=topology+' · '+normalization+' · '+row['phase']))
        require(len(profiles) == 1, 'catalogue_reader_mixed_model_profiles')
        write(O/'gallery-plan.json', dict(kind='timelearner_closed_physical_gallery_plan',
            schema_version=1, cases=cases))
        prepared = prepare(O/'gallery-plan.json', O/'prepared')
        results = []
        for row in rows:
            audit = load(O/'prepared/audits'/(row['phase']+'.json'))
            counts = audit['metrics']['pooled_counts']
            require(audit['frozen_model_verified'] and
                audit['metrics']['model_revision'] == row['model_revision'] and
                audit['metrics']['effective_threshold'] == row['threshold'] and
                all(counts[k] == row['counts'][k] for k in ('TP', 'FP', 'FN', 'TN')),
                'catalogue_reader_recomputed_frozen_results_differ:'+row['phase'])
            spec, observations = load_physical_model_data_evaluation(
                O/'restored'/row['native_member_prefix']/'evaluation.json')
            results.append(dict(phase=row['phase'], condition_fingerprint=row['condition_fingerprint'],
                counts=counts, timing=summarize_trial_timing(spec, observations, audit['metrics'])))
        require(prepared['observations'] == 8*len(rows), 'catalogue_reader_all_observations_required')
        write(O/'independent-reader.json', dict(execution='completed', validity='valid',
            cases=results, observations=prepared['observations'],
            all_declared_counts_match=True, actual_event_timing_checked=True,
            source_native_ownership_reattested=False,
            original_training_outcome=catalogue['source_training_outcome'],
            source_catalogue=q['catalogue'], new_Native_calls=0, scientific_verdict=None))
        guard()
        require(_source_snapshot(A, q['actor_commit']) == before and
            file_record(Path(__file__).resolve()) == q['reader_module'],
            'catalogue_reader_source_code_changed')
        write(O/'terminal.json', dict(execution='completed', validity='valid',
            independent_primary_readback=True, all_declared_counts_match=True,
            complete_conditions=len(rows), observations=prepared['observations'],
            actual_event_timing_checked=True, figures_rendered=False,
            visual_review_complete=False, prepared=str(O/'prepared'),
            profiles=[list(p) for p in sorted(profiles)],
            source_catalogue=q['catalogue'], reader=file_record(O/'independent-reader.json'),
            original_training_outcome=catalogue['source_training_outcome'],
            new_Native_calls=0, scientific_verdict=None))
    except BaseException as error:
        write(O/'failure.json', dict(reason=repr(error), traceback=traceback.format_exc(),
            monitor_errors=failures, new_Native_calls=0))
        raise
    finally:
        done.set()
        if thread is not None:
            thread.join(timeout=10)
        if previous is None:
            os.environ.pop('NMSDK_STRUCTTRAIN_DATA_ROOT', None)
        else:
            os.environ['NMSDK_STRUCTTRAIN_DATA_ROOT'] = previous
        if lease is not None:
            pool.release(lease['token'], note='Independent catalogue reader closed; no Native launched; derived files retained.')


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path)
    run(parser.parse_args().request)
