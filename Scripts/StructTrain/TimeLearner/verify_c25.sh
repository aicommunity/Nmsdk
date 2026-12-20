#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C25")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C25/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C25.reader_source.compare_c25 C25 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C25/$f";done
python3 -B -m C25.reader_source.first_attempts . "$where" C25 > "$where/first_attempts.json"
for f in first_attempts.csv first_attempts.json;do cmp "$where/$f" "C25/$f";done
python3 -B -m C25.reader_source.threshold_origin . "$where" C25 --single > "$where/thresholds.json"
python3 -B -m C25.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
for f in thresholds.json thresholds.csv recordings.json; do cmp "$where/$f" "C25/$f";done
python3 -B -m C25.review.whole_cost . "$where" C25 > "$where/whole_cost.json"
for f in whole_cost.json whole_cost.csv;do cmp "$where/$f" "C25/$f";done
# D360/A294. Build the unedited and edited structural proposals from
# the identical archived header. Read only the original training files.
mkdir "$where/sandbox"
cp "$fit"/*.h "$where/sandbox/"
python3 -B C25/development/instrument_c25.py "$where/sandbox"
g++ -std=c++17 -O3 -fopenmp -I "$where/sandbox" C25/development/diagnose_c25.cpp -o "$where/diagnose_c25"
python3 -B - <<'PY' > "$where/targets.in"
from C25.reader_source.first_attempts import NAMES
import json
for k in NAMES:
    p="S25/S25-N" if k=='S25-N' else k
    t=json.load(open(p+"/D-S/D-S-train.json"))
    assert t["train"] and not t["inputs"] and not t["model"]
    print(k,*t["target"])
PY
cmp "$where/targets.in" C25/development/targets.in
"$where/diagnose_c25" < "$where/targets.in" > "$where/diagnosis.txt"
cmp "$where/diagnosis.txt" C25/development/diagnosis.txt
python3 -B -m C25.review.sequence_c25 C25 "$where" > "$where/checks.json"
cmp "$where/checks.json" C25/development/checks.json
python3 -B -m unittest $(ls C25/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C25, D359 and A293 verified'
