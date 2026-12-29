#!/usr/bin/env bash
# Execute from a NEW U02 directory on a research node, once per role.
# Read the entire launcher before starting a long job. Updating a script on
# disk must not change its unread tail while the shell waits for the workers.
run_u02() {
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
case "$1" in iris|packet|native|fronts|fronts[0-9][0-9]|known) ;; *) exit 2 ;; esac
id=$1
mkdir -p work summary logs
mkdir "logs/$id"
log="$PWD/logs/$id"
exec > "$log/run.txt" 2>&1
trap 'rc=$?; date -u +"%FT%TZ" > "$log/end.utc"; echo "$rc" > "$log/exit"' EXIT
sha256sum --quiet -c frozen.sha256
sha256sum frozen.sha256 tools/* > "$log/tools.sha256"
date -u +"%FT%TZ" > "$log/start.utc"
hostname
uname -srmo
df -h .
python3 -V
ulimit -c 0
ulimit -f 524288
if [[ $id == packet || $id == known ]]; then
    (( $(df -BG --output=avail . | tail -1 | tr -dc 0-9) >= 38 ))
fi
cd work
case "$id" in
iris)
    cp ../frozen/{classic.py,panel.py,check.py,sequence.py,iris_delays.txt} .
    cp -R ../frozen/ref .
    python3 -c 'import numpy;print(numpy.__version__)'
    python3 -u check.py
    python3 -u sequence.py
    taskset -c 0-5 python3 -u panel.py
    ;;
packet)
    cp ../frozen/{*.py,forest.cpp} .
    cp -R ../frozen/{ref,tasks} .
    python3 -c 'import numpy;print(numpy.__version__)'
    g++ --version
    g++ -std=c++17 -O3 -march=native -ffp-contract=off -fopenmp -shared -fPIC forest.cpp -o libforest.so
    sha256sum libforest.so
    export NTH=12 OMP_NUM_THREADS=12
    python3 -u check.py
    ;;
known)
    [[ $(cat ../logs/packet/exit) == 0 ]]
    export NTH=1 OMP_NUM_THREADS=1
    seq 0 31 | xargs -P 12 -n 1 python3 -u gh.py
    ;;
native|fronts*)
    python3 -u "../tools/${id%%[0-9]*}.py" "$id"
    ;;
esac
cd ..
sha256sum --quiet -c frozen.sha256
}
run_u02 "$@"
