#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("D395")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
tar xf D395/source.tar -C "$where"
for f in PacketController.cpp PacketFit.h PacketSelective.h;do
    cmp "$where/Core/TimeLearner/$f" "D395/fit/$f"
done
python3 -B -m D395.reader_source.compare_staged D395 > "$where/summary.json"
cmp "$where/summary.json" D395/summary.json
python3 -B -m unittest $(ls D395/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D395 and A322 verified'
