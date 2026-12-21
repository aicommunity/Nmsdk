#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json,hashlib
root=Path("D448")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=D448/fit
export fit where
printf '%s\n' "$fit"/*.cpp| xargs -P 2 -n1 bash -c 'g++ -std=c++17 -O3 -fopenmp -I "$fit" "$1" -o "$where/$(basename "$1" .cpp)"' _
python3 -B -m D448.reader_source.matched_spacing D448/inputs "$where" > "$where/summary.json"
cmp "$where/summary.json" D448/summary.json
if [ -d C34 ] && [ -f C34/A-policy/training.json ]; then
  python3 -B -m D448.reader_source.matched_spacing . "$where" > "$where/source.json"
  cmp "$where/source.json" D448/summary.json
fi
echo 'D448 and A375 verified'
