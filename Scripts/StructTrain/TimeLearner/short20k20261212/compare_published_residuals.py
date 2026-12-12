"""Compare published residuals only. No raw recording access or model calls."""
import hashlib
import json
import sys
from pathlib import Path

old, docs = map(Path, sys.argv[1:])
files = {name: old / (name + 'TrainingResidualReadback.json') for name in ('Classic', 'Branch')}
files['fresh'] = docs / 'HistoricalEightFreshResiduals-20261210.json'
payload = {name: path.read_bytes() for name, path in files.items()}
records = {name: json.loads(data.decode('utf-8-sig')) for name, data in payload.items()}
result = {'sources': {files[k].name: hashlib.sha256(v).hexdigest() for k,v in payload.items()},
          'scope': 'published residuals, not recognition models', 'cases': {}}
for name in ('Classic', 'Branch'):
    a = records[name]
    b, = (c for c in records['fresh']['cases'] if c['job'].startswith('historical-'+name.lower()+'-rs-quarter-'))
    same = a['actual_revision'] == b['actual_model_revision']
    if same != (name == 'Classic') or b['physical_windows'] != 24:
        raise ValueError('Unexpected source identity or coverage')
    case = result['cases'][name] = {
        'epoch_06': a['historical_epoch'], 'restored_epoch_06': a['actual_epoch'],
        'recorded_revision_06': a['historical_revision'], 'restored_revision_06': a['actual_revision'],
        'fresh': b, 'fresh_matches_restored_revision': same, 'residual_rows_06': len(a['rows']),
        'paired_differences': None}
    if not same:
        if a['rows'] or a['final_groups']:
            raise ValueError('Branch coverage changed')
        continue
    if [r['input_index'] for r in a['rows']] != list(range(4)):
        raise ValueError('Incorrect path order')
    delta = []
    for i, row in enumerate(a['rows']):
        if row['model_revision'] != a['historical_revision'] or row['model_epoch'] != a['historical_epoch']:
            raise ValueError('Wrong recorded state')
        errors = [b['amplitude_percent'][i]-row['relative_amplitude_error_percent']]
        errors.extend(t-row[key]*1000 for t,key in zip(b['timing_residual_bounds_ms'][i], ('timing_low','timing_high'), strict=True))
        delta.append(dict(path=i+1, amplitude_percentage_points=errors[0], timing_bounds_ms=errors[1:]))
    case['paired_differences'] = delta
print(json.dumps(result, indent=2))
