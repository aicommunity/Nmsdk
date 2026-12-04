"""Independently restore/score matched primary and build archive-bound figures.

No simulator or Train runs here. Byte restoration, portable consistency and
visual review are separate claims. All derived outputs remain external caches.
"""
from pathlib import Path, PurePosixPath
import json
import os
import shutil
import sys
import threading
import time
import traceback


def archived_training_source(restored, catalogue):
    """Resolve the actual Train role through archived evaluation controls.

    Physical graphs can coincide between roles. A model hash alone cannot
    identify the controller; follow the original source path and verify bytes.
    """
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
    producer = load(restored/'producer/request.json')
    revisions = {p['source_model_revision'] for p in catalogue['evaluation']['phases'].values()}
    require(len(revisions) == 1, 'matched_reader_source_revisions_disagree')
    candidates = []
    for path in (restored/'controls').glob('*/request.json'):
        value = load(path)
        if (value.get('kind') == 'timelearner_matched_full_physical_archive_evaluation_job' and
                value.get('primary_output') == producer['roots']['evaluation-output'] and
                value.get('source_model_revision') in revisions):
            candidates.append(value)
    require(len(candidates) == 1, 'matched_reader_evaluation_control_ambiguous')
    evaluation = candidates[0]
    origin = evaluation['source']['model_archive']
    relative = PurePosixPath(origin['path']).relative_to(PurePosixPath(producer['roots']['training-output']))
    require(relative.is_absolute() is False and '..' not in relative.parts, 'matched_reader_source_path')
    archive_path = restored/'training-output'/relative
    actual = file_record(archive_path)
    require((actual['size'], actual['sha256']) == (origin['size'], origin['sha256']), 'matched_reader_source_archive_bytes')
    archive = load(archive_path); identity = archive['graph']['identity']
    declaration_path = archive_path.parent/'declaration.json'; declaration = load(declaration_path)
    final_identity = load(archive_path.parent/'final-neuron-identity.json')
    require(identity['valid'] and identity['sha256'] == canonical_model_sha256(identity['model']) and
            final_identity['valid'] and identity['sha256'] == final_identity['sha256'] ==
            canonical_model_sha256(final_identity['model']) == evaluation['source_model_revision'],
            'matched_reader_source_model_identity')
    require(declaration['role'] in ('ordinary_legacy_dispatch', 'native_service') and
            declaration['native_training_started'] is False and declaration['stimulus_emitted_before_declaration'] is False,
            'matched_reader_training_role')
    result_path = archive_path.parent/'result.json'
    if result_path.exists():
        result = load(result_path)
        require(result['role'] == declaration['role'] and result['physical_model_revision'] == identity['sha256'] and
                result['controller_version_property'] == declaration['controller_version_property'],
                'matched_reader_final_training_result_mismatch')
    return dict(role=declaration['role'], source_model_revision=identity['sha256'],
                declaration_archive_member=declaration_path.relative_to(restored).as_posix(),
                result_archive_member=result_path.relative_to(restored).as_posix() if result_path.exists() else None,
                final_training_result_available=result_path.exists(),
                model_archive_member=archive_path.relative_to(restored).as_posix(),
                controller_version_property=declaration['controller_version_property'])


def run(request):
    C = Path(request).resolve(strict=True).parent; q = json.loads((C/'request.json').read_bytes())
    B, A, D, AR = map(Path, (q[k] for k in ('base', 'actor', 'data', 'archive')))
    O = B/'readbacks'/q['job_id']; W = D/'workspaces/matched-independent-reader'/q['job_id']
    L = Path(q['local_output']); cache = D/'cache/timelearner'/q['job_id']
    if any(p.exists() for p in (O, W, L, cache)): raise ValueError('matched_reader_output_exists')
    O.mkdir(); W.mkdir(parents=True); L.mkdir(parents=True)
    log = (O/'worker.log').open('x', encoding='utf8', buffering=1); sys.stdout = sys.stderr = log
    sys.dont_write_bytecode = True; sys.path.insert(0, str(A))
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, coalesce_resource_requests
    from Scripts.StructTrain.TimeLearner.external_archive import resolve, materialize, store_data2, _data_root
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle, RETAIN_ALIASES
    from Scripts.StructTrain.TimeLearner.recognition_metrics import score_physical_archive_evaluation
    from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
    from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render, physical_trial_title
    pool = disk = lease = dl = thread = None; stop = threading.Event(); errors = []; begun = time.monotonic()
    def write(name, value): return write_json_record(O/name, value, output_root=O)
    def guard():
        require(not errors and time.monotonic()-begun < 7200 and not (C/'cancel.request').exists(), 'matched_reader_cancel_wall_or_monitor')
        require(shutil.disk_usage(B).free >= int(1.5*1024**3) and _allocated_output_bytes(O) <= 32*1024**2
                and _allocated_output_bytes(L) <= 224*1024**2, 'matched_reader_local_bound')
        require(shutil.disk_usage(D).free >= 32*1024**3 and _allocated_output_bytes(W) <= 2*1024**3, 'matched_reader_shared_bound')
        if lease: pool.heartbeat(lease['token'], ttl_seconds=1200)
        if dl: disk.heartbeat(dl['token'], ttl_seconds=1200)
    try:
        require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'], 'matched_reader_worker_changed')
        require(shutil.disk_usage(B).free >= int(1.5*1024**3)+256*1024**2, 'matched_reader_local_admission')
        _data_root(D); before = _source_snapshot(A, q['actor_commit'])
        pool = Reservations.open_existing(B/'resource-reservations.sqlite3')
        disk = Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
        lease = pool.reserve(q['job_id'], coalesce_resource_requests([dict(path=str(p), access=a) for p, a in
            [(A, 'read'), (C, 'read'), (AR, 'read'), (D/'archive', 'read'), (O, 'write'), (L, 'write')]]),
            ttl_seconds=1200, demands=dict(slots=1, memory_bytes=2*1024**3, disk_bytes=256*1024**2))
        dl = disk.reserve(q['job_id'], [dict(path=str(p), access='write') for p in (W, cache)],
                          ttl_seconds=1200, demands=dict(disk_bytes=2*1024**3))
        write('reservations.json', dict(main=lease, shared=dl))
        def watch():
            while not stop.wait(10):
                try: guard()
                except BaseException as error:
                    errors.append(repr(error)); import _thread; _thread.interrupt_main(); return
        thread = threading.Thread(target=watch, daemon=True); thread.start(); guard()
        catalogue_path = resolve(q['catalogue'], AR, data_root=D); catalogue = load(catalogue_path)
        require(catalogue['kind'] == 'timelearner_matched_full_physical_model_primary', 'matched_reader_catalogue_kind')
        objects = catalogue['objects']; source = W/'source'; source.mkdir()
        for name in ('bundle.json', 'primary.tar.xz'): materialize(objects[name], source/name, AR, data_root=D)
        bundle = load(source/'bundle.json'); restored = W/'restored'
        restored_result = restore_native_bundle(source/'bundle.json', restored, compatibility=RETAIN_ALIASES)
        require(len(bundle['members']) == catalogue['members'] and bundle['expanded_bytes'] == catalogue['expanded_bytes'], 'matched_reader_inventory_mismatch')
        training_source = archived_training_source(restored, catalogue)
        require(q.get('expected_training_role', training_source['role']) == training_source['role'], 'matched_reader_expected_role')
        role_slug, role_title = {'ordinary_legacy_dispatch':('legacy', 'legacy'),
                                'native_service':('native', 'общий контроллер')}[training_source['role']]
        phase_names = ('baseline', 'confirmation', 'Test') if catalogue['evaluation']['threshold_really_confirmed'] else ('baseline', 'Test')
        require(set(catalogue['evaluation']['phases']) == set(phase_names), 'matched_reader_phase_inventory')
        rows = []; thresholds = {}; metrics = {}
        observations = L/'observations'; observations.mkdir()
        for phase in phase_names:
            root = restored/'evaluation-output'/phase/'native/matched-physical-evaluation'
            package = load(root/'physical-archive-data.json'); spec = load(root/'evaluation-spec.json')
            recorded = [load(root/t['observation']) for t in spec['trials']]
            actual = score_physical_archive_evaluation(spec, recorded, package)
            require(actual == catalogue['evaluation']['phases'][phase]['metrics'], 'matched_reader_metric_mismatch:'+phase)
            model = package['configuration']['model']
            require(type(model['branch']) is bool and model['normalization'] in ('N0', 'N1') and
                    package['neuron']['graph']['identity']['model']['nodes'][0]['parameters']['LTMembraneClassName']['data']['value'] == '',
                    'matched_reader_figure_physics_label')
            normalization = {'N0':'Ns', 'N1':'Rs'}[model['normalization']]
            topology = 'Branch' if model['branch'] else 'Classic'
            case = topology.lower()+'-'+normalization.lower()+'-'+role_slug
            metrics[phase] = actual; phase_case = case+'-'+phase.lower(); thresholds[phase_case] = actual['effective_threshold']
            by_id = {r['trial_id']:r for r in actual['trials']}
            for trial, observation in zip(spec['trials'], recorded):
                name = phase.lower()+'-'+trial['sample_id']+'.json'; original = root/trial['observation']; shutil.copyfile(original, observations/name)
                record = file_record(observations/name); require(record['sha256'] == file_record(original)['sha256'], 'matched_reader_observation_copy_changed')
                rows.append(dict(id=phase.lower()+'-'+trial['sample_id'], case_id=phase_case,
                    title=topology+' · '+normalization+' · '+role_title+' · '+phase+'\n'+physical_trial_title(observation),
                    response=by_id[trial['trial_id']]['classification'], trial_id=trial['trial_id'], sample_id=trial['sample_id'],
                    reset_policy=trial['reset_policy'], model_revision=package['model_revision'], primary=objects['primary.tar.xz'],
                    archive_member_path=original.relative_to(restored).as_posix(),
                    observation=dict(path='observations/'+name, bytes=record['size'], sha256=record['sha256'])))
            guard()
        specification = L/'sources.json'; write_json_record(specification, dict(kind='timelearner_scientific_trial_figure_sources', schema_version=1, trials=rows), output_root=L)
        soma = render(specification, L/'soma'); guard()
        lt = render(specification, L/'lt', channel_source='lt_potential', decision_thresholds=thresholds); guard()
        def portable_inventory(path):
            value = snapshot(path.parent, [path.name])
            require(not value['links'][path.name], 'matched_reader_unexpected_report_alias')
            return {name:dict(bytes=record['bytes'], sha256=record['sha256'])
                    for name, record in value['regular'][path.name].items()}
        local = portable_inventory(L); shutil.copytree(L, cache)
        def cache_inventory(): return portable_inventory(cache)
        require(cache_inventory() == local and cache_inventory() == local, 'matched_reader_report_cache_copy_changed')
        require(_source_snapshot(A, q['actor_commit']) == before, 'matched_reader_actor_changed')
        receipt = dict(kind='timelearner_matched_primary_independent_reader_and_figures', schema_version=1,
            catalogue=q['catalogue'], bundle_members=len(bundle['members']), expanded_bytes=bundle['expanded_bytes'],
            all_primary_bytes_restored=True, metrics_recomputed_equal=True, metrics=metrics, observations=len(rows),
            figure_sets=len(soma['figures'])+len(lt['figures']), cache=str(cache), cache_files=len(local),
            source_training_evidence_checked=False, training_role_and_physical_source_bound=training_source,
            visually_reviewed=False, new_Native_calls=0, new_Train=False, scientific_verdict=None)
        write('receipt.json', receipt); ref = store_data2(O/'receipt.json', D)
        write('terminal.json', dict(execution='completed', validity='complete_independent_primary_reader_and_figures',
            receipt=ref, figures=receipt['figure_sets'], observations=len(rows), visually_reviewed=False, new_Native_calls=0, scientific_verdict=None))
    except BaseException as error:
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(), no_automatic_Native_retry=True, new_Native_calls=0)); raise
    finally:
        stop.set()
        if thread: thread.join(timeout=15)
        if dl: disk.release(dl['token'], note='Independent primary reader/renderer ended; no Native')
        if lease: pool.release(lease['token'], note='Independent primary reader/renderer ended; source retained')


if __name__ == '__main__': run(sys.argv[1])
