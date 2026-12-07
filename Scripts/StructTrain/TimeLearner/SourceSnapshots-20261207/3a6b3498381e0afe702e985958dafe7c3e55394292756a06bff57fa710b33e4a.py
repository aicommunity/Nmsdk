from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess,shutil
P=Path('/home/user/Nmsdk');B=Path('/home/user/Nmsdk-experiments');r=dict(project_exists=P.is_dir(),cmake=shutil.which('cmake'),ninja=shutil.which('ninja'),gxx=shutil.which('g++'))
def cmd(*a):
 p=subprocess.run(a,capture_output=True,text=True,timeout=20);return dict(rc=p.returncode,stdout=p.stdout[-1600:],stderr=p.stderr[-400:])
r['root_head']=cmd('git','-C',str(P),'rev-parse','HEAD');r['tracked_status']=cmd('git','-C',str(P),'status','--porcelain','--ignore-submodules=all','--untracked-files=no');r['target_commit_available']=cmd('git','-C',str(P),'cat-file','-e','4e82bc644b9e8447c5714e8c76cb145710ef7848^{commit}');r['worktrees']=cmd('git','-C',str(P),'worktree','list','--porcelain');caches=[]
for root in [P,B]:
 for d in root.iterdir():
  if d.is_dir()and any(x in d.name.lower()for x in ['build','cmake','runtime']):
   for cache in [d/'CMakeCache.txt',d/'build/CMakeCache.txt']:
    if cache.is_file():
     values={}
     for line in cache.read_text(errors='replace').splitlines():
      if line.startswith(('CMAKE_COMMAND:','CMAKE_MAKE_PROGRAM:','CMAKE_CXX_COMPILER:','CMAKE_BUILD_TYPE:','NMSDK_','BUILD_TESTING:','Qt5_DIR:','Qt6_DIR:','RDK_'))and'='in line:values[line.split('=',1)[0]]=line.split('=',1)[1]
     caches.append(dict(path=str(cache),values=values))
r['caches']=caches[:8];r['no_build_or_source_change']=True;print(json.dumps(r))
'''
print(json.dumps(remote('Worker4-provided-project-Native-readiness','4',s,timeout=110))[:7000])
