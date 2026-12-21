#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D432")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D432/fit
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/replay_c18_axon.cpp" -o "$where/replay_c18_axon"
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/separate_rc.cpp" -o "$where/separate_rc"
python3 -B -m D432.reader_source.contributions . "$where" > "$where/summary.json"
cmp "$where/summary.json" D432/summary.json
python3 -B -m unittest D432.reader_source.tests.test_inputs
echo 'D432 and A359 verified'
