from tl_data4_ops_20261206 import *
import concurrent.futures

def one(h):
 c="""from pathlib import Path
import json,shutil,sys,sqlite3
B=Path(BASE);O=B/'maintenance/Data4Consolidation-20261206-a1';out={'host':HOST,'free':shutil.disk_usage(B).free,'packs':{}}
for d in sorted(O.iterdir()):
 if d.is_dir()and any(x in d.name for x in('result-pack','extra-results','catalogue-host','restore-','retire-elder')):
  r={}
  for n in('progress.json','result.json','failure.json'):
   p=d/n
   if p.is_file():
    z=json.loads(p.read_bytes());r[n]={k:len(v)if isinstance(v,list)else v for k,v in z.items()if k in('completed','deferred','pending','error','cases_completed','cases_deferred','cases_total','compressed_bytes','source_bytes','case_start_index','cases','named_catalogue')}
  out['packs'][d.name]=r
if HOST not in(8,14):
 db=sqlite3.connect('file:'+str(B/'resource-reservations.sqlite3')+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
 out['held']=[dict(x)for x in db.execute("select * from leases where state='held'")];db.close()
print(json.dumps(out))
""".replace('BASE',repr(BASE[h])).replace('HOST',str(h))
 try:return remote(h,c,timeout=60)
 except Exception as e:return {'host':h,'error':str(e)[-1800:]}
with concurrent.futures.ThreadPoolExecutor(6)as p:r=list(p.map(one,[11,17,12,4,8,14]))
save('tl-data4-resume-live-20261206.json',r)
for z in r:print(json.dumps(z),flush=True)
