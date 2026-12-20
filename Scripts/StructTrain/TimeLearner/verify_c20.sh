#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C20")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
private={'sealed/axon.closed','sealed/dendrite.closed','sealed/allocation.json'}
assert not private.intersection(manifest)
assert files==set(manifest) or files==set(manifest)|private
print('restricted reader' if private.intersection(files) else 'training records only')
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
export OMP_NUM_THREADS=6
fit=C20/fit
for src in "$fit"/{diagnose_c16,diagnose_c20_stem,check_c20_open,check_c17_selective,check_c17r_fit,check_packet_stability,check_packet_restricted,packet_baselines}.cpp;do
 file=$(basename "$src" .cpp)
 g++ -std=c++17 -O2 -fopenmp -I "$fit" "$fit/$file.cpp" -o "$where/$file"
done
python3 -B -m C20.reader_source.compare_c20 C20 "$where" > "$where/summary.json"
for f in projection.csv comparison.csv summary.json;do cmp "$where/$f" "C20/$f";done
echo 'D330, A271, 12 C20 refusals and training probe verified. No C20 test observations.'
