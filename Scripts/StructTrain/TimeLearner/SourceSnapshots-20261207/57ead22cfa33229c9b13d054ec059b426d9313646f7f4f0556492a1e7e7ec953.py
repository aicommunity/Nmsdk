from tl_remote_api_20261130 import *
s=r'''import json,sys
import matplotlib
from pathlib import Path
print(json.dumps(dict(python=sys.executable,matplotlib=matplotlib.__version__,libs=str(Path(matplotlib.__file__).parent.parent))))
'''
print(json.dumps(remote('Worker4-matplotlib-real-interpreter','4',s)))
