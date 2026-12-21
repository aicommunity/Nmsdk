#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D415")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D415/fit
export where fit
tar xf D415/source.tar -C "$where"
for f in PacketController.cpp PacketFit.h PacketTransfer.h;do
    cmp "$where/Core/TimeLearner/$f" "$fit/$f"
done
printf '%s\n' "$fit/replay_translate.cpp" D415/{train415,pair416,axon343}.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B C29/development/feed413.py | tail -17 > "$where/d414.in"
"$where/train415" < "$where/d414.in" > "$where/levels.txt"
cmp "$where/levels.txt" D415/levels.txt
python3 -B D415/feed416.py > "$where/d416.in"
"$where/pair416" < "$where/d416.in" > "$where/d416.txt"
cmp "$where/d416.txt" D415/d416.txt
python3 -B -m D415.threshold343 D415 "$where/axon343" > "$where/a343.json"
cmp "$where/a343.json" D415/a343.json
python3 -B -m D415.reader_source.compare_translate D415 "$where" > "$where/summary.json"
cmp "$where/summary.json" D415/summary.json
python3 -B -m unittest $(ls D415/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D415-D416 and A341, A343 verified'
