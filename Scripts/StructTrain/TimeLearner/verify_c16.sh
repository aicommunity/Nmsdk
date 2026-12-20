#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C16")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
for file in diagnose_c16 check_c16_controls packet_baselines check_packet_stability check_packet_restricted replay_packet_restricted;do
    g++ -std=c++17 -O2 -I C16/fit "C16/fit/$file.cpp" -o "$where/$file"
done
python3 -B -m C16.reader_source.compare_c16 C16 "$where" > "$where/summary.json"
for f in pairs.csv comparison.csv summary.json;do cmp "$where/$f" "C16/$f";done
echo 'Training, refusals, common waveforms, spikes and paired comparisons verified'
