from pathlib import Path
import os,sys,json,base64,hashlib
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,base64,hashlib
O=Path('D:/Projects/TimeLearnerWorker/readbacks/win8-ClassicRs-88-independent-reader-and-temporal-20261201-r3');m=json.loads((O/'figures/manifest.json').read_bytes());files={};rows=[]
for prefix in['continuous-rotation4','reset-rotation4']:
 for response in['TP','FP']:
  r=next(r for r in m['figures']if r['id'].startswith(prefix+'-')and r['response']==response);selected=[r['positive_full_view']['files'][0]]
  if response=='TP':selected.append(r['files'][0])
  for item in selected:
   p=O/'figures'/item['name'];raw=p.read_bytes();assert len(raw)==item['bytes']and hashlib.sha256(raw).hexdigest()==item['sha256'];files[item['name']]=dict(size=len(raw),sha256=item['sha256'],base64=base64.b64encode(raw).decode())
  rows.append({k:r[k]for k in['id','trial_id','sample_id','response','soma_count','relative_stimulus_times','relative_spike_times']})
 for_lt=json.loads((O/('LT-'+prefix+'.json')).read_bytes());row=next(r for r in for_lt['trials']if r['sample_id']=='phasea-row-0');view=next(v for v in row['views']if v['view']=='overview');name=next(n for n in view['files']if n.endswith('.png'));p=O/('LT-'+prefix)/row['folder']/name;raw=p.read_bytes();files[prefix+'-target-LT.png']=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
print(json.dumps(dict(files=files,rows=rows,cache_record=json.loads((O/'terminal.json').read_bytes())['cache'])))
'''
r=remote('Win8-88-selected-qa-image-readback-20261201','8',s,'C:/Python313/python.exe',timeout=60);D=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-01-classic-rs-88-selected-qa-a1');assert not D.exists();D.mkdir();records=[]
for name,value in r['files'].items():
 raw=base64.b64decode(value['base64'],validate=True);assert len(raw)==value['size'] and hashlib.sha256(raw).hexdigest()==value['sha256'];p=D/name;p.write_bytes(raw);records.append(dict(path=str(p),size=len(raw),sha256=value['sha256']))
(D/'selection.json').write_text(json.dumps(dict(files=records,rows=r['rows'],source_cache=r['cache_record'],manual_QA_complete=False),indent=2)+'\n','utf8');print(json.dumps(dict(directory=str(D),files=records,rows=r['rows']),indent=2))
