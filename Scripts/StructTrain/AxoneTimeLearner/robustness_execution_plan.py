"""Expand every P7 presentation and attribute actual events without model calls.

Plans remain unbound: an independent P4/P5/P6 parent admission, frozen graph,
threshold, native implementation and resource admission are still required.
Event attribution consumes already audited onset ticks, never analogue peaks.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
INPUT = BASE+'/P7/all-spans-robustness-source-v1'
OUTPUT = BASE+'/P7/all-spans-robustness-execution-source-v1'
SPANS = (25, 50, 100, 200, 480)
MAXIMUM_SAMPLES = 1000001


def need(value, reason):
    if not value:
        raise ValueError(reason)


def integer(value, minimum=0):
    need(type(value) is int and value >= minimum, 'P7_execution_integer_required')
    return value


def encoded(value):
    # Compact source configs avoid duplicating the already published corpora.
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(',', ':'), allow_nan=False)+'\n').encode('utf-8')


def record(name, raw):
    return {'workspace_path': name, 'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest()}


def window(identity, pointer, begin, end, expected):
    begin, end = integer(begin), integer(end)
    need(end >= begin and 0 < end-begin+1 <= MAXIMUM_SAMPLES,
         'P7_execution_window_budget')
    ticks = [integer(tick, 1) for tick in expected]
    need(ticks and all(a < b for a, b in zip(ticks, ticks[1:])) and
         begin < ticks[0] <= ticks[-1] <= end, 'P7_execution_source_outside_window')
    return {'id': identity, 'source_isi_pointer': pointer,
            'clock_origin_tick': begin, 'end_tick': end,
            'local_end_tick': end-begin, 'maximum_samples': end-begin+1,
            'expected_absolute_source_ticks': ticks,
            'expected_local_source_ticks': [tick-begin for tick in ticks],
            'reset_before_window': True}


def block(identity, role, source, requested_end, owner, original_target_end=None):
    first, last = source[0], source[-1]
    requested_end = integer(requested_end)
    need(first <= last <= min(requested_end, owner['end_tick']),
         'P7_execution_response_not_observed')
    result = {'id': identity, 'role': role, 'window_id': owner['id'],
              'first_source_tick': first, 'last_source_tick': last,
              'requested_response_begin_tick': last,
              'requested_response_end_tick': requested_end,
              'observed_response_begin_tick': last,
              'observed_response_end_tick': min(requested_end, owner['end_tick']),
              'response_right_censored': owner['end_tick'] < requested_end}
    if original_target_end is not None:
        result['original_target_end_tick'] = integer(original_target_end)
    return result


def make_plan(corpus, corpus_record):
    need(corpus['kind'] == 'axone_all_spans_robustness_source_corpus' and
         corpus['schema_version'] == 1 and corpus['span_ms'] in SPANS and
         corpus['frequency_hz'] == 20000 and corpus['M'] == 4 and
         corpus['runtime_execution_allowed'] is False and corpus['models_executed'] is False,
         'P7_execution_unbound_corpus_required')
    groups = []

    def single(pointer, row, phase, **extra):
        identity = 'single_'+str(len(groups)).zfill(4)
        owner = window(identity+'_w0', pointer+'/isi_s', 0,
                       corpus['single_pattern_end_tick'], row['expected_source_ticks'])
        groups.append({'id': identity, 'phase': phase, 'stimulus_id': row['id'],
                       'windows': [owner],
                       'blocks': [block('block0', row['role'], row['expected_source_ticks'],
                                        corpus['single_pattern_end_tick'], owner,
                                        row.get('intended_original_target_end_tick'))], **extra})

    single('/nominal_target_exact', corpus['nominal_target_exact'], 'nominal')
    for level_index, level in enumerate(corpus['jitter']):
        need(len(level['presentation_variant_indices']) == 100,
             'P7_execution_jitter_presentations_missing')
        for presentation, variant_index in enumerate(level['presentation_variant_indices']):
            integer(variant_index)
            need(variant_index < len(level['variants']), 'P7_execution_jitter_variant_missing')
            single(f'/jitter/{level_index}/variants/{variant_index}',
                   level['variants'][variant_index], 'jitter',
                   jitter_basis_points=level['basis_points_of_span'],
                   presentation_index=presentation, variant_index=variant_index,
                   repeated_presentations_are_independent_samples=False)
    for index, row in enumerate(corpus['causal_interventions']):
        single(f'/causal_interventions/{index}', row, 'causal_intervention')

    single_count = len(groups)
    for stream_index, row in enumerate(corpus['continuous_streams']):
        base = f'/continuous_streams/{stream_index}'
        owners, blocks = [], []
        if row['reset_before_each_pattern']:
            for index, item in enumerate(row['blocks']):
                owners.append(window(row['id']+'_w'+str(index),
                                     base+f'/blocks/{index}/source_isi_s_after_reset',
                                     item['reset_before_block_at_tick'],
                                     item['reset_capture_end_tick'],
                                     item['expected_absolute_source_ticks']))
        else:
            owners.append(window(row['id']+'_w0', base+'/source_isi_s', 0,
                                 row['end_tick'], row['expected_source_ticks']))
        need(len(owners) == row['root_windows'] and len(row['blocks']) == 8,
             'P7_execution_stream_inventory_changed')
        need(owners[0]['clock_origin_tick'] == 0 and owners[-1]['end_tick'] == row['end_tick'] and
             all(a['end_tick']+1 == b['clock_origin_tick'] for a, b in zip(owners, owners[1:])),
             'P7_execution_reset_coverage_gap')
        for index, item in enumerate(row['blocks']):
            owner = owners[index] if row['reset_before_each_pattern'] else owners[0]
            blocks.append(block('block'+str(index), item['role'],
                                item['expected_absolute_source_ticks'],
                                item['frozen_P6_response_end_tick'], owner))
        groups.append({'id': row['id'], 'phase': 'stream', 'stimulus_id': row['id'],
                       'cyclic_rotation': row['cyclic_rotation'],
                       'last_to_first_gap_ticks': row['last_to_first_gap_ticks'],
                       'reset_before_each_pattern': row['reset_before_each_pattern'],
                       'windows': owners, 'blocks': blocks})
    windows = [w for g in groups for w in g['windows']]
    need(single_count == corpus['single_pattern_presentations_per_frozen_model'] and
         len(groups)-single_count == 48 and len(windows)-single_count == 216 and
         len({g['id'] for g in groups}) == len(groups) and
         len({w['id'] for w in windows}) == len(windows), 'P7_execution_inventory_changed')
    return {'kind': 'axone_all_spans_robustness_execution_source_plan', 'schema_version': 1,
            'span_ms': corpus['span_ms'], 'frequency_hz': 20000, 'corpus_record': corpus_record,
            'runtime_execution_allowed': False, 'models_executed': False,
            'parent_models_bound': False, 'required_training_parent_families': ['P4', 'P5'],
            'calibration_and_training_in_P7': False,
            'required_evaluation_parent': 'independently audited P6 frozen archive and threshold',
            'event_assignment': 'same root window; unique eligible block only; preserve ambiguity',
            'reset_censoring': 'reset ends the observed response; retain the requested P6 end separately',
            'groups': groups, 'group_count': len(groups), 'root_windows': len(windows),
            'samples_per_frozen_model': sum(w['maximum_samples'] for w in windows),
            'maximum_window_samples': max(w['maximum_samples'] for w in windows),
            'response_blocks_censored_by_reset': sum(b['response_right_censored']
                for g in groups for b in g['blocks'])}


def attribute_events(group, events, observed_samples):
    """Assign audited onset ticks once; do not infer training or accuracy.

    Each input onset is relative to its own root window. Full CSV/source/graph
    verification remains the independent reader's responsibility. Every owned
    window must have an explicit complete sample count; a missing window is
    never interpreted as an empty event list. In reset
    conditions an event cannot be assigned across the preceding root reset.
    """
    owners = {w['id']: w for w in group['windows']}
    need(len(owners) == len(group['windows']), 'P7_execution_duplicate_window')
    need(set(observed_samples) == set(owners) and all(
        type(observed_samples[name]) is int and observed_samples[name] == owner['maximum_samples']
        for name, owner in owners.items()), 'P7_execution_incomplete_window_coverage')
    blocks = group['blocks']
    need(len({b['id'] for b in blocks}) == len(blocks), 'P7_execution_duplicate_block')
    totals = {b['id']: {'assigned_event_count': 0, 'ambiguous_event_count': 0,
                        'early_event_count': 0} for b in blocks}
    assignments, previous = [], {}
    for event in events:
        name, tick = event['window_id'], integer(event['local_onset_tick'])
        need(name in owners, 'P7_execution_event_unknown_window')
        owner = owners[name]
        need(tick <= owner['local_end_tick'] and tick > previous.get(name, -1),
             'P7_execution_event_outside_or_repeated')
        previous[name] = tick
        absolute = owner['clock_origin_tick']+tick
        own_blocks = [b for b in blocks if b['window_id'] == name]
        eligible = [b['id'] for b in own_blocks
                    if b['observed_response_begin_tick'] <= absolute <= b['observed_response_end_tick']]
        early = [b['id'] for b in own_blocks if b['first_source_tick'] <= absolute < b['last_source_tick']]
        for identity in early:
            totals[identity]['early_event_count'] += 1
        if len(eligible) == 1:
            totals[eligible[0]]['assigned_event_count'] += 1
            category, assigned = 'assigned', eligible[0]
        elif len(eligible) > 1:
            for identity in eligible:
                totals[identity]['ambiguous_event_count'] += 1
            category, assigned = 'ambiguous', None
        else:
            category, assigned = 'outside', None
        assignments.append({'window_id': name, 'local_onset_tick': tick,
                            'absolute_onset_tick': absolute, 'category': category,
                            'assigned_block': assigned, 'eligible_blocks': eligible,
                            'early_for_blocks': early})
    outcomes = []
    for item in blocks:
        count = totals[item['id']]
        presence = ('observed_response' if count['assigned_event_count'] else
                    'ambiguous_response' if count['ambiguous_event_count'] else
                    'right_censored_without_response' if item['response_right_censored'] else
                    'no_response')
        outcomes.append({'block_id': item['id'], 'role': item['role'], **count,
                         'response_presence': presence,
                         'response_right_censored': item['response_right_censored']})
    return {'group_id': group['id'], 'events': assignments, 'blocks': outcomes,
            'actual_event_count': len(assignments),
            'ambiguous_events': sum(e['category'] == 'ambiguous' for e in assignments),
            'outside_events': sum(e['category'] == 'outside' for e in assignments),
            'classification_accuracy_calculated': False}


def generate(source: Path, output: Path):
    manifest = json.loads((source/(INPUT+'/manifest.json')).read_bytes())
    need(manifest['runtime_execution_allowed'] is False and manifest['spans_ms'] == list(SPANS),
         'P7_execution_source_manifest_required')
    files, rows = {}, []
    for span in SPANS:
        matches = [r for r in manifest['corpora'] if r['span_ms'] == span]
        need(len(matches) == 1, 'P7_execution_source_span_inventory')
        reference = matches[0]
        name = INPUT+f'/span{span}_f20000.json'
        raw = (source/name).read_bytes()
        need(reference['workspace_path'] == name and reference['bytes'] == len(raw) and
             reference['sha256'] == hashlib.sha256(raw).hexdigest(), 'P7_execution_source_bytes_changed')
        plan = make_plan(json.loads(raw), record(name, raw))
        dest = OUTPUT+f'/span{span}_f20000.json'
        files[dest] = encoded(plan)
        rows.append({**record(dest, files[dest]), 'span_ms': span,
                     **{k: plan[k] for k in ('group_count', 'root_windows', 'samples_per_frozen_model',
                                            'maximum_window_samples', 'response_blocks_censored_by_reset')}})
    files[OUTPUT+'/manifest.json'] = encoded({
        'kind': 'axone_robustness_execution_source_manifest', 'schema_version': 1,
        'runtime_execution_allowed': False, 'models_executed': False,
        'spans_ms': list(SPANS), 'plans': rows,
        'full_P4_and_P5_parent_scope_retained': True,
        'actual_training_and_evaluation_parents_still_required': True})
    for name, raw in files.items():
        need(len(raw) <= 1024**2, 'P7_execution_config_exceeds_1MiB')
        path = output/name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            need(path.read_bytes() == raw, 'P7_execution_frozen_plan_changed')
        else:
            path.write_bytes(raw)
    return files
