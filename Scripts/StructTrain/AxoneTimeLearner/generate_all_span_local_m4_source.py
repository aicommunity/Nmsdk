"""Declare fifty P5 conditions on the same five historical/main input corpora."""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import socket
import sys

BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
OUTPUT = BASE+'/P5/all-spans-local-m4-source-v1'
SPANS = (25, 50, 100, 200, 480)
METHODS = ('uniform_managed', 'uniform_teacher_plastic', 'uniform_teacher_frozen',
           'uniform_activity_plastic', 'uniform_activity_frozen', 'hetero_managed',
           'hetero_teacher_plastic', 'hetero_teacher_frozen', 'hetero_activity_plastic', 'hetero_activity_frozen')


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()


def inputs():
    return [BASE+'/P5/local-m4-v1/'+name+'.json' for name in METHODS] + [
        BASE+'/P6/main-inputs-v1/span'+str(span)+'_f20000.json' for span in SPANS]


def generate(source, output):
    baseline = json.loads((source/(BASE+'/P5/local-m4-v1/uniform_teacher_plastic.json')).read_bytes())
    baseline_last = sum(baseline['source_isi_s'])
    files = {}; cases = []
    for span in SPANS:
        corpus_path = BASE+'/P6/main-inputs-v1/span'+str(span)+'_f20000.json'
        corpus_raw = (source/corpus_path).read_bytes(); corpus = json.loads(corpus_raw)
        assert corpus['nominal_span_ms'] == span and corpus['M'] == 4 and corpus['frequency_hz'] == 20000
        assert len(corpus['historical_matrix']) == 8 and len(corpus['calibration_foils']) == 16
        assert len(corpus['independent_test_foils']) == 256 and corpus['models_executed'] is False
        target = corpus['target']
        for method in METHODS:
            original = json.loads((source/(BASE+'/P5/local-m4-v1/'+method+'.json')).read_bytes())
            value = copy.deepcopy(original); case_id = 'span'+str(span)+'_'+method
            teacher = baseline['teacher_first_isi_s'] + (sum(target['isi_s'])-baseline_last)
            value.update(kind='axone_all_spans_local_m4_source_configuration', id=case_id, span_ms=span,
                runtime_execution_allowed=False, actual_native_execution_performed=False,
                source_isi_s=target['isi_s'], expected_source_ticks=target['expected_source_ticks'],
                teacher_first_isi_s=teacher, scientific_result=None,
                teacher_timing_rule='same offset after last input as the declared 25 ms pilot; no Test-dependent timing',
                teacher_offset_after_last_input_s=teacher-sum(target['isi_s']),
                evaluation_corpus_workspace_path=corpus_path,
                evaluation_corpus_sha256=hashlib.sha256(corpus_raw).hexdigest(),
                evaluation_corpus_shared_with_main_training=True,
                source_prototype_workspace_path=BASE+'/P5/local-m4-v1/'+method+'.json',
                prealigned_positive_control=False,
                protocol_id='P5-all-spans-local-m4-source-v1')
            assert len(value['source_isi_s']) == len(value['expected_source_ticks']) == 4
            assert sum(target['isi_s']) < teacher < value['end_tick']/value['frequency_hz']
            # Duration is the only input factor. Local time constants, weights,
            # initial delays, budgets, source pulse width and amplitudes stay fixed.
            changed = {'kind', 'id', 'source_isi_s', 'expected_source_ticks', 'teacher_first_isi_s',
                       'evaluation_corpus_workspace_path', 'evaluation_corpus_sha256'}
            assert all(value[key] == item for key, item in original.items() if key not in changed)
            path = OUTPUT+'/'+case_id+'.json'; raw = encoded(value)
            files[path] = raw
            cases.append({'id': case_id, 'span_ms': span, 'method': value['method'],
                          'workspace_path': path, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
    assert len(cases) == len({c['id'] for c in cases}) == 50
    manifest = {'kind': 'axone_all_spans_local_m4_source_contract', 'schema_version': 1,
        'protocol_id': 'P5-all-spans-local-m4-source-v1', 'runtime_execution_allowed': False,
        'spans_ms': list(SPANS), 'conditions': cases, 'condition_count': 50,
        'maximum_training_windows': 6400, 'maximum_training_samples': 6400*30001,
        'source_class': 'NPulseGeneratorTransit', 'M': 4,
        'source_frequency_hz': 20000, 'source_amplitude': 1, 'source_pulse_width_s': .001,
        'local_trace_time_constant_s': .02, 'local_learning_rate_s': .005,
        'fixed_profile_across_spans': True, 'trace_scaling_is_separate_future_factor': True,
        'calibration_and_test_read_by_training': False, 'classification_evaluated': False,
        'managed_reference_and_four_local_variants_per_initial_state': True,
        'prealigned_control': 'Existing accepted-delay 25 ms pilot remains separate; no learned delay is claimed for other spans.',
        'models_executed': False, 'scientific_result': None,
        'remaining_before_execution': ['Native fixture and independent audit must support all five durations.',
            'Publish a separately hashed runtime contract and resource forecast before execution.',
            'Accept cold feedback initialization and preserve the original failed pilot.']}
    files[OUTPUT+'/manifest.json'] = encoded(manifest)
    for name, raw in files.items():
        assert len(raw) <= 1024**2 and encoded(json.loads(raw)) == raw
        path = output/name; path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            assert path.read_bytes() == raw, 'all_span_frozen_source_changed'
        else:
            path.write_bytes(raw)
    return files


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root', type=Path, required=True)
    p.add_argument('--output-root', type=Path, required=True)
    a = p.parse_args(); sys.dont_write_bytecode = True
    assert socket.gethostname().upper() == 'AQUA3060'
    files = generate(a.source_root.resolve(strict=True), a.output_root.resolve())
    print(json.dumps({'source_conditions': 50, 'spans_ms': list(SPANS), 'files': len(files),
                      'runtime_execution_allowed': False, 'models_executed': False}))


if __name__ == '__main__':
    main()
