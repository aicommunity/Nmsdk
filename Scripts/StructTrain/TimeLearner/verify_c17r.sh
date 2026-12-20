#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C17R")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C17R/fit
for file in check_c17r_controls check_c17r_fit check_c17r_history check_c17r_tip packet_baselines replay_packet_restricted;do
 g++ -std=c++17 -O2 -I "$fit" "$fit/$file.cpp" -o "$where/$file"
done
python3 -B -m C17R.reader_source.compare_c17r C17R "$where" > "$where/summary.json"
for f in pairs.csv comparison.csv summary.json history.csv;do cmp "$where/$f" "C17R/$f";done
echo 'D327/A268, C17 and C17R records, cold loading, diagnostic source and paired results verified'
