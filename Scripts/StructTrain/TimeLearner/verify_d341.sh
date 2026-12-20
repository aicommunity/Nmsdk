#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("D341")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D341/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m D341.reader_source.cross_levels . "$where" > "$where/A281.json"
cmp "$where/A281.json" D341/A281.json
"$where/bounds_d342" <C22/development/bounds25/targets.in > "$where/D342.txt"
cmp "$where/D342.txt" D341/D342.txt
python3 -B -m D341.reader_source.inspect_shift . "$where" > "$where/mixed.json"
cmp "$where/mixed.json" D341/mixed.json
python3 -B -m D341.reader_source.compare_split D341 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "D341/$f";done
echo 'D341-D344 / A281-A282 verified'
