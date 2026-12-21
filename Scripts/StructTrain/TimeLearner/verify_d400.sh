#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("D400")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D400/fit
tar xf D400/source.tar -C "$where"
for f in PacketController.cpp PacketFit.h PacketTransfer.h;do
    cmp "$where/Core/TimeLearner/$f" "$fit/$f"
done
export where fit
printf '%s\n' "$fit/replay_transfer.cpp" D400/{train400,peak401,struct402,axon329}.cpp | xargs -P 3 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
for f in train400 struct402;do
    python3 -B C28/development/feed399.py | "$where/$f" > "$where/$f.txt"
done
cmp "$where/train400.txt" D400/levels.txt
cmp "$where/struct402.txt" D400/struct402.txt
for f in peak401 axon329;do
    "$where/$f" > "$where/$f.txt"
    cmp "$where/$f.txt" "D400/$f.txt"
done
python3 -B -m D400.reader_source.compare_transfer D400 "$where" > "$where/summary.json"
cmp "$where/summary.json" D400/summary.json
python3 -B -m unittest $(ls D400/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D400-D402 and A327-A329 verified'
