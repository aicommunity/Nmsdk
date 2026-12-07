from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,hashlib
B=Path('/home/user/Nmsdk-experiments/readbacks');selections=[];pending=[]
specs=[
 ('Worker4-ClassicRs-SegEI-independent24-gallery48-20261203-r2','classic-rs-gen-segment-ei-test','lt_potential','TP',True),
 ('Worker4-ClassicRs-SegEI-independent24-gallery48-20261203-r2','classic-rs-gen-segment-ei-test','soma','TP',False),
 ('Worker4-ClassicRs-SegEI-independent24-gallery48-20261203-r2','classic-rs-gen-segment-ei-test','lt_potential','FP',False),
 ('Worker4-ClassicRs-SegEI-independent24-gallery48-20261203-r2','classic-rs-gen-segment-ei-test','lt_potential','TN',False),
 ('Worker4-ClassicNs-Both-independent16-gallery32-20261203-r1','classic-ns-gen-both-frozen-test','lt_potential','FN',False),
 ('Worker4-ClassicNs-Both-independent16-gallery32-20261203-r1','classic-ns-gen-both-frozen-test','soma','FN',False),
 ('Worker4-inhibition-PreinhNs-SegEIRs-independent32-gallery64-20261203-r1','branch-ns-preinh2-5-both-test','lt_potential','FN',False),
 ('Worker4-inhibition-PreinhNs-SegEIRs-independent32-gallery64-20261203-r1','branch-rs-gen-segment-ei-test','lt_potential','FN',False),
 ('Worker4-BranchRs-Preinh-correct-labels32-20261203-r1','branch-rs-preinh2-5-both-test','lt_potential','FN',False),
]
for job,case,channel,response,detail in specs:
 O=B/job
 if not(O/'terminal.json').is_file():pending.append(job);continue
 term=json.loads((O/'terminal.json').read_bytes());assert term['execution']=='completed'and term['validity']in('valid','valid_corrected_labels');cache=Path(term['cache'])
 m=json.loads((O/'report'/channel/'manifest.json').read_bytes());rows=[r for r in m['figures']if r['case_id']==case and r['response']==response];assert rows,(job,case,channel,response)
 row=rows[0];views={'positive_full_view':row.get('positive_full_view')}
 if detail:views.update({k:v for k,v in row.items()if'detail'in k})
 selected=[]
 for kind,value in views.items():
  if isinstance(value,dict):
   for f in value.get('files',[]):
    if f.get('name','').endswith('.png'):
     p=cache/channel/f['name'];raw=p.read_bytes();assert len(raw)==f['bytes']and hashlib.sha256(raw).hexdigest()==f['sha256'];selected.append(dict(view=kind,path=str(p),size=f['bytes'],sha256=f['sha256']))
 assert selected
 selections.append(dict(job=job,case=case,channel=channel,response=response,relative_stimulus_times=row['relative_stimulus_times'],relative_spike_times=row['relative_spike_times'],selected=selected))
print(json.dumps(dict(selections=selections,pending=pending)))
'''
r=remote('finite-new-figures-QA-selection','4',s)
(T/'tl-finite-new-figures-QA-selection-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8')
print(json.dumps(r))
