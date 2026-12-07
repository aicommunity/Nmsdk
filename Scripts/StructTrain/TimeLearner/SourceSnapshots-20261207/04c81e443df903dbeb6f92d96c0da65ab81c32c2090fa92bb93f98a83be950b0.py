from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import subprocess,json
B=Path('/home/user/timelearner-refactor');names=['source-order-fixed-a1','closure-s06-native-service','closure-s07-native-edits','closure-s07-bounded','source-stopped-normal-a1'];rows=[]
for n in names:
 p=B/n;r={'path':str(p)}
 for label,args in [('head',['rev-parse','HEAD']),('toplevel',['rev-parse','--show-toplevel']),('common',['rev-parse','--path-format=absolute','--git-common-dir']),('objects',['count-objects','-v']),('worktrees',['worktree','list','--porcelain']),('status',['status','--porcelain','--ignore-submodules=all','--untracked-files=all'])]:
  z=subprocess.run(['git','-C',str(p),*args],capture_output=True,text=True,timeout=15);r[label]=dict(rc=z.returncode,stdout=z.stdout[:4000],stderr=z.stderr[-400:])
 rows.append(r)
print(json.dumps(rows))
'''
r=remote('elder-clone-object-inspection','11',s,timeout=55);print(json.dumps(r)[:7500])
