from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Gen-Ns-fixed-geometry-eight-probes-analysis4-20261130-r3');print(json.dumps({t:json.loads((O/(t+'-identity-difference.json')).read_bytes())for t in ['classic','branch']}))
'''
print(remote('eight-Ns-probe-semantic-graph-differences','4',s))
