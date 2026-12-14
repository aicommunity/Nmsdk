"""Read the first IndependentEvaluation engineering windows without a model.

The caller binds sealed files, compiled sources, closed process and exact JUnit.
Expected packets come from a separately committed design. Placeholder export/Cal
hashes in these fixtures cannot attest scientific training or classification.
"""
import copy
import csv
import io
import math
from pathlib import Path

from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import (
    audit_window, check_record, identity, raw_file, request_signature, sha,
    signature, strict_json, unpack)
from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation import close
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest


def need(condition, reason):
    if not condition:
        raise ValueError('independent_evaluation_' + reason)


def load(path):
    return strict_json(raw_file(Path(path), 8*1024**2))


def requests(design, count, phase, ordinal):
    trial = design['trials'][ordinal]
    return [dict(receiver_id='r'+str(i+1),
        run_id=design['run_id']+'/'+phase+'/r'+str(i+1),
        trial_id='window'+str(ordinal), sample_id=trial['sample_id'],
        label='target' if trial['sample_id'] == design['targets'][i % 2] else 'foil',
        pattern_isi=trial['pattern_isi'], source_ticks=trial['source_ticks'],
        frequency_hz=design['frequency_hz'], end_tick=design['end_tick'],
        soma_channels=design['soma_channels']) for i in range(count)]


def values(root, reference):
    manifest = load(root/reference/'manifest.json')
    result = []
    for member in manifest['members']:
        raw = raw_file(root/reference/member['file'], 512*1024**2)
        check_record(member, raw, 512*1024**2)
        result.append(unpack(raw, member['json_bytes'], member['json_sha256'], 128*1024**2))
    return result


def pulses(values, threshold):
    result, tick = [], 0
    while tick < len(values):
        if values[tick] <= threshold:
            tick += 1
            continue
        start, peak = tick, values[tick]
        while tick < len(values) and values[tick] > threshold:
            peak = max(peak, values[tick])
            tick += 1
        result.append(dict(onset_tick=start, end_tick=tick, peak=peak,
                           right_censored=tick == len(values)))
    return result


def dense(raw, packet, expected, *, samples):
    """Compare every scalar and reconstruct terminal/output events from CSV."""
    need(type(raw) is bytes and 0 < len(raw) <= 8*1024**2, 'dense_budget')
    header = ['tick', 'time', 'source']
    for q in expected:
        rid = q['receiver_id']
        header += [rid+'_terminal'+str(i) for i in range(q['soma_channels'])]
        header += [rid+'_soma'+str(i) for i in range(q['soma_channels'])]
        header += [rid+'_decision', rid+'_output']
    reader = csv.reader(io.StringIO(raw.decode('utf-8'), newline=''))
    need(next(reader, None) == header, 'dense_header')
    rows = []
    for cells in reader:
        need(len(rows) < samples and len(cells) == len(header), 'dense_shape')
        row = [float(v) for v in cells]
        need(all(math.isfinite(v) for v in row), 'dense_nonfinite')
        need(row[0] == len(rows) and row[2] in (0., 1.), 'dense_tick_or_source')
        rows.append(row)
    joint, envelopes = packet[0], packet[1:]
    need(len(rows) == samples == joint['samples'] and len(envelopes) == len(expected), 'dense_samples')
    for i, row in enumerate(rows):
        for n, (envelope, q) in enumerate(zip(envelopes, expected)):
            frames = envelope['native']['samples']
            need(len(frames) == samples and envelope['receiver_id'] == q['receiver_id'], 'dense_native_roster')
            frame = frames[i]
            need(close(row[1], frame['time']) and
                 close(row[1], frames[0]['time']+i/q['frequency_hz']), 'dense_clock')
            base, channels = 3+n*(2*q['soma_channels']+2), q['soma_channels']
            need(len(frame['soma']) == channels and row[2] == frame['stimulus'] and
                 all(close(a, b) for a, b in zip(row[base+channels:base+2*channels], frame['soma'])) and
                 close(row[base+2*channels], frame['lt_potential']) and
                 close(row[base+2*channels+1], frame['lt_output']), 'dense_native_scalars')
    need(pulses([row[2] for row in rows], .5) == joint['source_events'], 'dense_source_events')
    for n, (envelope, q) in enumerate(zip(envelopes, expected)):
        physical, channels = envelope['physical'], q['soma_channels']
        base = 3+n*(2*channels+2)
        threshold = joint['stimulus']['output_event_threshold']
        need(len(physical['terminal_events']) == channels and
             [pulses([row[base+i] for row in rows], threshold) for i in range(channels)] ==
             physical['terminal_events'], 'dense_terminal_events')
        need(pulses([row[base+2*channels+1] for row in rows], threshold) ==
             physical['neuron_events'], 'dense_neuron_events')
    return dict(complete=True, rows=samples, scalars=samples*len(header),
                csv_sha256=sha(raw), every_native_frame_compared=True,
                terminal_and_neuron_events_reconstructed=True)


def report(summary, design, count, phase, ordinals, *, partial=False):
    need(summary['kind'] == 'axone_arbor_independent_evaluation' and summary['schema_version'] == 1 and
         summary['run_id'] == design['run_id'] and summary['purpose'] == phase and
         summary['frequency_hz'] == design['frequency_hz'] and summary['first_ordinal'] == 0 and
         summary['finished'] is True and summary['complete'] is (not partial) and
         summary['state'] == ('InvalidObservation' if partial else 'Finished') and
         summary['completed_global_observations'] == (0 if partial else len(ordinals)), 'summary_scope')
    need(summary['requested_global_presentations'] == len(ordinals) and
         summary['declared_global_presentations'] == (1 if phase == 'ColdTargetReplay' else 3) and
         summary['actual_global_presentations'] == (0 if partial else len(ordinals)), 'summary_presentations')
    for key in ('full_P8_accepted', 'training_attested', 'classification_attested',
                'external_export_and_Cal_archive_verified_by_this_component',
                'dense_trace_persistence_attested_by_this_component'):
        need(summary[key] is False, 'summary_unearned_attestation')
    need(summary['potentials_in_arbitrary_model_units'] is True, 'potential_units')
    recipients = summary['recipients']
    need(len(recipients) == count, 'summary_roster')
    for i, row in enumerate(recipients):
        target = design['targets'][i % 2]
        primary = ([target, 'test_foil'] if phase == 'IndependentTest' else
                   ['target0'] if target == 'target0' else [])
        need(row['receiver_id'] == 'r'+str(i+1) and row['target_sample_id'] == target and
             row['primary_samples'] == primary and row['threshold'] == 1. and
             row['declared_calibration_state'] == 'NoMeasuredGap' and
             signature(row['expected_model_sha256']), 'summary_recipient')
    need(summary['calibration_report_sha256'] == 'b'*64, 'engineering_Cal_placeholder')
    need([row['ordinal'] for row in summary['journal']] == ordinals, 'summary_journal')


def audit_case(folder, design, spec):
    folder = Path(folder)
    need(load(folder/'evaluation-design.json') == dict(engineering_only=True, Cal_executed=False), 'engineering_scope')
    count, phase = spec['receivers'], spec['phase']
    root = folder/'evaluation-store'
    need(root.is_dir(), 'missing_store')
    load(root/'store.json')
    windows = {}
    declarations = {}
    for item in root.iterdir():
        if item.name == 'store.json':
            header = load(item)
            need(header['kind'] == 'axone_arbor_observation_store' and header['schema_version'] == 1 and
                 header['potential_units'] == 'arbitrary_model_units', 'store_header')
        elif item.is_dir() and signature(item.name):
            manifest = load(item/'manifest.json')
            ordinal = manifest['ordinal']
            need(ordinal not in windows and manifest['phase'] == phase, 'duplicate_window')
            windows[ordinal] = item.name
        elif item.is_file() and item.name.startswith('declaration-'):
            raw = raw_file(item, 1024**2)
            need(item.name == 'declaration-'+sha(raw)+'.json', 'declaration_name')
            value = strict_json(raw)
            ordinal = value['ordinal']
            need(ordinal not in declarations and value['phase'] == phase, 'declaration_scope')
            expected = requests(design, count, phase, ordinal)
            need(value['kind'] == 'axone_arbor_expected_window' and value['schema_version'] == 1 and
                 value['receivers'] == [dict(receiver_id=q['receiver_id'], request=request_signature(q)) for q in expected],
                 'declaration_from_independent_design')
            declarations[ordinal] = item.name
        else:
            raise ValueError('independent_evaluation_unknown_store_member:'+item.name)
    need(sorted(windows) == spec['stored_ordinals'] and sorted(declarations) == spec['declared_ordinals'], 'case_window_roster')
    summaries = []
    if spec['summary']:
        summary = load(folder/spec['summary'])
        report(summary, design, count, phase, spec['stored_ordinals'], partial=spec['partial'])
        summaries.append(summary)
    out, known = [], {'evaluation-design.json', 'evaluation-store'}
    if spec['summary']:
        known.add(spec['summary'])
    if spec['cold_archive']:
        archive = load(folder/'evaluation-frozen-archive.json')
        need(archive['kind'] == 'axone_arbor_network_archive' and archive['schema_version'] == 1 and
             all(archive[key] is False for key in ('dynamic_checkpoint', 'training_attested', 'classifier_attested')),
             'cold_archive_scope')
        unsigned = dict(archive); unsigned.pop('sha256')
        need(archive['sha256'] == digest(unsigned) == summaries[0]['export_manifest_sha256'], 'cold_archive_hash')
        known.add('evaluation-frozen-archive.json')
    for ordinal in sorted(windows):
        expected = requests(design, count, phase, ordinal)
        reference = windows[ordinal]
        checked = audit_window(root, reference, requests=expected, phase=phase, ordinal=ordinal)
        need(checked['calibration_loadable'] is (not spec['partial']), 'partial_window_promoted')
        packet = values(root, reference)
        samples = 6 if spec['partial'] else design['end_tick']+1
        if spec['partial']:
            need(packet[0]['capture_complete'] is False and
                 all(row['native']['complete'] is False and len(row['native']['samples']) == 6 for row in packet[1:]),
                 'partial_prefix')
            for envelope in packet[1:]:
                native = envelope['native']
                need(native['armed'] is True and native['evaluation_verdict'] is None and
                     native['stimulus_times'] == native['spike_times'] == [], 'partial_events')
                for frame in native['samples']:
                    need(set(frame) == {'time', 'stimulus', 'lt_output', 'soma',
                         'stimulus_history', 'spike_history', 'lt_potential'} and
                         frame['stimulus_history'] == frame['spike_history'] == [], 'partial_frame_history')
        csv_name = 'evaluation-window'+str(ordinal)+'.csv';known.add(csv_name)
        raw = raw_file(folder/csv_name, 8*1024**2)
        trace = dense(raw, packet, expected, samples=samples)
        if summaries:
            summary = summaries[0]
            row, = [r for r in summary['journal'] if r['ordinal'] == ordinal]
            need(row['window_reference'] == reference and row['purpose'] == phase and
                 row['sample_id'] == expected[0]['sample_id'] and row['capture_complete'] is (not spec['partial']) and
                 row['observation_sha256'] == [digest(r['native']) for r in packet[1:]], 'journal_binding')
            need(identity(packet[0]['tree_before']) == summary['expected_tree_sha256'] and
                 digest(packet[0]['bindings']) == summary['expected_bindings_sha256'], 'summary_physical_binding')
            for envelope, receiver in zip(packet[1:], summary['recipients']):
                need(identity(envelope['physical']['model_before'], 2) == receiver['expected_model_sha256'], 'frozen_receiver_image')
        out.append(dict(ordinal=ordinal, store=checked, dense=trace, partial=spec['partial']))
    need({p.name for p in folder.iterdir()} == known, 'case_artifact_roster')
    return dict(complete=True, windows=out, declaration_count=len(declarations),
                engineering_only=True, refusal_cause_evidence=spec['refusal_cause_evidence'],
                source_profile_full_image_persisted=False, classification_evaluated=False,
                dynamic_checkpoint_attested=False, full_P8_accepted=False)


def mutation_controls(raw, packet, expected):
    """Six corruption controls on an actual complete first window, in memory."""
    samples = len(packet[1]['native']['samples'])
    dense(raw, packet, expected, samples=samples)
    lines = raw.decode('utf-8').splitlines()
    changes = []
    for label, column, value in (('source', 2, '1'), ('terminal', 3, '1'),
                                 ('nonfinite', 1, 'nan'), ('duplicate_tick', 0, '1')):
        rows = list(lines); cells = rows[1].split(','); cells[column] = value; rows[1] = ','.join(cells)
        changes.append((label, ('\n'.join(rows)+'\n').encode(), packet))
    changes.append(('short_window', ('\n'.join(lines[:-1])+'\n').encode(), packet))
    changed = copy.deepcopy(packet); changed[1]['native']['samples'][0]['soma'][0] += 1.
    changes.append(('native_soma', raw, changed))
    results = []
    for label, value, saved in changes:
        try:
            dense(value, saved, expected, samples=samples)
        except ValueError as error:
            results.append(dict(control=label, rejected=True, reason=str(error)))
        else:
            raise ValueError('independent_evaluation_corruption_accepted:'+label)
    return dict(complete=True, controls=results, actual_complete_window_accepted=True,
                model_or_native_executed=False, original_files_changed=False)
