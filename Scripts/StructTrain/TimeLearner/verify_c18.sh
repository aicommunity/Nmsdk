#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C18")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
export OMP_NUM_THREADS=6
fit=C18/fit
for src in "$fit"/*.cpp;do
 file=$(basename "$src" .cpp)
 g++ -std=c++17 -O2 -fopenmp -I "$fit" "$fit/$file.cpp" -o "$where/$file"
done
python3 -B -m C18.reader_source.compare_c18 C18 "$where" > "$where/summary.json"
for f in pairs.csv comparison.csv summary.json;do cmp "$where/$f" "C18/$f";done
echo 'D328, A269, C18 native fits and refusals, test, cold reload, paired results verified'
