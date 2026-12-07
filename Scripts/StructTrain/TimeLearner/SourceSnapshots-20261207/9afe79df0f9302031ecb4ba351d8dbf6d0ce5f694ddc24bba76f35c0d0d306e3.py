from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import subprocess,json,time
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/Jump12-physical-before-history-native10-20261202';S=Path('/home/user/Nmsdk-operators/physical-before-history-20261202');q={}
for n in ['progress.json','failure.json','reservation.json']:
 p=O/n
 if p.exists():
  x=json.loads(p.read_bytes());q[n]={k:v for k,v in x.items()if k not in ('resources','traceback')}
f=O/'worker.log';q['log_tail']=f.read_bytes()[-2000:].decode(errors='replace')if f.exists()else None;q['source_exists']=S.exists();q['source_repos']=[str(p.relative_to(S))for p in S.glob('**/.git')][:10]if S.exists()else[]
q['processes']=subprocess.check_output(['ps','-eo','pid,ppid,etimes,%cpu,%mem,comm'],text=True).splitlines();q['processes']=[r for r in q['processes']if any(n in r for n in ('407914','cmake','cc1plus','make',' g++'))][:12]
print(json.dumps(q))
'''
r=remote('physical-snapshot-build-live-detail','12',s,timeout=45);(T/'tl-physical-snapshot-build-live-detail-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
