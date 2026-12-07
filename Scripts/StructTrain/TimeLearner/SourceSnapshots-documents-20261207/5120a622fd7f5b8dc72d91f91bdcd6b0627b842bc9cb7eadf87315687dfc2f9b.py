"""Full Phase A diagnostics of recorded stopped models, without retraining.

Called only by the finite native DATA controller. Materialize declared embedded
primary first; the ordinary pipeline must then validate actual external files.
"""
import argparse
import html
import json
from pathlib import Path, PurePosixPath
import re

from .native_evidence import load, load_json, number, parse_json_bytes, require


SHA = re.compile('[0-9a-f]{64}')
COMMIT = re.compile('[0-9a-f]{40}')
CASE_FIELDS = {'name', 'source_name', 'summary_name', 'source_raw_bytes', 'source_raw_sha256'}
CASE_OPTIONS = {'diagnostic_threshold', 'duration', 'reset_policy', 'maximum_source_raw_bytes',
                'summary_raw_bytes', 'summary_raw_sha256', 'maximum_summary_raw_bytes', 'job_source_transport'}
SUMMARY_COMPRESSION_FIELDS = {'summary_raw_bytes', 'summary_raw_sha256'}
DEFAULT_SUMMARY_RAW_BYTES = 128*1024**2
MAXIMUM_SUMMARY_RAW_BYTES = 1024*1024**2


def _summary_limit(row):
    maximum = row.get('maximum_summary_raw_bytes', DEFAULT_SUMMARY_RAW_BYTES)
    require(type(maximum) is int and 0 < maximum <= MAXIMUM_SUMMARY_RAW_BYTES and
            ('maximum_summary_raw_bytes' not in row or SUMMARY_COMPRESSION_FIELDS <= set(row)),
            'native_data_diagnostic_summary_limit')
    return maximum


def validate_declaration(request):
    require(request['operation'] == 'diagnostic-evaluate', 'native_data_diagnostic_operation')
    matrix = request['matrix']
    require(type(matrix) is dict and set(matrix) == {'parameters_name', 'observations_name', 'revision'}
            and type(matrix['revision']) is str and COMMIT.fullmatch(matrix['revision']),
            'native_data_diagnostic_matrix')
    names = {r['name'] for r in request['inputs']}
    used = [matrix['parameters_name'], matrix['observations_name']]
    require(all(type(n) is str and n in names for n in used), 'native_data_diagnostic_matrix_input')
    cases = request['cases']
    require(type(cases) is list and 1 <= len(cases) <= 4 and all(type(r) is dict and
            CASE_FIELDS <= set(r) <= CASE_FIELDS | CASE_OPTIONS and type(r['name']) is str
            for r in cases) and len({r['name'] for r in cases}) == len(cases), 'native_data_diagnostic_cases')
    bindings = {};summary_sources = {}
    for row in cases:
        compression = SUMMARY_COMPRESSION_FIELDS & set(row)
        summary_maximum = _summary_limit(row)
        require(not compression or (compression == SUMMARY_COMPRESSION_FIELDS and
                type(row['summary_raw_bytes']) is int and 0 < row['summary_raw_bytes'] <= summary_maximum and
                type(row['summary_raw_sha256']) is str and SHA.fullmatch(row['summary_raw_sha256'])),
                'native_data_diagnostic_summary_binding')
        if summary_maximum > DEFAULT_SUMMARY_RAW_BYTES:
            require(request['limits']['memory_bytes'] >= 16*1024**3,
                    'native_data_diagnostic_large_summary_resource_declaration')
        if 'diagnostic_threshold' in row:
            number(row['diagnostic_threshold'])
        from .job_source_transport import TRANSPORT,MAXIMUM_SOURCE_BYTES
        file_source='job_source_transport' in row
        require(not file_source or row['job_source_transport']==TRANSPORT,
                'native_data_diagnostic_source_transport')
        maximum = row.get('maximum_source_raw_bytes', 256*1024**2)
        require(type(maximum) is int and 0 < maximum <= (MAXIMUM_SOURCE_BYTES if file_source else 512*1024**2) and
                type(row['source_raw_bytes']) is int and 0 < row['source_raw_bytes'] <= maximum
                and type(row['source_raw_sha256']) is str and SHA.fullmatch(row['source_raw_sha256']),
                'native_data_diagnostic_raw_binding')
        if maximum>512*1024**2:
            require(request['limits']['memory_bytes']>=16*1024**3 and
                    request['limits']['leaf_memory_bytes']>=16*1024**3,
                    'native_data_diagnostic_large_source_resource_declaration')
        require(2 <= number(row.get('duration', 2.)) <= 30 and
                row.get('reset_policy', 'reset_per_trial') in
                ('reset_per_trial', 'preserve_neuron_dynamics'), 'native_data_diagnostic_presentation')
        source, summary = row['source_name'], row['summary_name']
        require(type(source) is str and source in names and type(summary) is str and summary in names,
                'native_data_diagnostic_input_roles')
        binding = (summary, row['source_raw_bytes'], row['source_raw_sha256'],
                   row.get('summary_raw_bytes'), row.get('summary_raw_sha256'))
        require((source not in bindings or bindings[source] == binding) and
                (summary not in summary_sources or summary_sources[summary] == source),
                'native_data_diagnostic_input_roles')
        bindings[source] = binding;summary_sources[summary] = source
    roles = [*used, *bindings, *summary_sources]
    require(len(roles) == len(set(roles)) and set(roles) == names,
            'native_data_diagnostic_input_roles')


def read_summary(staged, row):
    """Explicitly framed summary transport; finite native input caps stay intact."""
    path = Path(staged)/row['summary_name']
    maximum = _summary_limit(row)
    if SUMMARY_COMPRESSION_FIELDS <= set(row):
        from .qt_json import read_qcompress_bytes
        return read_qcompress_bytes(path, expected_bytes=row['summary_raw_bytes'],
            expected_sha256=row['summary_raw_sha256'], maximum_bytes=maximum)
    from .collector_provenance import _frozen
    return _frozen(path, 64*1024**2)[0]


def recorded_source_archive(package):
    """Find raw composite data without replacing the actual terminal model."""
    require(type(package) is dict and package.get('kind')=='timelearner_stopped_state' and
            package.get('certificate') is None, 'recorded_diagnostic_requires_actual_stopped_composite')
    version=package.get('schema_version')
    if version==7:
        return package['measurement_archive']
    require(version==8 and type(version) is int, 'recorded_diagnostic_requires_actual_stopped_composite')
    historical=package.get('historical_state')
    require(type(historical) is dict and historical.get('schema_version') in (5,6,7) and
            historical.get('kind')=='timelearner_stopped_state' and historical.get('certificate') is None,
            'recorded_diagnostic_terminal_requires_composite_history')
    return historical['measurement_archive']


def audit_recorded_source(package, summary, *, external_resolver=None):
    """Audit the complete outer state; historical data never acquires its epoch."""
    recorded_source_archive(package)
    if package['schema_version']==8:
        from .terminal_package_evidence import audit_terminal_package
        return audit_terminal_package(package,summary,{}, {},external_resolver=external_resolver)
    from .candidate_window_package_evidence import audit_candidate_window_recovery_package
    return audit_candidate_window_recovery_package(package,summary,external_resolver=external_resolver)


def run_case(request, row, runtime_path, output):
    # DATA JSON declares a string path; the public file reader takes Path.
    # Normalize before the early capability gate as well as the runner call.
    runtime_path = Path(runtime_path)
    from .composite_primary import capture_primary_blobs, write_primary_snapshot, filesystem_primary_resolver
    from .native_pipeline_worker import run_job
    from .phasea_matrix import extract
    from .qt_json import read_qcompress_bytes
    from .stock_stopped_evaluation import job_for
    from .n1_protocol_robustness import _write

    if row.get('job_source_transport') is not None:
        from .native_cli import inspect_native_cli
        inspect_native_cli(load(runtime_path),['diagnostic-evaluate'],require_file_source=True)
    output = Path(output);staged = output/'native-inputs';matrix_spec = request['matrix']
    matrix = extract((staged/matrix_spec['parameters_name']).read_bytes(),
                     (staged/matrix_spec['observations_name']).read_bytes(), matrix_spec['revision'])
    raw = read_qcompress_bytes(staged/row['source_name'], expected_bytes=row['source_raw_bytes'],
                              expected_sha256=row['source_raw_sha256'],
                              maximum_bytes=row.get('maximum_source_raw_bytes', 256*1024**2))
    package = parse_json_bytes(raw);summary_raw = read_summary(staged, row)
    summary = parse_json_bytes(summary_raw)
    source_audit = audit_recorded_source(package, summary)
    require(len(package['configuration']['model']['inputs']) == 4,
            'recorded_diagnostic_requires_n4')
    source = output/(row['name']+'-source')
    archive = recorded_source_archive(package)
    references = [trial['primary_ref'] for group in archive['records'] for trial in group['raw_trials']]
    primary = capture_primary_blobs(archive['primary_blobs'], references, archive['maximum_total_primary_bytes'])
    write_primary_snapshot(primary, source)
    del primary
    state_path = source/'train_stopped_state.json'
    with state_path.open('xb') as stream:stream.write(raw)
    with (source/'train_stopped_summary.json').open('xb') as stream:stream.write(summary_raw)
    del raw, summary_raw
    # Embedded bytes have now become declared external source files. Future
    # audits must check those files, never silently replace a damaged mirror.
    audit_recorded_source(package, summary,
        external_resolver=filesystem_primary_resolver(source))
    model = package['configuration']['model']
    descriptor = dict(name=row['name'], model_revision=package['model_revision'],
        topology='Branch' if model['branch'] else 'Classic', initial_threshold=model['initial_threshold'])
    job = job_for(descriptor, package, matrix, diagnostic_threshold=row.get('diagnostic_threshold'),
                  duration=row.get('duration', 2.), reset_policy=row.get('reset_policy', 'reset_per_trial'))
    require(len(job['trials']) == 8 and all(t['reset_policy'] == row.get('reset_policy', 'reset_per_trial')
                                          for t in job['trials']),
            'recorded_diagnostic_complete_matrix_required')
    job_path = output/(row['name']+'-diagnostic-job.json');_write(job_path, job)
    _write(output/(row['name']+'-matrix.json'), matrix)
    _write(output/(row['name']+'-source-audit.json'), source_audit)
    policy = dict(kind='timelearner_native_process_policy', schema_version=1, backend='bound_cgroup',
        memory_bytes=request['limits']['leaf_memory_bytes'], tasks=request['limits']['leaf_tasks'],
        cooperative_capture=True)
    options={'process_policy':policy}
    if 'job_source_transport' in row:options['job_source_transport']=row['job_source_transport']
    # The complete, audited payload is now on disk. The production pipeline
    # independently reloads and audits both it and its snapshot. Keeping the
    # preparation objects here would retain two more complete histories while
    # those checked copies are loaded; large real N4 sources reach the parent
    # memory limit before Console can run. No fields or checks are omitted.
    del package, summary, archive, job
    result = run_job('diagnostic-evaluate', job_path, state_path, runtime_path, output/row['name'],
                     request['limits']['leaf_wall_seconds'], **options)
    require(result['execution'] == 'completed' and result['validity'] == 'valid',
            'recorded_diagnostic_execution_incomplete')
    metrics = result['analysis']['metrics']
    require(metrics['diagnostic_only'] is True and metrics['training_completed'] is False and
            metrics['training_certificate_present'] is False and metrics['evaluation_verdict'] is None,
            'recorded_diagnostic_false_training_verdict')
    return result


def audit_closed_execution(directory, controller, runtime_manifest):
    """Shared saved execution joins; no process attestation from JSON alone."""
    from .native_data_checks import validate_request
    from .collector_provenance import _frozen

    directory, controller = Path(directory).resolve(strict=True), Path(controller).resolve(strict=True)
    request = validate_request(load(controller/'request.json'))
    require(request['schema_version'] == 2, 'recorded_matrix_requires_diagnostic_request')
    runtime_raw, runtime_record = _frozen(Path(runtime_manifest).resolve(strict=True), 16*1024**2)
    require(runtime_record['sha256'] == request['runtime_manifest']['sha256'],
            'recorded_matrix_pinned_runtime_changed')
    runtime = parse_json_bytes(runtime_raw)
    terminal = load(directory/'terminal.json')
    require(terminal['operation_passed'] is True and terminal['heartbeat_errors'] == [],
            'recorded_matrix_operation_not_completed')
    result = load(controller/'supervisor-result.json')
    require(result['outer_closed'] and result['reason'] is None and result['record_errors'] == [],
            'recorded_matrix_controller_not_closed')
    outer = load(controller/'outer-closure.json')
    require(outer['all_processes_closed'] and outer['binding'] == result['outer_binding'],
            'recorded_matrix_outer_binding')
    outcome = load(controller/'original-outcome.json')['kernel_before_stop']['state']
    require(outcome['ExecMainStatus'] == '0' and outcome['Result'] == 'success',
            'recorded_matrix_original_worker_failed')
    leases = load_json(controller/'reservation-final.json')
    require(type(leases) is list and len(leases) == 1 and leases[0]['state'] == 'released',
            'recorded_matrix_lease_not_released')
    for stem in ('source', 'tool'):
        require((directory/(stem+'-before.json')).read_bytes() ==
                (directory/(stem+'-after.json')).read_bytes(), 'recorded_matrix_source_changed')
    original = PurePosixPath(request['execution_root'])/'readbacks'/request['job_id']
    children = result['children_closed']
    expected = {str(original/r['name']/'process/contained') for r in request['cases']}
    require(len(children) == len(expected) and {r['directory'] for r in children} == expected,
            'recorded_matrix_foreign_or_missing_children')
    by_directory = {r['directory']: r for r in children}
    for row in request['cases']:
        child = by_directory[str(original/row['name']/'process/contained')]
        binding = load(directory/row['name']/'process/contained/owned-unit.json')
        require(child['binding'] == binding and child['closure']['binding'] == binding and
                child['closure']['all_processes_closed'], 'recorded_matrix_foreign_child_binding')
    return request, runtime


def audit_matrix(directory, controller, runtime_manifest):
    """Portable DATA joins; saved closure alone never proves successful work."""
    from .native_pipeline_worker import audit_run_manifest
    from .phasea_matrix import extract, trial_design
    from .recognition_metrics import load_diagnostic_evaluation
    from .collector_provenance import frozen_digest

    directory = Path(directory).resolve(strict=True)
    request, runtime = audit_closed_execution(directory, controller, runtime_manifest)
    staged = directory/'native-inputs'
    for record in request['inputs']:
        path = staged/record['name']
        actual = frozen_digest(path, 64*1024**2)
        require(actual['bytes'] == record['bytes'] and actual['sha256'] == record['sha256'],
                'recorded_matrix_staged_input_changed')
    matrix = extract((staged/request['matrix']['parameters_name']).read_bytes(),
                     (staged/request['matrix']['observations_name']).read_bytes(), request['matrix']['revision'])
    rows = []
    for row in request['cases']:
        root = directory/row['name']
        audit = audit_run_manifest(root/'run-manifest.json')
        manifest = load(root/'run-manifest.json')
        require(manifest['operation'] == 'diagnostic-evaluate' and manifest['execution'] == 'completed'
                and manifest['validity'] == 'valid', 'recorded_matrix_invalid_case')
        require(manifest['runtime_fingerprint'] == runtime['runtime_fingerprint'] and
                manifest['source_closure'] == runtime['source_closure'],
                'recorded_matrix_case_runtime_substitution')
        source = root/'input/source/train_stopped_state.json'
        actual = frozen_digest(source, row.get('maximum_source_raw_bytes', 256*1024**2))
        require(actual['bytes'] == row['source_raw_bytes'] and actual['sha256'] == row['source_raw_sha256'],
                'recorded_matrix_source_substitution')
        require((root/'input/source/train_stopped_summary.json').read_bytes() == read_summary(staged, row),
                'recorded_matrix_summary_substitution')
        job = load(root/'input/job.json');package = job['source_stopped'];model = package['configuration']['model']
        run_id = row['name']+'/stopped-phasea-diagnostic'
        require(job['trials'] == trial_design(matrix, model['initial_isi'], run_id,
                duration=row.get('duration', 2.), reset_policy=row.get('reset_policy', 'reset_per_trial'), rotations=1),
                'recorded_matrix_wrong_pattern_design')
        spec, observations = load_diagnostic_evaluation(root/'native/evaluation.json')
        require(len(observations) == len(spec['trials']) == 8 and
                all(o['complete'] for o in observations), 'recorded_matrix_incomplete_observations')
        metrics = manifest['analysis']['metrics']
        specified = 'diagnostic_threshold' in row
        require(job['schema_version'] == (2 if specified else 1) and
                metrics['effective_threshold'] == (row['diagnostic_threshold'] if specified else model['initial_threshold']) and
                (not specified or (job['diagnostic_threshold'] == row['diagnostic_threshold'] and
                                   metrics['diagnostic_threshold_experiment'] is True)),
                'recorded_matrix_effective_threshold_changed')
        require(metrics['diagnostic_only'] is True and metrics['training_completed'] is False and
                metrics['training_certificate_present'] is False and metrics['evaluation_verdict'] is None,
                'recorded_matrix_false_training_or_scientific_verdict')
        rows.append(dict(name=row['name'], source_model_revision=package['model_revision'],
            training_outcome=package['training_outcome'], topology='Branch' if model['branch'] else 'Classic',
            source_threshold=package['neuron']['metadata']['calibration']['threshold'],
            trial_count=len(observations), metrics=metrics, run_audit=audit))
        if specified:
            rows[-1].update(diagnostic_threshold=row['diagnostic_threshold'],
                            threshold_protocol='predeclared_same_matrix_diagnostic')
        if 'duration' in row or 'reset_policy' in row:
            rows[-1]['presentation_protocol'] = dict(duration=row.get('duration', 2.),
                reset_policy=row.get('reset_policy', 'reset_per_trial'))
    return dict(kind='timelearner_recorded_n4_matrix_analysis',
        schema_version=2 if len(request['cases'])>2 or any(CASE_OPTIONS & set(r) for r in request['cases']) else 1,
        original_job_id=request['job_id'], models=rows, trials=8*len(rows), diagnostic_only=True,
        training_completed=False, native_execution_attested=False, scientific_verdict=None)


def report_matrix(directory, controller, runtime_manifest, output):
    """Reuse the production renderer for every trial/soma; never change models."""
    from .live_pipeline_reports import render_pipeline_run
    from .plotting import plotting_runtime
    directory, controller = Path(directory).resolve(strict=True), Path(controller).resolve(strict=True)
    output = Path(output).resolve()
    require(not output.exists() and all(not output.is_relative_to(p) and not p.is_relative_to(output)
            for p in (directory, controller)), 'recorded_matrix_report_overlaps_primary')
    plotting_runtime()  # Fail before the expensive full-source DATA audit.
    analysis = audit_matrix(directory, controller, runtime_manifest)
    output.mkdir(parents=True)
    reports = []
    for row in analysis['models']:
        value = render_pipeline_run(directory/row['name']/'run-manifest.json', output/row['name'])
        reports.append(dict(name=row['name'], report=value))
    manifest = dict(analysis=analysis, reports=reports, visual_acceptance_complete=False,
                    scientific_verdict=None)
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    links = ''.join('<li><a href="'+html.escape(r['name'])+'/index.html">'+html.escape(r['name'])+'</a></li>'
                    for r in reports)
    protocol = ('predeclared diagnostic thresholds and presentation windows/reset policies' if analysis['schema_version'] == 2
                else 'inherited fixed thresholds')
    (output/'index.html').write_text('<!doctype html><meta charset="utf-8"><h1>Recorded N4 diagnostic responses</h1>'
        '<p>Stopped models; '+protocol+'. All eight patterns per model, actual input overlays. '
        'No training convergence, threshold selection or independent scientific verdict.</p><ul>'+links+'</ul>', encoding='utf-8')
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('audit', 'report'))
    parser.add_argument('directory', type=Path);parser.add_argument('controller', type=Path)
    parser.add_argument('runtime_manifest', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args(argv)
    if args.action == 'audit':result = audit_matrix(args.directory, args.controller, args.runtime_manifest)
    else:
        require(args.output is not None, 'recorded_matrix_report_output_required')
        result = report_matrix(args.directory, args.controller, args.runtime_manifest, args.output)
    print(json.dumps(result, allow_nan=False));return 0


if __name__ == '__main__':
    raise SystemExit(main())
