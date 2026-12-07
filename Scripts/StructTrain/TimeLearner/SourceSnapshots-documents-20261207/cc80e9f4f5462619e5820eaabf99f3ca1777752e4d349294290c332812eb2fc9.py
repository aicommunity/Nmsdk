"""Summarize every declared cadence condition, including valid negative results.

Baseline transfer controls must be named separately. A sample row can never
establish the response counts of the other conditions.
"""
import math


def summarize(rows, expected_phases, *, extra_phases=()):
    expected, extra = tuple(expected_phases), tuple(extra_phases)
    if not expected or len(set(expected)) != len(expected) or len(set(extra)) != len(extra) or set(expected) & set(extra):
        raise ValueError('matrix_phase_declaration')
    observed, accepted, rejected, controls = set(), {}, {}, {}
    for phase, row in rows:
        if phase in observed:
            raise ValueError('matrix_duplicate_phase:' + phase)
        observed.add(phase)
        if phase in extra:
            controls[phase] = row
            continue
        if phase not in expected or row.get('phase') != phase:
            raise ValueError('matrix_unexpected_phase:' + phase)
        if row.get('execution') != 'completed' or row.get('validity') != 'valid':
            rejected[phase] = row
            continue
        c = row['counts']
        if any(type(c.get(k)) is not int or c[k] < 0 for k in ('TP', 'FP', 'FN', 'TN')):
            raise ValueError('matrix_invalid_counts:' + phase)
        if c['TP'] + c['FN'] != 1 or c['FP'] + c['TN'] != 7:
            raise ValueError('matrix_incomplete_counts:' + phase)
        for k, value in [('targets', 1), ('foils', 7)]:
            if k in c and c[k] != value:
                raise ValueError('matrix_inconsistent_counts:' + phase)
        ratios = dict(accuracy=(c['TP'] + c['TN']) / 8, target_hit_rate=c['TP'], foil_response_rate=c['FP'] / 7)
        for k, value in ratios.items():
            if k in c and (type(c[k]) not in (int, float) or not math.isfinite(c[k]) or abs(c[k] - value) > 1e-12):
                raise ValueError('matrix_inconsistent_ratio:' + phase)
        accepted[phase] = {k: c[k] for k in ('TP', 'FP', 'FN', 'TN')}
    missing = [p for p in expected if p not in observed]
    imperfect = {p: c for p, c in accepted.items() if c != dict(TP=1, FP=0, FN=0, TN=7)}
    return dict(declared_conditions=len(expected), accepted_conditions=len(accepted),
                all_declared_conditions_valid=not missing and not rejected,
                missing_phases=missing, rejected_phases=rejected,
                extra_control_count=len(controls), counts_by_phase=accepted,
                imperfect_conditions=imperfect,
                perfect_conditions=len(accepted) - len(imperfect),
                all_accepted_conditions_perfect=bool(accepted) and not imperfect,
                scientific_verdict=None)
