from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s4=r'''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/classic-ns-tau-cquarter-cadence32-worker4-20261201');t=json.loads((O/'terminal.json').read_bytes());r=t['rows'][0]
print(json.dumps(dict(row_keys=list(r),timing_keys=list(r.get('timing',{})),row_small={k:v for k,v in r.items()if k in ['phase','execution','validity','model_revision','threshold','source_training_outcome','native_manifest']},trial_count=len(r.get('timing',{}).get('trials',[])))))
'''
se=r'''from pathlib import Path
import json
O=Path('/home/user/timelearner-refactor/readbacks/Elder-ClassicNs-quarter-geometry8-only-20261202');p=next(O.glob('*-result.json'));r=json.loads(p.read_bytes())
out=dict(result_path=str(p),result_keys=list(r),small={k:v for k,v in r.items()if k not in ['cases','trials','configuration','source_inventory','inventory','source_before','source_after','source']})
print(json.dumps(out))
'''
s12=r'''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-builds/Jump12-C0-terminal-fixture120-sdk-20261202/fixture');cache=(B/'build/CMakeCache.txt').read_text();out=dict(flags=[l for l in cache.splitlines()if l.startswith('NMSDK_BUILD_RECORDED_MODEL_INPUT_TESTS:')])
A=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
for name in ['Elder-Classic-Rs-cold-Train-full-primary-fr1756.json','Elder-Classic-Rs-full299-audit-actual-DATA-fr1768.json']:
 p=A/'experiments/2026-11-29'/name
 if p.is_file():
  q=json.loads(p.read_bytes());out[name]=q
print(json.dumps(out))
'''
def one(t):
 name,ip,s=t
 try:return dict(name=name,access='ok',observation=remote('primary-shapes-'+name+'-20261202',ip,s,timeout=45))
 except Exception as e:return dict(name=name,access='failed',reason=repr(e))
with ThreadPoolExecutor(max_workers=3)as pool:rows=list(pool.map(one,[('Worker4','4',s4),('Elder','11',se),('Jump12','12',s12)]))
(T/'tl-current-primary-shapes-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:print(json.dumps(r,ensure_ascii=False))
