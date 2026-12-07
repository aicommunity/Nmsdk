"""Independently read declared closed recognition corpora, without Console.

All observation checks, timing and figure-source preparation use the maintained
production readers. Per-model packages keep their own thresholds and outcomes.
"""
from pathlib import Path, PureWindowsPath
import ctypes
import json
import math
import os
import shutil
import sys
import threading
import time
import traceback


def corpus_contract(request, catalogue):
    """Keep the original corpus fixed; admit the separately declared Fast3 pair.

    Baseline and calibrated phases have different model revisions/thresholds.
    They must never share a plot scale group or a frozen-model certificate.
    This validates retained declarations; runtime rescoring still checks the
    actual observations, process records and effective model of every phase.
    """
    def need(value, reason):
        if not value:
            raise ValueError(reason)

    version = request.get('schema_version')
    need(request.get('kind') == 'timelearner_windows_core_recognition_reader' and
         type(version) is int and version in (1, 2), 'core_reader_request_schema')
    if version == 1:
        need('corpus' not in request and 'expected_primary_members' not in request,
             'core_reader_legacy_corpus_override')
        expected = {f'{t}-{n}-{p}' for t in ('Classic', 'Branch')
                    for n in ('Ns', 'Rs') for p in ('Gen', 'PSI25', 'PSI10')}
        phase_names = {'confirmation', 'frozen-test'}
        members, publication_prefix = 3380, 'Core12'
    else:
        need(request.get('corpus') == 'retained-fast3-two-frequency2000-v1',
             'core_reader_unknown_corpus')
        members = request.get('expected_primary_members')
        need(type(members) is int and 0 < members <= 24000,
             'core_reader_declared_member_count')
        expected = {'Classic-Rs-2000Hz', 'Branch-Rs-2000Hz'}
        phase_names, publication_prefix = {'baseline', 'confirmation', 'Test'}, 'Fast3Retained2'
    need(catalogue.get('kind') == 'timelearner_closed_windows_recognition_full_primary' and
         type(catalogue.get('schema_version')) is int and catalogue['schema_version'] == 1,
         'core_reader_catalogue_schema')
    cases = catalogue.get('source_cases')
    need(type(cases) is list and len(cases) == len(expected) and
         all(type(c) is dict and type(c.get('ID')) is str for c in cases) and
         {c['ID'] for c in cases} == expected, 'core_reader_source_case_set')
    groups, normalized = [], []
    group_by_phase = {}
    for case in cases:
        phases = case.get('phases')
        need(type(phases) is list and len(phases) == len(phase_names) and
             all(type(p) is dict and type(p.get('phase')) is str for p in phases) and
             {p['phase'] for p in phases} == phase_names, 'core_reader_source_phase_set')
        for phase in phases:
            need(type(phase.get('threshold')) in (int, float) and
                 math.isfinite(phase['threshold']) and
                 type(phase.get('model_revision')) is str and
                 len(phase['model_revision']) == 64 and
                 all(c in '0123456789abcdef' for c in phase['model_revision']),
                 'core_reader_phase_model_or_threshold')
        if version == 2:
            topology = case['ID'].split('-')[0]
            need(all(p.get('topology', topology) == topology and
                     p.get('normalization', 'Rs') == 'Rs' and
                     type(p.get('frequency_hz', 2000)) in (int, float) and
                     p.get('frequency_hz', 2000) == 2000 for p in phases),
                 'core_reader_conflicting_effective_profile_declaration')
            phases = [dict(p, topology=topology, normalization='Rs', frequency_hz=2000)
                      for p in phases]
            normalized_case = dict(case, phases=phases)
            selections = [('-baseline', [p for p in phases if p['phase'] == 'baseline']),
                          ('-recognition', [p for p in phases if p['phase'] != 'baseline'])]
        else:
            normalized_case, selections = case, [('', phases)]
        normalized.append(normalized_case)
        for suffix, selected in selections:
            need(len({p['model_revision'] for p in selected}) == 1 and
                 len({p['threshold'] for p in selected}) == 1,
                 'core_reader_confirmation_Test_model_or_threshold_mismatch')
            group = dict(normalized_case, ID=case['ID']+suffix, phases=selected,
                         source_case_id=case['ID'])
            groups.append(group)
            for phase in selected:
                group_by_phase[(case['ID'], phase['phase'])] = group['ID'].lower()
    phase_count = len(cases)*len(phase_names)
    return dict(cases=normalized, groups=groups, group_by_phase=group_by_phase,
                primary_members=members, phase_count=phase_count,
                observations=8*phase_count, publication_prefix=publication_prefix)


def run(request):
    request = Path(request).resolve(strict=True)
    q = json.loads(request.read_bytes())
    base, actor, output = (Path(q[k]) for k in ('worker_root', 'actor', 'output_root'))
    if (os.name != 'nt' or request.parent != base/'controls'/q['job_id'] or
            output != base/'jobs'/q['job_id'] or output.exists()):
        raise ValueError('core_reader_owned_paths')
    output.mkdir()
    log = (output/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(actor))
    from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
    from Scripts.StructTrain.TimeLearner.external_archive import resolve, store, store_data2
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
    from Scripts.StructTrain.TimeLearner.portable_primary import (
        create_native_bundle, restore_native_bundle, RETAIN_ALIASES)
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

    def write(path, value):
        return write_json_record(output/path, value, output_root=output)['file']

    begun = time.monotonic()
    done = threading.Event()
    errors = []
    thread = None

    def guard():
        require(not errors and not (request.parent/'cancel.request').exists(),
                'core_reader_cancel_or_monitor_failure')
        require(time.monotonic()-begun < q['maximum_wall_seconds'], 'core_reader_wall_limit')
        require(shutil.disk_usage(base).free >= q['minimum_free_bytes'] and
                live_output_bytes(output) <= q['maximum_output_bytes'], 'core_reader_local_disk_limit')

    def monitor():
        while not done.wait(10):
            try:
                guard()
            except BaseException as error:
                errors.append(repr(error))
                import _thread
                _thread.interrupt_main()
                return

    try:
        require(q['kind'] == 'timelearner_windows_core_recognition_reader' and
                type(q['schema_version']) is int and q['schema_version'] in (1, 2),
                'core_reader_request_schema')
        require(base.resolve(strict=True) == base and actor.resolve(strict=True) == actor and
                actor.is_relative_to(base) and q['memory_bytes'] == 8*1024**3 and
                q['maximum_output_bytes'] == 12*1024**3 and
                q['minimum_free_bytes'] >= 32*1024**3 and
                0 < q['maximum_wall_seconds'] <= 21600 and
                file_record(Path(__file__))['sha256'] == q['worker_sha256'],
                'core_reader_limits_or_worker_changed')
        api, kernel = _kernel()
        whole = api.create_job(None, 'Local\\TimeLearner-CoreReader-'+q['job_id'])
        api.check(whole)
        limits = api.Limits()
        limits.basic.flags = 0x2000 | 0x200 | 0x8 | 0x20
        limits.basic.processes = 32
        limits.basic.priority = 0x4000
        limits.job_memory = q['memory_bytes']
        api.check(api.set_job(whole, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        api.check(api.assign(whole, kernel.GetCurrentProcess()))
        memory = api.Memory()
        memory.length = ctypes.sizeof(memory)
        api.check(api.memory_status(ctypes.byref(memory)))
        require(memory.available_physical >= q['memory_bytes']+3*1024**3 and
                shutil.disk_usage(base).free >= q['minimum_free_bytes']+q['maximum_output_bytes'],
                'core_reader_memory_or_disk_admission')
        write('owner.json', dict(pid=os.getpid(), **api.identity(kernel.GetCurrentProcess())))
        write('limits-readback.json', api.limits(whole))
        before = _source_snapshot(actor, q['actor_commit'])
        archive, data2 = Path(q['archive_root']), Path(q['data2_root'])
        require(file_record(archive/'archive.root.json')['sha256'] == q['archive_marker_sha256'],
                'core_reader_archive_marker_changed')
        source = resolve(q['catalogue'], archive, data_root=data2)
        require(source.read_bytes() == (archive/q['catalogue_relative_path']).read_bytes(),
                'core_reader_named_catalogue_changed')
        catalogue = load(source)
        contract = corpus_contract(q, catalogue)
        cases = contract['cases']
        (output/'package').mkdir()
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
        for name in ('bundle.json', 'primary.tar.xz'):
            source = resolve(catalogue['objects'][name], archive, data_root=data2)
            shutil.copyfile(source, output/'package'/name)
            copied = file_record(output/'package'/name)
            require((copied['size'], copied['sha256']) ==
                    (catalogue['objects'][name]['bytes'], catalogue['objects'][name]['sha256']),
                    'core_reader_primary_copy_changed')
        write('progress-restore.json', dict(phase='restore-all-primary', expected_members=catalogue['members']))
        restoration = restore_native_bundle(output/'package/bundle.json', output/'restored',
                                             compatibility=RETAIN_ALIASES)
        require(restoration['archive_members_verified'] == catalogue['members'] == contract['primary_members'],
                'core_reader_incomplete_primary')
        write('restoration.json', restoration)
        bundle_record = file_record(output/'package/bundle.json')
        plans = []
        mapping = {}
        for case in cases:
            for phase in case['phases']:
                guard()
                identifier = case['ID'].lower()+'-'+phase['phase'].lower()
                original = PureWindowsPath(phase['native_execution']['path'])
                prefix = original.parent.relative_to(PureWindowsPath('D:/Projects/TimeLearnerWorker')).as_posix()
                require(prefix.startswith('jobs/') and '..' not in prefix.split('/'), 'core_reader_native_prefix')
                require('native_member_prefix' not in phase or phase['native_member_prefix'] == prefix,
                        'core_reader_declared_native_prefix_changed')
                native = output/'restored'/prefix
                execution = file_record(native/'execution.json')
                require(all(execution[k] == phase['native_execution'][k] for k in ('size', 'sha256')),
                        'core_reader_execution_binding_changed:'+identifier)
                job = load(native/'job.json')
                model = job['source_model_data']['configuration']['model']
                require(model['branch'] is (phase['topology'] == 'Branch') and
                        model['normalization'] == {'Ns': 'N0', 'Rs': 'N1'}[phase['normalization']] and
                        model['frequency_hz'] == phase['frequency_hz'] == 2000,
                        'core_reader_effective_model_changed:'+identifier)
                process_record = file_record(native.parent/'process-result.json')
                require(all(process_record[k] == phase['process_result'][k] for k in ('size', 'sha256')),
                        'core_reader_original_process_binding_changed:'+identifier)
                process = load(native.parent/'process-result.json')
                require(process['execution'] == 'completed' and process['all_processes_closed'] is True,
                        'core_reader_original_process_incomplete:'+identifier)
                mapping[identifier] = (case, phase, native)
                plans.append(dict(id=identifier,
                    scale_group=contract['group_by_phase'][(case['ID'], phase['phase'])], title_mode='pattern',
                    native_directory=str(native), bundle=bundle_record,
                    primary=catalogue['objects']['primary.tar.xz'], primary_member_prefix=prefix,
                    source_catalog=dict(relative_path=q['catalogue_relative_path'],
                        bytes=q['catalogue']['bytes'], sha256=q['catalogue']['sha256']),
                    context_title=case['ID']+' · '+phase['phase']))
        require(len(mapping) == len(plans) == contract['phase_count'], 'core_reader_duplicate_phase')
        write('gallery-plan.json', dict(kind='timelearner_closed_physical_gallery_plan',
                                        schema_version=1, cases=plans))
        prepared = prepare(output/'gallery-plan.json', output/'prepared')
        require(prepared['observations'] == contract['observations'], 'core_reader_observation_count')
        results = []
        for identifier, (case, phase, native) in mapping.items():
            guard()
            audit = load(output/'prepared/audits'/(identifier+'.json'))
            metrics = audit['metrics']
            require(audit['frozen_model_verified'] and metrics['model_revision'] == phase['model_revision'] and
                    metrics['effective_threshold'] == phase['threshold'] and len(metrics['trials']) == 8 and
                    all(metrics['pooled_counts'][k] == phase['counts'][k] for k in ('TP', 'FP', 'FN', 'TN')),
                    'core_reader_independent_result_differs:'+identifier)
            spec, observations = load_physical_model_data_evaluation(native/'evaluation.json')
            results.append(dict(id=identifier, case_id=case['ID'], phase=phase['phase'],
                counts=metrics['pooled_counts'], model_revision=metrics['model_revision'],
                threshold=metrics['effective_threshold'], original_training_outcome=case['training_outcome'],
                timing=summarize_trial_timing(spec, observations, metrics)))
        reader = write('independent-reader.json', dict(execution='completed', validity='valid',
            cases=results, primary_members_verified=contract['primary_members'],
            complete_observations=contract['observations'],
            all_original_counts_match=True, actual_event_timing_checked=True,
            original_process_ownership_reattested=False, new_Native_calls=0, scientific_verdict=None))
        sources = load(output/'prepared/sources.json')
        publications = []
        (output/'by-model').mkdir()
        for case in contract['groups']:
            guard()
            slug = case['ID'].lower()
            group = output/'by-model'/slug
            group.mkdir()
            trials = [r for r in sources['trials'] if r['case_id'] == slug]
            require(len(trials) == 8*len(case['phases']), 'core_reader_model_trial_set:'+slug)
            write(Path('by-model')/slug/'sources.json', dict(sources, trials=trials))
            members = {'prepared/sources.json': group/'sources.json'}
            for trial in trials:
                members['prepared/'+trial['observation']['path']] = output/'prepared'/trial['observation']['path']
            for phase in case['phases']:
                name = case['source_case_id'].lower()+'-'+phase['phase'].lower()+'.json'
                members['prepared/audits/'+name] = output/'prepared/audits'/name
            create_native_bundle(members, group/'primary', dictionary_bytes=8*1024**2,
                                 deduplicate_content=True)
            objects = {}
            for name in ('bundle.json', 'primary.tar.xz'):
                require(shutil.disk_usage(data2).free >= 32*1024**3+(group/'primary'/name).stat().st_size,
                        'core_reader_external_output_admission')
                objects[name] = store_data2(group/'primary'/name, data2)
                resolve(objects[name], archive, data_root=data2)
            require(len({p['model_revision'] for p in case['phases']}) == 1 and
                    len({p['threshold'] for p in case['phases']}) == 1,
                    'core_reader_confirmation_Test_model_or_threshold_mismatch')
            publication = dict(kind='timelearner_prepared_scientific_gallery_primary', schema_version=1,
                source_catalogue=q['catalogue'], objects=objects, observations=len(trials),
                model_revision=case['phases'][0]['model_revision'], threshold=case['phases'][0]['threshold'],
                original_training_outcome=case['training_outcome'], case_id=case['ID'],
                figures_rendered=False, manual_visual_QA_complete=False, new_Native_calls=0, scientific_verdict=None)
            write(Path('by-model')/slug/'catalogue.json', publication)
            require(shutil.disk_usage(archive).free >= 8*1024**3+1024**2,
                    'core_reader_catalogue_disk_floor')
            reference = store(group/'catalogue.json', archive)
            relative = ('experiments/2026-12-03/Win14-'+contract['publication_prefix']+'-'+slug+
                        '-prepared-20261203.json')
            named = archive/relative
            with named.open('xb') as stream:
                stream.write((group/'catalogue.json').read_bytes())
            require(file_record(named)['sha256'] == reference['sha256'], 'core_reader_named_prepared_changed')
            publications.append(dict(case_id=case['ID'], catalogue=reference, relative_path=relative,
                                     observations=len(trials), objects=objects))
        require(_source_snapshot(actor, q['actor_commit']) == before, 'core_reader_actor_changed')
        guard()
        write('terminal.json', dict(execution='completed', validity='valid', reader=reader,
            complete_observations=contract['observations'], phases=contract['phase_count'],
            prepared_model_packages=publications,
            actual_job_limits=api.limits(whole), figures_rendered=False,
            manual_visual_QA_complete=False, new_Native_calls=0, scientific_verdict=None))
    except BaseException as error:
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(),
                                  monitor_errors=errors, new_Native_calls=0))
        raise
    finally:
        done.set()
        if thread is not None:
            thread.join(timeout=12)
        log.flush()
    return output/'terminal.json'
