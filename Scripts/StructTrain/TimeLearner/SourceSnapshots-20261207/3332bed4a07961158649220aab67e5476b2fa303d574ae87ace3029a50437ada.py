from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
A=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203');sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
S=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203/M40-inhibition-Classic-Rs-Gen-both-20261203-r1');P=S/'train/process'
print(json.dumps(dict(process_files=[str(x.relative_to(P))for x in P.rglob('request.json')],top=[x.name for x in P.iterdir()],source=str(S),process=file_record(P/'result.json'),execution=file_record(S/'train/native/execution.json'),job=file_record(S/'train-job.json'),snapshot_records=[file_record(x)for x in (S/'train/native').glob('train_physical_model_data*.json')],summary=json.loads((S/'terminal.json').read_bytes())if(S/'terminal.json').exists()else None)))
'''
s4='''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Worker4-BranchNs-Cpair-independent48-gallery96-20261203-r1');r={}
for n in ('independent-reader.json','terminal.json','cache-readback.json','gallery-plan.json'):
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
r['report_top']=[str(p.relative_to(O/'report'))for p in (O/'report').glob('*/*')][:15]
print(json.dumps(r))
'''
def f(ip,s):
 r=remote('accepted-data-read-'+ip,ip,s);(T/('tl-accepted-data-read-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8');return ip,r
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for ff in concurrent.futures.as_completed([ex.submit(f,ip,s)for ip,s in [('17',s),('4',s4)]]):
  ip,r=ff.result();print(ip,json.dumps(r)[:4200])
