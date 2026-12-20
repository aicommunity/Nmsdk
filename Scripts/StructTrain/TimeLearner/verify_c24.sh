#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C24")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C24/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C24.reader_source.compare_c24 C24 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C24/$f";done
python3 -B -m C24.reader_source.first_attempts . "$where" C24 > "$where/first_attempts.json"
for f in first_attempts.csv first_attempts.json;do cmp "$where/$f" "C24/$f";done
python3 -B -m C24.reader_source.threshold_origin . "$where" C24 --single > "$where/thresholds.json"
python3 -B -m C24.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
for f in thresholds.json thresholds.csv recordings.json; do cmp "$where/$f" "C24/$f";done
python3 -B -m C24.review.whole_cost . "$where" C24 > "$where/whole_cost.json"
for f in whole_cost.json whole_cost.csv;do cmp "$where/$f" "C24/$f";done
python3 -B -m C24.review.axon_contrasts C24 "$where" > "$where/contrast.json"
cmp "$where/contrast.json" C24/contrast.json
"$where/diagnose_d353" < C24/development/train.in > "$where/diagnosis.txt"
"$where/probe_d354" < C24/development/train.in > "$where/probe_d354.txt"
for f in diagnosis.txt probe_d354.txt;do cmp "$where/$f" "C24/development/$f";done
"$where/bounds_d356" < C24/development/open.in > "$where/bounds.txt"
cmp "$where/bounds.txt" C24/development/bounds.txt
python3 -B -m C24.review.scale_bounds . "$where" > "$where/limits.json"
cmp "$where/limits.json" C24/development/limits.json
python3 -B -m unittest $(ls C24/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C24, A289, A291 and D353-D354/D356-D357 verified'
