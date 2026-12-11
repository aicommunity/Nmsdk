"""Translate exact428 source inputs plus EXTERNAL freeze into decoder442 JSON.

Pure request construction, not runtime admission or physical archive validation.
The case runner must first bind the real post-Cal export, Cal reading, complete
roster, typed physical images and the frozen thresholds. Test data never select
the model, threshold, schedule or training rule. No source packet routing.
"""
import copy
import json
import math
import re

import p8_common_input_panels as panels
import p8_independent_evaluation as evaluation

FREEZE_FIELDS = frozenset(('kind', 'schema_version', 'run_id', 'source_evaluation_record',
    'export_manifest_sha256', 'calibration_report_sha256', 'tree_sha256',
    'source_model_sha256', 'bindings_sha256', 'recipients'))
RECIPIENT_FIELDS = frozenset(('receiver_id', 'target_sample_id', 'model_sha256',
                              'threshold', 'calibration_state'))
TERMINAL_CAL = frozenset(('Confirmed', 'NoMeasuredGap', 'CandidateRejected',
    'ConfirmationFailed', 'BudgetExhausted', 'InvalidObservation'))


def need(condition, reason):
    if not condition:
        raise ValueError('p8_native_evaluation_request_' + reason)


def strict(raw):
    need(type(raw) is bytes and 0 < len(raw) <= 1024**2, 'raw_size')
    def pairs(rows):
        out = {}
        for key, value in rows:
            need(key not in out, 'duplicate_key')
            out[key] = value
        return out
    def constant(_):
        raise ValueError('p8_native_evaluation_request_nonfinite_json')
    value = json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=constant)
    need(type(value) is dict, 'object')
    return value


def signature(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None


def trial(row):
    return dict(sample_id=row['sample_id'], isi_s=copy.deepcopy(row['isi_s']),
                source_ticks=copy.deepcopy(row['source_ticks']), end_tick=row['end_tick'])


def build_phase_suite(evaluation_raw,panel_raw,corpus_raw,freeze_raw):
    """Author all declared readout phases; never admit or execute a model.

    Applicable to every original duration and terminal Cal state, including
    NoMeasuredGap. Each cold request requires its own actual fresh import.
    The caller must bind the independently read original export beforehand.
    """
    source=strict(evaluation_raw)
    ordinary=[build(evaluation_raw,panel_raw,corpus_raw,freeze_raw,phase)
        for phase in ('IndependentTest','HistoricalReadout')]
    cold=[build(evaluation_raw,panel_raw,corpus_raw,freeze_raw,'ColdTargetReplay',cold_index=i)
        for i in range(source['unique_target_classes'])]
    need(all(len(request['trials'])==1 and request['first_ordinal']==i for i,request in enumerate(cold)),
        'each_cold_target_has_one_distinct_import_request')
    return dict(kind='axone_P8_frozen_evaluation_phase_suite',schema_version=1,
        requests=ordinary+cold,cold_fresh_imports_required=len(cold),
        independent_Test_executed=False,historical_readout_executed=False,
        native_cold_import_performed=False,Train_reexecuted=False,runtime_admission_attested=False)


def build_phase_packet(evaluation_raw, panel_raw, corpus_raw, freeze_raw):
    """Native JSON-lines input, with one distinct cold import per target.

    This only declares post-Cal observations. The caller must independently
    bind the real accepted parent, frozen files, runtime and capacity admission.
    """
    suite=build_phase_suite(evaluation_raw,panel_raw,corpus_raw,freeze_raw)
    source=strict(evaluation_raw);frozen=strict(freeze_raw)
    header=dict(kind='axone_p8_scientific_evaluation_phase_packet',schema_version=1,
        case_id=frozen['run_id'],source_evaluation_record=panels.raw_record(evaluation_raw),
        requests=len(suite['requests']),unique_targets=source['unique_target_classes'])
    rows=[header]+[dict(request=request) for request in suite['requests']]
    lines=[evaluation.canonical(row) for row in rows]
    need(all(len(line)<=1024**2 for line in lines),'bounded_phase_packet_line')
    packet=b''.join(lines)
    need(len(packet)<=32*1024**2,'bounded_complete_phase_packet')
    return packet,dict(expected_windows=sum(len(r['trials']) for r in suite['requests']),
        expected_fresh_imports=1+suite['cold_fresh_imports_required'],
        phase_requests=len(suite['requests']),Train_reexecuted=False,runtime_admission_attested=False)


def build(evaluation_raw, panel_raw, corpus_raw, freeze_raw, phase, *, cold_index=None):
    """One whole phase; ColdTargetReplay is ONE target after a fresh import.

    No frozen hash is inferred from current model objects. Externally supplied
    freeze values remain expectations which the physical component must check.
    A syntactically valid request cannot attest export/Cal provenance by itself.
    """
    source = strict(evaluation_raw)
    strict(panel_raw); corpus = strict(corpus_raw)
    evaluation.validate(source, panel_raw, corpus_raw)
    frozen = strict(freeze_raw)
    need(set(frozen) == FREEZE_FIELDS and frozen['kind'] == 'axone_p8_external_evaluation_freeze' and
         type(frozen['schema_version']) is int and frozen['schema_version'] == 1, 'freeze_schema')
    need(type(frozen['run_id']) is str and re.fullmatch('[A-Za-z0-9_./-]{1,512}', frozen['run_id']), 'run_id')
    need(frozen['source_evaluation_record'] == panels.raw_record(evaluation_raw), 'foreign_evaluation_source')
    for key in ('export_manifest_sha256', 'calibration_report_sha256', 'tree_sha256',
                'source_model_sha256', 'bindings_sha256'):
        need(signature(frozen[key]), 'freeze_' + key)
    recipients = frozen['recipients']
    need(type(recipients) is list and len(recipients) == source['receiver_count'], 'complete_frozen_roster')
    for actual, expected in zip(recipients, source['recipients']):
        need(type(actual) is dict and set(actual) == RECIPIENT_FIELDS and
             actual['receiver_id'] == expected['receiver_id'] and actual['target_sample_id'] == expected['target_sample_id'] and
             signature(actual['model_sha256']), 'frozen_receiver_identity')
        threshold = actual['threshold']
        need(type(threshold) in (int, float) and math.isfinite(threshold) and threshold > 0., 'frozen_threshold')
        need(type(actual['calibration_state']) is str and actual['calibration_state'] in TERMINAL_CAL, 'terminal_Cal')
    need(phase in evaluation.PHASES, 'unknown_phase')
    selected, = [row for row in source['phases'] if row['purpose'] == phase]
    first = 0
    if phase == 'ColdTargetReplay':
        need(type(cold_index) is int and 0 <= cold_index < len(selected['trials']), 'one_fresh_cold_index')
        rows = [selected['trials'][cold_index]]
        # A persistent store keys declarations by (phase, ordinal). Reusing0
        # after each import would collide for several unique target classes.
        first = cold_index
    else:
        need(cold_index is None, 'cold_index_on_other_phase')
        rows = selected['trials']
    targets = source['phases'][0]['trials'][:source['unique_target_classes']]
    cal = [dict(sample_id=row['id'], isi_s=copy.deepcopy(row['isi_s']),
        source_ticks=copy.deepcopy(row['expected_source_ticks']), end_tick=source['end_tick'])
        for row in corpus['calibration_foils']]
    request = dict(kind='axone_arbor_independent_evaluation_request', schema_version=1,
        run_id=frozen['run_id'], frequency_hz=source['frequency_hz'], phase=phase, first_ordinal=first,
        targets=[trial(row) for row in targets], trials=[trial(row) for row in rows], calibration_foils=cal,
        test_foil_sample_ids=[row['sample_id'] for row in selected['trials'][source['unique_target_classes']:]]
                            if phase == 'IndependentTest' else [],
        recipients=copy.deepcopy(recipients),
        freeze={key:frozen[key] for key in ('export_manifest_sha256', 'calibration_report_sha256',
                                          'tree_sha256', 'source_model_sha256', 'bindings_sha256')},
        limits=dict(maximum_window_scalars=16000000, maximum_window_events=200000))
    need(len(evaluation.canonical(request)) <= 1024**2, 'request_size')
    return request
