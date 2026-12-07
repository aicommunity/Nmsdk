"""Frozen eight-pattern orders balanced by position and immediate predecessor.

Cyclic rotations preserve every non-boundary predecessor. These eight rows
instead contain every directed pair of distinct samples exactly once, across
the seven within-row transitions. They do not balance more distant history or
constitute independent stochastic repetitions. The native cadence/reset path
continues to construct and validate all physical jobs.
"""
from collections import Counter
from copy import deepcopy
from pathlib import Path

from . import frozen_physical_iti_study as iti
from .model_identity import canonical_model_sha256 as sha
from .native_evidence import require
from .native_pipeline_worker import validate_job


PROTOCOL = 'frozen_eight_pattern_predecessor_balanced_order_and_reset_v1'


def balanced_orders(sample_ids):
    """Return eight deterministic rows, each sample in each position once."""
    require(type(sample_ids) in (list, tuple) and len(sample_ids) == 8 and
            all(type(s) is str and bool(s) for s in sample_ids) and
            len(set(sample_ids)) == 8, 'order_requires_eight_unique_sample_ids')
    # Consecutive differences modulo eight are 1,6,3,4,5,2,7. Translating
    # this row by each residue therefore covers all 56 directed pairs.
    first = (0, 1, 7, 2, 6, 3, 5, 4)
    rows = [[sample_ids[(i+shift) % 8] for i in first] for shift in range(8)]
    pairs = Counter((a, b) for row in rows for a, b in zip(row, row[1:]))
    require(pairs == Counter({(a, b): 1 for a in sample_ids for b in sample_ids if a != b}) and
            all({row[i] for row in rows} == set(sample_ids) for i in range(8)),
            'order_internal_position_or_predecessor_balance')
    return rows


def declare_job(original, run_id, *, order_index, cadence, reset_policy):
    require(type(order_index) is int and 0 <= order_index < 8, 'order_invalid_index')
    # Reuse the production validation of source model, labels, tick lattice,
    # original windows and explicitly reset source state. Never reorder the
    # source itself: its closing tail belongs to its original final trial.
    base, baseline = iti.declare_job(original, run_id, rotation=0, cadence=cadence,
                                     reset_policy=reset_policy)
    sample_ids = [t['sample_id'] for t in original['trials']]
    order = balanced_orders(sample_ids)[order_index]
    by_id = {t['sample_id']: t for t in base['trials']}
    frequency = baseline['frequency_hz']
    duration_ticks = round(baseline['duration_before_final_trial']*frequency)
    requests = []
    for position, sample_id in enumerate(order):
        trial = by_id[sample_id]
        ticks = duration_ticks if position < 7 else max(2*frequency,
            sum(round(v*frequency) for v in trial['pattern_isi']) + 1 + 2*frequency)
        requests.append(dict(trial, run_id=run_id,
            trial_id=f'{run_id}/balanced-order-{order_index}/position-{position}',
            duration=ticks/frequency, maximum_samples=ticks+5,
            reset_policy='reset_per_trial' if position == 0 else reset_policy))
    job = deepcopy(base)
    job.pop('sha256')
    job.update(trials=requests, maximum_model_ticks=sum(t['maximum_samples']-1 for t in requests))
    job['sha256'] = sha(job)
    validate_job('physical-model-evaluate', job, (job['source_model_data'],))
    target_position = next(i for i, t in enumerate(requests) if t['label'] == 'target')
    design = {k: v for k, v in baseline.items() if k != 'rotation'}
    design.update(protocol_id=PROTOCOL, order_index=order_index, sample_order=order,
        original_sample_order=sample_ids, target_position=target_position,
        target_predecessor=None if target_position == 0 else order[target_position-1],
        final_observation_duration=requests[-1]['duration'],
        balance_scope='eight_rows_all_positions_and_all_56_directed_adjacent_pairs',
        higher_order_history_balanced=False, all_permutations_checked=False)
    return job, design


def condition(job, design, runtime, *, threshold):
    require(design.get('protocol_id') == PROTOCOL, 'order_condition_protocol_mismatch')
    return iti.condition(job, design, runtime, threshold=threshold, protocol_source=Path(__file__))


def run_case(declaration, runtime_path, output, *, run_id, order_index, cadence,
             reset_policy, maximum_wall_seconds, process_policy):
    from .frozen_physical_trial_study import run_declared_case
    return run_declared_case(declaration, runtime_path, output, run_id=run_id,
        study=dict(order_index=order_index, cadence=cadence, reset_policy=reset_policy),
        declare_job=declare_job, bind_condition=condition, expected_trials=8,
        protocol_id=PROTOCOL, result_kind='timelearner_frozen_predecessor_balanced_result',
        maximum_wall_seconds=maximum_wall_seconds, process_policy=process_policy)
