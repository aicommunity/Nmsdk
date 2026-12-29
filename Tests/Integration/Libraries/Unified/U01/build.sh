#!/bin/bash
# Called only from the isolated server working directory after unpacking.
set -euo pipefail
export TMPDIR="$PWD/logs/tmp"
test -f protocol/config.json
config=src/Tests/Integration/Libraries/CMakeLists.txt
line='include("${CMAKE_SOURCE_DIR}/../tools/probe.cmake")'
if ! grep -Fxq "$line" "$config"; then
    printf '\n%s\n' "$line" >> "$config"
fi
python3 - <<'PY'
import json, subprocess, os
args=json.load(open("protocol/config.json"))
assert args[args.index("-S")+1] == os.getcwd()+"/src"
assert args[args.index("-B")+1] == os.getcwd()+"/build"
subprocess.run(args,check=True)
PY
nice -n 8 /usr/bin/cmake --build build --parallel 6 --target Uni01
exe=$(find build runtime -type f -executable -name Uni01 -print -quit)
test -n "$exe"
rt=$(dirname "$exe")
cat > "$rt/NeuroModelerConsole.ini" <<INI
[General]
AutoexecLastProjectFlag=0
AutoStartProjectFlag=0
LibrariesPath=$PWD/src/Bin/
ClDescPath=$PWD/src/Bin/ClDesc/
ConfigsMainPath=$PWD/src/Bin/Configs/
WatchPresetsPath=$PWD/src/Bin/WatchPresets/

[Server]
AutostartServer=0
BindAddress=127.0.0.1

[Log]
LogCreationMode=3
DebugMode=0
CoutLogMode=1
INI
echo "$exe" > logs/executable.txt
sha256sum "$exe" "$rt/NeuroModelerConsole.ini" tools/{probe.cpp,probe.cmake,build.sh}
