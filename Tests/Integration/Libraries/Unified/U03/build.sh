#!/usr/bin/env bash
# Run only from the isolated U03 working tree on M40.
set -euo pipefail
export TMPDIR="$PWD/logs/tmp"
test "$(hostname)" = M40
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -gt 50
[[ "$1" =~ ^build[0-9]{2}$ ]]
mkdir "logs/$1"
label="$1"
shift
exec > "logs/$label/run.log" 2>&1
trap 'rc=$?; date -u > "logs/$label/end.utc"; echo "$rc" > "logs/$label/exit"' EXIT
date -u > "logs/$label/start.utc"
ulimit -c 0
python3 - <<'PY'
import os,json,subprocess
args=json.load(open('protocol/config.json'))
assert args[args.index('-B')+1]==os.getcwd()+'/build'
assert args[args.index('-S')+1]==os.getcwd()+'/src'
subprocess.run(args,check=True)
PY
nice -n 8 cmake --build build --parallel 8 --target "$@"
