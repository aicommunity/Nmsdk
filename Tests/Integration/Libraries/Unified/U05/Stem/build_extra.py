"""Compile an additional replay against the existing M40 CMake Release objects."""
from pathlib import Path
import shlex
import subprocess
import shutil
import socket
import os
import sys

root = Path.cwd()
if socket.gethostname() != 'M40' or root.name != 'U05-05':
    raise RuntimeError("run in the M40 U05-05 tree")
build = root/'build/Tests/Integration/Libraries'
obj = build/'CMakeFiles/Test_PulseLib_ActiveStem.dir'
args = shlex.split((obj/'link.txt').read_text())
if len(sys.argv)!=2 or sys.argv[1] not in ("pairs","replay","matched"):
    raise ValueError("specify pairs, replay or matched")
name = sys.argv[1]
srcname = "replay" if name=="matched" else name
source = root/("src/Tests/Integration/Libraries/Unified/U05/Stem/"+srcname+".cpp")
flags = {}
for line in (obj/'flags.make').read_text().splitlines():
    flag,sep,values = line.partition(' = ')
    if sep and flag in ('CXX_DEFINES','CXX_INCLUDES','CXX_FLAGS'):
        flags[flag] = shlex.split(values)
target = root/'work'/name
runtime = target/'runtime'
runtime.mkdir(parents=True)
shutil.copy2(root/'runtime/Release/NeuroModelerConsole.ini',runtime)
out = runtime/('Test_PulseLib_Stem'+name.capitalize())
compile_args = [args[0],*flags['CXX_DEFINES'],*flags['CXX_INCLUDES'],*flags['CXX_FLAGS'],
                '-o',str(target/(name+'.o')),'-c',str(source)]
args[args.index('CMakeFiles/Test_PulseLib_ActiveStem.dir/Unified/U05/Stem/test.cpp.o')] = str(target/(name+'.o'))
args[args.index('-o')+1] = str(out)
for cmd in (compile_args,args):
    print(shlex.join(cmd),flush=True)
    subprocess.run(cmd,cwd=build,check=True)
run = target/'run'
run.mkdir()
env = dict(os.environ,QT_QPA_PLATFORM='offscreen',TMPDIR=str(run),
           TIMELEARNER_EXECUTION_OUTPUT=str(run/'capture'))
if name=="matched":
    print("Use the built binary for each scheme in its own directory", flush=True)
    sys.exit(0)
subprocess.run([str(out),str(root/('work/series05/D01/design.txt' if name=='pairs' else 'work/series05'))],cwd=run,env=env,check=True)
