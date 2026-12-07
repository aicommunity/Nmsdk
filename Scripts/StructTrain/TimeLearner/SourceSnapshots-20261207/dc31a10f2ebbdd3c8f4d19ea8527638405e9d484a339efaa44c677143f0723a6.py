from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import base64,hashlib,json,sys
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/generated-catalogue-capture-20261130';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.external_archive import resolve
arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');cat=json.loads((arc/'experiments/2026-11-30/Elder-ClassicRs-pair-Soma-LT-report-20261130.json').read_bytes());meta=json.loads(resolve(cat['bundle'],arc).read_bytes());R=B/'readbacks/Elder-ClassicRs-pair-independent-reader4-20261130/restored-figures/report';files=[]
for i in [0,1]:
 r=json.loads((R/('LT-'+str(i)+'.json')).read_bytes())
 for trial in r['trials']:
  if trial['sample_id']not in ['phasea-row-0','phasea-row-6']:continue
  for view in trial['views']:
   if view['view']!='positive-lobe-detail-overview'and not view['view'].startswith('positive-lobe-detail-measured-peak'):continue
   rel='LT-'+str(i)+'/'+trial['folder']+'/'+next(n for n in view['files']if n.endswith('.png'));raw=(R/rel).read_bytes();expected=meta['members']['report/'+rel];assert len(raw)==expected['bytes']and hashlib.sha256(raw).hexdigest()==expected['sha256'];files.append(dict(name='model-'+str(i)+'-'+trial['sample_id']+'-'+('overview'if view['view'].endswith('overview')else'peak')+'.png',source=str(R/rel),sample_id=trial['sample_id'],model=i,view=view['view'],sha256=expected['sha256'],bytes=len(raw),data=base64.b64encode(raw).decode()))
print(json.dumps(files))
'''
v=remote('Rs-selected-LT-figure-bytes4','4',s);D=T/'Rs-selected-LT-figures-20261130';assert not D.exists();D.mkdir()
for r in v:
 raw=base64.b64decode(r.pop('data'),validate=True);assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];p=D/r['name'];p.write_bytes(raw);r['local_cache']=str(p)
(D/'manifest.json').write_text(json.dumps(v,indent=2)+chr(10),'utf8');print(json.dumps(v))
