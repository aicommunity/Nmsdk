from pathlib import Path
import os,sys,json
sys.path.insert(0,str(Path(os.environ['TEMP'])))
from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,hashlib,datetime
B=Path('/home/user/timelearner-refactor');j='Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r6';P=B/'readbacks'/(j+'-prepare');out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','SubState','-p','ExecMainStatus'],text=True),files={})
for name in ['failure.json','terminal.json','tests.json','test-progress.txt','test-stacks.txt','tests.stderr.txt']:
 p=P/name
 if p.is_file():
  raw=p.read_bytes();out['files'][name]=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=json.loads(raw) if name.endswith('.json') else raw.decode('utf8',errors='replace')[-7000:])
p=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive/experiments/2026-12-01/Elder-ClassicRs-candidate-88-observations-full-primary-20261201-publication-r2.json');raw=p.read_bytes();out['catalogue']=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=json.loads(raw));print(json.dumps(out))
'''
r=remote('Elder-r6-and-88-catalogue-LT-priority-20261201','11',s,timeout=60)
(Path(os.environ['TEMP'])/'TimeLearner-Elder-r6-and-88-LT-priority-readback-20261201.json').write_text(json.dumps(r,indent=2),'utf8')
c=r.pop('catalogue');print(json.dumps(r,indent=2));print(json.dumps(dict(catalogue_record={k:v for k,v in c.items()if k!='value'},catalogue_fields=list(c['value']),catalogue_scalars={k:v for k,v in c['value'].items()if not isinstance(v,(dict,list))},catalogue_primary={k:v for k,v in c['value'].items()if k in ['bundle','primary','metadata_recovery']}),indent=2))
