from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
rows=json.loads((T/'tl-matched-core-twelve-bound-phase-records-20261203.json').read_bytes())
s=r'''
from pathlib import Path
import json,sys,datetime,os
B=Path('D:/Projects/TimeLearnerWorker');A=B/'source-report-cache-timing-4188fa7749db-20261201';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,k=_kernel();rows=ROWS
roots={};bindings=[];known=set()
for row in rows:
 controller=Path(row['controller']['path']);assert file_record(controller)==row['controller'];bindings.append(row['controller']);known.add(controller.parent.name)
 for phase in row['phases']:
  for field in ('native_execution','process_result','physical_data'):
   p=Path(phase[field]['path']);assert file_record(p)==phase[field];bindings.append(phase[field])
  result=json.loads(Path(phase['process_result']['path']).read_bytes());assert result['all_processes_closed']is True
  known.add(Path(phase['native_execution']['path']).parents[1].name.rsplit('-'+phase['phase'],1)[0])
for base_name in sorted(known):
 c=B/'controls'/base_name
 if c.is_dir():roots['controls/'+base_name]=str(c)
 for p in (B/'jobs').glob(base_name+'*'):
  if p.is_dir():roots['jobs/'+p.name]=str(p)
# The exact observed source roots are frozen before collection. No native action.
files={};owners=[];total=0
for prefix,directory in roots.items():
 root=Path(directory);assert root.resolve(strict=True)==root and not root.is_symlink()and not root.is_junction()
 for current,dirs,names in os.walk(root,followlinks=False):
  dirs[:]=[n for n in dirs if n!='.git']
  assert all(not(Path(current)/n).is_symlink()and not(Path(current)/n).is_junction()for n in dirs)
  for name in names:
   p=Path(current)/name;assert not p.is_symlink()and not p.is_junction();size=p.stat().st_size
   key=prefix+'/'+p.relative_to(root).as_posix();assert key not in files;files[key]={'path':str(p),'size':size};total+=size
   if name=='owned-process.json':
    owner=json.loads(p.read_bytes());now=live(api,k,owner);assert now is False
    owners.append({'owner':file_record(p),'identity':owner,'original_identity_live':now})
assert 0<len(files)<=24000 and total<=24*1024**3
print(json.dumps({'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'roots':roots,'files':files,'total_source_bytes':total,'known_bindings':bindings,'owned_processes':owners,'source_cases':rows,'new_Native_calls':0}))
'''.replace('ROWS',repr(rows))
r=remote('core12-closed-evaluation-source-inventory-20261203','8',s,py='C:/Python313/python.exe',timeout=90)
(T/'tl-core12-closed-evaluation-source-inventory-20261203.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print(json.dumps({'source_cases':len(r['source_cases']),'source_roots':len(r['roots']),'files':len(r['files']),'bytes':r['total_source_bytes'],'closed_Native_identities':len(r['owned_processes'])}))
