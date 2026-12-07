import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,sys,subprocess
from pathlib import Path
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/matched-physical-485c2ee51047-20261204'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
train='Jump12-matched-ClassicRs-legacy-native-Train-20261204-r4';ev='Jump12-matched-ClassicRs-legacy-frozen8-20261204-r1';tq=json.loads((B/'requests'/train/'request.json').read_bytes());eq=json.loads((B/'requests'/ev/'request.json').read_bytes());tr=json.loads(Path(tq['runtime_manifest']['path']).read_bytes());er=json.loads(Path(eq['runtime_manifest']['path']).read_bytes())
roots={'evaluation-output':eq['primary_output'],'evaluation-metadata':str(B/'readbacks'/ev),'training-output':tq['primary_output'],'training-metadata':str(B/'readbacks'/train),'training-runtime':str(Path(tr['executable']['path']).parent),'evaluation-runtime':str(Path(er['executable']['path']).parent),'training-build-metadata':str(Path(tq['runtime_manifest']['path']).parent),'evaluation-build-metadata':str(Path(eq['runtime_manifest']['path']).parent)}
jobs=[Path(tq['runtime_manifest']['path']).parent.name,Path(eq['runtime_manifest']['path']).parent.name,train,ev]
groups=[str(Path(tq['primary_output'])/role/'process/contained')for role in ['ClassicRsLegacy','ClassicRsNative']]+[str(Path(eq['primary_output'])/phase/'process/contained')for phase in ['baseline','confirmation','Test']]
pools={}
for p in B.glob('*data2*.sqlite3'):
 try:
  x=Reservations.open_existing(p).inspect();pools[p.name]={k:v for k,v in x.items()if k!='leases'};pools[p.name]['held']=[dict(job_id=y['job_id'],demands=y.get('demands'))for y in x['leases']if y['state']=='held']
 except Exception as e:pools[p.name]=dict(error=repr(e))
print(json.dumps(dict(roots=roots,source_jobs=list(dict.fromkeys(jobs)),contained_groups=groups,data_pools=pools,terminal=json.loads((B/'readbacks'/ev/'terminal.json').read_bytes()))))
'''
r=remote('ClassicRs-original-primary-preparation-20261204','12',s,timeout=45);(T/'tl-ClassicRs-original-primary-preparation-20261204.json').write_text(json.dumps(r,indent=2),'utf8')
print(json.dumps({k:v for k,v in r.items()if k!='terminal'}))
