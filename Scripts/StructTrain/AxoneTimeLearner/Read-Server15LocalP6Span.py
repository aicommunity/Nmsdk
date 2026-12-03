"""Read selected sealed metadata for a completed span of the frozen local P6.

This does not repeat the primary-data audit, fit thresholds, or run models.
Run on .15. The live matrix and pipeline receipts are hashed, not called sealed.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
from pathlib import Path
import socket

ROOT = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SOURCE = '41f4f1c4632c520791c84e19d747b8e751b0d879'
ARCHIVE = '7d37d9df-beda-4bdd-9cc2-7068e364f154'
VOLUME = 'CC129017'
MATRIX = 'Experiments/local-p6-group-matrix-41f4f1c4-execution-02/result.json'


def need(value, reason):
    if not value:
        raise ValueError(reason)


def read(path, expected=None):
    path = Path(path).resolve(strict=True)
    need(path.is_relative_to(ROOT) and path.is_file(), 'metadata_outside_archive')
    need(path.stat().st_size <= 4 * 1024**2, 'selected_metadata_size_bound')
    raw = path.read_bytes()
    record = dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw),
                  sha256=hashlib.sha256(raw).hexdigest())
    if expected is not None:
        need(all(record[k] == expected[k] for k in ('bytes', 'sha256')),
             'selected_metadata_digest_mismatch:' + record['path'])
    return json.loads(raw), record


def sealed(reference):
    pointer, pointer_record = read(reference['path'], reference)
    need(pointer['kind'] == 'axone_server15_archive_pointer' and
         pointer['archive_id'] == ARCHIVE and pointer['volume_serial'] == VOLUME and
         Path(pointer['authoritative_root']) == ROOT and
         pointer['integrity'] == 'two_equal_full_inventories', 'archive_pointer_identity')
    manifest, manifest_record = read(ROOT / pointer['manifest_relative'], pointer['manifest'])
    need(manifest['archive_id'] == ARCHIVE and manifest['volume_serial'] == VOLUME and
         manifest['attempt_relative'] == pointer['attempt_relative'], 'manifest_identity')
    need(len(manifest['files']) == manifest['file_count'] == pointer['file_count'] and
         sum(v['bytes'] for v in manifest['files'].values()) ==
         manifest['total_bytes'] == pointer['total_bytes'], 'manifest_inventory_metadata')
    result, result_record = read(ROOT / pointer['attempt_relative'] / 'result.json',
                                 manifest['files']['result.json'])
    return pointer, manifest, result, dict(pointer=pointer_record, manifest=manifest_record,
                                         result=result_record)


def closed(job):
    need(job['execution'] == 'completed' and job['validity'] == 'valid' and
         job['returncode'] == 0 and job['all_processes_closed'] is True and
         job['descendants_terminated'] is False, 'owned_job_not_naturally_closed')
    times = job['process_times']
    need(int(times['exit_filetime']) > int(times['creation_filetime']), 'job_lifetime')


def wilson(fp, n):
    z = 1.959963984540054
    p = fp / n
    den = 1 + z*z/n
    centre = (p + z*z/(2*n)) / den
    radius = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    return dict(false_positives=fp, negatives=n, rate=p, z=z,
                interval=[max(0., centre-radius), min(1., centre+radius)],
                interpretation='Descriptive fixed-panel binomial summary; not independent training replicates.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--span-ms', type=int, choices=(25, 50, 100, 200, 480), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need(socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    output = args.output.resolve()
    need(output.is_relative_to(ROOT / 'Reviews') and not output.exists(), 'fresh_review_output')
    matrix, matrix_record = read(ROOT / MATRIX)
    need(matrix['root_commit'] == SOURCE and not matrix.get('error'), 'frozen_matrix_source')
    selected = [r for r in matrix['cases'] if r['span_ms'] == args.span_ms]
    expected = {f'span{args.span_ms}_{initial}_{method}' for initial in ('uniform', 'hetero')
                for method in ('managed', 'teacher_plastic', 'teacher_frozen',
                               'activity_plastic', 'activity_frozen')}
    need(len(selected) == 10 and {r['case_id'] for r in selected} == expected,
         'complete_ten_condition_span_required')
    admissions = [g for g in matrix['native_groups'] if g['span_ms'] == args.span_ms]
    need(len(admissions) == 1, 'unique_native_group')
    admission = admissions[0]
    gp, gm, group, group_records = sealed(admission['group_pointer'])
    need(group['root_commit'] == SOURCE and group['native_group_complete'] is True and
         group['finished'] is True and group['all_owned_worker_jobs_closed'] is True and
         group['all_ten_native_processes_overlapped'] is True and group['stop_reason'] is None,
         'native_group_not_complete')
    need(group['group_id'] == admission['group_id'] and group['span_ms'] == args.span_ms,
         'native_group_binding')
    group_run, group_run_record = read(ROOT / gp['attempt_relative'] / 'group-run.json',
                                       gm['files']['group-run.json'])
    need(group_run['group_id'] == group['group_id'] and group_run['stop_reason'] is None and
         group_run['all_owned_worker_jobs_closed'] is True and
         set(group_run['workers']) == expected, 'ten_group_worker_records')
    for job in group_run['workers'].values():
        closed(job)
    rows = []
    fields = ('case_id', 'span_ms', 'method', 'role', 'plasticity_enabled', 'training_state',
              'training_complete', 'classifier_accepted_before_test', 'diagnostic_evaluation',
              'source_corpus_sha256', 'training_source_configuration_record',
              'actual_evaluation_windows', 'actual_samples', 'calibration', 'independent_counts',
              'historical_counts', 'terminal_packet_extra_test_windows',
              'terminal_packet_loss_test_windows', 'cold_target_replay_all_samples_equal')
    for accepted in selected:
        np, nm, native, native_records = sealed(accepted['native_pointer'])
        ap, am, analysis, analysis_records = sealed(accepted['analysis_pointer'])
        need(native['complete'] is True and native['native_checks_passed'] is True and
             native['source_commit'] == analysis['source_commit'] == SOURCE and
             analysis['case_id'] == accepted['case_id'] and analysis['span_ms'] == args.span_ms and
             analysis['analysis_complete'] is True and analysis['model_executed'] is False and
             analysis['classification_evaluated'] is True, 'native_analysis_identity')
        need(analysis['native_manifest_sha256'] == native_records['manifest']['sha256'] ==
             accepted['native_manifest_sha256'], 'analysis_native_manifest_binding')
        for key in ('training_complete', 'classifier_accepted_before_test', 'diagnostic_evaluation',
                    'actual_evaluation_windows', 'actual_samples'):
            need(analysis[key] == accepted[key], 'matrix_analysis_mismatch:' + key)
        attempt = Path(np['attempt_relative']).name
        pipeline, pipeline_record = read(ROOT / f'Experiments/pipeline-{attempt}/result.json')
        need(pipeline['condition_id'] == accepted['case_id'] and pipeline['root_commit'] == SOURCE and
             pipeline['finished'] is True and pipeline['analysis_complete'] is True and
             pipeline['independent_evaluation_audit_complete'] is True and
             pipeline['native_preexecuted'] is True and pipeline['native_controller_started'] is False,
             'pipeline_independent_reader_not_complete')
        need(pipeline['native_pointer'] == accepted['native_pointer'] and
             pipeline['analysis_pointer'] == accepted['analysis_pointer'], 'pipeline_pointer_binding')
        closed(pipeline['reader_job'])
        for key, negatives in (('independent_counts', 256), ('historical_counts', 7)):
            counts = analysis[key]
            need(counts['TP'] + counts['FN'] == 1 and counts['FP'] + counts['TN'] == negatives,
                 'evaluation_panel_counts')
        need(analysis['actual_samples'] == analysis['actual_evaluation_windows'] * 30001,
             'full_twenty_khz_windows')
        row = {key: analysis[key] for key in fields}
        row.update(analysis=analysis_records, native=native_records, pipeline=pipeline_record,
                   reader_job_closure=pipeline['reader_job'],
                   fp_wilson95_descriptive=wilson(analysis['independent_counts']['FP'], 256)
                   if analysis['classifier_accepted_before_test'] else None)
        rows.append(row)
    result = dict(kind='axone_p6_selected_span_metadata_readback', schema_version=1,
        observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        producer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        execution_root_commit=SOURCE, archive_id=ARCHIVE, volume_serial=VOLUME,
        scope='Selected sealed Native/analysis/group metadata only. Live matrix and closed pipeline receipts are hashed but not claimed sealed. No new full raw-data audit, models, threshold fitting, or training.',
        whole_P6_completion_attested=False, verified_span_ms=args.span_ms, verified_conditions=len(rows),
        span_windows=sum(row['actual_evaluation_windows'] for row in rows),
        span_samples=sum(row['actual_samples'] for row in rows),
        matrix_observation=dict(record=matrix_record, accepted_conditions=len(matrix['cases']),
            span_ms=matrix['span_ms'], finished=matrix['finished'],
            scientific_matrix_complete=matrix['scientific_matrix_complete']),
        group=dict(**group_records, group_run=group_run_record, group_id=group['group_id'],
            all_ten_workers_closed_with_code_zero=True, forced_descendant_termination=False,
            controller_process_closure_captured=group['controller_process_closure_captured']), rows=rows)
    output.mkdir(parents=True, exist_ok=False)
    (output / 'readback.json').write_text(json.dumps(result, ensure_ascii=False, indent=2,
                                                   allow_nan=False) + '\n', encoding='utf-8')
    print(json.dumps(dict(output=str(output / 'readback.json'), span_ms=args.span_ms,
                          conditions=len(rows), windows=result['span_windows'])))


if __name__ == '__main__':
    main()
