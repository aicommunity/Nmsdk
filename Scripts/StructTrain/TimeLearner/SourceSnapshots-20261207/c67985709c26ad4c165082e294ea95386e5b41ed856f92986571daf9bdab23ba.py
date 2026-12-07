from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json
p=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-physical-before-history-native10-20261202-r3/snapshot/syntax-4-0.log');print(json.dumps(dict(path=str(p),tail=p.read_bytes()[-6500:].decode(errors='replace'))))
'''
r=remote('physical-snapshot-r3-test-syntax-diagnostic','12',s,timeout=45);(T/'tl-physical-snapshot-r3-test-syntax-diagnostic-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(r['tail'])
