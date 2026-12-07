from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Win8-all33-temporal-report-source-links-fixed4-20261130');out={n:json.loads((O/n).read_bytes())for n in ['source-link-tests.json','terminal.json','failure.json']if(O/n).is_file()}
for r in out.values():
 if type(r)is dict:r.pop('log',None)
print(json.dumps(out))
'''
print(json.dumps(remote('source-links-tests-and-publication-current4','4',s))[:3700])
