from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Gen-Ns-fixed-geometry-eight-probes-analysis4-20261130-r2');r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).exists()};r['files']=[p.name for p in O.iterdir()];print(json.dumps(r))
'''
print(remote('Ns-eight-analysis-r2-state','4',s))
