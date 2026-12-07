from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
old=r'''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments')
old=json.loads((B/'requests/Jump12-algorithm-requirements836-parallel4-20261202/request.json').read_bytes())
new=json.loads((B/'requests/Jump12-native-compatibility-clock16-20261202/request.json').read_bytes())
def ids(node):
 out=[]
 if isinstance(node,dict):
  for k,v in node.items():
   if k=='expected_test_ids':out+=v
   else:out+=ids(v)
 elif isinstance(node,list):
  for v in node:out+=ids(v)
 return out
a=ids(old);b=ids(new)
assert len(a)==836 and len(b)==16
print(json.dumps(dict(old_ids=len(a),new_ids=len(b),intersection=sorted(set(a)&set(b)),new_Native_calls=0)))
'''
tasks=[('overlap','12',old)]
for name,ip,base,job in [('long16','17','/media/user/Data/TimeLearnerRefactor','classic-rs-balanced-long16-parallel4-refresh-m40-20261202'),('worker4','4','/home/user/Nmsdk-experiments','classic-ns-tau-cquarter-cadence32-worker4-20261201')]:
 script='p='+repr(dict(base=base,job=job))+'\n'+r'''from pathlib import Path
import json,datetime
O=Path(p['base'])/'readbacks'/p['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for name in ['progress.json','failure.json','terminal.json']:
 f=O/name
 if f.is_file():
  q=json.loads(f.read_bytes());out[name]={k:v for k,v in q.items()if k not in ['cases','results','trials','traceback','counts_by_phase']}
out['result_files']=len(list(O.glob('*-result.json')))
print(json.dumps(out))
'''
 tasks.append((name,ip,script))
def one(t):
 name,ip,script=t
 try:return dict(name=name,access='ok',observation=remote('parallel-finish-'+name+'-20261202',ip,script,timeout=40))
 except Exception as e:return dict(name=name,access='failed',reason=repr(e))
with ThreadPoolExecutor(max_workers=3)as pool:rows=list(pool.map(one,tasks))
(T/'tl-parallel-finish-readback-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:print(json.dumps(r,ensure_ascii=False))
