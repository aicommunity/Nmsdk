from tl_data4_ops_20261206 import *
import concurrent.futures

def one(h):
 c="""from pathlib import Path
import json,sys,sqlite3,shutil
B=Path(BASE);O=B/'maintenance/Data4Consolidation-20261206-a1';r={'host':HOST,'free':shutil.disk_usage(B).free,'items':{}}
if HOST in(11,17,4):
 A=B/('operators/data4-storage-3e06363af0c7-20261206'if HOST==11 else'maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206'if HOST==4 else'operators/data4-storage-ae918ee33d04-20261206');sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
 db=sqlite3.connect('file:'+str(B/'resource-reservations.sqlite3')+'?mode=ro',uri=True);db.row_factory=sqlite3.Row;r['held']=[dict(x)for x in db.execute(\"select job_id,owner,deadline,demands from leases where state='held'\")];db.close()
for d in sorted(O.iterdir()):
 if not d.is_dir()or not any(x in d.name for x in('result-pack','extra-results','current-working-tree-space-a3')):continue
 item={}
 for n in('result.json','failure.json','progress.json'):
  if(d/n).is_file():
   x=json.loads((d/n).read_bytes());item[n]={k:len(v)if isinstance(v,list)else v for k,v in x.items()if k in('error','completed','deferred','pending','allocated_bytes_reclaimed','cases_completed','completed_roots','total_roots','phase','current_root')}
 if HOST in(11,17,4)and(d/'contained').is_dir():item['closed']=inspect(d/'contained')['all_processes_closed']
 r['items'][d.name]=item
if HOST==14:
 A=B/'operators/data4-storage-c87b40a877f0-20261206';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import task
 r['tasks']={role:task(name)for role,name in [('main','TimeLearner-Data4ClosedResultsPack-14-20261206-a1'),('extra','TimeLearner-Data4ClosedExtrasPack-14-20261206-a1')]}
print(json.dumps(r))
""".replace('BASE',repr(BASE[h])).replace('HOST',str(h))
 try:return remote(h,c)
 except Exception as e:return {'host':h,'error':str(e)[-1500:]}
with concurrent.futures.ThreadPoolExecutor(4)as p:r=list(p.map(one,[11,17,4,14]))
save('tl-data4-overnight-closure-census-20261207.json',r)
for z in r:print(json.dumps(z),flush=True)
