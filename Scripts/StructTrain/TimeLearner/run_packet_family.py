from pathlib import Path
import json
import sys
from packet_project_worker import run

base = Path.cwd()
job = Path(sys.argv[1]).resolve()
node = int(sys.argv[2])
exe = base/'autonomous-59/runtime/Release'/sys.argv[3]
loader = [] if node == 17 else [exe.parent/'ld-linux-x86-64.so.2','--library-path',base/'d7-rx-01/lib']
run(job.with_suffix(''),base/'project66-final/Packet25'/('C3-'+job.name[0]),job,exe,loader,node)
print((job.with_suffix('')/'usage.json').read_text())
