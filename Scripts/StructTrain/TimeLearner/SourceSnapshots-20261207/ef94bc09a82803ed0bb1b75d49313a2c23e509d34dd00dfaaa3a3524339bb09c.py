from pathlib import Path
import subprocess,os,json,ast,concurrent.futures
T=Path(os.environ['TEMP'])
S=r'''
from pathlib import Path
import os,subprocess,json,shutil,re,urllib.parse,time
host=HOST;platform=PLATFORM
if platform=='windows':
 bases=[Path('C:/Projects/Nmsdk'),Path('D:/Projects/Nmsdk'),Path('C:/Projects/TimeLearnerWorker'),Path('D:/Projects/TimeLearnerWorker')]
else:
 bases=[p for p in Path('/home/user').iterdir()if p.is_dir()and any(w in p.name.lower()for w in('nmsdk','timelearner','tl-agent'))]
 if host=='17':bases.extend([Path('/media/user/Data/TimeLearnerRefactor'),Path('/media/user/Data/Nmsdk-GitCodeCache')])
candidates=set()
def repo(p):
 return(p/'.git').exists()or((p/'HEAD').is_file()and(p/'objects').is_dir())
for base in bases:
 if not base.is_dir()or base.is_symlink():continue
 if'axone'in str(base).lower():continue
 if repo(base):candidates.add(base)
 if base.name.lower()=='tl-agent':
  for p in base.iterdir():
   if p.is_dir()and repo(p):candidates.add(p)
 for p in base.iterdir():
  if not p.is_dir()or p.is_symlink()or'axone'in p.name.lower():continue
  if repo(p):candidates.add(p)
  if p.name in('operators','worktrees','.worktrees')or p.name.startswith(('closure-','sdk-')):
   for q in p.iterdir():
    if q.is_dir()and'axone'not in q.name.lower()and repo(q):candidates.add(q)
    if(q/'root').is_dir()and repo(q/'root'):candidates.add(q/'root')
for p in list(candidates):
 for name in('Bin','Rdk','Libraries/Nmsdk-PulseLib','Libraries/Nmsdk-MotionControlLib','Libraries/Nmsdk-BasicLib','Libraries/Nmsdk-CvLib','Libraries/Nmsdk-HardwareLib','Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib','Libraries/Rdk-HardwareLib'):
  q=p/name
  if repo(q):candidates.add(q)
candidates={p for p in candidates if p.name in ('Rdk-BasicLib','Rdk-CvBasicLib','Rdk-HardwareLib')}
git=shutil.which('git')
if git is None and platform=='windows':
 git=next((str(p)for p in[Path('C:/Program Files/Git/cmd/git.exe'),Path('C:/Program Files/Git/bin/git.exe')]if p.is_file()),None)
assert git,'git_executable_unavailable'
env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0','GCM_INTERACTIVE':'Never','GIT_NO_LAZY_FETCH':'1','GIT_SSH_COMMAND':'ssh -o BatchMode=yes -o ConnectTimeout=8'}
seen={};rows=[];errors=[];remote_cache={}
def sanitized(url):
 return re.sub(r'(https?://)[^/@]+@',r'\1[redacted]@',url)
for p in sorted(candidates):
 def g(*a):return subprocess.check_output([git,'-c','safe.directory='+str(p),'-C',str(p),*a],env=env,stderr=subprocess.PIPE,timeout=30).decode('utf8',errors='replace').strip()
 try:
  c=Path(g('rev-parse','--git-common-dir'));c=c if c.is_absolute()else p/c;c=str(c.resolve())
  if c in seen:seen[c]['worktree_paths'].append(str(p));continue
  head=g('rev-parse','HEAD');ref=g('symbolic-ref','-q','--short','HEAD')if subprocess.run([git,'-C',str(p),'symbolic-ref','-q','HEAD'],env=env,capture_output=True).returncode==0 else None
  branches=[]
  for l in g('for-each-ref','--format=%(refname:short)\t%(objectname)\t%(upstream:short)','refs/heads').splitlines():
   name,sha,*up=l.split('\t');branches.append(dict(name=name,commit=sha,upstream=up[0]if up else None,protected_Axone=bool(re.search('axone|arbor',name,re.I))))
  try:origin=g('remote','get-url','origin')
  except subprocess.CalledProcessError:origin=None
  remote={};remote_error=None
  if origin:
   if origin not in remote_cache:
    try:
     q=subprocess.run([git,'-C',str(p),'ls-remote','--heads','origin'],env=env,capture_output=True,timeout=30)
     remote_cache[origin]=(dict(l.split('\t')[::-1]for l in q.stdout.decode().splitlines())if q.returncode==0 else{},None if q.returncode==0 else sanitized(q.stderr.decode(errors='replace')[-1000:]))
    except Exception as e:remote_cache[origin]=({},repr(e))
   remote,remote_error=remote_cache[origin]
  for b in branches:
   b['same_named_origin_commit']=remote.get('refs/heads/'+b['name'])
   b['tip_advertised_by_some_origin_branch']=b['commit']in remote.values()
  r=dict(repository=str(p),worktree_paths=[str(p)],common_dir=c,HEAD=head,current_branch=ref,origin=sanitized(origin)if origin else None,origin_error=remote_error,branches=branches,remote_heads=remote)
  seen[c]=r;rows.append(r)
 except Exception as e:errors.append(dict(path=str(p),error=sanitized(repr(e))))
print(json.dumps(dict(host=host,kind='TimeLearner_server_local_branch_inventory',repositories=rows,errors=errors,source_files_changed=False,branches_pushed=False)))
'''
configs=[('11','linux',None),('17','linux',None),('12','linux',None),('4','linux',None),('8','windows','C:/Python313/python.exe'),('14','windows','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')]
def one(c):
 h,platform,py=c;s=S.replace('HOST',repr(h)).replace('PLATFORM',repr(platform));ast.parse(s)
 cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=6']
 if h!='12':cmd+=['-J','user@10.245.1.12']
 cmd+=['user@10.245.1.'+h,'"'+py+'" -X utf8 -B -'if py else'python3 -B -']
 p=subprocess.run(cmd,input=s,capture_output=True,text=True,encoding='utf8',errors='replace',timeout=1200)
 (T/('tl-consolidation-extra-Git-'+h+'-20261206.json')).write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr),ensure_ascii=False,indent=2),'utf8')
 if p.returncode:return dict(host=h,error=p.stderr[-1200:])
 x=json.loads(p.stdout);return dict(host=h,repositories=len(x['repositories']),local_branches=sum(len(r['branches'])for r in x['repositories']),tips_not_advertised=sum(not b['tip_advertised_by_some_origin_branch']for r in x['repositories']for b in r['branches']),errors=len(x['errors']))
with concurrent.futures.ThreadPoolExecutor(6)as pool:
 for x in pool.map(one,configs):print(json.dumps(x),flush=True)
