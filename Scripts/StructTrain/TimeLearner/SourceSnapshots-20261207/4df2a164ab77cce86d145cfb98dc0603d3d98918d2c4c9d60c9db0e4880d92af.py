from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,hashlib
P=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/Worker4-nine-Linux-recognition-independent192-gallery384-20261203-r1');selections=[]
choices=[('lt_potential','classic-ns-gen-next-segment-frozen-test','TP','positive_full_view'),('lt_potential','classic-rs-gen-next-segment-frozen-test','TP','positive_full_view'),('lt_potential','classic-rs-gen-next-segment-frozen-test','TP','native_event_detail'),('lt_potential','classic-rs-gen-off-frozen-test','FP','positive_full_view'),('lt_potential','classic-rs-gen-off-frozen-test','TN','positive_full_view'),('lt_potential','classic-rs-preinh2-5-both-frozen-test','FN','positive_full_view'),('soma','classic-ns-gen-segment-ei-frozen-test','TP','positive_full_view'),('lt_potential','branch-rs-gen-off-frozen-test','TP','positive_full_view'),('lt_potential','branch-rs-gen-off-frozen-test','TN','positive_full_view'),('soma','classic-ns-preinh2-5-both-frozen-test','FN','positive_full_view')]
for channel,case,response,view in choices:
 rows=json.loads((P/channel/'manifest.json').read_bytes())['figures'];row=next(r for r in rows if r['case_id']==case and r['response']==response);f=next(x for x in row[view]['files']if x['name'].endswith('.png'));path=P/channel/f['name'];raw=path.read_bytes();assert len(raw)==f['bytes']and hashlib.sha256(raw).hexdigest()==f['sha256'];selections.append(dict(case=case,channel=channel,response=response,view=view,title=row['title'],relative_stimulus_times=row['relative_stimulus_times'],relative_spike_times=row['relative_spike_times'],path=str(path),size=f['bytes'],sha256=f['sha256']))
print(json.dumps(dict(selections=selections)))
'''
r=remote('nine-figures-QA-selection','4',s);(T/'tl-nine-figures-QA-selection-20261204.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(dict(images=len(r['selections']),selected_cases=[s['case']for s in r['selections']]),ensure_ascii=False))
