from pathlib import Path
import subprocess,os,json,base64,concurrent.futures,ast
T=Path(os.environ['TEMP'])
S=r'''
from pathlib import Path
import os,json,collections,shutil,sqlite3,sys
B=Path(BASE);assert B.resolve(strict=True)==B
sizes=collections.Counter();manifests=[];runtimes=[];restores=[];skipped=[];file_count=0;aliases=[]
for top in B.iterdir():
 if not top.is_dir():continue
 if any(n in top.name.lower()for n in('axone','arbor')):skipped.append(str(top));continue
 selected=top.name in('readbacks','jobs','archives','archive-transfers','artifact-staging','artifact-controls')or top.name.startswith(('build-','bt-','runtime-'))
 if not selected:continue
 for base,ds,fs in os.walk(top,followlinks=False):
  p=Path(base)
  ds[:]=[n for n in ds if n!='.git'and not(p/n).is_symlink()and not(p/n).is_junction()and'axone'not in n.lower()]
  if p.name in('restored','independent-restored','restored-source','source-restored','restored-primary'):restores.append(str(p))
  if'bundle.json'in fs:
   m=p/'bundle.json'
   if m.stat().st_size<=16*1024**2:
    try:x=json.loads(m.read_bytes())
    except(ValueError,UnicodeDecodeError):x={}
    if isinstance(x,dict)and x.get('kind')=='compact_native_primary'and isinstance(x.get('members'),dict):manifests.append(dict(path=str(m),members=len(x['members']),archive_sha256=x.get('archive_sha256'),archive_bytes=x.get('archive_bytes')))
  for n in fs:
   f=p/n
   if f.is_symlink()or f.is_junction():aliases.append(str(f));continue
   try:z=f.stat()
   except OSError:continue
   rel=f.relative_to(B);key='/'.join(rel.parts[:2])if top.name in('readbacks','jobs')else top.name;sizes[key]+=z.st_size;file_count+=1
 if top.name.startswith('runtime-'):
  fs=[p for p in (top/'Lib.CMake').glob('*')if p.is_file()and p.suffix.lower()in('.a','.lib','.pdb')]
  if fs:runtimes.append(dict(path=str(top),caches=[dict(path=str(p),bytes=p.stat().st_size)for p in fs]))
locks=[]
for parent in [B,B/'locks']:
 if not parent.is_dir():continue
 for db in parent.glob('*.sqlite3'):
  try:
   c=sqlite3.connect('file:'+db.as_posix()+'?mode=ro',uri=True);c.row_factory=sqlite3.Row
   tables=[r[0]for r in c.execute("select name from sqlite_master where type='table'")];held=[dict(r)for r in c.execute("select * from leases where state='held'")]if'leases'in tables else[];c.close();locks.append(dict(path=str(db),tables=tables,held=held))
  except Exception as e:locks.append(dict(path=str(db),error=repr(e)))
actors=[]
for p in B.glob('source-*'):
 if(p/'Scripts/StructTrain/TimeLearner/generated_metadata.py').is_file():actors.append(str(p))
print(json.dumps(dict(root=str(B),files=file_count,logical_bytes=sum(sizes.values()),sizes=[dict(path=k,bytes=v)for k,v in sizes.most_common()],manifests=manifests,restore_roots=restores,runtimes=runtimes,actors=actors[:8],ledgers=locks,protected_Axone=skipped,aliases_skipped=len(aliases),free_bytes=shutil.disk_usage(B).free)))
'''
configs=[('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe'),('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')]
def one(args):
 h,b,py=args;s=S.replace('BASE',repr(b));ast.parse(s)
 p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.'+h,'"'+py+'" -X utf8 -B -'],input=s,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=400)
 (T/('tl-cleanup-Windows-'+h+'-data-cache-inventory-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
 if p.returncode:return dict(host=h,returncode=p.returncode,error=p.stderr[-1500:])
 x=json.loads(p.stdout);return dict(host=h,files=x['files'],GiB=round(x['logical_bytes']/1024**3,3),manifests=len(x['manifests']),restore_roots=len(x['restore_roots']),static_runtimes=len(x['runtimes']),actors=x['actors'][:2],ledgers=[dict(path=r['path'],held=len(r.get('held',[])))for r in x['ledgers']],largest=[dict(path=r['path'],GiB=round(r['bytes']/1024**3,3))for r in x['sizes'][:8]])
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 for x in pool.map(one,configs):print(json.dumps(x),flush=True)
