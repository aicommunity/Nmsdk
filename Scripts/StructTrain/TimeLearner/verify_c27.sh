#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C27")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C27/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C27.reader_source.compare_c27 C27 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C27/$f";done
python3 -B -m C27.reader_source.first_attempts . "$where" C27 > "$where/first_attempts.json"
for f in first_attempts.csv first_attempts.json;do cmp "$where/$f" "C27/$f";done
python3 -B -m C27.reader_source.threshold_origin . "$where" C27 --single > "$where/thresholds.json"
python3 -B -m C27.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
for f in thresholds.json thresholds.csv recordings.json; do cmp "$where/$f" "C27/$f";done
python3 -B -m C27.review.whole_cost . "$where" C27 > "$where/whole_cost.json"
for f in whole_cost.json whole_cost.csv;do cmp "$where/$f" "C27/$f";done
python3 -B -m C27.reader_source.prospective_reserve C27 > "$where/prospective.json"
cmp "$where/prospective.json" C27/prospective.json
g++ -std=c++17 -O3 -fopenmp -I "$fit" C27/development/decompose_current.cpp -o "$where/decompose_current"
python3 -B C27/development/decompose_current.py | "$where/decompose_current" > "$where/decomposition.txt"
cmp "$where/decomposition.txt" C27/development/decomposition.txt
python3 -B -m C27.reader_source.midpoint_c26 C26 C27/development/midpoint > "$where/midpoint.json"
cmp "$where/midpoint.json" C27/development/midpoint/result.json
for pair in timing_c27:timing timing_overlap:overlap; do
    exe=${pair%:*}
    log=${pair#*:}
    g++ -std=c++17 -O3 -fopenmp -I "$fit" "C27/development/$exe.cpp" -o "$where/$exe"
    python3 -c 'import json; print(*json.load(open("C27/D-S/D-S-train.json"))["target"])' | "$where/$exe" > "$where/$log.txt"
    cmp "$where/$log.txt" "C27/development/$log.txt"
done
python3 -B C27/development/overlap_fit.py C27 > "$where/overlap_fit.txt"
cmp "$where/overlap_fit.txt" C27/development/overlap_fit.txt
g++ -std=c++17 -O3 -fopenmp -I "$fit" C27/development/crossover_c27.cpp -o "$where/crossover"
python3 -B -m C27.review.crossover_c27 | "$where/crossover" > "$where/crossover.txt"
cmp "$where/crossover.txt" C27/development/crossover.txt
python3 -B C27/development/paired_open.py > "$where/paired_open.txt"
cmp "$where/paired_open.txt" C27/development/paired_open.txt
python3 -B - <<'PY'
from pathlib import Path
from C27.reader_source.compare_c16 import windows
for method in ('A-coupled','A-full','A-RC'):
    for part,size in zip(['train','part0','part1','part2','cold'],[51,11,11,11,1]):
        def rows(m):
            return windows(Path('C27')/m/(m+'-'+part))
        equal=[x==y for x,y in zip(rows('A-S'),rows(method),strict=True)]
        assert len(equal)==size and all(equal),(method,part)
PY
python3 -B -m unittest $(ls C27/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C27, D376 and A304 verified'
