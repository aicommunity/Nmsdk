#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D421")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D421/fit
export where fit
tar xf D421/source.tar -C "$where"
for f in PacketController.cpp PacketFit.h PacketTransfer.h;do
    cmp "$where/Core/TimeLearner/$f" "$fit/$f"
done
g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/predict_fixed.cpp" -o "$where/predict_fixed"
OMP_NUM_THREADS=1 python3 -B -m D421.reader_source.fixed_forecast . "$where" > "$where/forecast.json"
cmp "$where/forecast.json" D421/forecast.json
python3 -B - <<'PY'
from pathlib import Path
from D421.reader_source.packet_family_study import training,read
root=Path("D421")
d=root/'C20'
assert read(d/'prediction.json')=={'D-fixed':read(root/'forecast.json')['C20']}
x=training(d,'D-fixed')
assert x==read(d/'D-fixed/training.json') and x['error']=='packet_fixed_geometry'
assert x['windows']==0 and x['wall']<600 and 'released' not in x
assert not list((d/'D-fixed').glob('D-fixed-part*'))
print('C20: no data released')
PY
python3 -B -m D421.reader_source.compare_fixed D421 > "$where/summary.json"
cmp "$where/summary.json" D421/summary.json
python3 -B -m unittest $(ls D421/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D421 and A348 verified'
