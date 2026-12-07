from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
sys.path.insert(0,'/home/user/Nmsdk-experiments/operators/profile-science-7940aa3bbc24-exact-20261204')
from Scripts.StructTrain.TimeLearner.external_archive import resolve
A=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');out=[]
for host in ('12','17'):
 for kind in ('COn-Train-actual-Test-complete-primary-'+host+'-20261130-r2.json','COn-closed-figure-publication-'+host+'-20261130.json'):
  p=A/'experiments/2026-11-30'/kind;q=json.loads(p.read_bytes());b=json.loads(resolve(q['bundle'],A).read_bytes());names=list(b['members'])
  wanted=[n for n in names if n.endswith(('job.json','execution.json','result.json','terminal.json','manifest.json','LT-report.json','dataset.json','data.json','physical-model-archive.json','audit.json','probe.json'))and not n.startswith('source-21/')and not n.startswith('source-22/')]
  out.append(dict(name=kind,top_prefixes=sorted(set(n.split('/')[0]for n in names)),selected=wanted,PNG=[n for n in names if n.endswith('.png')],manifest=b))
print(json.dumps(out))
'''
q=remote('CNs-archive-layout-20261205','4',s,timeout=55)
(T/'tl-CNs-archive-layout-20261205.json').write_text(json.dumps(q,ensure_ascii=False,indent=2),'utf8')
for v in q:
 print(v['name']);print(v['top_prefixes']);print('\n'.join(v['selected'])[:16000]);print('PNGs',v['PNG'][:10])
