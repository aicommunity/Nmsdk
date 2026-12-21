#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C16R2")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C16R2/fit
for f in check_direct packet_baselines replay_c18_axon contact_step training_coverage;do
    g++ -std=c++17 -O3 -fopenmp -I "$fit" "$fit/$f.cpp" -o "$where/$f"
done
python3 -B -m C16R2.reader_source.direct_c16 C16R2 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C16R2/$f";done
python3 -B -m C16R2.reader_source.c16_arrivals C16R2 "$where" > "$where/arrivals.json"
python3 -B -m C16R2.reader_source.contact_step C16R2 "$where" > "$where/steps.json"
python3 -B -m C16R2.reader_source.shift_control C16R2 > "$where/shift.json"
OMP_NUM_THREADS=1 python3 -B -m C16R2.reader_source.training_coverage C16R2 "$where" > "$where/coverage.json"
python3 -B -m C16R2.reader_source.matched_settings C16R2 "$where" > "$where/matched.json"
python3 -B -m C16R2.reader_source.physical_s25 C16R2/S25-NR "$where" > "$where/physical.json"
for f in arrivals steps shift coverage matched physical;do cmp "$where/$f.json" "C16R2/$f.json";done
python3 -B -m unittest $(ls C16R2/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'D390-D394 and A316-A321 verified'
