from tl_data4_ops_20261206 import *
def one(h):
 c='''from pathlib import Path
import json,sys,sqlite3
B=Path(BASE);res={}
for role in ['remaining-support-files-a1']:
 p=B/'maintenance/Data4Consolidation-20261207-a1'/role
 res[role]={n:json.loads((p/n).read_text()) for n in ['result.json','failure.json'] if (p/n).is_file()}
 res[role]['stderr']=(p/'contained/stderr.log').read_text(errors='replace')[-1600:]if(p/'contained/stderr.log').exists()else''
for role in ['catalogue-host11-closed-result-pack-a1','catalogue-host14-closed-result-pack-a1','catalogue-host4-closed-result-pack-a1']:
 p=B/'maintenance/Data4Consolidation-20261206-a1'/role
 if p.exists():res[role]={n:json.loads((p/n).read_text())for n in ['result.json','failure.json']if(p/n).is_file()}
q=sqlite3.connect('file:'+str(B/'resource-reservations.sqlite3')+'?mode=ro',uri=True);res['lease_schema']=q.execute("select sql from sqlite_master where type='table'").fetchall();q.close()
print(json.dumps(res))
'''.replace('BASE',repr(BASE[h]))
 try:return h,remote(h,c,timeout=60)
 except Exception as e:return h,dict(error=str(e))
with concurrent.futures.ThreadPoolExecutor(4)as p:r=dict(p.map(one,[11,4,17,14]))
save('tl-data4-current-status-20261207-a2.json',r)
for h,d in r.items():
 d.pop('lease_schema',None);print(h,json.dumps(d,ensure_ascii=False)[:12000])
