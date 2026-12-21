#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D430")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D430/fit
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/replay_fixed.cpp" -o "$where/replay_fixed"
python3 -B -m D430.audit430 D430 "$where" > "$where/summary.json"
cmp "$where/summary.json" D430/summary.json
python3 -B -m unittest $(ls D430/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D430 and A357 verified'
