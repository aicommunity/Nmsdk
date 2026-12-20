#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("D358")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D358/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m D358.reader_source.compare_d358 D358 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "D358/$f";done
python3 -B -m D358.reader_source.route_coverage . > "$where/coverage.json"
cmp "$where/coverage.json" D358/coverage.json
python3 -B D358/fit/inputs_d361.py > "$where/limiting.in"
cmp "$where/limiting.in" D358/limiting.in
"$where/explain_d361" < "$where/limiting.in" > "$where/limiting.txt"
cmp "$where/limiting.txt" D358/limiting.txt
python3 -B -m unittest $(ls D358/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D358 verified'
