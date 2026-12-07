from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s12='''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-L8-primary-controls-and-catalogue-recovery-20261203-r1');r={}
for n in ('failure.json','terminal.json'):
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
print(json.dumps(r))
'''
s14='''from pathlib import Path
import json
B=Path('C:/Projects/TimeLearnerWorker');j='win14-inhibition-branchns-nextseg-recognition-20261203-r2';O=B/'jobs'/j;t=json.loads((O/'terminal.json').read_bytes());r={'confirmation':{k:v for k,v in t['confirmations']['Branch-Ns-Gen-next_segment'].items()},'Test':t['tests']['Branch-Ns-Gen-next_segment'],'proposal_threshold':t['proposals']['Branch-Ns-Gen-next_segment']['threshold']};p=O/'Branch-Ns-Gen-next_segment-Test/native/trial-0.json';raw=json.loads(p.read_bytes());r['target_trial_fields']=list(raw)
for k,v in raw.items():
 if any(s in k.lower()for s in ('spike','stimulus','onset')):r[k]=v
print(json.dumps(r))
'''
def one(ip,s,py):
 r=remote('accepted-final-result-'+ip,ip,s,py=py);(T/('tl-accepted-final-result-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8');return ip,r
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,'12',s12,'python3'),ex.submit(one,'14',s14,'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8')]):
  try:print(json.dumps(f.result())[:7300])
  except Exception as e:print(repr(e))
