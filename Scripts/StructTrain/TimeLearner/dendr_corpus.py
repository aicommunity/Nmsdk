"""Measured coarse-grid corpus shared by the new dendritic frequency pairs.

Historical inputs are measured by Native before sampling. The reader derives
events independently from complete actual traces, rather than rounding old
20000 Hz ticks. Preparing declarations alone never admits a neural Train.
"""
from collections import defaultdict
from copy import deepcopy
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

from .dendr_matrix import SPANS, PREFIX, _read_record
from .generated_metadata import write_json_record
from .native_evidence import load, require
from .runtime import file_record

CLOCKS = ('reset_per_trial', 'continuous_model_time')
MASK64 = (1 << 64)-1


class SplitMix64:
    def __init__(self, seed):
        require(type(seed) is int and 0 <= seed <= MASK64, 'dendr_rng_seed')
        self.state = seed
        self.draws = 0

    def next(self):
        self.state = (self.state+0x9E3779B97F4A7C15) & MASK64
        value = self.state
        value = ((value ^ (value >> 30))*0xBF58476D1CE4E5B9) & MASK64
        value = ((value ^ (value >> 27))*0x94D049BB133111EB) & MASK64
        self.draws += 1
        return value ^ (value >> 31)

    def below(self, bound):
        require(type(bound) is int and 0 < bound <= 1 << 64, 'dendr_rng_bound')
        limit = (1 << 64)-((1 << 64) % bound)
        for _ in range(1000000):
            value = self.next()
            if value < limit:
                return value % bound
        raise ValueError('dendr_rng_rejection_limit')


def historical_request(snapshot, span, clock):
    require(span in SPANS and clock in CLOCKS, 'dendr_historical_source_condition')
    root = Path(snapshot).resolve(strict=True)
    manifest = load(root/'manifest.json')
    require(manifest.get('kind') == 'dendr_timelearner2_source_snapshot' and
            manifest.get('runtime_execution_allowed') is False, 'dendr_historical_snapshot')
    name = PREFIX+f'P6/main-inputs-v1/span{span}_f20000.json'
    record = manifest['files'][name]
    corpus = _read_record(root, record)
    require(corpus['nominal_span_ms'] == span and corpus['frequency_hz'] == 20000 and
            corpus['M'] == 4, 'dendr_historical_corpus_identity')
    patterns = deepcopy(corpus['historical_matrix'])
    require(len(patterns) == 8 and {p['id'] for p in patterns} == {f'matrix_{i}' for i in range(8)},
            'dendr_historical_eight_labels')
    for pattern in patterns:
        require(pattern['isi_s'] == [float(s) for s in pattern['historical_isi_decimal_s']] and
                len(pattern['isi_s']) == 4 and all(math.isfinite(v) and v > 0 for v in pattern['isi_s']),
                'dendr_historical_nominal_intervals')
        # These retained ticks describe the old 20000 Hz corpus, not this run.
        pattern.pop('expected_source_ticks', None)
        pattern.pop('expected_relative_ticks', None)
    return dict(kind='dendr_timelearner2_source_request', schema_version=1,
        id=f'span{span}-f2000-{clock}-historical', nominal_span_ms=span, frequency_hz=2000,
        clock_policy=clock, stage='historical_measurement', patterns=patterns,
        historical_source_record=record, neuron_instantiated=False, scientific_verdict=None)


def prepare_historical(snapshot, output):
    output = Path(output).absolute()
    require(not output.exists() and output.parent.is_dir(), 'dendr_source_requests_new_output')
    output.mkdir()
    records = {}
    for span in SPANS:
        for clock in CLOCKS:
            request = historical_request(snapshot, span, clock)
            path = output/(request['id']+'.json')
            receipt = write_json_record(path, request, output_root=output)
            records[request['id']] = dict(path=path.name, bytes=receipt['file']['size'], sha256=receipt['file']['sha256'])
    index = dict(kind='dendr_timelearner2_historical_measurement_requests', schema_version=1,
        conditions=records, source_conditions=10, windows=80, maximum_whole_source_campaign_windows=5600,
        runtime_execution_allowed=False, native_calls=0, scientific_verdict=None)
    write_json_record(output/'index.json', index, output_root=output)
    return index


def _trace_observation(path, frequency):
    before = file_record(path)
    require(before['size'] <= 2*1024**2, 'dendr_source_trace_byte_limit')
    edges = []; widths = []; firings = []; was_high = False; high_count = 0; count = 0
    total_high = 0; previous_end = 0.; last_index = 0
    with path.open(newline='', encoding='ascii') as stream:
        reader = csv.reader(stream)
        columns = next(reader)
        require(columns in (['tick', 'relative_time_s', 'stimulus'],
            ['tick','relative_time_s','stimulus','one_shot_end_time_s','next_spike_index']), 'dendr_source_trace_columns')
        telemetry = len(columns) == 5
        for count, row in enumerate(reader, 1):
            require(len(row) == len(columns) and row[0] == str(count-1), 'dendr_source_trace_tick')
            time = float(row[1]); value = float(row[2]); tick = count-1
            require(math.isfinite(time) and abs(time-tick/frequency) <= 1e-12 and value in (0., 1.),
                    'dendr_source_trace_grid_or_value')
            high = value == 1.
            if telemetry:
                end = float(row[3]); index = int(row[4])
                require(math.isfinite(end) and end >= 0 and str(index) == row[4] and
                        last_index <= index <= 4, 'dendr_source_playback_telemetry')
                if end > 0 and end != previous_end:
                    require(index == len(firings) and high, 'dendr_source_firing_telemetry_disagrees')
                    firings.append(tick)
                previous_end = end; last_index = index
            if high and not was_high:
                edges.append(tick); high_count = 0
            if high: high_count += 1; total_high += 1
            if not high and was_high: widths.append(high_count)
            was_high = high
    if not telemetry:
        require(len(edges) == 4 and widths == [frequency//1000]*4, 'dendr_source_trace_incomplete_packet')
        firings = list(edges)
    require(count == frequency*3//2+1 and not was_high and len(firings) == 4 and
            (not telemetry or last_index == 4) and total_high == 4*(frequency//1000) and
            all(w > 0 and w % (frequency//1000) == 0 for w in widths), 'dendr_source_trace_incomplete_packet')
    require(file_record(path) == before, 'dendr_source_trace_changed')
    return dict(actual_onset_ticks=edges, pulse_high_sample_counts=widths, sample_count=count,
                trace_bytes=before['size'], trace_sha256=before['sha256'], actual_pulse_start_ticks=firings,
                total_high_sample_count=total_high, adjacent_pulses_form_continuous_high_segment=len(edges)<4)


def audit_source_gate(directory):
    root = Path(directory).resolve(strict=True)
    gate = load(root/'result.json'); process = load(root/'process/result.json')
    require(gate.get('kind') == 'timelearner_native_test_gate_result' and gate.get('validity') == 'valid' and
            gate.get('assertion_status') == 'passed' and gate.get('execution') == 'completed' and
            process.get('ownership_scope') == 'bound_cgroup' and process.get('all_processes_closed') is True and
            process.get('runtime_provenance') == 'loaded_files_captured' and process.get('returncode') == 0,
            'dendr_source_gate_not_admitted')
    specification = load(root/'specification.json')
    require(specification['expected_test_ids'] == ['DendrSourceOnly.DeclaredFiniteWindows'] and
            specification['schema_version'] == 6 and specification['cooperative_runtime_capture'] is True,
            'dendr_source_native_inventory')
    request_path = root/'native-inputs/dendr-source-request.json'
    request_raw = request_path.read_bytes(); request = load(request_path)
    result_path = root/'native/source-observations.json'; result = load(result_path)
    frequency = request['frequency_hz']; clock = request['clock_policy']; patterns = request['patterns']
    require(frequency in (2000, 20000) and clock in CLOCKS and request['nominal_span_ms'] in SPANS and
            request['kind'] == 'dendr_timelearner2_source_request' and request['schema_version'] == 1,
            'dendr_source_request_identity')
    expected_count = {'historical_measurement':8, 'remaining_corpus':272, 'full_corpus':280}.get(request['stage'])
    require(len(patterns) == expected_count and len({p['id'] for p in patterns}) == len(patterns),
            'dendr_source_declared_windows')
    require(result['kind'] == 'dendr_timelearner2_source_observations' and result['schema_version'] in (1, 2) and
            result['complete'] is True and result['request_sha256'] == hashlib.sha256(request_raw).hexdigest() and
            all(result[k] == request[k] for k in ('frequency_hz','clock_policy','stage','nominal_span_ms')) and
            result['source'] == dict(dataset_class='NDatasetMatrix', generator_class='NPulseGeneratorTransit',
                amplitude=1., pulse_length_s=.001, frequency_deviation=0., delay_s=2., state_generation=2,
                advance_sample_after_burst=False, loop_samples=True), 'dendr_source_result_binding')
    observations = result['observations']; require(len(observations) == len(patterns), 'dendr_source_observation_count')
    traces = []
    for index, (pattern, observed) in enumerate(zip(patterns, observations)):
        require(observed['id'] == pattern['id'] and observed['isi_s'] == pattern['isi_s'] and
                observed['neuron_instantiated'] is False and observed['source_graph_components'] == 1 and
                observed['playback_phase'] == 'before_children' and
                observed['trace'] == f'source-{index:03}.csv', 'dendr_source_observation_identity')
        path = root/'native'/observed['trace']
        require(path.resolve(strict=True).parent == (root/'native').resolve(strict=True) and not path.is_symlink(),
                'dendr_source_trace_alias')
        trace = _trace_observation(path, frequency)
        base_fields = {'actual_onset_ticks','pulse_high_sample_counts','sample_count','trace_bytes','trace_sha256'}
        require(all(observed[k] == trace[k] for k in (base_fields if result['schema_version'] == 1 else set(trace))),
                'dendr_source_trace_disagrees_with_native_summary')
        expected_origin = 0 if clock == 'reset_per_trial' else 86400*1000000+index*(frequency*3//2+1)*(1000000//frequency)
        require(observed['origin_microseconds'] == str(expected_origin), 'dendr_source_clock_policy_changed')
        if 'expected_source_ticks' in pattern:
            require(pattern['expected_source_ticks'] == trace['actual_pulse_start_ticks'], 'dendr_source_actual_ticks_not_declared')
        for expected_key, observed_key in [('expected_rising_edge_ticks','actual_onset_ticks'),
                                          ('expected_pulse_high_sample_counts','pulse_high_sample_counts')]:
            if expected_key in pattern:
                require(pattern[expected_key] == trace[observed_key], 'dendr_source_physical_waveform_not_declared')
        traces.append(dict(id=pattern['id'], isi_s=pattern['isi_s'], trace_record=file_record(path), **trace))
    return dict(kind='dendr_timelearner2_independent_source_readback', schema_version=1,
        request=request, observations=traces, gate_result=file_record(root/'result.json'),
        native_observations=file_record(result_path), runtime=file_record(root/'runtime.json'),
        all_complete_traces_independently_read=True, scientific_verdict=None)


def _negative_group(span, name, size, target, excluded):
    seed = (0x44454E4400000000 if name == 'Cal' else 0x44454E4410000000)+span
    rng = SplitMix64(seed); first, last = target[0], target[-1]
    low, high = first+4, last-4
    require(high-low >= 4, 'dendr_source_span_too_short_for_negative_corpus')
    accepted = []; attempts = 0
    while len(accepted) < size and attempts < 1000000:
        attempts += 1
        a = low+rng.below(high-low+1); b = low+rng.below(high-low+1)
        a, b = sorted((a, b)); ticks = (first, a, b, last)
        if b-a < 4 or ticks in excluded: continue
        excluded.add(ticks); accepted.append(ticks)
    require(len(accepted) == size, 'dendr_negative_corpus_rejection_limit')
    return accepted, dict(seed=f'0x{seed:016X}', candidate_attempts=attempts, rng_draws=rng.draws)


def corpus_pair(reset_gate, continuous_gate):
    audits = [audit_source_gate(reset_gate), audit_source_gate(continuous_gate)]
    require([a['request']['clock_policy'] for a in audits] == list(CLOCKS) and
            all(a['request']['frequency_hz'] == 2000 and a['request']['stage'] == 'historical_measurement' for a in audits),
            'dendr_corpus_requires_two_actual_coarse_clock_measurements')
    first, second = audits
    span = first['request']['nominal_span_ms']
    require(second['request']['nominal_span_ms'] == span and
            first['request']['patterns'] == second['request']['patterns'] and
            [(o['actual_pulse_start_ticks'],o['actual_onset_ticks'],o['pulse_high_sample_counts']) for o in first['observations']] ==
            [(o['actual_pulse_start_ticks'],o['actual_onset_ticks'],o['pulse_high_sample_counts']) for o in second['observations']],
            'dendr_historical_clock_measurements_disagree')
    historical = first['request']['patterns']
    measured = {o['id']:tuple(o['actual_pulse_start_ticks']) for o in first['observations']}
    waves = {o['id']:o for o in first['observations']}
    require({p['role'] for p in historical if p['id'] == 'matrix_0'} == {'target'}, 'dendr_historical_target_role')
    target = measured['matrix_0']; excluded = set(measured.values()); groups = {}; recipes = {}
    for name, count in [('Cal',16), ('Test',256)]:
        groups[name], recipes[name] = _negative_group(span, name, count, target, excluded)
    collisions = defaultdict(list)
    for sample_id, ticks in measured.items(): collisions[ticks].append(sample_id)
    common = dict(kind='dendr_timelearner2_measured_common_corpus', schema_version=1,
        nominal_span_ms=span, M=4, grid_hz=2000, negative_minimum_isi_s=.002,
        historical_source_proofs=audits, sampler='splitmix64-unbiased-rejection-pairs-v1', sampler_groups=recipes,
        historical_quantization_collisions=[dict(ids=ids, actual_source_ticks_2000=list(ticks))
            for ticks, ids in collisions.items() if len(ids)>1], runtime_execution_allowed=False,
        source_confirmation_pending=True, scientific_verdict=None)
    pair = {}
    for frequency in (2000, 20000):
        scale = frequency//2000; patterns = []
        for old in historical:
            ticks = measured[old['id']]
            isi = list(old['isi_s']) if frequency == 2000 else [t/2000 for t in (ticks[0], *(b-a for a,b in zip(ticks,ticks[1:])))]
            patterns.append(dict(id=old['id'], role=old['role'], group='Historical', isi_s=isi,
                historical_isi_decimal_s=old['historical_isi_decimal_s'],
                actual_source_ticks_2000=list(ticks), expected_source_ticks=[t*scale for t in ticks],
                expected_rising_edge_ticks=[t*scale for t in waves[old['id']]['actual_onset_ticks']],
                expected_pulse_high_sample_counts=[w*scale for w in waves[old['id']]['pulse_high_sample_counts']]))
        for group, values in groups.items():
            for index, ticks in enumerate(values):
                isi = [t/2000 for t in (ticks[0], *(b-a for a,b in zip(ticks,ticks[1:])))]
                patterns.append(dict(id=group.lower()+f'_{index:03}', role='negative', group=group, isi_s=isi,
                    actual_source_ticks_2000=list(ticks), expected_source_ticks=[t*scale for t in ticks],
                    expected_rising_edge_ticks=[t*scale for t in ticks],
                    expected_pulse_high_sample_counts=[frequency//1000]*4))
        pair[frequency] = dict(common, frequency_hz=frequency, patterns=patterns,
            historical_2000_uses_original_measured_program=True,
            historical_20000_uses_measured_coarse_tick_program=True)
    signature=dict(M=4,grid_hz=2000,pulse_width_grid_ticks=2,amplitude=1,
        patterns=[{k:p[k] for k in ('id','role','group','actual_source_ticks_2000')}
                  for p in pair[2000]['patterns']])
    fingerprint=hashlib.sha256(json.dumps(signature,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    for corpus in pair.values():corpus['physical_input_fingerprint_sha256']=fingerprint
    return pair


def confirmation_request(corpus, clock):
    frequency = corpus['frequency_hz']
    require(corpus['kind'] == 'dendr_timelearner2_measured_common_corpus' and clock in CLOCKS and
            frequency in (2000,20000), 'dendr_corpus_confirmation_identity')
    return dict(kind='dendr_timelearner2_source_request', schema_version=1,
        id=f"span{corpus['nominal_span_ms']}-f{frequency}-{clock}-confirmation",
        nominal_span_ms=corpus['nominal_span_ms'], frequency_hz=frequency, clock_policy=clock,
        stage='remaining_corpus' if frequency == 2000 else 'full_corpus',
        patterns=deepcopy(corpus['patterns'][8:] if frequency == 2000 else corpus['patterns']),
        neuron_instantiated=False, scientific_verdict=None)


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    allow_nan=False).encode()).hexdigest()


def audit_corpus_confirmation(corpora, historical_cases, confirmation_cases):
    """Re-read every actual trace; source admission alone cannot admit Train.

    Directories must already have been restored/verified from their lossless
    primary inventories by the caller. Saved kernel evidence is portable;
    fresh kernel inspection, when required, belongs on the original executor.
    No flags in the coordinator's aggregate result substitute for these reads.
    """
    corpora = Path(corpora).resolve(strict=True)
    historical_cases, confirmation_cases = [Path(p).resolve(strict=True)
                                            for p in (historical_cases, confirmation_cases)]
    index = load(corpora/'index.json')
    expected = {f'span{s}-f{f}' for s in SPANS for f in (2000, 20000)}
    require(index['kind'] == 'dendr_timelearner2_measured_corpus_index' and
            index['schema_version'] == 1 and set(index['corpora']) == expected,
            'dendr_confirmation_complete_corpus_index')
    require({p.name for p in confirmation_cases.iterdir()} == {
        f'span{s}-f{f}-{c}-confirmation' for s in SPANS for f in (2000, 20000) for c in CLOCKS},
        'dendr_confirmation_complete_case_set')
    require({p.name for p in historical_cases.iterdir()} == {
        f'span{s}-f2000-{c}-historical' for s in SPANS for c in CLOCKS},
        'dendr_confirmation_complete_historical_set')
    rows = []; fingerprints = {}
    for span in SPANS:
        normalized = []
        for frequency in (2000, 20000):
            key = f'span{span}-f{frequency}'; ref = index['corpora'][key]
            require(ref['path'] == key+'.json', 'dendr_confirmation_corpus_path')
            path = corpora/ref['path']; binding = file_record(path)
            require((binding['size'], binding['sha256']) == (ref['bytes'], ref['sha256']),
                    'dendr_confirmation_corpus_changed')
            corpus = load(path); patterns = corpus['patterns']; scale = frequency//2000
            require(corpus['kind'] == 'dendr_timelearner2_measured_common_corpus' and
                    corpus['schema_version'] == 1 and corpus['nominal_span_ms'] == span and
                    corpus['frequency_hz'] == frequency and corpus['grid_hz'] == 2000 and
                    corpus['M'] == 4 and len(patterns) == 280 and
                    [p['id'] for p in patterns] == [*[f'matrix_{i}' for i in range(8)],
                        *[f'cal_{i:03}' for i in range(16)], *[f'test_{i:03}' for i in range(256)]],
                    'dendr_confirmation_corpus_contract')
            signature = dict(M=4, grid_hz=2000, pulse_width_grid_ticks=2, amplitude=1,
                patterns=[{k:p[k] for k in ('id', 'role', 'group', 'actual_source_ticks_2000')}
                          for p in patterns])
            fingerprint = _digest(signature)
            require(fingerprint == ref['physical_input_fingerprint_sha256'] ==
                    corpus['physical_input_fingerprint_sha256'], 'dendr_confirmation_fingerprint')
            excluded = {tuple(p['actual_source_ticks_2000']) for p in patterns[:8]}
            for name, count, start in [('Cal', 16, 8), ('Test', 256, 24)]:
                negatives, recipe = _negative_group(span, name, count,
                    tuple(patterns[0]['actual_source_ticks_2000']), excluded)
                require([tuple(p['actual_source_ticks_2000']) for p in patterns[start:start+count]] == negatives and
                        corpus['sampler_groups'][name] == recipe and
                        all(p['role'] == 'negative' and p['group'] == name for p in patterns[start:start+count]),
                        'dendr_confirmation_negative_sampling')
            for clock in CLOCKS:
                case_id = key+'-'+clock+'-confirmation'
                final = audit_source_gate(confirmation_cases/case_id)
                require(final['request'] == confirmation_request(corpus, clock),
                        'dendr_confirmation_request_corpus_binding')
                audits = [final]; observations = final['observations']
                if frequency == 2000:
                    initial = audit_source_gate(historical_cases/(key+'-'+clock+'-historical'))
                    require(initial['request']['stage'] == 'historical_measurement' and
                            initial['request']['clock_policy'] == clock and initial['request']['frequency_hz'] == frequency and
                            initial['request']['nominal_span_ms'] == span and
                            len(initial['request']['patterns']) == 8,
                            'dendr_confirmation_historical_identity')
                    proof = corpus['historical_source_proofs'][list(CLOCKS).index(clock)]
                    require(initial['native_observations']['sha256'] == proof['native_observations']['sha256'] and
                            initial['gate_result']['sha256'] == proof['gate_result']['sha256'],
                            'dendr_confirmation_historical_proof_changed')
                    for actual, declared in zip(initial['request']['patterns'], patterns[:8]):
                        require(all(actual[k] == declared[k] for k in
                            ('id', 'role', 'isi_s', 'historical_isi_decimal_s')),
                            'dendr_confirmation_historical_program_changed')
                    observations = initial['observations']+observations; audits.insert(0, initial)
                require(len(observations) == 280, 'dendr_confirmation_280_actual_windows')
                waveform = []; inventory = []
                for pattern, measured in zip(patterns, observations):
                    require(pattern['id'] == measured['id'] and pattern['isi_s'] == measured['isi_s'] and
                            pattern['expected_source_ticks'] == measured['actual_pulse_start_ticks'] and
                            pattern['expected_rising_edge_ticks'] == measured['actual_onset_ticks'] and
                            pattern['expected_pulse_high_sample_counts'] == measured['pulse_high_sample_counts'],
                            'dendr_confirmation_actual_waveform_changed')
                    for name in ('actual_pulse_start_ticks', 'actual_onset_ticks', 'pulse_high_sample_counts'):
                        require(all(t % scale == 0 for t in measured[name]),
                                'dendr_confirmation_noncommon_grid')
                    require([t//scale for t in measured['actual_pulse_start_ticks']] ==
                            pattern['actual_source_ticks_2000'], 'dendr_confirmation_actual_common_ticks')
                    waveform.append(dict(id=measured['id'], **{k:[t//scale for t in measured[k]] for k in
                        ('actual_pulse_start_ticks', 'actual_onset_ticks', 'pulse_high_sample_counts')}))
                    inventory.append(dict(id=measured['id'], bytes=measured['trace_bytes'], sha256=measured['trace_sha256']))
                normalized.append((fingerprint, waveform))
                rows.append(dict(id=case_id, frequency_hz=frequency, clock_policy=clock, nominal_span_ms=span,
                    actual_windows=280, corpus=binding, physical_input_fingerprint_sha256=fingerprint,
                    actual_normalized_waveforms_sha256=_digest(waveform), trace_inventory_sha256=_digest(inventory),
                    trace_bytes=sum(o['trace_bytes'] for o in observations),
                    gates=[{k:a[k] for k in ('gate_result', 'native_observations', 'runtime')} for a in audits]))
            require(file_record(path) == binding, 'dendr_confirmation_corpus_changed_during_audit')
        require(all(item == normalized[0] for item in normalized),
                'dendr_confirmation_frequency_or_clock_pair_disagrees')
        fingerprints[str(span)] = normalized[0][0]
    require(len(rows) == 20 and sum(r['actual_windows'] for r in rows) == 5600,
            'dendr_confirmation_complete_scientific_coverage')
    return dict(kind='dendr_timelearner2_source_admission', schema_version=1,
        source_conditions=20, scientific_source_windows=5600, complete_gate_reads=30,
        all_actual_traces_independently_read=True, source_generator_admitted=True,
        neural_training_admitted=False, scientific_trains=0, source_files_deleted=0,
        physical_input_fingerprints_by_span=fingerprints, conditions=rows, scientific_verdict=None)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare-historical', 'audit-gate'))
    parser.add_argument('source', type=Path); parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    if args.action == 'prepare-historical':
        result = prepare_historical(args.source, args.output)
    else:
        result = audit_source_gate(args.source)
        write_json_record(args.output, result, output_root=args.output.parent)
    print(json.dumps(dict(output=str(args.output), kind=result['kind'], scientific_verdict=None)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
