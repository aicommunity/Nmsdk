#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C22")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C22/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C22.reader_source.compare_c22 C22 "$where" > "$where/summary.json"
python3 -B -m C22.reader_source.review_opposite . "$where" > "$where/known.json"
cmp "$where/known.json" C22/diagnostic/known.json
python3 -B -m C22.reader_source.training_boundaries C22/development/bounds25 "$where" > "$where/bounds.json"
cmp "$where/bounds.json" C22/development/bounds25/summary.json
cmp "$where/boundaries.csv" C22/development/bounds25/boundaries.csv
python3 -B C22/reader_source/probe_d340.py "$fit" > "$where/D340.txt"
cmp "$where/D340.txt" C22/development/D340.txt
python3 -B -m C22.reader_source.compare_link . "$where" > "$where/A280.json"
cmp "$where/A280.json" C22/development/A280.json
for f in diagnostic.csv comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C22/$f";done
echo 'C22 controls, projects and comparisons verified'
