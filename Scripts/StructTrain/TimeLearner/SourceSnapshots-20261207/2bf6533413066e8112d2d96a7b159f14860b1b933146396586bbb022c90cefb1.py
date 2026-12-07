from pathlib import Path
import os,subprocess,json,time
os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0')
rows=[]
for p in PATHS:
 p=str(Path(p));r=dict(path=p)
 if not Path(p).exists():r['missing']=True;rows.append(r);continue
 if any(x in p.lower()for x in('axone','nmsdk-axone')):r['protected']=True;rows.append(r);continue
 def git(args):
  q=subprocess.run(['git','-c','safe.directory='+p,'-C',p]+args,capture_output=True,timeout=45);return q.returncode,q.stdout.decode('utf-8',errors='replace'),q.stderr.decode('utf-8',errors='replace')[-350:]
 try:
  code,head,err=git(['rev-parse','HEAD']);r.update(HEAD=head.strip()if code==0 else None,error=err if code else None)
  if code:rows.append(r);continue
  code,out,err=git(['diff','--name-only','HEAD','--ignore-submodules=all']);r['modified']=out.splitlines();r['diff_error']=err if code else None
  code,out,err=git(['ls-files','--others','--exclude-standard','--','*.py','*.ps1','*.psm1','*.sh','*.cmd','*.bat','*.cpp','*.h','*.hpp','*.c','*.cmake','CMakeLists.txt','*.md','*.json']);r['untracked']=out.splitlines();r['untracked_error']=err if code else None
  code,out,err=git(['for-each-ref','--format=%(refname:short) %(objectname)','refs/heads']);r['branches']=dict(x.split(' ',1)for x in out.splitlines())
 except Exception as e:r['error']=repr(e)
 rows.append(r)
print(json.dumps(dict(host=HOST,repositories=rows)))
