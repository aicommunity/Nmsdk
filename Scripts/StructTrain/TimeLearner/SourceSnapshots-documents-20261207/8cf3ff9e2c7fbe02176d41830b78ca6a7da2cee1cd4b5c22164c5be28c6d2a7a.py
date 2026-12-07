"""Restore an explicitly bound Windows cadence archive and prepare real figures.

No Console or training is started. The existing production readers rescore all
observations; the existing figure preparer retains their exact primary bytes.
"""
from pathlib import Path
import ctypes
import json
import os
import shutil
import sys
import threading
import time
import traceback


def run(request):
    q = json.loads(Path(request).read_bytes())
    base, actor, output = (Path(q[k]) for k in ('worker_root', 'actor', 'output_root'))
    controls = Path(request).resolve(strict=True).parent
    if os.name != 'nt' or controls != base/'controls'/q['job_id'] or output != base/'jobs'/q['job_id'] or output.exists():
        raise ValueError('windows_closed_cadence_reader_scope')
    output.mkdir()
    log = (output/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(actor))
    from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
    from Scripts.StructTrain.TimeLearner.external_archive import resolve, store, store_data2
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle, restore_native_bundle, RETAIN_ALIASES
    from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
    from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel

    def require(value, reason):
        if not value:
            raise ValueError(reason)

    def load(path):
        return json.loads(Path(path).read_bytes())

    def write(name, value):
        return write_json_record(output/name, value, output_root=output)['file']

    begun = time.monotonic()
    done = threading.Event()
    failures = []

    def guard():
        require(not failures and not (controls/'cancel.request').exists(), 'cadence_reader_cancel_or_monitor_failure')
        require(time.monotonic()-begun < q['maximum_wall_seconds'], 'cadence_reader_wall_budget')
        require(shutil.disk_usage(base).free >= q['minimum_free_bytes'], 'cadence_reader_disk_floor')
        require(live_output_bytes(output) <= q['maximum_output_bytes'], 'cadence_reader_output_budget')

    def monitor():
        while not done.wait(10):
            try:
                guard()
            except BaseException as error:
                failures.append(repr(error))
                import _thread
                _thread.interrupt_main()
                return

    thread = None
    try:
        require(q['kind'] == 'timelearner_windows_closed_cadence_reader' and q['schema_version'] == 1,
                'windows_closed_cadence_reader_request')
        require(base.resolve(strict=True) == base and actor.resolve(strict=True) == actor
                and actor.is_relative_to(base) and 2*1024**3 <= q['memory_bytes'] <= 16*1024**3
                and q['minimum_free_bytes'] >= 32*1024**3
                and 0 < q['maximum_output_bytes'] <= 32*1024**3
                and 0 < q['maximum_wall_seconds'] <= 86400, 'cadence_reader_declared_limits')
        require(file_record(Path(__file__))['sha256'] == q['worker_sha256'], 'cadence_reader_worker_changed')
        require(len(q['cases']) == len({r['phase'] for r in q['cases']}) == 32
                and {r['phase'] for r in q['cases']} == {
                    f'{cadence}-r{i}-{policy}' for cadence in ('long', 'short')
                    for i in range(8) for policy in ('reset', 'preserve')}, 'cadence_reader_declared_case_set')
        api, kernel = _kernel()
        whole = api.create_job(None, 'Local\\TimeLearner-CadenceReader-'+q['job_id'])
        api.check(whole)
        limits = api.Limits()
        limits.basic.flags = 0x2000 | 0x200 | 0x8 | 0x20
        limits.basic.processes = 32
        limits.basic.priority = 0x4000
        limits.job_memory = q['memory_bytes']
        api.check(api.set_job(whole, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        api.check(api.assign(whole, kernel.GetCurrentProcess()))
        write('owner.json', dict(pid=os.getpid(), **api.identity(kernel.GetCurrentProcess())))
        memory = api.Memory()
        memory.length = ctypes.sizeof(memory)
        api.check(api.memory_status(ctypes.byref(memory)))
        require(memory.available_physical >= q['memory_bytes']+3*1024**3
                and shutil.disk_usage(base).free >= q['minimum_free_bytes']+q['maximum_output_bytes'],
                'cadence_reader_memory_or_disk_admission')
        before = _source_snapshot(actor, q['actor_commit'])
        archive, data2 = Path(q['archive_root']), Path(q['data2_root'])
        require(file_record(archive/'archive.root.json')['sha256'] == q['archive_marker_sha256'],
                'cadence_reader_archive_identity')
        source_catalogue = resolve(q['catalogue'], archive, data_root=data2)
        require(source_catalogue.read_bytes() == (archive/q['catalogue_relative_path']).read_bytes(),
                'cadence_reader_catalogue_alias_changed')
        catalogue = load(source_catalogue)
        package = output/'package'
        package.mkdir()
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
        for name in ('bundle.json', 'primary.tar.xz'):
            original = resolve(catalogue['objects'][name], archive, data_root=data2)
            shutil.copyfile(original, package/name)
            record = file_record(package/name)
            require(record['sha256'] == catalogue['objects'][name]['sha256']
                    and record['size'] == catalogue['objects'][name]['bytes'], 'cadence_reader_object_copy_changed')
        guard()
        restoration = restore_native_bundle(package/'bundle.json', output/'restored', compatibility=RETAIN_ALIASES)
        require(restoration['archive_members_verified'] == catalogue['members'], 'cadence_reader_inventory_incomplete')
        write('restoration.json', restoration)
        declaration_path = output/'restored/native-job/declared-controls/conditions.json'
        declaration_record = file_record(declaration_path)
        require(all(declaration_record[k] == q['source_declaration'][k] for k in ('size', 'sha256')),
                'cadence_reader_original_declaration_changed')
        declaration = load(declaration_path)['cases']
        require(set(declaration) == {r['phase'] for r in q['cases']} and len({
            r['condition']['condition_fingerprint'] for r in declaration.values()}) == 32,
            'cadence_reader_original_conditions_incomplete')
        cases = []
        group = 'model-'+q['model_revision'][:16]
        for row in q['cases']:
            guard()
            phase = row['phase']
            prefix = 'native-job/'+phase+'/native'
            native = output/'restored'/prefix
            job = load(native/'job.json')
            require(job['sha256'] == declaration[phase]['job_sha256'], 'cadence_reader_job_not_as_declared')
            profile = job['source_model_data']['configuration']['model']
            require(profile['branch'] is q['expected_branch'] and profile['normalization'] == q['expected_normalization'],
                    'cadence_reader_actual_model_profile_changed')
            process = load(native.parent/'process-result.json')
            require(process['execution'] == 'completed' and process['all_processes_closed']
                    and process['runtime_provenance'] == 'loaded_files_captured', 'cadence_reader_original_process_incomplete')
            cases.append(dict(id=phase, scale_group=group, title_mode='pattern', native_directory=str(native),
                bundle=file_record(package/'bundle.json'), primary=catalogue['objects']['primary.tar.xz'],
                primary_member_prefix=prefix, source_catalog=dict(relative_path=q['catalogue_relative_path'],
                    bytes=q['catalogue']['bytes'], sha256=q['catalogue']['sha256']),
                context_title=q['context_title']+' · '+phase))
        write('gallery-plan.json', dict(kind='timelearner_closed_physical_gallery_plan', schema_version=1, cases=cases))
        prepared = prepare(output/'gallery-plan.json', output/'prepared')
        rows = []
        for row in q['cases']:
            guard()
            phase = row['phase']
            audit = load(output/'prepared/audits'/(phase+'.json'))
            metrics = audit['metrics']
            require(audit['frozen_model_verified'] and metrics['model_revision'] == q['model_revision']
                    and metrics['effective_threshold'] == q['threshold'] and len(metrics['trials']) == 8
                    and all(metrics['pooled_counts'][k] == row['counts'][k] for k in ('TP', 'FP', 'FN', 'TN')),
                    'cadence_reader_recomputed_result_differs:'+phase)
            spec, observations = load_physical_model_data_evaluation(
                output/'restored/native-job'/phase/'native/evaluation.json')
            rows.append(dict(phase=phase, counts=metrics['pooled_counts'],
                condition_fingerprint=declaration[phase]['condition']['condition_fingerprint'],
                timing=summarize_trial_timing(spec, observations, metrics)))
        require(prepared['observations'] == 256, 'cadence_reader_incomplete_observation_set')
        reader = write('independent-reader.json', dict(execution='completed', validity='valid', cases=rows,
            complete_observations=256, all_declared_counts_match=True, actual_event_timing_checked=True,
            model_revision=q['model_revision'], threshold=q['threshold'],
            original_training_outcome=q['original_training_outcome'], new_Native_calls=0,
            original_process_ownership_reattested=False, scientific_verdict=None))
        sources = {'reader/independent-reader.json': output/'independent-reader.json'}
        for path in (output/'prepared').rglob('*'):
            if path.is_file():
                sources['prepared/'+path.relative_to(output/'prepared').as_posix()] = path
        create_native_bundle(sources, output/'prepared-primary', dictionary_bytes=8*1024**2, deduplicate_content=True)
        objects = {}
        for name in ('bundle.json', 'primary.tar.xz'):
            path = output/'prepared-primary'/name
            require(shutil.disk_usage(data2).free >= 32*1024**3+path.stat().st_size,
                    'cadence_reader_overflow_disk_admission')
            objects[name] = (store(path, archive) if shutil.disk_usage(archive).free >=
                q['minimum_archive_free_bytes']+path.stat().st_size+2*1024**2 else store_data2(path, data2))
            require(file_record(resolve(objects[name], archive, data_root=data2))['sha256'] == objects[name]['sha256'],
                    'cadence_reader_prepared_publication_changed')
        publication = dict(kind='timelearner_prepared_scientific_gallery_primary', schema_version=1,
            source_catalogue=q['catalogue'], objects=objects, observations=256, model_revision=q['model_revision'],
            threshold=q['threshold'], original_training_outcome=q['original_training_outcome'],
            figures_rendered=False, manual_visual_QA_complete=False, new_Native_calls=0, scientific_verdict=None)
        write('prepared-catalogue.json', publication)
        reference = store(output/'prepared-catalogue.json', archive)
        named = archive/q['prepared_catalogue_relative_path']
        named.parent.mkdir(parents=True, exist_ok=True)
        with named.open('xb') as stream:
            stream.write((output/'prepared-catalogue.json').read_bytes())
        require(file_record(named)['sha256'] == reference['sha256'], 'cadence_reader_prepared_catalogue_changed')
        require(_source_snapshot(actor, q['actor_commit']) == before, 'cadence_reader_actor_changed')
        guard()
        write('terminal.json', dict(execution='completed', validity='valid', independent_reader=reader,
            prepared_catalogue=reference, complete_observations=256, model_and_threshold_unchanged=True,
            original_training_outcome_unchanged=True, figures_rendered=False, manual_visual_QA_complete=False,
            actual_job_limits=api.limits(whole), new_Native_calls=0, scientific_verdict=None))
    except BaseException as error:
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(),
            monitor_failures=failures, new_Native_calls=0, no_automatic_Train_retry=True))
        raise
    finally:
        done.set()
        if thread is not None:
            thread.join(15)


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    run(Path(__file__).with_name('request.json'))
