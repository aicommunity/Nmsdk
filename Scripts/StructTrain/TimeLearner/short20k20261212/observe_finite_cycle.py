import sys,subprocess,json,time
from pathlib import Path
sys.dont_write_bytecode=True
code='''import json,subprocess
from pathlib import Path
B=Path(BASE);out=[]
for j in JOBS:
 p=B/'readbacks'/j;r=subprocess.run(['systemctl','--user','show','dendr-timelearner2-'+j+'.service','-p','MainPID','-p','ActiveState','-p','MemoryCurrent'],capture_output=True,text=True,check=True);v=dict(job=j,handle=dict(l.split('=',1) for l in r.stdout.splitlines() if '=' in l))
 for name in ('progress.json','failure.json','result.json','terminal.json'):
  if (p/name).exists():
   path=p/name;assert path.stat().st_size<2*1024**2;value=json.loads(path.read_bytes());v[name]=value if name in ('progress.json','failure.json') else {k:value[k] for k in ('execution','validity','replica_verified','training_outcome','total_physical_windows','final_status','Cal_passed') if k in value}
 v['closed_reference_cases']=[dict(id=f.parent.name,**{k:x for k,x in json.loads(f.read_bytes()).items() if k in ('reference_complete','physical_windows','validity','reason')}) for f in p.glob('cases/*/result.json')];out.append(v)
print(json.dumps(out))
'''
groups=[('17','/media/user/Data/Nmsdk-DendrTimeLearner-2-Work',[f'short20k-reference-screen-b{b}-20261212-a4' for b in (1,2)]+['short20k-search-queue-20261212-a2','short20k-evaluation-queue-20261212-a2']+[f'short20k-search-{m}-{v}-20261212-a1' for m in ('classic','branch') for v in ('f','f1','f5')]+[f'short20k-cal-{m}-{v}-20261212-a1' for m in ('classic','branch') for v in ('f','f1','f5')]),('11','/home/user/dendr-timelearner2',['short20k-all-reference-analysis-20261212-a1','short20k-historical-source-publication-20261212-a1','short20k-search-archive-bridge-20261212-a3','short20k-evaluation-archive-bridge-20261212-a3'])]
allrows=[]
for ip,base,jobs in groups:
 actual=code.replace('BASE',repr(base)).replace('JOBS',repr(jobs));r=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','-J','user@10.245.1.12','user@10.245.1.'+ip,'python3 -B -'],input=actual,capture_output=True,text=True,timeout=60,creationflags=0x08000000);assert r.returncode==0,r.stderr;allrows.extend(json.loads(r.stdout))
p=Path(__file__).parent/('finite-observation-'+str(int(time.time()))+'.json');p.write_bytes((json.dumps(allrows,indent=2)+'\n').encode());print(p)
for r in allrows:
 if r['handle']['MainPID']!='0' or any(k in r for k in ('failure.json','terminal.json')):print(json.dumps(r))
