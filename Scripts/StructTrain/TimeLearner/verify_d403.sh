#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("D403")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D403/fit
tar xf D403/source.tar -C "$where"
for f in PacketController.cpp PacketFit.h PacketTransfer.h;do
    cmp "$where/Core/TimeLearner/$f" "$fit/$f"
done
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/replay_half.cpp" -o "$where/replay_half"
python3 -B -m D403.reader_source.compare_half D403 "$where" > "$where/summary.json"
cmp "$where/summary.json" D403/summary.json
python3 -B -m D403.reader_source.shift404 D403 > "$where/shift.json"
cmp "$where/shift.json" D403/shift.json
python3 -B -m unittest $(ls D403/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D403 and A330-A331 verified'
