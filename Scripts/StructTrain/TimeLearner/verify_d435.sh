#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D435")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D435/fit
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/fixed_active_segment.cpp" -o "$where/fixed_active_segment"
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/exchange_sites.cpp" -o "$where/exchange_sites"
python3 -B -m D435.reader_source.fixed_active_segment . "$where" > "$where/summary.json"
cmp "$where/summary.json" D435/summary.json
python3 -B -m unittest D435.reader_source.tests.test_exchange
echo 'D435 and A362 verified'
