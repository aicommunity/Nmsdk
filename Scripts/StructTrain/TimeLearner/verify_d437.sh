#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D437")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D437/fit
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/packet_baselines.cpp" -o "$where/packet_baselines"
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/replay_c18_axon.cpp" -o "$where/replay_c18_axon"
python3 -B -m D437.reader_source.compare_close_pair . "$where" > "$where/summary.json"
cmp "$where/summary.json" D437/summary.json
python3 -B -m unittest $(ls D437/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D437 and A364 verified'
