#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D425")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
for f in replay_c18_axon packet_baselines;do
 g++ -std=c++17 -O3 -fopenmp -I C30/fit "C30/fit/$f.cpp" -o "$where/$f"
done
python3 -B -m D425.reader_source.threshold_tolerance . "$where" C30 > "$where/summary.json"
cmp "$where/summary.json" D425/summary.json
cmp "$where/tolerance.csv" D425/tolerance.csv
python3 -B -m unittest D425.reader_source.tests.test_tolerance
echo 'D425 and A352 verified'
