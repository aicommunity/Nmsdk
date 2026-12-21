#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D447")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
python3 -B D447/cohort_work.py . > "$where/inputs.json"
cmp "$where/inputs.json" D447/inputs.json
cmp D447/cohort_work.py D447/reader_source/cohort_work.py
cmp D447/curve_work.py D445/curve_work.py
cmp D447/count_curves.cpp D445/count_curves.cpp
python3 -B D447/curve_work.py D447 "$where" > "$where/output.json"
cmp "$where/output.json" D447/output.json
python3 -B -m D447.reader_source.compare_cohort_work . "$where" > "$where/summary.json"
cmp "$where/summary.json" D447/summary.json
cmp "$where/cohort.csv" D447/cohort.csv
echo 'D447 and A374 verified'
