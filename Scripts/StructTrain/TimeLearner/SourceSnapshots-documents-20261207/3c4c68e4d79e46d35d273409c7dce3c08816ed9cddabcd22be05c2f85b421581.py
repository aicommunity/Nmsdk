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


def archived_DATA4_training_source(restored, producer, evaluation):
    """Rebind original source roles to restored members, retaining old paths."""
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    names = ('physical_DATA', 'training_job', 'training_execution', 'training_process', 'training_audit')
    require(set(evaluation['source']) == set(names), 'matched_reader_DATA4_source_roles')
    originals = {k: PurePosixPath(evaluation['source'][k]['path']) for k in names}
    train_root = PurePosixPath(producer['roots']['original-training-output'])
    control_root = PurePosixPath(producer['base'])/'requests'
    paths = {}
    for key in names:
        root = control_root if key == 'training_audit' else train_root
        prefix = 'controls' if key == 'training_audit' else 'original-training-output'
        relative = originals[key].relative_to(root)
        require(not relative.is_absolute() and '..' not in relative.parts, 'matched_reader_DATA4_source_path')
        path = restored/prefix/relative; record = file_record(path); expected = evaluation['source'][key]
        require((record['size'], record['sha256']) == (expected['size'], expected['sha256']),
                'matched_reader_DATA4_original_source_bytes:'+key)
        paths[key] = path
    data, job, execution, process, reader = (load(paths[k]) for k in names)
    physical = audit_physical_model_data(data, frozen=False)
    require(data['schema_version'] == 4 and
            data['source_boundary']['kind'] == 'timelearner_closed_physical_snapshot' and
            job['sha256'] == digest({k:v for k,v in job.items() if k != 'sha256'}) and
            execution['sha256'] == digest({k:v for k,v in execution.items() if k != 'sha256'}) and
            execution['job_sha256'] == job['sha256'] and execution['execution'] == 'completed' and
            process['execution'] == 'completed' and process['all_processes_closed'] is True and
            process['runtime_provenance'] == 'loaded_files_captured', 'matched_reader_DATA4_source_scope')
    require(reader['kind'] == 'timelearner_closed_training_audit_result' and reader['schema_version'] == 2 and
            reader['execution'] == 'completed' and reader['source_and_primary_unchanged'] is True and
            reader['new_Train'] is False and reader['new_Native_calls'] == 0 and
            PurePosixPath(reader['source_case']) == originals['physical_DATA'].parent.parent and
            reader['execution_file_sha256'] == evaluation['source']['training_execution']['sha256'],
            'matched_reader_DATA4_prior_full_reader_binding')
    audit = reader['production_audit']
    require(audit['training_outcome'] == execution['training_outcome'] and
            audit['completed_boundary'] == execution['completed_boundary'] and
            audit['training_audit']['model_revision'] == execution['model_revision'] ==
                data['model_revision'] == evaluation['source_model_revision'] and
            data['configuration'] == job['configuration'], 'matched_reader_DATA4_model_or_history_changed')
    for key, name in [('physical_DATA', originals['physical_DATA'].name), ('package', execution['package_path'])]:
        artifacts = [r for r in execution['artifacts'] if r['path'] == name]
        require(len(artifacts) == 1, 'matched_reader_DATA4_native_artifact_missing')
        path = paths['training_execution'].parent/name
        require(path.parent == paths['training_execution'].parent, 'matched_reader_DATA4_native_artifact_path')
        record = file_record(path)
        require((record['size'], record['sha256']) == (artifacts[0]['bytes'], artifacts[0]['sha256']),
                'matched_reader_DATA4_native_artifact_bytes:'+key)
        if key == 'package':
            require(record['sha256'] == reader['package_file_sha256'], 'matched_reader_DATA4_package_reader_mismatch')
    return dict(role='native_service', source_layout='native_physical_DATA4',
        source_model_revision=data['model_revision'], physical_audit=physical,
        model_archive_member=paths['physical_DATA'].relative_to(restored).as_posix(),
        original_training_outcome=execution['training_outcome'], completed_boundary=execution['completed_boundary'],
        source_Train_repeated=False, original_process_ownership_reattested=False,
        prior_full_training_reader_bytes_bound=True, full_training_audit_recomputed_here=False,
        training_certificate_transferred=False)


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
    if evaluation.get('source_layout') == 'native_physical_DATA4':
        return archived_DATA4_training_source(restored, producer, evaluation)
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


def stable_archived_training_source(restored, catalogue):
    """Require matching strict reads of this job's closed restored copies."""
    from Scripts.StructTrain.TimeLearner.native_evidence import require
    previous = None; attempts = []
    for attempt in range(5):
        try:
            value = archived_training_source(restored, catalogue)
        except RuntimeError as error:
            if not str(error).startswith('file changed during provenance capture: '):
                raise
            attempts.append(dict(attempt=attempt+1, strict_capture_error=repr(error)))
        else:
            attempts.append(dict(attempt=attempt+1, strict_capture_complete=True))
            if previous is not None:
                require(value == previous, 'matched_reader_restored_training_source_changed')
                return value, attempts
            previous = value
        if attempt < 4:
            time.sleep(1)
    raise RuntimeError('matched_reader_restored_source_stability_unresolved:'+json.dumps(attempts))


def run(request):
    C = Path(request).resolve(strict=True).parent; q = json.loads((C/'request.json').read_bytes())
    B, A, D, AR = map(Path, (q[k] for k in ('base', 'actor', 'data', 'archive')))
    O = B/'readbacks'/q['job_id']; W = D/'workspaces/matched-independent-reader'/q['job_id']
    L = Path(q['local_output']); cache = D/'cache/timelearner'/q['job_id']
    local_limit = q.get('maximum_local_bytes', 224*1024**2)
    if type(local_limit) is not int or not 64*1024**2 <= local_limit <= 224*1024**2:
        raise ValueError('matched_reader_local_budget_invalid')
    prior = q.get('reuse_closed_restoration')
    if prior is not None and (type(prior) is not str or PurePosixPath(prior).name != prior or prior in ('.', '..')):
        raise ValueError('matched_reader_reuse_job_name')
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
                and _allocated_output_bytes(L) <= local_limit, 'matched_reader_local_bound')
        require(shutil.disk_usage(D).free >= 32*1024**3 and _allocated_output_bytes(W) <= 2*1024**3, 'matched_reader_shared_bound')
        if lease: pool.heartbeat(lease['token'], ttl_seconds=1200)
        if dl: disk.heartbeat(dl['token'], ttl_seconds=1200)
    try:
        require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'], 'matched_reader_worker_changed')
        require(shutil.disk_usage(B).free >= int(1.5*1024**3)+local_limit+32*1024**2, 'matched_reader_local_admission')
        _data_root(D); before = _source_snapshot(A, q['actor_commit'])
        pool = Reservations.open_existing(B/'resource-reservations.sqlite3')
        disk = Reservations.open_existing(q.get('data_registry', B/'resource-reservations-disk2tb.sqlite3'))
        resources = [dict(path=str(p), access=a) for p, a in
            [(A, 'read'), (C, 'read'), (AR, 'read'), (D/'archive', 'read'), (O, 'write'), (L, 'write')]]
        if prior is not None:
            resources.append(dict(path=str(D/'workspaces/matched-independent-reader'/prior/'restored'), access='read'))
        lease = pool.reserve(q['job_id'], coalesce_resource_requests(resources),
            ttl_seconds=1200, demands=dict(slots=1, memory_bytes=2*1024**3, disk_bytes=local_limit+32*1024**2))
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
        prior = q.get('reuse_closed_restoration')
        if prior is None:
            restored_result = restore_native_bundle(source/'bundle.json', restored, compatibility=RETAIN_ALIASES)
        else:
            import subprocess
            from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
            require(type(prior) is str and PurePosixPath(prior).name == prior and prior not in ('.', '..'),
                    'matched_reader_reuse_job_name')
            old = load(B/'requests'/prior/'request.json')
            require(old['catalogue'] == q['catalogue'] and
                    old['base'] == str(B) and prior != q['job_id'], 'matched_reader_reuse_source_identity')
            state = subprocess.check_output(['systemctl', '--user', 'show', 'tl-'+prior+'.service',
                                             '-p', 'MainPID', '-p', 'ActiveState'], text=True)
            require('MainPID=0\n' in state and 'ActiveState=active\n' not in state,
                    'matched_reader_reuse_producer_live')
            restored = D/'workspaces/matched-independent-reader'/prior/'restored'
            require(restored.resolve(strict=True) == restored and not restored.is_symlink(),
                    'matched_reader_reuse_restoration_alias')
            declarations = [dict(root=str(restored), relative_path=n, expected_bytes=r['bytes'],
                                 expected_sha256=r['sha256']) for n, r in bundle['members'].items()]
            verify_closed_namespace(restored, declarations, {})
            restored_result = dict(kind='complete_existing_restoration_rehashed',
                archive_members_verified=len(declarations), restored=str(restored),
                source_archive_modified=False, restoration_repeated=False, scientific_verdict=None)
        require(len(bundle['members']) == catalogue['members'] and bundle['expanded_bytes'] == catalogue['expanded_bytes'], 'matched_reader_inventory_mismatch')
        training_source, source_reads = stable_archived_training_source(restored, catalogue)
        write('restoration-and-source-readback.json', dict(restoration=restored_result, strict_reads=source_reads))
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
            nodes = package['neuron']['graph']['identity']['model']['nodes']
            has_LT = any(n['path'] == '$.LTMembrane' for n in nodes)
            require(type(model['branch']) is bool and model['normalization'] in ('N0', 'N1') and
                    has_LT == q.get('expected_additional_LT', False) and
                    bool(nodes[0]['parameters']['LTMembraneClassName']['data']['value']) == has_LT,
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
                    title=topology+' · '+normalization+' · '+role_title+
                        (' · '+q['physical_profile_label'] if q.get('physical_profile_label') else '')+
                        ' · '+phase+'\n'+physical_trial_title(observation),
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
        local = portable_inventory(L)
        from Scripts.StructTrain.TimeLearner.report_cache import publish
        cache_receipt = publish(L, cache, D, entries=list(local),
            indexes=[name for name in local if name.endswith('index.html')], maximum_bytes=local_limit)
        require(_source_snapshot(A, q['actor_commit']) == before, 'matched_reader_actor_changed')
        receipt = dict(kind='timelearner_matched_primary_independent_reader_and_figures', schema_version=1,
            catalogue=q['catalogue'], bundle_members=len(bundle['members']), expanded_bytes=bundle['expanded_bytes'],
            all_primary_bytes_restored=True, metrics_recomputed_equal=True, metrics=metrics, observations=len(rows),
            figure_sets=len(soma['figures'])+len(lt['figures']), cache=str(cache), cache_files=len(local),
            cache_receipt=cache_receipt, report_local_link_closure_checked=True,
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
