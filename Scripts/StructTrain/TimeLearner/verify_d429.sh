#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D429")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
python3 -B -m D429.reader_source.fit_order . "$where" > "$where/summary.json"
cmp "$where/summary.json" D429/summary.json
cmp "$where/matched.csv" D429/matched.csv
python3 -B -m unittest D429.reader_source.tests.test_fit_order
echo 'D429 and A356 verified'
