"""Real Same-Matrix probes of full legacy/native physical archives.

No Train is launched. The original source graph is imported in each contained
phase. Shared native observations, strict metrics and the production midgap
rule are used; a physical snapshot never becomes a training certificate.
"""
from pathlib import Path
import json
import os
import shutil
import sys
import threading
import time
import traceback


def phase_wall_budget(request):
    """Keep the old default; longer frozen evaluations require an explicit budget."""
    from Scripts.StructTrain.TimeLearner.native_evidence import require
    seconds = request.get('maximum_phase_wall_seconds', 2160)
    require(type(seconds) is int and 0 < seconds <= 7200,
            'matched_evaluation_phase_wall_budget')
    total = request['maximum_wall_seconds']
    require(type(total) is int and total >= 3*seconds+60,
            'matched_evaluation_phase_wall_exceeds_controller_budget')
    return seconds


def evaluation_source(request):
    """Read the actual archived graph; DATA4 never becomes a learned state."""
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    layout = request.get('source_layout', 'four_archived_components')
    if layout == 'four_archived_components':
        names = ('model_archive', 'dataset', 'configuration', 'raw_final_state')
        sources = {key: Path(request['source'][key]['path']) for key in names}
        require(all(file_record(p) == request['source'][key] for key, p in sources.items()),
                'matched_evaluation_source_changed')
        archive, dataset, configuration, final = (load(sources[key]) for key in names)
        return sources, archive, dataset, configuration, final['lengths'], None
    require(layout == 'native_physical_DATA4', 'matched_evaluation_unknown_source_layout')
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    names = ('physical_DATA', 'training_job', 'training_execution', 'training_process', 'training_audit')
    require(set(request['source']) == set(names), 'matched_evaluation_DATA4_source_roles')
    sources = {key: Path(request['source'][key]['path']) for key in names}
    require(all(file_record(p) == request['source'][key] for key, p in sources.items()),
            'matched_evaluation_DATA4_source_bytes_changed')
    data, job, execution, process, reader = (load(sources[key]) for key in names)
    physical = audit_physical_model_data(data, frozen=False)
    require(data['schema_version'] == 4 and
            data['source_boundary']['kind'] == 'timelearner_closed_physical_snapshot' and
            job['sha256'] == digest({k: v for k, v in job.items() if k != 'sha256'}) and
            execution['sha256'] == digest({k: v for k, v in execution.items() if k != 'sha256'}) and
            execution['job_sha256'] == job['sha256'] and execution['execution'] == 'completed' and
            process['execution'] == 'completed' and process['all_processes_closed'] is True and
            process['runtime_provenance'] == 'loaded_files_captured',
            'matched_evaluation_DATA4_native_source_scope')
    require(reader['kind'] == 'timelearner_closed_training_audit_result' and reader['schema_version'] == 2 and
            reader['execution'] == 'completed' and reader['source_and_primary_unchanged'] is True and
            reader['new_Train'] is False and reader['new_Native_calls'] == 0 and
            Path(reader['source_case']) == sources['physical_DATA'].parent.parent and
            reader['execution_file_sha256'] == request['source']['training_execution']['sha256'],
            'matched_evaluation_DATA4_full_history_reader_binding')
    audited = reader['production_audit']
    require(audited['training_outcome'] == execution['training_outcome'] and
            audited['completed_boundary'] == execution['completed_boundary'] and
            audited['training_audit']['model_revision'] == execution['model_revision'] ==
                data['model_revision'] == request['source_model_revision'] and
            data['configuration'] == job['configuration'],
            'matched_evaluation_DATA4_history_or_model_changed')
    record = request['source']['physical_DATA']
    matches = [r for r in execution['artifacts'] if r['path'] == sources['physical_DATA'].name]
    require(len(matches) == 1 and matches[0]['bytes'] == record['size'] and
            matches[0]['sha256'] == record['sha256'], 'matched_evaluation_DATA4_not_original_native_artifact')
    packages = [r for r in execution['artifacts'] if r['path'] == execution['package_path']]
    require(len(packages) == 1 and packages[0]['sha256'] == reader['package_file_sha256'],
            'matched_evaluation_DATA4_original_training_package_mismatch')
    positions = [item['length'] for item in data['parameters']]
    require(len(positions) == len(data['configuration']['model']['inputs']) == 4,
            'matched_evaluation_DATA4_attachment_dimensions')
    proof = dict(kind='timelearner_native_DATA4_frozen_evaluation_source_binding', schema_version=1,
        source=request['source'], model_revision=data['model_revision'], physical_audit=physical,
        original_training_outcome=execution['training_outcome'], completed_boundary=execution['completed_boundary'],
        attachment_positions=positions, native_artifact_bound_to_execution=True,
        full_history_audit_bound=True, training_certificate_transferred=False,
        source_process_ownership_reattested=False, scientific_verdict=None)
    return sources, data['neuron'], data['dataset'], data['configuration'], positions, proof


def run(request):
    C = Path(request).resolve(strict=True).parent
    q = json.loads((C/'request.json').read_bytes())
    phase_wall_seconds = phase_wall_budget(q)
    B, A, S, W = map(Path, (q[k] for k in ('base', 'actor', 'sdk_source', 'primary_output')))
    O = B/'readbacks'/q['job_id']
    if O.exists() or W.exists():
        raise ValueError('matched_physical_evaluation_output_exists')
    O.mkdir(); W.mkdir(parents=True)
    log = (O/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(A))
    from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations, coalesce_resource_requests
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate, supported_specification
    from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
    from Scripts.StructTrain.TimeLearner.recognition_metrics import score_physical_archive_evaluation
    from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import midgap_from_rows, CRITERION, RULE
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require, number
    pool = disk = lease = dl = thread = None
    stop = threading.Event(); errors = []; groups = []; begun = time.monotonic()

    def write(name, value):
        return write_json_record(O/name, value, output_root=O)

    def guard():
        require(not errors and not (C/'cancel.request').exists() and
                time.monotonic()-begun < q['maximum_wall_seconds'], 'matched_evaluation_cancel_wall_or_monitor')
        require(shutil.disk_usage(B).free >= q['minimum_metadata_free_bytes'] and
                _allocated_output_bytes(O) <= 32*1024**2, 'matched_evaluation_metadata_bound')
        require(shutil.disk_usage(W).free >= 32*1024**3 and
                _allocated_output_bytes(W) <= q['maximum_primary_bytes'], 'matched_evaluation_primary_bound')
        if lease: pool.heartbeat(lease['token'], ttl_seconds=1200)
        if dl: disk.heartbeat(dl['token'], ttl_seconds=1200)

    try:
        require(file_record(C/'worker.py')['sha256'] == q['worker_sha256'] and
                file_record(C/'controller.py')['sha256'] == q['controller_sha256'], 'matched_evaluation_controls_changed')
        runtime_path = Path(q['runtime_manifest']['path'])
        require(file_record(runtime_path) == q['runtime_manifest'], 'matched_evaluation_runtime_manifest_changed')
        runtime = load(runtime_path); verify_runtime(runtime)
        require(source_closure(S) == runtime['source_closure'], 'matched_evaluation_runtime_source_mismatch')
        scope = q.get('runtime_scope', 'additional_fixture')
        if scope == 'additional_fixture':
            require(runtime.get('evaluation_fixture_Git') == q['evaluation_fixture_Git'],
                    'matched_evaluation_additional_fixture_mismatch')
        elif scope == 'full_sdk':
            fixture = q['evaluation_fixture_Git']
            require(fixture['path'] == 'Tests/Integration/Libraries/Test_PulseLib_MatchedPhysicalEvaluation.cpp' and
                    fixture['commit'] == q['sdk_root_commit'] == runtime['source_closure']['root']['head'] and
                    file_record(S/fixture['path'])['sha256'] == fixture['sha256'],
                    'matched_evaluation_full_SDK_fixture_mismatch')
        else:
            require(False, 'matched_evaluation_runtime_scope')
        source_before = _source_snapshot(S, q['sdk_root_commit'])
        actor_before = _source_snapshot(A, q['actor_commit'])
        sources, source_archive, snapshot, configuration, positions, source_binding = evaluation_source(q)
        require(source_archive['graph']['identity']['sha256'] == q['source_model_revision'] and
                len(q['trials']) == 8 and len({t['sample_id'] for t in q['trials']}) == 8 and
                sum(t['label'] == 'target' for t in q['trials']) == 1, 'matched_evaluation_source_or_design')
        require(shutil.disk_usage(W).free >= 32*1024**3+q['maximum_primary_bytes'], 'matched_evaluation_initial_capacity')
        pool = Reservations.open_existing(B/'resource-reservations.sqlite3')
        same = Path(q['primary_registry']).resolve(strict=True) == (B/'resource-reservations.sqlite3').resolve(strict=True)
        resources = [dict(path=str(p), access=a) for p, a in
            [(A, 'read'), (S, 'read'), (C, 'read'), (Path(runtime['executable']['path']).parent, 'read'), (O, 'write')]]
        resources += [dict(path=str(p.parent), access='read') for p in sources.values()]
        if same: resources.append(dict(path=str(W), access='write'))
        lease = pool.reserve(q['job_id'], coalesce_resource_requests(resources), ttl_seconds=1200,
            demands=dict(slots=1, memory_bytes=5*1024**3,
                         disk_bytes=32*1024**2+(q['maximum_primary_bytes'] if same else 0)))
        if not same:
            disk = Reservations.open_existing(q['primary_registry'])
            dl = disk.reserve(q['job_id'], [dict(path=str(W), access='write')], ttl_seconds=1200,
                              demands=dict(disk_bytes=q['maximum_primary_bytes']))
        write('reservations.json', dict(main=lease, primary=dl))
        write('owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))
        if source_binding is not None:
            write('actual-native-source-binding.json', source_binding)
            archive_input = W/'source-model-archive.json'; dataset_input = W/'source-dataset-snapshot.json'
            write_json_record(archive_input, source_archive, output_root=W)
            write_json_record(dataset_input, snapshot, output_root=W)
        else:
            archive_input, dataset_input = sources['model_archive'], sources['dataset']

        def watch():
            while not stop.wait(10):
                try: guard()
                except BaseException as error:
                    errors.append(repr(error))
                    for group in groups:
                        cancel = group/'cancel.request'
                        if group.is_dir() and not cancel.exists(): cancel.write_text('owned evaluation monitor: '+repr(error), 'utf8')
                    return
        thread = threading.Thread(target=watch, daemon=True); thread.start()
        phases = {}

        def phase(name, threshold):
            guard(); run_id = q['job_id']+'/'+name
            design = dict(kind='matched_full_physical_archive_evaluation', schema_version=1, run_id=run_id,
                source_model_revision=q['source_model_revision'], configuration=configuration,
                attachment_positions=positions, trials=q['trials'], duration=2., threshold=threshold)
            design_path = W/(name+'-input.json'); write_json_record(design_path, design, output_root=W)
            inputs = [('matched-physical-evaluation-input.json', design_path),
                      ('source-model-archive.json', archive_input), ('source-dataset-snapshot.json', dataset_input)]
            spec = dict(kind='timelearner_native_test_gate', schema_version=6, runtime_manifest=str(runtime_path),
                source_root=str(S), expected_test_ids=['TimeLearnerMatchedPhysicalEvaluation.FrozenMatrix'],
                maximum_wall_seconds=phase_wall_seconds, asan_options='', cooperative_runtime_capture=True,
                process_limits=dict(memory_bytes=4*1024**3, tasks=64),
                data_inputs=[dict(name=label, path=str(path), bytes=file_record(path)['size'],
                                 sha256=file_record(path)['sha256']) for label, path in inputs],
                artifact_directories={key:'artifact-'+str(i) for i, key in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
            require(supported_specification(spec), 'matched_evaluation_native_specification')
            spec_path = W/(name+'-native-specification.json'); write_json_record(spec_path, spec, output_root=W)
            output = W/name; groups.append(output/'process/contained')
            gate = run_native_gate(spec_path, output); write(name+'-native-result.json', gate)
            require(inspect(groups[-1])['all_processes_closed'] and gate['validity'] == 'valid' and
                    gate['assertion_status'] == 'passed' and gate['inventory']['expected'] == gate['inventory']['observed'] == 1,
                    'matched_evaluation_native_observations_incomplete:'+name)
            primary = output/'native/matched-physical-evaluation'; package = load(primary/'physical-archive-data.json')
            records = load(primary/'result.json'); observations = [load(primary/file) for file in records['observations']]
            expected = [dict(trial_id=run_id+'/'+t['sample_id'], sample_id=t['sample_id'], label=t['label'],
                pattern_hash=digest(t['pattern_isi']), reset_policy='reset_per_trial', presentation_index=i,
                duration=2., observation=t['sample_id']+'.json') for i, t in enumerate(q['trials'])]
            evaluation = dict(kind='timelearner_physical_archive_evaluation_spec', schema_version=1, run_id=run_id,
                model_revision=package['model_revision'], coverage_policy='per_trial_windows', criterion=CRITERION,
                trials=expected, data_only=True, source_boundary=package['source_boundary'])
            write_json_record(primary/'evaluation-spec.json', evaluation, output_root=W)
            metrics = score_physical_archive_evaluation(evaluation, observations, package)
            require(metrics['validity'] == 'valid', 'matched_evaluation_invalid_observation')
            write(name+'-metrics.json', metrics)
            row = dict(native_gate=file_record(O/(name+'-native-result.json')), source_model_revision=q['source_model_revision'],
                       physical_archive=file_record(primary/'physical-archive-data.json'), metrics=metrics, primary=str(primary))
            target_observation = next(o for o in observations if o['label'] == 'target')
            row['target_spike_lags_from_last_input'] = [t-target_observation['stimulus_times'][-1]
                                                       for t in target_observation['spike_times']]
            row['early_target_spike_count'] = sum(t < 0 for t in row['target_spike_lags_from_last_input'])
            phases[name] = row
            return package, observations

        baseline, observations = phase('baseline', 100.)
        rows = []
        for observation in observations:
            require(observation['schema_version'] == 2 and observation['spike_count'] == 0 and
                    observation['reset_policy'] == 'reset_per_trial', 'matched_evaluation_baseline_not_nonspiking')
            rows.append(dict(trial_id=observation['trial_id'], sample_id=observation['sample_id'], label=observation['label'],
                lt_maximum=max(number(s['lt_potential']) for s in observation['samples'])))
        proposal = dict(rule=RULE, protocol='historical_same_matrix', rows=rows, **midgap_from_rows(rows))
        write('threshold-proposal.json', proposal)
        threshold = proposal['threshold'] if proposal['status'] == 'candidate' else 100.
        if proposal['status'] == 'candidate': phase('confirmation', threshold)
        phase('Test', threshold)
        require(all(file_record(sources[key]) == q['source'][key] for key in sources) and
                _source_snapshot(S, q['sdk_root_commit']) == source_before and
                _source_snapshot(A, q['actor_commit']) == actor_before, 'matched_evaluation_frozen_sources_changed')
        guard()
        write('terminal.json', dict(execution='completed', validity='complete_actual_frozen_evaluation', phases=phases,
            maximum_phase_wall_seconds=phase_wall_seconds,
            protocol='historical_same_matrix', threshold=threshold, threshold_proposal_status=proposal['status'],
            threshold_really_confirmed='confirmation' in phases, new_Train=False,
            source_training_evidence_checked=source_binding is not None,
            training_certificate_transferred=False, independent_holdout=False, independent_restoration_complete=False,
            scientific_verdict=None))
    except BaseException as error:
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(),
            maximum_phase_wall_seconds=phase_wall_seconds, no_automatic_Native_retry=True, new_Train=False))
        raise
    finally:
        stop.set()
        if thread: thread.join(timeout=15)
        closure = []
        for group in groups:
            try: closure.append(dict(path=str(group), state=inspect(group)))
            except BaseException as error: closure.append(dict(path=str(group), error=repr(error)))
        closed = all(row.get('state', {}).get('all_processes_closed') is True for row in closure)
        write('final-closure.json', dict(groups=closure, all_processes_closed=closed))
        if closed:
            if dl: disk.release(dl['token'], note='Full physical archive evaluation closed')
            if lease: pool.release(lease['token'], note='Full physical archive evaluation closed')


if __name__ == '__main__':
    run(sys.argv[1])
