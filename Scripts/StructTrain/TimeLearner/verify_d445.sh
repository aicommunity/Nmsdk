#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D445")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
python3 -B D445/curve_work.py D445 "$where" > "$where/output.json"
cmp "$where/output.json" D445/output.json
python3 -B D445/compare_curve_work.py . > "$where/summary.json"
cmp "$where/summary.json" D445/summary.json
echo 'D445 and A372 verified'
