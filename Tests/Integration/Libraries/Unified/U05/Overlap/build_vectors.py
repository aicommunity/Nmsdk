"""Compile an integer control against the existing M40 CMake Release objects."""
from pathlib import Path
import shlex
import subprocess
import shutil
import socket

root = Path.cwd()
if socket.gethostname() != 'M40' or root.name != 'U05-08':
    raise RuntimeError("run in the M40 U05-08 tree")
build = root/'build/Tests/Integration/Libraries'
obj = build/'CMakeFiles/Test_PulseLib_OverlappingRelay.dir'
args = shlex.split((obj/'link.txt').read_text())
name = "synthetic"
srcname = name
source = root/("src/Tests/Integration/Libraries/Unified/U05/Overlap/"+srcname+".cpp")
flags = {}
for line in (obj/'flags.make').read_text().splitlines():
    flag,sep,values = line.partition(' = ')
    if sep and flag in ('CXX_DEFINES','CXX_INCLUDES','CXX_FLAGS'):
        flags[flag] = shlex.split(values)
target = root/'work'/name
runtime = target/'runtime'
runtime.mkdir(parents=True)
shutil.copy2(root/'runtime/Release/NeuroModelerConsole.ini',runtime)
out = runtime/('Test_PulseLib_Overlap'+name.capitalize())
compile_args = [args[0],*flags['CXX_DEFINES'],*flags['CXX_INCLUDES'],*flags['CXX_FLAGS'],
                '-o',str(target/(name+'.o')),'-c',str(source)]
args[args.index('CMakeFiles/Test_PulseLib_OverlappingRelay.dir/Unified/U05/Overlap/test.cpp.o')] = str(target/(name+'.o'))
args[args.index('-o')+1] = str(out)
for cmd in (compile_args,args):
    print(shlex.join(cmd),flush=True)
    subprocess.run(cmd,cwd=build,check=True)
