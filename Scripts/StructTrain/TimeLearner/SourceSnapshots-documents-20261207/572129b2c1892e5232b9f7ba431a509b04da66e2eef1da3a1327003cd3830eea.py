"""Compare two immutable runtimes on one identical complete frozen evaluation.

This is a finite technical replay, not new training or threshold selection.
Scientific job IDs stay identical for exact byte comparison; attempt owners,
runtime manifests, process groups and output directories are separate.
"""
from pathlib import Path
import json
import os
import shutil
import sys
import threading
import time
import traceback


def load(path):
    return json.loads(Path(path).read_bytes())


def require(value, reason):
    if not value:
        raise ValueError(reason)


def write(path, value):
    from .generated_metadata import write_json_record
    path = Path(path)
    return write_json_record(path, value, output_root=path.parent)


def run(request):
    request = Path(request).resolve(strict=True)
    controls = request.parent
    q = load(request)
    base, actor = Path(q['base']), Path(q['actor'])
    out = base/'readbacks'/q['job_id']
    require(sys.platform == 'linux' and base == Path('/home/user/Nmsdk-experiments') and
            controls == base/'requests'/q['job_id'] and actor.is_relative_to(base) and
            q['kind'] == 'timelearner_linux_frozen_runtime_pair' and q['schema_version'] == 1 and
            not out.exists() and q['unit'] == 'timelearner-'+q['job_id'] and
            set(q['variants']) == {'baseline', 'candidate'}, 'runtime_pair_owned_scope')
    require(q['controller_memory_bytes'] == q['native_memory_bytes'] == 4*1024**3 and
            q['maximum_output_bytes'] == 2*1024**3 and q['minimum_free_bytes'] == 32*1024**3 and
            q['native_wall_seconds'] == 9000 and q['maximum_active_seconds'] == 21600 and
            q['maximum_wait_seconds'] == 86400, 'runtime_pair_declared_limits')
    sys.path.insert(0, str(actor))
    from .runtime import file_record, source_closure, snapshot, applied_loader_environment
    from .resource_reservations import Reservations, ReservationError, coalesce_resource_requests
    from .owned_python_job import _allocated_output_bytes, _source_snapshot
    from .contained_runner import execute
    from .contained_process import inspect, stop
    from .native_pipeline_worker import validate_job, audit_execution
    from .native_gate import _environment
    from .recognition_metrics import load_physical_model_data_evaluation
    from .trial_response_timing import summarize_trial_timing

    require(file_record(controls/'worker.py')['sha256'] == q['worker_sha256'], 'runtime_pair_worker_changed')
    group = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].lstrip('/')
    require((group/'memory.max').read_text().strip() == str(q['controller_memory_bytes']) and
            (group/'memory.swap.max').read_text().strip() == '0', 'runtime_pair_controller_kernel_limit')
    out.mkdir()
    log = (out/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = log
    sys.stderr = log
    write(out/'owner.json', dict(pid=os.getpid(),
          start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
          boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))
    pool = Reservations.open_existing(base/'resource-reservations.sqlite3')
    lease = None
    groups = []
    done = threading.Event()
    errors = []
    watcher = None
    active_start = None
    actor_before = _source_snapshot(actor, q['actor_commit'])
    try:
        for record in [q['source_job'], q['source_model'], q['pair_terminal']]:
            require(file_record(Path(record['path'])) == record, 'runtime_pair_source_changed')
        prior = load(q['pair_terminal']['path'])
        require(prior['execution'] == 'completed' and prior['validity'] == 'valid' and
                prior['observed_tests_per_variant'] == 32 and prior['all_native_groups_closed'],
                'runtime_pair_functional_pair_required')
        job = load(q['source_job']['path'])
        validate_job('physical-model-evaluate', job, (job['source_model_data'],))
        require(len(job['trials']) == 8 and
                job['source_model_data']['model_revision'] == q['model_revision'], 'runtime_pair_source_job')
        paths = [(actor, 'read'), (controls, 'read'), (out, 'write'),
                 (Path(q['source_job']['path']).parent, 'read'),
                 (Path(q['source_model']['path']).parent, 'read'),
                 (Path(q['pair_terminal']['path']).parent, 'read')]
        for variant in q['variants'].values():
            paths.extend([(Path(variant['source']), 'read'), (Path(variant['runtime']), 'read')])
        resources = coalesce_resource_requests([dict(path=str(p), access=a) for p, a in paths])
        waiting = time.monotonic()
        while lease is None:
            require(not (controls/'cancel.request').exists() and
                    time.monotonic()-waiting < q['maximum_wait_seconds'], 'runtime_pair_wait_or_cancel')
            require(shutil.disk_usage(base).free >= q['minimum_free_bytes']+q['maximum_output_bytes'],
                    'runtime_pair_disk_admission')
            try:
                lease = pool.reserve(q['job_id'], resources, ttl_seconds=1200,
                    demands=dict(slots=1, memory_bytes=q['controller_memory_bytes']+q['native_memory_bytes'],
                                 disk_bytes=q['maximum_output_bytes']))
            except ReservationError as error:
                if str(error) not in ('reservation_capacity_exhausted', 'reservation_resource_conflict'):
                    raise
                time.sleep(5)
        write(out/'reservation.json', lease)
        active_start = time.monotonic()

        def guard(_=None):
            require(not errors and not (controls/'cancel.request').exists() and
                    time.monotonic()-active_start < q['maximum_active_seconds'], 'runtime_pair_cancel_or_wall_limit')
            require(shutil.disk_usage(base).free >= q['minimum_free_bytes'] and
                    _allocated_output_bytes(out) <= q['maximum_output_bytes'], 'runtime_pair_disk_limit')
            pool.heartbeat(lease['token'], ttl_seconds=1200)

        def watch():
            while not done.wait(5):
                try:
                    guard()
                except BaseException as error:
                    errors.append(repr(error))
                    for directory in groups:
                        if (directory/'request.json').exists() and not inspect(directory)['all_processes_closed']:
                            stop(directory)
                    return

        watcher = threading.Thread(target=watch, daemon=True)
        watcher.start()
        results = {}
        for label in ('baseline', 'candidate'):
            variant = q['variants'][label]
            sdk, runtime = Path(variant['source']), Path(variant['runtime'])
            closure = source_closure(sdk)
            require(closure == prior['variants'][label]['source'] and
                    closure['root']['head'] == variant['root_commit'] and
                    closure['Libraries/Nmsdk-PulseLib']['head'] == variant['pulse_commit'],
                    'runtime_pair_isolated_source_changed')
            directory = out/label
            directory.mkdir()
            loader = dict(q['loader_environment'])
            search = [p for p in loader.get('LD_LIBRARY_PATH', '').split(':')
                      if p and p != q['old_runtime_directory']]
            loader['LD_LIBRARY_PATH'] = ':'.join([str(runtime), *search])
            with _environment({key: loader.get(key) for key in ('LD_LIBRARY_PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM')}):
                manifest = snapshot(sdk, runtime/'NeuroModelerConsole', runtime/'NeuroModelerConsole.ini',
                                    Path(variant['build'])/'CMakeCache.txt')
            for library in manifest['resolved_libraries']:
                path = Path(library['path'])
                if path.name.startswith(('libNmsdk', 'libRdk', 'librdk')):
                    require(path.is_relative_to(runtime), 'runtime_pair_project_library_from_other_runtime')
            write(directory/'runtime.json', manifest)
            shutil.copyfile(q['source_job']['path'], directory/'job.json')
            require(file_record(directory/'job.json')['sha256'] == q['source_job']['sha256'],
                    'runtime_pair_job_bytes_changed')
            groups.append(directory/'process/contained')
            guard()
            with applied_loader_environment(manifest):
                result = execute(manifest, ['--app-ini', manifest['app_ini']['path'],
                    '--timelearner-physical-model-evaluate', str(directory/'job.json'),
                    '--timelearner-output', str(directory/'native')], runtime, directory/'process',
                    q['native_wall_seconds'], cancel_file=controls/'cancel.request',
                    memory_bytes=q['native_memory_bytes'], tasks=64, cooperative_capture=True, monitor=guard)
            write(directory/'process-result.json', result)
            require(result['execution'] == 'completed' and result['all_processes_closed'] and
                    result['runtime_provenance'] == 'loaded_files_captured', 'runtime_pair_native_incomplete')
            audit = audit_execution('physical-model-evaluate', directory/'native', job, (job['source_model_data'],))
            require(audit['frozen_model_verified'] and audit['metrics']['model_revision'] == q['model_revision'] and
                    audit['metrics']['effective_threshold'] == q['threshold'],
                    'runtime_pair_frozen_model_changed')
            write(directory/'audit.json', audit)
            spec, observations = load_physical_model_data_evaluation(directory/'native/evaluation.json')
            require(len(observations) == 8 and all(o['complete'] and len(o['stimulus_times']) == 4 and
                    abs(o['stimulus_times'][-1]-o['stimulus_times'][0]-.48) <= 1e-10
                    for o in observations), 'runtime_pair_complete_eight_480ms_required')
            names = ['model.json', 'model-after.json', 'evaluation.json']+['trial-'+str(i)+'.json' for i in range(8)]
            artifacts = {name: file_record(directory/'native'/name) for name in names}
            results[label] = dict(Native_wall_seconds=result['wall_seconds'], artifacts=artifacts,
                counts=audit['metrics']['pooled_counts'], timing=summarize_trial_timing(spec, observations, audit['metrics']),
                runtime_fingerprint=manifest['runtime_fingerprint'], source=closure,
                all_native_groups_closed=inspect(groups[-1])['all_processes_closed'])
            write(directory/'terminal.json', results[label])
            require(source_closure(sdk) == closure, 'runtime_pair_source_changed_during_run')
            del audit, observations
            guard()
        for name, first in results['baseline']['artifacts'].items():
            second = results['candidate']['artifacts'][name]
            require(first['sha256'] == second['sha256'] and first['size'] == second['size'],
                    'runtime_pair_waveform_or_model_changed:'+name)
        require(_source_snapshot(actor, q['actor_commit']) == actor_before, 'runtime_pair_actor_changed')
        write(out/'terminal.json', dict(execution='completed', validity='valid', results=results,
              identical_job_bytes=True, identical_models_and_all_eight_observations=True,
              full_480ms_burst_AB_completed=True, repeats_per_variant=1,
              speedup_estimate=results['baseline']['Native_wall_seconds']/results['candidate']['Native_wall_seconds'],
              speedup_is_not_a_repeated_benchmark=True, new_Train=False, new_threshold_selection=False,
              original_training_outcome=q['original_training_outcome'], scientific_verdict=None))
    except BaseException as error:
        write(out/'failure.json', dict(reason=repr(error), traceback=traceback.format_exc(),
              monitor_errors=errors, no_automatic_Native_retry=True))
        raise
    finally:
        done.set()
        if watcher is not None:
            watcher.join(timeout=10)
        for directory in groups:
            if (directory/'request.json').exists() and not inspect(directory)['all_processes_closed']:
                stop(directory)
        if lease is not None and all(not (d/'request.json').exists() or inspect(d)['all_processes_closed'] for d in groups):
            pool.release(lease['token'], note='All owned runtime-pair Native groups closed; files retained.')


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path)
    run(parser.parse_args(argv).request)


if __name__ == '__main__':
    main()
