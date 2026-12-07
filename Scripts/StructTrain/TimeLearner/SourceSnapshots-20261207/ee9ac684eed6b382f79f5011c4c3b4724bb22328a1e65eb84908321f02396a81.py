from pathlib import Path
import subprocess,os,json
T=Path(os.environ['TEMP'])
s='''from pathlib import Path
import json,hashlib,subprocess,shutil
B=Path('/media/user/Data/TimeLearnerRefactor');P=B/'readbacks/storage-cleanup-static-duplicates-20261206-a1/plan.json'
x=json.loads(P.read_bytes())
p=subprocess.run(['ps','-eo','pid=,comm=,args='],capture_output=True,text=True,check=True)
active=[l for l in p.stdout.splitlines() if l.split(None,2)[1] in ('NeuroModelerCon','NeuroModelerConsole','cmake','ninja','make','gmake','cc1plus','c++','g++','clang++','ld')]
print(json.dumps(dict(plan_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),files_scanned=x['files_scanned'],files_to_remove=len(x['rows']),logical_bytes=x['bytes_planned'],retired_runtimes=len(x['retired_runtimes']),sample=[dict(target=r['target']['path'],keeper=r['keeper']['path']) for r in x['rows'][:5]],active_build_native=active,free_bytes=shutil.disk_usage(B).free)))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=40)
(T/'tl-cleanup-M40-static-plan-review-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
print(p.returncode,p.stdout[-4000:],p.stderr[-1200:])
