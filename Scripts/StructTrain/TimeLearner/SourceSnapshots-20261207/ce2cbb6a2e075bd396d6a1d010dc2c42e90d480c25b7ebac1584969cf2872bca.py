from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,hashlib
O=Path('/home/user/Nmsdk-experiments/readbacks/Worker4-inhibition-NextRs-SegEINs-independent40-gallery80-20261203-r3');term=json.loads((O/'terminal.json').read_bytes());cache=Path(term['cache']);out=[]
for channel,case,response in [('lt_potential','branch-ns-gen-segment-ei-test','TP'),('soma','branch-ns-gen-segment-ei-test','TP'),('lt_potential','branch-ns-gen-segment-ei-test','FP'),('lt_potential','branch-ns-gen-segment-ei-test','TN'),('lt_potential','branch-rs-gen-next-segment-frozen-test','FN'),('lt_potential','branch-rs-gen-next-segment-test','FN')]:
 m=json.loads((O/'report'/channel/'manifest.json').read_bytes());rows=[r for r in m['figures']if r['case_id']==case and r['response']==response]
 if not rows:continue
 row=rows[0];views={'positive_full_view':row.get('positive_full_view'),**{k:v for k,v in row.items()if'detail'in k}}
 selected=[]
 for kind,value in views.items():
  if isinstance(value,dict):
   for f in value.get('files',[]):
    if f.get('name','').endswith('.png'):
     p=cache/channel/f['name'];raw=p.read_bytes();assert len(raw)==f['bytes']and hashlib.sha256(raw).hexdigest()==f['sha256'];selected.append(dict(view=kind,path=str(p),size=f['bytes'],sha256=f['sha256']))
 out.append(dict(id=row['id'],channel=channel,response=response,relative_stimulus_times=row['relative_stimulus_times'],relative_spike_times=row['relative_spike_times'],keys=list(row),selected=selected))
print(json.dumps(dict(terminal=term,selections=out)))
'''
r=remote('accepted-order-gallery40-QA-selected','4',s);(T/'tl-gallery40-QA-selection-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8')
print(json.dumps(dict(selections=[{k:v for k,v in x.items()if k!='keys'}for x in r['selections']])))
