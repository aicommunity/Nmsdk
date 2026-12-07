import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,csv
from pathlib import Path
W=Path('/home/user/TimeLearnerCadenceOutputs/M40-legacy-growth-routing-corrected-acceptance-20261204-r1/regression/native/legacy-growth-routing');r={}
for mode in ['Ns','Rs']:
 last=0.;prev=0.;onsets=[];count=0
 with(W/mode/'trace.csv').open()as f:
  for x in csv.DictReader(f):
   t=float(x['model_time']);v=float(x['source_output'])
   if v>0.and prev<=0.:onsets.append(t)
   last=t;prev=v;count+=1
 r[mode]=dict(last=last,samples=count,onsets=onsets,later=[t for t in onsets if t>8.704],result=json.loads((W/mode/'result.json').read_bytes()))
print(json.dumps(r))
'''
r=remote('corrected-routing-postmove-stimulus-gap-20261204','17',s,timeout=45);(T/'tl-corrected-routing-postmove-stimulus-gap-20261204.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
