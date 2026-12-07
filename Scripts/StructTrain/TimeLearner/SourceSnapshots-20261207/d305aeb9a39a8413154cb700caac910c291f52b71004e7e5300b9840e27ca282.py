from pathlib import Path
import sys,os,json,base64,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
proof=json.loads((T/'tl-core12-generation2-cache-publication-current-20261203.json').read_bytes())['terminal.json']['cases'];proof=[c for c in proof if c['case_id'].endswith('-PSI10')];assert len(proof)==4
s=r'''from pathlib import Path
import json,base64,hashlib
cases=CASES;out=[]
for case in cases:
 root=Path(case['destination']);raw=(root/'cache.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==case['cache_manifest_object']['sha256'];cache=json.loads(raw);assert cache['full_destination_read_passes']==2 and cache['all_local_file_links_resolve']is True
 for channel in ['soma','lt_potential']:
  manifest=root/channel/'manifest.json';mb=manifest.read_bytes();m=json.loads(mb);row=next(r for r in m['figures']if r['id'].endswith('-frozen-test-0'));assert row['sample_id']=='phasea-row-0'
  rec=next(r for r in row['positive_full_view']['files']if r['name'].endswith('.png'));p=root/channel/rec['name'];b=p.read_bytes();assert len(b)==rec['bytes']and hashlib.sha256(b).hexdigest()==rec['sha256'];assert cache['files'][channel+'/'+rec['name']]['sha256']==rec['sha256']
  out.append({'case_id':case['case_id'],'channel':channel,'figure_id':row['id'],'sample_id':row['sample_id'],'source':str(p),'file':rec,'manifest':{'path':str(manifest),'size':len(mb),'sha256':hashlib.sha256(mb).hexdigest()},'cache_manifest_object':case['cache_manifest_object'],'source_observation':row['source_observation'],'model_revision':row['model_revision'],'base64':base64.b64encode(b).decode()})
print(json.dumps(out))
'''.replace('CASES',repr(proof))
rows=remote('core12-psi10-r2-selected-target-figures-20261203','17',s,timeout=55);D=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-03-core12-psi10-selected-qa-r2');assert not D.exists();D.mkdir();records=[]
for row in rows:
 b=base64.b64decode(row.pop('base64'),validate=True);assert hashlib.sha256(b).hexdigest()==row['file']['sha256'];p=D/(row['case_id']+'-'+row['channel']+'-target-positive-full.png');p.write_bytes(b);row['local_path']=str(p);row['visually_reviewed']=False;records.append(row)
(D/'sources.json').write_text(json.dumps({'selected':records,'all_images_visually_reviewed':False,'selected_targets_only':True},ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps({'directory':str(D),'files':len(records),'PNG_bytes':sum(r['file']['bytes']for r in records)}))
