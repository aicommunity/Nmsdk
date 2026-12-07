from tl_remote_api_20261130 import *
import concurrent.futures
s4=r'''from pathlib import Path
import json,sys,hashlib
B=Path('/home/user/Nmsdk-experiments');q=json.loads((B/'requests/Win14-NsGen-cap32-33conditions-independent-reader4-20261130-r2/request.json').read_bytes());arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.external_archive import resolve
cats={}
for n in ['Elder-ClassicRs-pair-actual-Test-primary-20261130','Elder-ClassicRs-pair-Soma-LT-report-20261130']:
 p=arc/'experiments/2026-11-30'/(n+'.json');cat=json.loads(p.read_bytes());meta=json.loads(resolve(cat['bundle'],arc).read_bytes());names=list(meta['members']);cats[n]=dict(catalogue=cat,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),members=len(names),selected=[x for x in names if x.endswith('run-manifest.json')or x.startswith('control-Git')or x.endswith('control-Git-bindings.json')])
print(json.dumps(dict(actor=q['actor'],actor_commit=q['actor_commit'],catalogues=cats)))
'''
s11=r'''from pathlib import Path
import json
B=Path('/home/user/timelearner-refactor');q=json.loads((B/'requests/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4/request.json').read_bytes());p=Path(q['conversion_result']);v=json.loads(p.read_bytes());print(json.dumps(dict(request=q,conversion_result=v)))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 fs={pool.submit(remote,'Rs-primary-reader-scope4','4',s4):'4',pool.submit(remote,'Rs-Train-provenance-scope11','11',s11):'11'}
 for f in concurrent.futures.as_completed(fs):
  try:
   v=f.result();print(fs[f],json.dumps(v)[:13500])
  except Exception as e:print(fs[f],repr(e))
