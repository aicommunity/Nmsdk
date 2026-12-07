set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s08-native-posttune-console-build-normal-a1"
src="$base/source-order-fixed-a1"; build="$base/build-order-fixed-normal-a1"
runtime="$base/runtime-s08-native-posttune-console-normal-a1"
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
test "$(cat "$base/readbacks/s08-native-posttune-controller-normal-a2/process-exit-status.txt")" = 0
test ! -e "$runtime"
test "$(df -B1 --output=avail "$base" | tail -n 1)" -gt 1610612736
test -z "$(git -C "$src" status --porcelain)"
# No checkout while any executable from this owned build is live.
SRC="$src" BUILD="$build" python3 - <<'PY' > "$out/live-source-check.json"
import json,os
from pathlib import Path
base=Path('/home/user/timelearner-refactor');active=[]
for p in Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:
  exe=(p/'exe').resolve(strict=True);cwd=(p/'cwd').resolve(strict=True)
 except (OSError,RuntimeError):continue
 if (str(exe).startswith(str(base)+'/runtime-') or
     (str(cwd).startswith(os.environ['BUILD']) and exe.name in {'cmake','gmake','make','cc1plus'})):
  active.append({'pid':int(p.name),'executable':str(exe),'cwd':str(cwd)})
print(json.dumps({'active_owned_jobs':active}))
assert not active
PY
df -h "$base" > "$out/disk-before.txt"
git -C "$src" -c fetch.recurseSubmodules=false fetch origin ffd5b15a264f6d66e131230ddd301ef8ae754ea3 > "$out/checkout.log" 2>&1
git -C "$src" -c submodule.recurse=false checkout --detach ffd5b15a264f6d66e131230ddd301ef8ae754ea3 >> "$out/checkout.log" 2>&1
git -C "$src" -c submodule.recurse=false submodule update --init --recursive >> "$out/checkout.log" 2>&1
git -C "$src" submodule status --recursive > "$out/source-closure.txt"
git -C "$src" rev-parse HEAD >> "$out/source-closure.txt"
cmake -S "$src" -B "$build" -DNMSDK_DEPLOY_ROOT="$runtime" -DNMSDK_RESOURCE_ROOT="$src/Bin" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON > "$out/configure.log" 2>&1
cmake --build "$build" --target NeuroModelerConsole -j 1 > "$out/build.log" 2>&1
cd "$src"
PYTHONDONTWRITEBYTECODE=1 python3 -m Scripts.StructTrain.TimeLearner.runtime --root "$src" --executable "$runtime/NeuroModelerConsole" --app-ini "$runtime/NeuroModelerConsole.ini" --cache "$build/CMakeCache.txt" --output "$out/runtime-before.json"
"$runtime/NeuroModelerConsole" --help > "$out/help.txt" 2>&1
grep -- '--timelearner-posttune' "$out/help.txt"
df -h "$base" > "$out/disk-after.txt"

