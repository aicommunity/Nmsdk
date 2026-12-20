#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C23")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C23/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C23.reader_source.compare_c23 C23 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C23/$f";done
python3 -B -m C23.review.first_attempts . "$where" C23 > "$where/first_attempts.json"
for f in first_attempts.csv first_attempts.json;do cmp "$where/$f" "C23/$f";done
python3 -B -m C23.review.path_representation . C23 > "$where/A284.json"
cmp "$where/A284.json" C23/development/A284.json
"$where/whole_contact" < C23/development/whole.in > "$where/D346.txt"
cmp "$where/D346.txt" C23/development/D346.txt
python3 -B -m C23.review.stage_requirements . "$where" > "$where/requirements.json"
for f in requirements.json requirements.csv; do cmp "$where/$f" "C23/development/$f";done
python3 -B -m C23.review.review_stages . "$where" > "$where/stages.json"
cmp "$where/stages.json" C23/development/stages.json
python3 -B -m C23.review.prefix_registration . > "$where/D320.json"
cmp "$where/D320.json" C23/development/D320.json
python3 -B -m C23.review.check_prefix_project C23/development/D-window C11 > "$where/D-window.json"
cmp "$where/D-window.json" C23/development/D-window-summary.json
g++ -std=c++17 -O3 -fopenmp -I"$fit" C23/development/axon/onset_decision.cpp -o "$where/onset_decision"
"$where/onset_decision" < C23/development/axon/fixed.in > "$where/decision.txt"
cmp "$where/decision.txt" C23/development/axon/decision.txt
echo 'C23, first attempts, D320, A261 verified'
