from pathlib import Path
import json,sys,subprocess,os,difflib
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.inherited_properties import catalog
from Scripts.StructTrain.TimeLearner.property_drift import _source,_methods
P=Path('E:/Science-Repo/pulselib-export-memory');D=Path('E:/Science-Repo/rdk-class-image-portability')
old=json.loads((R/'Docs/StructTrain/TimeLearner/InheritedPropertySource.json').read_bytes())
pc=subprocess.check_output(['git','-C',str(P),'rev-parse','HEAD'],text=True).strip()
dc=subprocess.check_output(['git','-C',str(D),'rev-parse','HEAD'],text=True).strip()
new=catalog(P,pc,D,dc)
changes=[]
for a,b in zip(old['shared_records'],new['shared_records']):
 assert a['name']==b['name']
 changed=[k for k in ['owner','applies_to','name','type','flags','setter']if a[k]!=b[k]]
 mentions=lambda v:{k:[r['source']for r in rows]for k,rows in v['lifecycle_source_mentions'].items()}
 if mentions(a)!=mentions(b):changed.append('lifecycle_source_mentions')
 consumers=lambda v:[{k:r[k]for k in ['method','body_sha256']}for r in v['consumers']]
 if consumers(a)!=consumers(b):changed.append('consumer_bodies')
 changes.append(dict(name=a['name'],changed_source_fields=changed))
before,_=_source(D,old['rdk_commit'],'Core/Engine/UContainer.cpp')
after,_=_source(D,dc,'Core/Engine/UContainer.cpp')
am=_methods(before,'UContainer');bm=_methods(after,'UContainer')
methods=sorted({r['method']for prop in new['shared_records']for r in prop['consumers']})
diffs={}
for name in methods:
 a=am[name];b=bm[name]
 assert len(a)==len(b)
 chunks=[]
 for x,y in zip(a,b):
  if x['body']!=y['body']:chunks.extend(difflib.unified_diff(x['body'].splitlines(),y['body'].splitlines(),fromfile=old['rdk_commit']+':'+name,tofile=dc+':'+name,lineterm=''))
 if chunks:diffs[name]='\n'.join(chunks)
T=Path(os.environ['TEMP']);out=dict(before_source=old['rdk_commit'],current=new,records=changes,changed_consumer_diffs=diffs,source_only=True,runtime_acceptance=False)
(T/'tl-current-inherited-source-review-20261201.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(pulse=pc,rdk=dc,records=changes),ensure_ascii=False))
for name,value in diffs.items():print('\nMETHOD '+name+'\n'+value)
