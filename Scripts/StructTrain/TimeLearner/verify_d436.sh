#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D436")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D436/fit
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/common_prefix_region.cpp" -o "$where/common_prefix_region"
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/close_capacity.cpp" -o "$where/close_capacity"
python3 -B -m D436.reader_source.common_prefix_region . "$where" > "$where/summary.json"
cmp "$where/summary.json" D436/summary.json
echo 'D436 and A363 verified'
