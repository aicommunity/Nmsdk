from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import subprocess,json
B=Path(BASE);j=JOB;O=B/'readbacks'/j;v={}
for n in ['terminal.json','failure.json','tests.json']:
 p=O/n
 if p.is_file():v[n]=json.loads(p.read_bytes())
print(json.dumps(dict(job=j,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True),files=v,journal=subprocess.check_output(['journalctl','--user','-u','timelearner-'+j+'.service','--no-pager','-n','3'],text=True))))
'''
tasks=[('12','/home/user/Nmsdk-experiments','Jump12-portable-cadence-actor-91d2b4f25720-20261201'),('17','/media/user/Data/TimeLearnerRefactor','M40-portable-cadence-actor-91d2b4f25720-20261201')]
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for v in pool.map(lambda x:remote(x[2]+'-poll',x[0],s.replace('BASE',repr(x[1])).replace('JOB',repr(x[2]))),tasks):print(json.dumps(v))
