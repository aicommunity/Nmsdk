from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');jobs={}
for j in ['branch-rs-balanced-long16-parallel7-jump12-20261201','Jump12-BranchRs-balanced-short16-Data2-full-primary-20261201','Jump12-observer-functional-baseline16-20261202','Jump12-observer-sdk-pair-20261202']:
 O=B/'readbacks'/j;C=B/'requests'/j;files={}
 for p in [C/'startup-or-operation-failure.json',O/'failure.json',O/'terminal.json',O/'waiting.json',O/'progress.json',O/'reservation.json']:
  if p.is_file():
   v=json.loads(p.read_bytes());files[p.name]={k:x for k,x in v.items()if k not in['cases','results','trials','traceback','resources','owner']}
   if'traceback'in v:files[p.name]['traceback_tail']=v['traceback'][-1800:]
 state=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','InvocationID','-p','ActiveState','-p','MemoryMax','-p','CPUQuotaPerSecUSec'],text=True).splitlines());kernel=None
 if state['MainPID']!='0':
  p=Path('/proc',state['MainPID']);kernel={l.split(':',1)[0]:l.split(':',1)[1].strip()for l in(p/'status').read_text().splitlines()if l.split(':',1)[0]in ['Name','State','VmRSS','VmHWM']}if p.exists()else None
 jobs[j]=dict(state=state,kernel=kernel,files=files)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),jobs=jobs,new_Native_calls=0)))
'''
v=remote('observer-work-and-science-current-20261202','12',s,timeout=60)
(T/'tl-observer-work-and-science-current-20261202.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(v,ensure_ascii=False))
