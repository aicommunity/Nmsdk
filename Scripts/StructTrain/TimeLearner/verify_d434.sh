#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D434")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D434/fit
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/replay_c18_axon.cpp" -o "$where/replay_c18_axon"
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/exchange_sites.cpp" -o "$where/exchange_sites"
python3 -B -m D434.reader_source.exchange_sites . "$where" > "$where/summary.json"
cmp "$where/summary.json" D434/summary.json
python3 -B -m unittest D434.reader_source.tests.test_exchange
echo 'D434 and A361 verified'
