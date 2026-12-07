from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');J='M40-ClassicRs-quarter-effective-domain-read-20261201';O=B/'readbacks'/J;sys.path.insert(0,str(B/'operators/report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
files={}
for name in ['failure.json','terminal.json','domain-diagnostic.json']:
 p=O/name
 if p.is_file():files[name]=dict(record=file_record(p),value=json.loads(p.read_bytes()))
state=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show','timelearner-'+J+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True).splitlines());kernel=None
if state['MainPID']!='0':
 P=Path('/proc',state['MainPID']);kernel={l.split(':',1)[0]:l.split(':',1)[1].strip()for l in(P/'status').read_text().splitlines()if l.split(':',1)[0]in ['Name','State','VmRSS','VmHWM']}
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),state=state,kernel=kernel,files=files)))
'''
v=remote('M40-effective-domain-read-current-20261201','17',s,timeout=60)
out=dict(UTC=v['UTC'],state=v['state'],kernel=v['kernel'])
if 'failure.json'in v['files']:out['failure']=v['files']['failure.json']
if 'terminal.json'in v['files']:out['terminal']=v['files']['terminal.json']
if 'domain-diagnostic.json'in v['files']:
 d=v['files']['domain-diagnostic.json']['value'];out.update(selected=d['selected_local_restores'],effective_floors=sorted({r['effective_minimum_resistance']for r in d['domains']if r['audit']['physics_verified']}),channel_examples=d['domains'][0].get('channels'))
print(json.dumps(out,ensure_ascii=False))
