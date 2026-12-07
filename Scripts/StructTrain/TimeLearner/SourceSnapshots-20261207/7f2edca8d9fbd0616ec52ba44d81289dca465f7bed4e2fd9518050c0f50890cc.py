from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
tasks=[('11','/home/user/timelearner-refactor','Elder-final-direct-PostTune-GUI16-retirement-20261205-r1'),('4','/home/user/Nmsdk-experiments','Worker4-migration467-production-cli-20261205-r1'),('12','/home/user/Nmsdk-experiments','Jump12-final-ClassicNs-Fast3-DATA4-audit-and-native-import-20261205-r2')]
def get(ip,base,job):
 s='''from pathlib import Path
import json,subprocess
B=Path(BASE);J=JOB;O=B/'readbacks'/J;q=json.loads((B/'requests'/J/'request.json').read_bytes())
r={'unit':subprocess.check_output(['systemctl','--user','show',q['unit']+'.service','-p','MainPID','-p','ActiveState','-p','SubState','-p','InvocationID'],text=True),'files':[p.name for p in O.iterdir()]}
for n in ('failure.json','terminal.json','prepared.json','tests.json','source-restoration.json','limits.json'):
 if (O/n).is_file():r[n]=json.loads((O/n).read_bytes())
if (O/'failure.json').is_file():r['tail']=(O/'worker.log').read_text()[-2500:]
print(json.dumps(r))
'''.replace('BASE',repr(base)).replace('JOB',repr(job))
 return remote('three-final-jobs-'+ip+'-20261205',ip,s,timeout=55)
out={}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 fs={pool.submit(get,*row):row[0] for row in tasks}
 for f,ip in fs.items():
  try:out[ip]=f.result()
  except Exception as e:out[ip]={'error':repr(e)}
(T/'tl-three-final-jobs-20261205.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
for ip,v in out.items():print(ip,json.dumps({k:x for k,x in v.items() if k not in ('files','tail','source-restoration.json')},ensure_ascii=False)[:3800])
