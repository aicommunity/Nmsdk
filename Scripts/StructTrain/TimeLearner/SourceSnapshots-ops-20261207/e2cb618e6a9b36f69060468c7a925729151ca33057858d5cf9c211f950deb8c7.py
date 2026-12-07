import os,sys,json,time,concurrent.futures,datetime
sys.path.insert(0,os.environ['TEMP']);from tl_data4_ops_20261206 import *
last={};deadline=time.monotonic()+4*3600
code="from pathlib import Path\nimport json,shutil\nO=Path(BASE)/'maintenance/PostMigrationClosure-20261207-a1/retire-verified-members-a2';out=dict(cases=len(list((O/'cases').glob('*.json'))),free_bytes=shutil.disk_usage(BASE).free);out.update({n:json.loads((O/n).read_bytes())for n in('result.json','failure.json')if(O/n).exists()});print(json.dumps(out))"
def one(h):
 try:
  x=remote(h,'BASE='+repr(BASE[h])+'\n'+code,90);save('tl-postmigration-retirement-'+str(h)+'-a2-monitored-20261207.json',x);return h,x
 except Exception as e:return h,dict(error=str(e)[-350:])
while time.monotonic()<deadline:
 with concurrent.futures.ThreadPoolExecutor(6)as p:values=dict(p.map(one,[11,17,12,4,8,14]))
 for h,x in values.items():
  sig=(x.get('cases'),bool(x.get('result.json')),bool(x.get('failure.json')),x.get('error'))
  if last.get(h)!=sig:print(json.dumps(dict(host=h,**x)),flush=True);last[h]=sig
 if all('result.json'in x for x in values.values()):print('ALL_MAIN_RETIREMENTS_COMPLETE',flush=True);break
 if any('failure.json'in x for x in values.values()):print('RETIREMENT_FAILURE_REQUIRES_INSPECTION',flush=True);break
 time.sleep(45)
else:raise TimeoutError('monitor deadline; workers were not stopped')
