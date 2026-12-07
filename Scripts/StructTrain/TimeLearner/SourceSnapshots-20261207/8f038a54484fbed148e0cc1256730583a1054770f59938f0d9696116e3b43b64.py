from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,subprocess
p=PAYLOAD;u='timelearner-'+p['job']+'.service';v=subprocess.check_output(['systemctl','--user','show',u,'-p','MainPID','-p','InvocationID'],text=True);fields=dict(x.split('=',1)for x in v.splitlines());pid=int(fields['MainPID']);r=dict(unit=fields)
if pid:
 P=Path('/proc')/str(pid);r['stat']=(P/'stat').read_text().rsplit(')',1)[1].split()[:22];r['wchan']=(P/'wchan').read_text();r['open_files']={x.name:str(x.readlink())for x in(P/'fd').iterdir()if x.exists()};r['status']=[x for x in(P/'status').read_text().splitlines()if x.startswith(('State:','VmRSS:','VmSize:'))]
print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Rs-fourth-reset-preparation-progress-'+ip,ip,s.replace('PAYLOAD',repr(dict(job=j)))):ip for ip,j in [('12','rs-fourth-reset-candidate12-20261130'),('17','rs-fourth-reset-baseline17-20261130')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:1700])
  except BaseException as ex:print(fs[f],str(ex))
