#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C20R")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C20R/fit
for file in check_c20r_controls check_c20r_fit check_c20r_regression packet_baselines replay_packet_restricted;do
 g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/$file.cpp" -o "$where/$file"
done
python3 -B -m C20R.reader_source.compare_c20r C20R "$where" > "$where/summary.json"
for f in steps.csv comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C20R/$f";done
echo 'D331/A272, C19 reloads, C20 failures and C20R replay verified'
