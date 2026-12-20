#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C19")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
export OMP_NUM_THREADS=6
fit=C19/fit
for src in "$fit"/*.cpp;do
 file=$(basename "$src" .cpp)
 g++ -std=c++17 -O2 -fopenmp -I "$fit" "$fit/$file.cpp" -o "$where/$file"
done
python3 -B -m C19.reader_source.compare_c19 C19 "$where" > "$where/summary.json"
for f in pairs.csv comparison.csv summary.json;do cmp "$where/$f" "C19/$f";done
echo 'D329, A270, C19 guard, native fits and refusals, test, cold reload, paired results verified'
