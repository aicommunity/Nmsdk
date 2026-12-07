from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/Win8-all33-fixed-temporal-report-independent-reader4-20261130';print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()}))
'''
print(json.dumps(remote('Win8-fixed283-temporal-reader-final','4',s))[:4500])
