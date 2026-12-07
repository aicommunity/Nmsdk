from pathlib import Path
import os, sys, json, concurrent.futures
T = Path(os.environ['TEMP'])
sys.path.insert(0, str(T))
from tl_remote_api_20261130 import remote

def probe(ip, base, jobs):
    script = '''from pathlib import Path
import json,subprocess,sys
B=Path(BASE)
sys.path.insert(0,'/home/user/Nmsdk-operators/matched-physical-485c2ee51047-20261204')
if not (Path(sys.path[0])/'Scripts').is_dir():
 sys.path[0]='/media/user/Data/TimeLearnerRefactor/operators/matched-physical-485c2ee51047-20261204'
result={}
for job in JOBS:
 C=B/'requests'/job; O=B/'readbacks'/job
 q=json.loads((C/'request.json').read_bytes())
 r={'unit':subprocess.check_output(['systemctl','--user','show',q['unit']+'.service','-p','MainPID','-p','ActiveState','-p','SubState','-p','InvocationID'],text=True)}
 r['files']=[p.name for p in O.iterdir() if p.is_file()]
 for name in ('terminal.json','failure.json','progress.json','receipt.json','independent-receipt.json','gallery-manifest.json'):
  if (O/name).is_file():r[name]=json.loads((O/name).read_bytes())
 if job.startswith('M40-final-Classic-Ns-Fast3-cold'):
  from Scripts.StructTrain.TimeLearner.contained_process import inspect
  for p in O.rglob('*binding*.json'):
   try:
    v=json.loads(p.read_bytes())
    if v.get('kind')=='timelearner_contained_binding':r['binding_inspection']=inspect(v);break
   except (ValueError,TypeError):pass
 result[job]=r
print(json.dumps(result))
'''.replace('BASE', repr(base)).replace('JOBS', repr(jobs))
    return remote('continue-goal-live-'+ip+'-20261205',ip,script,timeout=55)

tasks = [('17','/media/user/Data/TimeLearnerRefactor',['M40-final-Classic-Ns-Fast3-cold-20261204-r1']),
         ('4','/home/user/Nmsdk-experiments',['Worker4-final-BranchNs-Fast3-DATA4-independent24-gallery48-20261205-r1'])]
output={}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    fs={pool.submit(probe,*row):row[0] for row in tasks}
    for f,ip in fs.items():
        try: output[ip]=f.result()
        except Exception as e: output[ip]={'error':repr(e)}
(T/'tl-continue-goal-live-20261205.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),'utf8')
for ip, rows in output.items():
    if 'error' in rows: print(ip,rows);continue
    for job,r in rows.items():
        print(ip,job,r['unit'].strip(),r['files'])
        for n in ('failure.json','progress.json'):
            if n in r: print(n,json.dumps(r[n],ensure_ascii=False)[:2000])
        if 'terminal.json' in r: print('terminal',json.dumps(r['terminal.json'],ensure_ascii=False)[:2500])
        if 'binding_inspection' in r: print('binding',r['binding_inspection'].get('execution'),r['binding_inspection'].get('all_processes_closed'))
