#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D444")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D444/fit
export fit where
printf '%s\n' "$fit"/eight_contacts.cpp "$fit"/test_close_groups.cpp| xargs -P 3 -n1 bash -c 'g++ -std=c++17 -O3 -fopenmp -I "$fit" "$1" -o "$where/$(basename "$1" .cpp)"' _
echo '20 150 209 520'|"$where/test_close_groups"
python3 -B -m unittest $(ls D444/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
python3 -B -m D444.reader_source.compare_close_groups . "$where" > "$where/summary.json"
cmp "$where/summary.json" D444/summary.json
echo 'D444 and A371 verified'
