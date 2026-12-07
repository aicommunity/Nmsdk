from pathlib import Path
import os,sys,json,base64,hashlib
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,hashlib,base64,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');J='M40-BranchRs-cadence32-Data2-independent-gallery-20261201-r3';O=B/'readbacks'/J;D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache')/J
sys.path.insert(0,str(B/'operators/report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
terminal=json.loads((O/'terminal.json').read_bytes());assert terminal['execution']=='completed'
sources=json.loads((D/'prepared/sources.json').read_bytes());target=next(t for t in sources['trials']if t['id']=='short-r4-preserve-4');out=[]
for folder in ['soma-figures','LT-figures']:
 files=[p for p in (D/folder).glob('*.png')if target['id']in p.name]
 for p in files:
  raw=p.read_bytes();assert len(raw)<2*1024**2
  out.append(dict(folder=folder,record=file_record(p),data=base64.b64encode(raw).decode()))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),terminal=file_record(O/'terminal.json'),independent_reader=file_record(O/'independent-reader.json'),target=target,images=out,top_files={folder:[p.name for p in(D/folder).iterdir()if p.is_file()and p.suffix!='.png']for folder in ['soma-figures','LT-figures']})))
'''
v=remote('M40-Branch32-selected-gallery-images-20261201','17',s,timeout=60)
dest=T/'TimeLearner-Branch32-gallery-QA-20261201';dest.mkdir(exist_ok=True)
for r in v['images']:
 raw=base64.b64decode(r.pop('data'));assert len(raw)==r['record']['size']and hashlib.sha256(raw).hexdigest()==r['record']['sha256']
 p=dest/(r['folder']+'-'+Path(r['record']['path']).name)
 if p.exists():assert p.read_bytes()==raw
 else:p.write_bytes(raw)
 r['local_path']=str(p)
(dest/'sources.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf-8')
print(json.dumps(v,ensure_ascii=False))
