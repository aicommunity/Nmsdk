#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C26")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C26/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C26.reader_source.compare_c26 C26 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C26/$f";done
python3 -B -m C26.reader_source.first_attempts . "$where" C26 > "$where/first_attempts.json"
for f in first_attempts.csv first_attempts.json;do cmp "$where/$f" "C26/$f";done
python3 -B -m C26.reader_source.threshold_origin . "$where" C26 --single > "$where/thresholds.json"
python3 -B -m C26.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
for f in thresholds.json thresholds.csv recordings.json; do cmp "$where/$f" "C26/$f";done
python3 -B -m C26.review.whole_cost . "$where" C26 > "$where/whole_cost.json"
for f in whole_cost.json whole_cost.csv;do cmp "$where/$f" "C26/$f";done
python3 -B C26/development/controls_c26.py > "$where/train.in"
cmp "$where/train.in" C26/development/train.in
g++ -std=c++17 -O3 -fopenmp -I "$fit" C26/development/controls_c26.cpp -o "$where/controls_c26"
"$where/controls_c26" < "$where/train.in" > "$where/result.txt"
cmp "$where/result.txt" C26/development/result.txt
python3 -B -m C26.review.supplement_c26 C26 > "$where/supplement.json"
cmp "$where/supplement.json" C26/development/supplement.json
python3 -B -m C26.review.replay_d367 C26 > "$where/replay.json"
cmp "$where/replay.json" C26/development/D367/replay.json
python3 -B -m C26.review.adjacent_c26 C26 > "$where/adjacent.json"
cmp "$where/adjacent.json" C26/development/adjacent/results.json
g++ -std=c++17 -O3 -fopenmp -I "$fit" C26/development/fixed_proposals.cpp -o "$where/fixed_proposals"
python3 -B -m C26.review.fixed_proposals . "$where" > "$where/fixed.json"
cmp "$where/fixed.json" C26/development/fixed.json
python3 -B -m C26.review.common_cohort . "$where" > "$where/cohort.json"
for f in cohort.json cohort.csv; do cmp "$where/$f" "C26/development/$f";done
g++ -std=c++17 -O3 -fopenmp -I "$fit" C26/development/neighbour_control.cpp -o "$where/neighbour_control"
python3 -B -m C26.review.neighbour_control . "$where/neighbour_control" > "$where/neighbour.json"
cmp "$where/neighbour.json" C26/development/neighbour.json
python3 -B -m C26.review.physical_pairs . > "$where/physical.json"
cmp "$where/physical.json" C26/development/physical.json
python3 -B -m C26.review.paired_reserve . > "$where/reserve.json"
cmp "$where/reserve.json" C26/development/reserve.json
g++ -std=c++17 -O3 -fopenmp -I "$fit" C26/development/recovered_guard.cpp -o "$where/recovered_guard"
python3 -B C26/development/recovered_guard.py | "$where/recovered_guard" > "$where/recovered.txt"
cmp "$where/recovered.txt" C26/development/recovered.txt
python3 -B C26/development/trace_recovered.py > "$where/trace.txt"
cmp "$where/trace.txt" C26/development/trace.txt
python3 -B - <<'PY'
from pathlib import Path
from C26.reader_source.compare_c16 import windows
for method in ('A-coupled','A-full','A-RC'):
    for part,size in zip(['train','part0','part1','part2','cold'],[51,11,11,11,1]):
        def rows(m):
            return windows(Path('C26')/m/(m+'-'+part))
        equal=[x==y for x,y in zip(rows('A-S'),rows(method),strict=True)]
        assert len(equal)==size and all(equal),(method,part)
PY
python3 -B -m unittest C26.review.tests.test_cohort
python3 -B -m unittest $(ls C26/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C26, D363-D375 and A296-A303 verified'
