#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D419")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
g++ -std=c++17 -O3 -fopenmp -I D415/fit D419/coverage419.cpp -o "$where/run"
OMP_NUM_THREADS=1 python3 -B D419/coverage419.py . "$where/run" > "$where/summary.json"
cmp "$where/summary.json" D419/summary.json
echo 'D419 and A346 verified'
