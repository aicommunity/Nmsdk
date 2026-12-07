from pathlib import Path
import sys,os,json,base64,hashlib,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s1=r'''from pathlib import Path
import json,base64,hashlib
root=Path('/home/user/TimeLearnerCadenceOutputs/m40-core12-classic-rs-gen-gallery-20261203-r2');p=root/'lt_potential/manifest.json';b=p.read_bytes();m=json.loads(b);r=next(r for r in m['figures']if r['id']=='classic-rs-gen-frozen-test-0');assert r['export_bbox']=='tight';f=next(f for f in r['positive_full_view']['files']if f['name'].endswith('.png'));p=root/'lt_potential'/f['name'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==f['sha256'];print(json.dumps({'record':r,'manifest':{'path':str(root/'lt_potential/manifest.json'),'size':len(b),'sha256':hashlib.sha256(b).hexdigest()},'base64':base64.b64encode(raw).decode()}))
'''
s2=r'''from pathlib import Path
import json,hashlib
D=Path('D:/Projects/TimeLearnerWorker/jobs/win8-fast3-retained2-recognition-20261203/Classic-Rs-2000Hz-confirmation');p=D/'native/trial-0.json';raw=p.read_bytes();o=json.loads(raw);terminal=json.loads((D/'terminal.json').read_bytes());last=o['stimulus_onset']+o['relative_stimulus_times'][-1];print(json.dumps({'record':{'path':str(p),'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},'complete':o['complete'],'censored':o['censored'],'valid':o['valid'],'stimulus_onset':o['stimulus_onset'],'relative_stimulus_times':o['relative_stimulus_times'],'spike_times':o['spike_times'],'target_spike_from_last_input_ms':[(t-last)*1000 for t in o['spike_times']],'threshold':terminal['effective_threshold'],'model_revision':terminal['model_revision'],'counts':terminal['counts'],'scope':'one completed confirmation target observation; not full independent reader or separate Test acceptance'}))
'''
def call(ip,s,py):return ip,remote('core12-layout-and-Fast3-'+ip+'-20261203',ip,s,py=py,timeout=50)
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for ip,r in ex.map(lambda x:call(*x),[('17',s1,'python3'),('8',s2,'C:/Python313/python.exe -X utf8')]):
  if ip=='17':
   raw=base64.b64decode(r.pop('base64'),validate=True);D=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-03-core12-gen4-selected-qa-r2');D.mkdir(exist_ok=False);p=D/'Classic-Rs-Gen-lt-target-positive-full.png';p.write_bytes(raw);r['local_path']=str(p);r['visually_reviewed']=False;(D/'source.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps({'layout_candidate':str(p),'export_bbox':r['record']['export_bbox']}))
  else:(T/'tl-Fast3-Classic2k-confirmation-target-timing-20261203.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(r))
