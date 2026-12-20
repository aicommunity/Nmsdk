#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C27")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C27/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C27.reader_source.compare_c27 C27 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C27/$f";done
python3 -B -m C27.reader_source.first_attempts . "$where" C27 > "$where/first_attempts.json"
for f in first_attempts.csv first_attempts.json;do cmp "$where/$f" "C27/$f";done
python3 -B -m C27.reader_source.threshold_origin . "$where" C27 --single > "$where/thresholds.json"
python3 -B -m C27.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
for f in thresholds.json thresholds.csv recordings.json; do cmp "$where/$f" "C27/$f";done
python3 -B -m C27.review.whole_cost . "$where" C27 > "$where/whole_cost.json"
for f in whole_cost.json whole_cost.csv;do cmp "$where/$f" "C27/$f";done
python3 -B -m C27.reader_source.prospective_reserve C27 > "$where/prospective.json"
cmp "$where/prospective.json" C27/prospective.json
g++ -std=c++17 -O3 -fopenmp -I "$fit" C27/development/decompose_current.cpp -o "$where/decompose_current"
python3 -B C27/development/decompose_current.py | "$where/decompose_current" > "$where/decomposition.txt"
cmp "$where/decomposition.txt" C27/development/decomposition.txt
python3 -B -m C27.reader_source.midpoint_c26 C26 C27/development/midpoint > "$where/midpoint.json"
cmp "$where/midpoint.json" C27/development/midpoint/result.json
python3 -B -m unittest $(ls C27/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C27, D376 and A304 verified'
