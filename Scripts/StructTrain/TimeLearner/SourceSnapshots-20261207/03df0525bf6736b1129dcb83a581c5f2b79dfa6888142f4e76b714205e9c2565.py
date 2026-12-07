from tl_remote_api_20261130 import *
import concurrent.futures
scripts={
 'classic11-paths':('17',r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor/readbacks');D=B/'stockpsi10-ns-classic-m40-20261130-controller';O=B/'stockpsi10-ns-classic-m40-20261130';print(json.dumps(dict(controller=[str(p.relative_to(D))for p in D.rglob('request.json')],phases=[str(p.relative_to(O))for p in O.rglob('request.json')])))
'''),
 'elder-object-inventory':('11',r'''from pathlib import Path
import os,json,subprocess
B=Path('/home/user/timelearner-refactor');rows={};count=0
for w,ds,fs in os.walk(B):
 ds[:]=[x for x in ds if x not in('.git','node_modules','.venv')]
 if 'CMakeFiles'not in Path(w).parts:continue
 for n in fs:
  p=Path(w)/n
  if p.suffix not in('.o','.obj','.pch')or p.is_symlink():continue
  base=p
  while base!=B and not(base/'CMakeCache.txt').is_file():base=base.parent
  if base==B:continue
  s=p.stat();r=rows.setdefault(str(base),dict(count=0,allocated=0,first_mtime=s.st_mtime,last_mtime=s.st_mtime));r['count']+=1;r['allocated']+=s.st_blocks*512;r['first_mtime']=min(r['first_mtime'],s.st_mtime);r['last_mtime']=max(r['last_mtime'],s.st_mtime)
print(json.dumps(sorted([dict(path=p,**v)for p,v in rows.items()],key=lambda r:r['allocated'],reverse=True)))
'''),
 'jump12-bound-runtime':('12',r'''from pathlib import Path
import sys,json
sdk=Path('/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130');sys.path.insert(0,str(sdk));from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
print(json.dumps(dict(closure=source_closure(sdk),files=[file_record(Path(p))for p in ['/home/user/Nmsdk-builds/Jump12-observer-profiles-sdk-20261130/runtime/NeuroModelerConsole','/home/user/Nmsdk-builds/Jump12-observer-profiles-sdk-20261130/runtime/NeuroModelerConsole.ini']],registries=[str(p)for root in [Path('/home/user/Nmsdk-operators'),Path('/home/user/Nmsdk-experiments')]if root.is_dir()for p in root.glob('**/resource-reservations.sqlite3')if len(p.relative_to(root).parts)<=3])))
'''),
 'worker4-full-runtime':('4',r'''from pathlib import Path
import json
R=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-Console0d-runtime-portability4-20261130-r2/restored');print(json.dumps(dict(runtime=json.loads((R/'runtime-manifest.json').read_bytes()),restored_manifest_path=str(R/'runtime-manifest.json'))))
''')}
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 futures={ex.submit(remote,k,*v):k for k,v in scripts.items()}
 for f in concurrent.futures.as_completed(futures):
  k=futures[f]
  try:r=f.result();print(k,json.dumps(r)[:2500])
  except Exception as e:print(k,str(e))
