#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C16R")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
for file in check_c16r_regression packet_baselines replay_packet_restricted;do
 g++ -std=c++17 -O2 -I C16R/fit "C16R/fit/$file.cpp" -o "$where/$file"
done
"$where/check_c16r_regression"
g++ -std=c++17 -O2 -I C16/fit C16R/controls/check_c16r_controls.cpp -o "$where/controls"
for method in D A;do
 "$where/controls" "$method" < C16R/controls/panel.txt > "$where/$method.txt"
 cmp "$where/$method.txt" "C16R/controls/$method.txt"
done
echo 'D325 and A266 confirmed using C16 headers'
python3 -B -m C16R.reader_source.compare_c16r C16R "$where" > "$where/summary.json"
for f in pairs.csv comparison.csv summary.json;do cmp "$where/$f" "C16R/$f";done
echo 'C16R native training, compatibility, paired decisions and C16 references confirmed'
