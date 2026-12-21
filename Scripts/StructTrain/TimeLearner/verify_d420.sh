#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D420")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
g++ -std=c++17 -O3 -fopenmp -I C29/fit D420/resistance420.cpp -o "$where/step"
g++ -std=c++17 -O3 -fopenmp -I C29/fit C29/fit/replay_c18_axon.cpp -o "$where/ax"
python3 -B D420/feed420.py > "$where/train"
"$where/step" < "$where/train" > "$where/gaps.txt"
cmp "$where/gaps.txt" D420/gaps.txt
python3 -B -m D420.effect420 D420 "$where/ax" > "$where/summary.json"
cmp "$where/summary.json" D420/summary.json
echo 'D420 and A347 verified'
