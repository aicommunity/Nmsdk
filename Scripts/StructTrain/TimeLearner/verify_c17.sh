#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C17")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C17/fit
for file in diagnose_c17 check_c17_selective check_c17_controls packet_baselines check_packet_restricted check_packet_stability replay_packet_restricted;do
 g++ -std=c++17 -O2 -I "$fit" "$fit/$file.cpp" -o "$where/$file"
done
for m in D A;do
 "$where/check_c17_controls" "$m" < C17/open/$m.in > "$where/$m.txt"
 cmp "$where/$m.txt" "C17/open/$m.txt"
done
python3 -B -m C17.reader_source.compare_c17 C17 "$where" > "$where/summary.json"
for f in pairs.csv comparison.csv summary.json;do cmp "$where/$f" "C17/$f";done
echo 'D326, A267, C17 allocation, refusals, admissions, cold loading, diagnostic and paired responses verified'
