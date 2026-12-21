#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("C29")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C29/fit
dev=C29/development
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp "$dev"/*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C29.reader_source.compare_c29 C29 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C29/$f";done
sed "s/^from \./from ..reader_source./;s/if task=='C28':/if task in ('C28','C29'):/" C29/reader_source/threshold_origin.py | cmp - "$dev/threshold_origin.py"
python3 -B -m C29.development.threshold_origin . "$where" C29 --single > "$where/thresholds.json"
python3 -B -m C29.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
for f in thresholds.json thresholds.csv recordings.json; do cmp "$where/$f" "C29/$f";done
python3 -B -m C29.development.axon_native > "$where/axon_native.txt"
cmp "$where/axon_native.txt" C29/axon_native.txt
python3 -B - <<'PY'
from C29.reader_source.staged_cost import account,read
from pathlib import Path
p=Path('C29')
print(account(p/'profile/C29.cost',read(p/'prediction.json')['D-staged']))
PY
g++ -std=c++17 -O3 -fopenmp -I D403/fit D407/coverage408.cpp -o "$where/coverage408"
python3 -B "$dev/feed411.py" > "$where/d411.in"
head -1 "$where/d411.in" > "$where/goal.in"
"$where/coverage408" < "$where/d411.in" > "$where/d411.txt"
"$where/pair412" > "$where/d412.txt"
python3 -B "$dev/feed413.py" > "$where/d413.in"
"$where/pair413" < "$where/d413.in" > "$where/d413.txt"
tail -17 "$where/d413.in" > "$where/d414.in"
"$where/pair414" < "$where/d414.in" > "$where/d414.txt"
python3 -B "$dev/errors414.py" > "$where/errors414.txt"
"$where/axon337" < "$where/goal.in" > "$where/a337.txt"
"$where/axon338" > "$where/a338.txt"
python3 -B "$dev/feed339.py" > "$where/a339.in"
for k in 339 340;do
    "$where/axon$k" < "$where/a339.in" > "$where/a$k.txt"
    python3 -B "$dev/report$k.py" > "$where/report$k.txt"
done
python3 -B -m C29.development.history342 . "$where/axon342" > "$where/a342.json"
for f in d411 d412 d413 d414 errors414 a337 a338 a339 a340 report339 report340;do
    cmp "$where/$f.txt" "$dev/$f.txt"
done
cmp "$where/a342.json" "$dev/a342.json"
python3 -B -m C29.development.first_attempts . "$where" C29 > "$where/first_attempts.json"
python3 -B -m C29.development.whole_cost . "$where" C29 > "$where/whole_cost.json"
python3 -B - <<'PY'
from pathlib import Path
import os,json,csv
p=Path(os.environ['where'])
def read(f):return json.loads(f.read_bytes())
def rows(f):
    with f.open(encoding='utf-8-sig') as s:return list(csv.DictReader(s,delimiter=';'))
for f in ('first_attempts.csv','whole_cost.csv'):
    before=rows(Path('C27')/f)
    after=rows(p/f)
    assert [r for r in after if r['task']!='C29']==before,f
    assert len(after)==len(before)+8
first=read(p/'first_attempts.json')
cost=read(p/'whole_cost.json')
assert 'C28' not in first['designs'] and len(first['designs'])==14
for m,k in first['methods'].items():
    assert k['admitted']==cost[m]['admitted'] and k['fp']==cost[m]['fp']
    assert k['correct_runs']==cost[m]['correct']
    assert k['attempts']==len(cost[m]['tasks'])
print('14 assignments, first 13 unchanged')
PY
for f in first_attempts.csv first_attempts.json whole_cost.csv whole_cost.json;do cmp "$where/$f" "C29/$f";done
python3 -B -m unittest $(ls C29/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C29, D410-D414, A336-A340 A342, D417 and A344 verified'
