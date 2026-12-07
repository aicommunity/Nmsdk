from pathlib import Path
import subprocess,os,json,concurrent.futures,ast
T=Path(os.environ['TEMP'])
s=r'''
from pathlib import Path
import os,json,collections,time
B=Path(BASE);R=B/'readbacks';totals=collections.Counter();manifests=[];restores=[];count=0
for base,ds,fs in os.walk(R,followlinks=False):
 p=Path(base)
 if p.is_symlink():ds[:]=[];continue
 ds[:]=[n for n in ds if n!='.git'and not(p/n).is_symlink()]
 if p.name in('restored','independent-restored','restored-source','source-restored','restored-primary'):restores.append(str(p))
 if 'bundle.json'in fs:
  m=p/'bundle.json'
  if m.stat().st_size<=16*1024**2:
   try:x=json.loads(m.read_bytes())
   except(ValueError,UnicodeDecodeError):x={}
   if isinstance(x,dict)and x.get('kind')=='compact_native_primary'and isinstance(x.get('members'),dict):manifests.append(dict(path=str(m),members=len(x['members']),archive_sha256=x.get('archive_sha256'),archive_bytes=x.get('archive_bytes')))
 for n in fs:
  f=p/n
  try:
   if f.is_symlink():continue
   z=f.stat();rel=f.relative_to(R);totals[rel.parts[0]]+=z.st_size;count+=1
  except OSError:pass
print(json.dumps(dict(root=str(R),files=count,logical_bytes=sum(totals.values()),largest=[dict(name=k,bytes=v)for k,v in totals.most_common(15)],manifests=manifests,restore_roots=restores)))
'''
def one(h,b):
 q=s.replace('BASE',repr(b));ast.parse(q)
 p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.'+h,'python3 -B -'],input=q,capture_output=True,text=True,encoding='utf8',timeout=200)
 (T/('tl-cleanup-'+h+'-readback-candidates-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
 if p.returncode:return dict(host=h,error=p.stderr[-800:])
 x=json.loads(p.stdout);return dict(host=h,files=x['files'],GiB=round(x['logical_bytes']/1024**3,3),manifests=len(x['manifests']),restores=len(x['restore_roots']),largest=[dict(name=r['name'],GiB=round(r['bytes']/1024**3,3))for r in x['largest'][:7]])
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for x in pool.map(lambda x:one(*x),[('11','/home/user/timelearner-refactor'),('4','/home/user/Nmsdk-experiments')]):print(json.dumps(x),flush=True)
