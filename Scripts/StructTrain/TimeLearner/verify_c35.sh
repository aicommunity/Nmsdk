#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("C35")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C35/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C35.reader_source.compare_c35 C35 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C35/$f";done
python3 -B -m C35.reader_source.threshold_origin . "$where" C35 --single > "$where/thresholds.json"
python3 -B -m C35.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
for f in thresholds.json thresholds.csv recordings.json; do cmp "$where/$f" "C35/$f";done
python3 -B -m C35.reader_source.threshold_tolerance . "$where" C35 > "$where/tolerance.json"
for f in tolerance.csv tolerance.json; do cmp "$where/$f" "C35/$f";done
python3 -B -m unittest $(ls C35/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C35, D452 and A379 verified'
