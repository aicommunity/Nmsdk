#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("D349")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D349/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m D349.reader_source.compare_first D349 "$where" > "$where/summary.json"
cmp "$where/summary.json" D349/summary.json
for d in C14R S25-N;do
    for f in comparison.csv pairs.csv;do cmp "$where/$d/$f" "D349/$d/$f";done
done
python3 -B -m D349.reader_source.compare_first_errors . > "$where/errors.json"
cmp "$where/errors.json" D349/errors.json
python3 -B -m D349.reader_source.threshold_origin . "$where" C23 > "$where/thresholds.json"
for f in thresholds.json thresholds.csv;do cmp "$where/$f" "D349/$f";done
python3 -B -m D349.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
cmp "$where/recordings.json" D349/recordings.json
python3 -B -m D349.reader_source.whole_cost . "$where" C23 > "$where/whole_cost.json"
for f in whole_cost.json whole_cost.csv;do cmp "$where/$f" "D349/$f";done
python3 -B -m unittest $(ls D349/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D349/A287 and D350/A288 verified'
