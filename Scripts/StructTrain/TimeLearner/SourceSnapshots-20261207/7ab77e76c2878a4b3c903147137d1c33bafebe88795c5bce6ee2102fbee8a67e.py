from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import csv,json
O=Path('/home/user/Nmsdk-experiments/readbacks/Gen-Ns-one-to32-independent-analysis4-20261130');r={}
def diff(a,b,path=''):
 if type(a)!=type(b):return[(path,a,b)]
 if isinstance(a,dict):
  if set(a)!=set(b):return[(path+'/keys',sorted(a),sorted(b))]
  return sum((diff(a[k],b[k],path+'/'+k)for k in a),[])
 if isinstance(a,list):
  if len(a)!=len(b):return[(path+'/length',len(a),len(b))]
  return sum((diff(x,y,path+'/'+str(i))for i,(x,y)in enumerate(zip(a,b))),[])
 return[]if a==b else[(path,a,b)]
for top,prefix in [('classic','source-0'),('branch','source-2')]:
 first=O/'lower'/top/(top+'-Ns1')/'native';source=json.loads((first/'job.json').read_bytes());rows=[]
 with(first/'probe_trial_1.csv').open()as f:control=[(row['time'],row['stimulus'])for row in csv.DictReader(f)]
 for ns in [2,4,8,16,32]:
  N=O/'lower'/top/(top+'-Ns'+str(ns))/'native'if ns<=8 else O/'upper'/prefix/(top+'-Ns'+str(ns))/'native';job=json.loads((N/'job.json').read_bytes())
  with(N/'probe_trial_1.csv').open()as f:current=[(row['time'],row['stimulus'])for row in csv.DictReader(f)]
  assert current==control;rows.append(dict(Ns=ns,job_differences=diff(source,job),time_and_actual_stimulus_exactly_equal=True))
 r[top]=rows
p=O/'cross-count-job-and-input-readback.json';p.write_text(json.dumps(r,indent=2));print(json.dumps(r))
'''
print(json.dumps(remote('Ns-one-to32-actual-factor-and-input-check','4',s))[:6500])
