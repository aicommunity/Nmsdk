from pathlib import Path
import subprocess,os,json
T=Path(os.environ['TEMP'])
s='''from pathlib import Path
import json,subprocess,shutil,hashlib,sqlite3
B=Path('/home/user/timelearner-refactor')
runtimes=[]
for p in B.glob('runtime-*'):
 fs=list((p/'Lib.CMake').glob('lib*.a'))
 if fs:runtimes.append(dict(name=p.name,files=len(fs),bytes=sum(f.stat().st_size for f in fs)))
actors=[]
for p in (B/'operators').glob('*'):
 f=p/'Scripts/StructTrain/TimeLearner/static_archive_cleanup.py'
 if f.is_file():
  g=subprocess.run(['git','hash-object',str(f)],capture_output=True,text=True)
  if g.stdout.strip()=='fc2c3147d3d923a629acdf73ced065bef333a2fd':actors.append(str(p))
p=subprocess.run(['ps','-eo','pid=,comm=,args='],capture_output=True,text=True,check=True)
active=[l for l in p.stdout.splitlines() if l.split(None,2)[1]in('NeuroModelerCon','NeuroModelerConsole','cmake','ninja','make','gmake','cc1plus','c++','g++','clang++','ld')]
print(json.dumps(dict(root=str(B),runtimes=runtimes,actors=actors[:3],active=active,free_bytes=shutil.disk_usage(B).free)))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=50)
(T/'tl-cleanup-Elder-static-cache-inventory-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
if p.returncode==0:
 x=json.loads(p.stdout);print(json.dumps(dict(runtimes=len(x['runtimes']),archives=sum(r['files']for r in x['runtimes']),GiB=round(sum(r['bytes']for r in x['runtimes'])/1024**3,3),actors=x['actors'],active=x['active'],freeGiB=round(x['free_bytes']/1024**3,3))))
else:print(p.returncode,p.stderr[-1500:])
