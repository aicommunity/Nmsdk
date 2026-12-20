#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("S26")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
for file in check_packet_restricted replay_packet_restricted;do
    g++ -std=c++17 -O2 -I S26/fit "S26/fit/$file.cpp" -o "$where/$file"
done
python3 -B -m S26.reader_source.compare_packet_restricted S26 "$where" > "$where/summary.json"
for f in pairs.csv comparison.csv summary.json;do cmp "$where/$f" "S26/$f";done
echo 'Training, refusals, common waveforms, spikes and paired comparisons verified'
