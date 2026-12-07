from tl_data4_ops_20261206 import *
import concurrent.futures,time

def one(h):
 c="""from pathlib import Path
import json,shutil
B=Path(BASE);O=B/'maintenance/Data4Consolidation-20261206-a1';r={'host':HOST,'free':shutil.disk_usage(B).free,'items':{}}
for d in sorted(O.iterdir()):
 if not d.is_dir()or not any(x in d.name for x in('result-pack','extra-results','known-link','first-deferred','current-legacy-space','extra-frozen','Git-pack-copies','loose-files','restore-local-metrics','catalogue-local-metrics')):continue
 z={}
 for n in('result.json','failure.json','progress.json'):
  if(d/n).is_file():
   x=json.loads((d/n).read_bytes());z[n]={k:len(v)if isinstance(v,list)else v for k,v in x.items()if k in('error','completed','deferred','pending','allocated_bytes_reclaimed','cases_completed','cases_deferred','cases_total','raw_bytes','files','all_selected_payloads_verified','all_original_members_verified')}
 r['items'][d.name]=z
print(json.dumps(r))
""".replace('BASE',repr(BASE[h])).replace('HOST',str(h))
 try:return remote(h,c)
 except Exception as e:return {'host':h,'error':str(e)[-800:]}
with concurrent.futures.ThreadPoolExecutor(5)as p:r=list(p.map(one,[11,17,12,4,14]))
save('tl-data4-compact-all-work-progress-20261206.json',r)
for z in r:print(json.dumps(z),flush=True)
