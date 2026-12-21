#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("C30")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C30/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C30.reader_source.compare_c30 C30 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C30/$f";done
python3 -B -m C30.reader_source.threshold_origin . "$where" C30 --single > "$where/thresholds.json"
python3 -B -m C30.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
for f in thresholds.json thresholds.csv recordings.json; do cmp "$where/$f" "C30/$f";done
python3 -B -m C30.reader_source.fixed_cost C30 > "$where/costs.json"
cmp "$where/costs.json" C30/profile/costs.json
python3 -B -m C30.reader_source.first_attempts . "$where" C30 > "$where/first_attempts.json"
python3 -B -m C30.reader_source.whole_cost . "$where" C30 > "$where/whole_cost.json"
python3 -B - <<'PY'
from pathlib import Path
import os,json,csv
p=Path(os.environ['where'])
def read(f):return json.loads(f.read_bytes())
def rows(f):
    with f.open(encoding='utf-8-sig') as s:return list(csv.DictReader(s,delimiter=';'))
for f in ('first_attempts.csv','whole_cost.csv'):
    before=rows(Path('C29')/f)
    after=rows(p/f)
    assert [r for r in after if r['task']!='C30']==before,f
    assert len(after)==len(before)+len(read(Path('C30/experiment.json'))['methods'])
first=read(p/'first_attempts.json')
cost=read(p/'whole_cost.json')
assert 'C28' not in first['designs'] and len(first['designs'])==15
for m,k in first['methods'].items():
    assert k['admitted']==cost[m]['admitted'] and k['fp']==cost[m]['fp']
    assert k['correct_runs']==cost[m]['correct']
    assert k['attempts']==len(cost[m]['tasks'])
print('15 assignments, first 14 unchanged')
PY
for f in first_attempts.csv first_attempts.json whole_cost.csv whole_cost.json;do cmp "$where/$f" "C30/$f";done
python3 -B -m unittest $(ls C30/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C30, D422 and A349 verified'
