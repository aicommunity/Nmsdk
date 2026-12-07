import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,sys,subprocess,shutil
from pathlib import Path
A=Path('/home/user/timelearner-refactor/operators/matched-physical-485c2ee51047-20261204');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
old='Elder-matched-ClassicNs-legacy-independent24-gallery48-20261204-r1';L=Path('/home/user/TimeLearnerCadenceOutputs')/old;cache=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner')/old
state=subprocess.check_output(['systemctl','--user','show','tl-'+old+'.service','-p','MainPID'],text=True);assert state.strip()=='MainPID=0'
def inventory(p):
 s=snapshot(p.parent,[p.name]);assert not s['links'][p.name]
 return {k:dict(bytes=v['bytes'],sha256=v['sha256'])for k,v in s['regular'][p.name].items()}
a=inventory(L);b=inventory(cache);assert a==b and a==inventory(cache)
print(json.dumps(dict(old_job=old,closed=True,local=str(L),shared_cache=str(cache),files=len(a),bytes=sum(v['bytes']for v in a.values()),verified_equal_twice=True,free_before=shutil.disk_usage('/home/user').free)))
'''
r=remote('Elder-verified-local-gallery-duplicate-20261204','11',s,timeout=50);(T/'tl-Elder-gallery-local-duplicate-20261204.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
