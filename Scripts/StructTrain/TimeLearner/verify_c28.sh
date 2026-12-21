#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Reconstruction in $where"
python3 -B - <<'PY'
from pathlib import Path
import json, hashlib
root=Path("C28")
manifest=json.loads((root/'manifest.json').read_bytes())
files={str(f.relative_to(root)) for f in root.rglob('*') if f.is_file() and f!=root/'manifest.json'}
assert set(manifest)==files
for path,h in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h,path
print(len(files),'hashes confirmed')
PY
fit=C28/fit
export where fit
printf '%s\n' "$fit"/[a-z]*.cpp | xargs -P 4 -n1 bash -c 'f=$1; g++ -std=c++17 -O3 -fopenmp -I "$fit" "$f" -o "$where/$(basename "$f" .cpp)"' _
python3 -B -m C28.reader_source.compare_c28 C28 "$where" > "$where/summary.json"
for f in comparison.csv summary.json pairs.csv;do cmp "$where/$f" "C28/$f";done
python3 -B -m C28.reader_source.threshold_origin . "$where" C28 --single > "$where/thresholds.json"
python3 -B -m C28.reader_source.threshold_recordings . "$where/thresholds.json" > "$where/recordings.json"
for f in thresholds.json thresholds.csv recordings.json; do cmp "$where/$f" "C28/$f";done
python3 -B -m C28.reader_source.staged_cost C28 > "$where/costs.json"
cmp "$where/costs.json" C28/costs.json
for name in pair397 der398 case399;do
    g++ -std=c++17 -O3 -fopenmp -I "$fit" C28/development/"$name".cpp -o "$where/$name"
    if [ "$name" = case399 ];then
        python3 -B C28/development/feed399.py | "$where/$name" > "$where/$name.txt"
    else
        "$where/$name" > "$where/$name.txt"
    fi
    cmp "$where/$name.txt" C28/development/"$name".txt
done
python3 -B -m C28.development.axon_native > "$where/axon_native.txt"
cmp "$where/axon_native.txt" C28/axon_native.txt
for f in resistance405 tip_step406;do
    g++ -std=c++17 -O3 -fopenmp -I "$fit" C28/development/"$f".cpp -o "$where/$f"
done
python3 -B C28/development/feed405.py > "$where/feed.in"
"$where/resistance405" < "$where/feed.in" > "$where/resistance405.txt"
tail -17 "$where/feed.in" > "$where/target.in"
"$where/tip_step406" < "$where/target.in" > "$where/tip_step406.txt"
status=0
"$where/check_c17r_fit" D-tip < "$where/target.in" > "$where/tip406.txt" || status=$?
test "$status" = 2
for f in resistance405 tip_step406 tip406;do cmp "$where/$f.txt" "C28/development/$f.txt";done
python3 -B -m unittest $(ls C28/reader_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C28, D396 and A323 verified'
