#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D407")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
for name in equivalent407 coverage408;do
    cmp D407/"$name.py" D407/reader_source/"$name.py"
    g++ -O3 -std=c++17 -fopenmp -I D403/fit D407/"$name.cpp" -o "$where/$name"
done
python3 -B -m D407.reader_source.equivalent407 . "$where/equivalent407" > "$where/summary.json"
cmp "$where/summary.json" D407/summary.json
python3 -B -m D407.reader_source.coverage408 . "$where/coverage408" > "$where/coverage.json"
cmp "$where/coverage.json" D407/coverage.json
echo 'D407, D408, A333 and A334 verified'
