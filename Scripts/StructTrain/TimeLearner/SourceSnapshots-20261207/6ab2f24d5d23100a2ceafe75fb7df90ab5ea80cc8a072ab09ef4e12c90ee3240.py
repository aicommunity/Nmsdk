from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys,importlib.util
p=Path('/home/user/.local/lib/python3.10/site-packages');sys.path.insert(0,str(p));spec=importlib.util.find_spec('matplotlib');r=dict(python=sys.version,libs=str(p),libs_exists=p.is_dir(),matplotlib_spec=str(spec))
if spec:
 import matplotlib;matplotlib.use('Agg');import matplotlib.backends.backend_agg;r.update(version=matplotlib.__version__,backend=matplotlib.get_backend())
print(json.dumps(r))
'''
print(remote('Elder-Rs-figure-runtime-admission','11',s))
