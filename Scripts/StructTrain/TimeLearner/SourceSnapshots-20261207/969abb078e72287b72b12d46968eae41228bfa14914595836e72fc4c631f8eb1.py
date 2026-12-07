from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json
P=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/Worker4-nine-Linux-recognition-independent192-gallery384-20261203-r1');out={}
for channel in('soma','lt_potential'):
 v=json.loads((P/channel/'manifest.json').read_bytes());rows=v['figures'];out[channel]=dict(count=len(rows),keys=list(rows[0]),sample={k:x for k,x in rows[0].items()if k not in('sample_indices','time_grid','samples')},cases=sorted({r['case_id']for r in rows}))
print(json.dumps(out))
'''
r=remote('nine-figures-QA-manifest-shape','4',s);(T/'tl-nine-figures-QA-manifest-shape-20261204.json').write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n','utf8');print(json.dumps(r,ensure_ascii=False))
