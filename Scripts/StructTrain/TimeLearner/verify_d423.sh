#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D423")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
for f in signed423 select350;do
 g++ -std=c++17 -O3 -fopenmp -I D421/fit D423/$f.cpp -o "$where/$f"
done
python3 -B D423/assessment423.py . "$where" > "$where/summary.json"
cmp "$where/summary.json" D423/summary.json
echo 'D423 and A350 verified'
