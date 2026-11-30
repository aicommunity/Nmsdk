"""Exercise the new reader against actual historical CSV, then corrupt copies."""
from copy import deepcopy
import json
import math


def check(reader, canonical, baseline, output):
    output.mkdir()
    original = reader.read(baseline)
    raw = baseline.with_suffix('.csv').read_text(encoding='utf-8')
    accepted = reader.audit_window(baseline, canonical, reader.SHORT)
    results = [{'id': 'new_reader_accepts_actual_sealed_601_sample_trace', 'passed': True}]
    changes = [
        ('truncated_csv_rejected', lambda m: None, lambda rows: rows[:-1]),
        ('duplicated_tick_rejected', lambda m: None, lambda rows: [*rows[:2], rows[1], *rows[2:]]),
        ('wrong_absolute_clock_rejected', lambda m: None, lambda rows: alter(rows, 1, 1, '.0005')),
        ('nonfinite_signal_rejected', lambda m: None, lambda rows: alter(rows, 2, 4, 'nan')),
        ('nonbinary_source_rejected', lambda m: None, lambda rows: alter(rows, 2, 2, '.25')),
        ('partial_row_rejected', lambda m: None, lambda rows: [*rows[:2], ','.join(rows[2].split(',')[:-1]), *rows[3:]]),
        ('unreported_terminal_event_rejected', lambda m: m['terminal_events'][0].append(
            {'onset_tick': 1, 'end_tick': 2, 'peak': 1., 'right_censored': False}), lambda rows: rows),
        ('reported_source_onset_rejected', lambda m: m['source_events'][0].update(onset_tick=21), lambda rows: rows),
        ('changed_typed_model_hash_rejected', lambda m: m['tree_model_identity'].update(sha256='0'*64), lambda rows: rows),
        ('one_ulp_source_isi_rejected', lambda m: m['stimulus']['source_isi_s'].__setitem__(1, math.nextafter(.04, math.inf)), lambda rows: rows),
        ('insufficient_declared_budget_rejected', lambda m: m['stimulus'].update(maximum_samples=600), lambda rows: rows),
        ('changed_window_end_rejected', lambda m: m['stimulus'].update(end_tick=599), lambda rows: rows),
        ('incomplete_observation_rejected', lambda m: m.update(capture_complete=False), lambda rows: rows),
    ]
    for name, metadata_change, csv_change in changes:
        folder = output/name
        folder.mkdir()
        path = folder/baseline.name
        metadata = deepcopy(original)
        metadata_change(metadata)
        path.write_text(json.dumps(metadata, allow_nan=False), encoding='utf-8')
        path.with_suffix('.csv').write_text('\n'.join(csv_change(raw.splitlines()))+'\n', encoding='utf-8')
        try:
            reader.audit_window(path, canonical, reader.SHORT)
        except ValueError:
            results.append({'id': name, 'passed': True})
        else:
            raise ValueError('long_readout_parser_mutation_escaped:'+name)
    return results, accepted


def alter(rows, line, column, value):
    rows = list(rows)
    items = rows[line].split(',')
    items[column] = value
    rows[line] = ','.join(items)
    return rows
