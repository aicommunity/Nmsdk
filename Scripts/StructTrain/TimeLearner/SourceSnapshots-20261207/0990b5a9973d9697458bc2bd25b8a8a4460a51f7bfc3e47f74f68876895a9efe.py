from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Win8-all33-temporal-report-independent-reader4-20261130');print(json.dumps({n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()}))
'''
print(json.dumps(remote('Win8-all33-report-reader-current4','4',s))[:3500])
