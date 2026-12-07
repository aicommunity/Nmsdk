from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys
p=Path('/home/user/Nmsdk-experiments/readbacks/Plotting-environment-worker4-20261130/site-packages');sys.path.insert(0,str(p));import matplotlib
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/ClassicRs-short-matched-reset-pairs-independent-reader4-20261130';print(json.dumps(dict(matplotlib=matplotlib.__version__,libs=str(p),reader={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()})))
'''
print(json.dumps(remote('Rs-short-pairs-reader-and-plot-runtime4','4',s))[:5500])
