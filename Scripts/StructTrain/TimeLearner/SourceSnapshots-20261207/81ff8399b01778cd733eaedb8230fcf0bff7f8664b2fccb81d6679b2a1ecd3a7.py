from pathlib import Path
import sys,os,json,base64,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
r=json.loads((T/'tl-BranchNs-gallery-manifest-20261203.json').read_bytes());selected=[]
for profile in ('asymrm-c1nf','tau-h0-cquarter'):
 figs=[f for f in r['lt_potential']['manifest.json']['figures'] if f['case_id']==profile+'-frozen-test']
 target=next(f for f in figs if f['response']=='TP')
 for cls in ('TP','FP','TN'):
  f=next(f for f in figs if f['response']==cls);rec=next(x for x in f['positive_full_view']['files'] if x['name'].endswith('.png'));selected.append(dict(relative='lt_potential/'+rec['name'],**rec,trial=dict(id=f['id'],response=f['response'],sample_id=f['sample_id'],model_revision=f['model_revision'],relative_spike_times=f['relative_spike_times'],primary=f['source_primary'],observation=f['source_observation'])))
 rec=next(x for x in target['native_event_detail']['files'] if x['name'].endswith('.png'));selected.append(dict(relative='lt_potential/'+rec['name'],**rec,trial=dict(id=target['id'],response='TP',model_revision=target['model_revision'],relative_spike_times=target['relative_spike_times'],detail=target['native_event_detail'])))
 soma=next(f for f in r['soma']['manifest.json']['figures'] if f['id']==target['id']);rec=next(x for x in soma['positive_full_view']['files'] if x['name'].endswith('.png'));selected.append(dict(relative='soma/'+rec['name'],**rec,trial=dict(id=soma['id'],response=soma['response'],model_revision=soma['model_revision'],soma_count=soma['soma_count'])))
cache='/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/Worker4-BranchNs-Cpair-independent48-gallery96-20261203-r1'
s='''from pathlib import Path
import json,base64,hashlib
B=Path(CACHE);rows=[]
for rec in SELECTED:
 p=B/rec['relative'];raw=p.read_bytes();assert len(raw)==rec['bytes']and hashlib.sha256(raw).hexdigest()==rec['sha256'];rows.append(dict(relative=rec['relative'],raw=base64.b64encode(raw).decode()))
print(json.dumps(rows))
'''.replace('CACHE',repr(cache)).replace('SELECTED',repr(selected))
data=remote('BranchNs-selected-PNGs','4',s);O=T/'tl-BranchNs-Cpair-selected-QA-20261203';O.mkdir()
for rec,row in zip(selected,data):
 assert row['relative']==rec['relative'];raw=base64.b64decode(row['raw'],validate=True);assert len(raw)==rec['bytes']and hashlib.sha256(raw).hexdigest()==rec['sha256'];p=O/rec['relative'].replace('/','-');p.write_bytes(raw);rec['local_path']=str(p)
(O/'selected-files.json').write_text(json.dumps(dict(cache=cache,selected=selected),ensure_ascii=False,indent=2),'utf8');print(json.dumps(dict(files=len(selected),directory=str(O),all_bytes_verified=True)))
