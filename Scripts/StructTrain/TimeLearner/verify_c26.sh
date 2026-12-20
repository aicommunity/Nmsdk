#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C26")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C26/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C26.reader_source.compare_c26 C26 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C26/$f";done
python3 -B -m C26.reader_source.first_attempts . "$where" C26 > "$where/first_attempts.json"
for f in first_attempts.csv first_attempts.json;do cmp "$where/$f" "C26/$f";done
python3 -B -m C26.reader_source.threshold_origin . "$where" C26 --single > "$where/thresholds.json"
python3 -B -m C26.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
for f in thresholds.json thresholds.csv recordings.json; do cmp "$where/$f" "C26/$f";done
python3 -B -m C26.review.whole_cost . "$where" C26 > "$where/whole_cost.json"
for f in whole_cost.json whole_cost.csv;do cmp "$where/$f" "C26/$f";done
python3 -B C26/development/controls_c26.py > "$where/train.in"
cmp "$where/train.in" C26/development/train.in
g++ -std=c++17 -O3 -fopenmp -I "$fit" C26/development/controls_c26.cpp -o "$where/controls_c26"
"$where/controls_c26" < "$where/train.in" > "$where/result.txt"
cmp "$where/result.txt" C26/development/result.txt
python3 -B -m unittest $(ls C26/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C26, D364 and A297 verified'
