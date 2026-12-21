#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D424")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D424/fit
export where fit
tar xf D424/source.tar -C "$where"
for f in PacketController.cpp PacketFit.h PacketTransfer.h;do
    cmp "$where/Core/TimeLearner/$f" "$fit/$f"
done
for f in predict_displaced replay_fixed;do
 g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/$f.cpp" -o "$where/$f"
done
python3 -B -m D424.reader_source.displaced_forecast . "$where" > "$where/forecast.json"
cmp "$where/forecast.json" D424/forecast.json
python3 -B -m D424.reader_source.compare_displaced D424 "$where" > "$where/summary.json"
cmp "$where/summary.json" D424/summary.json
python3 -B -m D424.reader_source.overlap424 . > "$where/overlap.json"
cmp "$where/overlap.json" D424/overlap.json
python3 -B -m unittest $(ls D424/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D424, A351 and C30R verified'
