#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("C32")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C32/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C32.reader_source.compare_c32 C32 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C32/$f";done
python3 -B -m C32.reader_source.threshold_origin . "$where" C32 --single > "$where/thresholds.json"
python3 -B -m C32.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
for f in thresholds.json thresholds.csv recordings.json; do cmp "$where/$f" "C32/$f";done
python3 -B -m C32.reader_source.first_attempts . "$where" C32 > "$where/first_attempts.json"
python3 -B -m C32.reader_source.whole_cost . "$where" C32 > "$where/whole_cost.json"
python3 -B - <<'PY'
from pathlib import Path
import os,json,csv
p=Path(os.environ['where'])
def read(f):return json.loads(f.read_bytes())
def rows(f):
    with f.open(encoding='utf-8-sig') as s:return list(csv.DictReader(s,delimiter=';'))
for f in ('first_attempts.csv','whole_cost.csv'):
    before=rows(Path('C31')/f)
    after=rows(p/f)
    assert [r for r in after if r['task']!='C32']==before,f
    assert len(after)==len(before)+len(read(Path('C32/experiment.json'))['methods'])
first=read(p/'first_attempts.json')
cost=read(p/'whole_cost.json')
assert 'C28' not in first['designs'] and len(first['designs'])==17
for m,k in first['methods'].items():
    assert k['admitted']==cost[m]['admitted'] and k['fp']==cost[m]['fp']
    assert k['correct_runs']==cost[m]['correct']
    assert k['attempts']==len(cost[m]['tasks'])
print('17 assignments, first 16 unchanged')
PY
for f in first_attempts.csv first_attempts.json whole_cost.csv whole_cost.json;do cmp "$where/$f" "C32/$f";done
python3 -B -m C32.reader_source.threshold_tolerance . "$where" C32 > "$where/tolerance.json"
python3 -B - <<'PY'
from pathlib import Path
import json,os
n=json.loads((Path(os.environ['where'])/'tolerance.json').read_bytes())['rows']
o=json.loads(Path('C31/tolerance.json').read_bytes())['rows']
assert len(n)==17 and n.pop('C32') and n==o
print('16 first-attempt tolerances retained')
PY
for f in tolerance.csv tolerance.json; do cmp "$where/$f" "C32/$f";done
python3 -B -m unittest $(ls C32/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C32, D433 and A360 verified'
