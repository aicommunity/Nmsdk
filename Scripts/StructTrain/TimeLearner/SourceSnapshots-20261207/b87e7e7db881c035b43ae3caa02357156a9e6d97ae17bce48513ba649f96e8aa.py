from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('4','/home/user/Nmsdk-experiments','ClassicRs-short-matched-reset-pairs-independent-reader4-20261130'),('4','/home/user/Nmsdk-experiments','ClassicRs-short-matched-reset-pairs-Soma-LT-report4-20261130'),('11','/home/user/timelearner-refactor','rs-candidate-short-continuous-target-first-elder11-20261130')]
s=r'''from pathlib import Path
import json,datetime,subprocess
p=PAYLOAD;B=Path(p['base']);O=B/'readbacks'/p['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for n in ['terminal.json','failure.json']:
 f=O/n
 if f.is_file():out[n]=json.loads(f.read_bytes())
out['systemd']=subprocess.check_output(['systemctl','--user','show','timelearner-'+p['job']+'.service','-p','LoadState','-p','ActiveState','-p','MainPID','-p','MemoryCurrent','-p','Result'],text=True);print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:
 fs={pool.submit(remote,j+'-latest-state',ip,s.replace('PAYLOAD',repr(dict(base=b,job=j)))):j for ip,b,j in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:5500])
  except Exception as e:print(fs[f],repr(e))
