#!/bin/bash
set -euo pipefail
# Run from the parent of the three archives, on a server with Python 3 and C++17.
where=$(mktemp -d)
echo "Independent reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("S25")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
for file in packet_baselines check_packet_stability check_packet_nominal diagnose_packet_families check_packet_lengths check_packet_shared; do
    g++ -std=c++17 -O2 -I S25/fit "S25/fit/$file.cpp" -o "$where/$file"
done
python3 -B -m S25.reader_source.verify_packet_families S25 "$where"
python3 -B -m S25.reader_source.compare_packet_families S25 "$where/pairs.csv" > "$where/summary.json"
cmp "$where/pairs.csv" S25/pairs.csv
cmp "$where/comparison.csv" S25/comparison.csv
cmp "$where/summary.json" S25/summary.json
echo "Admissions, refusals, controls and paired classifications confirmed"
