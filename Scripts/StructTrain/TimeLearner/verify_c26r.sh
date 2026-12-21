#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C26R")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C26R/fit
for f in check_direct packet_baselines;do
    g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/$f.cpp" -o "$where/$f"
done
python3 -B -m C26R.reader_source.compare_direct C26R "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C26R/$f";done
python3 -B -m C26R.reader_source.compat_direct C26R > "$where/compat.json"
cmp "$where/compat.json" C26R/compat.json
for f in stages_direct fixed_preset;do
    g++ -std=c++17 -O3 -fopenmp -I "$fit" "C26R/development/$f.cpp" -o "$where/$f"
done
python3 -B C26R/development/stages_direct.py | "$where/stages_direct" > "$where/stages.txt"
python3 -B C26R/development/fixed_preset.py | "$where/fixed_preset" > "$where/preset.txt"
python3 -B C26R/development/open_nominals.py "$where" > "$where/nominals.txt"
for f in stages preset nominals;do cmp "$where/$f.txt" "C26R/development/$f.txt";done
python3 -B -m C26R.reader_source.c16_middle C26R > "$where/c16.json"
cmp "$where/c16.json" C26R/development/C16/result.json
python3 -B -m unittest $(ls C26R/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D384-D389 and A311-A315 verified'
