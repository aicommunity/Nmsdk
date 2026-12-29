"""Link the existing learner tests to the read-only U01 build on M40."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import time

work = Path.cwd()
base = work.parents[1] / 'U01'
frozen = work.parent / 'frozen'
build = base / 'build'
out = work / 'native'
assert sys.platform == 'linux' and not sys.flags.optimize
assert shutil.disk_usage(work).free > 50*1024**3
out.mkdir()
src = work / 'src'
shutil.copytree(base / 'src', src, symlinks=True)
lib = src / 'Tests/Integration/Libraries'
for f in [*(lib.parent / 'Data/LearnerModes').glob('*'), *lib.glob('Test_PulseLib_*Modes.cpp'),
          lib / 'Test_PulseLib_Main.cpp']:
    if (frozen / f.name).is_file():
        assert f.read_bytes() == (frozen / f.name).read_bytes()
runtime = out / 'runtime'
runtime.mkdir()
ini = 'NeuroModelerConsole.ini'
(runtime / ini).write_text((base / 'runtime/Release' / ini).read_text().replace(str(base / 'src'), str(src)))
commands = json.loads((build / 'compile_commands.json').read_text())
objects = []
for stem in ['Main', 'LearnerModes']:
    name = 'Test_PulseLib_' + stem + '.cpp'
    assert (lib / name).read_bytes() == (frozen / name).read_bytes()
    record, = [r for r in commands if Path(r['file']).name == name]
    command = shlex.split(record['command'])
    assert '-MF' not in command and '-MD' not in command and '-MMD' not in command
    obj = str(out / (stem + '.o'))
    command[command.index('-o') + 1] = obj
    command[command.index(record['file'])] = str(lib / name)
    print(record['directory'], shlex.join(command))
    subprocess.run(command, cwd=record['directory'], check=True)
    objects.append(obj)
cwd = build / 'Tests/Integration/Libraries'
link = cwd / 'CMakeFiles/Uni01.dir/link.txt'
cmd = shlex.split(link.read_text())
idx, = [i for i, p in enumerate(cmd) if p.endswith('/probe.cpp.o')]
cmd[idx:idx+1] = objects
exe = runtime / 'Uni02'
cmd[cmd.index('-o') + 1] = str(exe)
print(cwd, shlex.join(cmd))
subprocess.run(cmd, check=True, cwd=cwd)
with (out / 'build.sha256').open('x') as stream:
    for f in [build / 'compile_commands.json', link, runtime / ini, exe,
              *sorted(set(cwd / p for p in cmd if p.endswith(('.a','.o'))))]:
        print(hashlib.file_digest(f.open('rb'), 'sha256').hexdigest(), ' ' + str(f), file=stream)

def run(index):
    label = 'shard%02d' % (index+1)
    sub = out / label
    sub.mkdir()
    env = dict(os.environ, NMSDK_LEARNER_FULL='1', QT_QPA_PLATFORM='offscreen',
               GTEST_TOTAL_SHARDS='9', GTEST_SHARD_INDEX=str(index),
               TIMELEARNER_EXECUTION_OUTPUT=str(sub / 'capture'))
    args = [exe, '--gtest_color=no', '--gtest_output=xml:' + str(sub / 'tests.xml'),
            '--gtest_filter=*StructureAndIterations*:LearnerModesData.ReferenceTotals']
    before = time.time()
    with (sub / 'run.log').open('xb') as log:
        proc = subprocess.run(args, cwd=sub, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=21600)
    print(label, proc.returncode, time.time()-before)
    (sub / 'exit').write_text(str(proc.returncode))
    return proc.returncode

with ThreadPoolExecutor(max_workers=9) as pool:
    codes = list(pool.map(run, range(9)))
sys.exit(int(any(codes)))
