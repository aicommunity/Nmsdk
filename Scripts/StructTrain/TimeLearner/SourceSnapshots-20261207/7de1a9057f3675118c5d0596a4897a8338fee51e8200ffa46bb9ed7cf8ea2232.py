from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,subprocess
B=Path(BASE);old=B/OLD;A=B/'operators/capacitance-admission-ad97-20261130';r={}
for name,p in [('old',old),('new',A)]:
 r[name]=dict(exists=p.exists(),git_entry_exists=(p/'.git').exists(),git_entry_is_file=(p/'.git').is_file())
 for args in [('rev-parse','--show-toplevel'),('rev-parse','--git-common-dir'),('rev-parse','--absolute-git-dir')]:
  q=subprocess.run(['git','-C',str(p),*args],capture_output=True,text=True);r[name][' '.join(args)]=dict(rc=q.returncode,stdout=q.stdout.strip(),stderr=q.stderr.strip())
print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Ctrim-source-clone-diagnosis-'+ip,ip,s.replace('BASE',repr(b)).replace('OLD',repr(old))):ip for ip,b,old in [('17','/media/user/Data/TimeLearnerRefactor','operators/matrix-python-guard89-0a0d-20261129'),('12','/home/user/Nmsdk-experiments','operators/fleet-workspace-466-20261130')]}
 for f in concurrent.futures.as_completed(fs):print(fs[f],f.result())
