#!/usr/bin/env bash
# The auxiliary runs use independent output directories under the new U02 root.
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NTH=1
case "$1" in observe|iterations|sensitivity|outside|controls|signals) ;; *) exit 2 ;; esac
id="$1"01
script="$1"
export U02_OUTSIDE=0
if [[ $1 == sensitivity ]]; then id=sensitivity02; fi
if [[ $1 == outside ]]; then export U02_OUTSIDE=1; script=sensitivity; fi
log="$PWD/logs/$id"
mkdir "$log"
exec > "$log/run.txt" 2>&1
trap 'rc=$?; date -u +"%FT%TZ" > "$log/end.utc"; echo "$rc" > "$log/exit"' EXIT
sha256sum --quiet -c frozen.sha256
sha256sum tools/* > "$log/run.sha256"
date -u +"%FT%TZ" > "$log/start.utc"
ulimit -c 0
ulimit -f 131072
nice -n 10 python3 -u "tools/$script.py" "$id"
if [[ $1 == observe ]]; then
    test ! -e summary/observations.tar.gz
    tar -czf summary/observations.tar.gz -C work/observe01 mode00/trace.csv mode01/trace.csv mode02/trace.csv
fi
sha256sum --quiet -c frozen.sha256
