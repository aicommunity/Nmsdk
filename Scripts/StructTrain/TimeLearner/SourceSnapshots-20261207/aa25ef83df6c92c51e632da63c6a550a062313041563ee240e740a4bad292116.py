from tl_remote_api_20261130 import *
import concurrent.futures
scripts={
 'classic11-origin':('17',r'''
from pathlib import Path
import sys,json,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');sys.path.insert(0,str(B/'operators/matrix-python-guard89-0a0d-20261129'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
j='stockpsi10-ns-classic-m40-20261130';O=B/'readbacks'/j;C=B/'requests'/j;N=O/'train/native';load=lambda p:json.loads(p.read_bytes())
t=load(O/'terminal.json');e=load(N/'execution.json');s=load(N/'train_stopped_summary.json');h=s['historical_summary'];r=dict(training_outcome=t['training_outcome'],completed_boundary=False,model_revision=s['actual_model_revision'],actual_model_epoch=s['model_epoch'],counters=h['counters'],files={k:file_record(p)for k,p in dict(package=N/'train_stopped_state.json',summary=N/'train_stopped_summary.json',execution=N/'execution.json',job=O/'job.json',original_job=C/'original-job.json',initial=C/'initial-state.json',runtime=C/'runtime.json').items()},native_closure=inspect(O/'train/process/contained'),controller_closure=inspect(B/'readbacks'/(j+'-controller')/'contained'),preflight_closures={x:inspect(O/x/'process/contained')for x in ['preflight','factor-preflight']},UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),reason=h.get('reason'))
assert all(v['all_processes_closed']for v in [r['native_closure'],r['controller_closure'],*r['preflight_closures'].values()]);r['all_preflight_groups_closed']=True;print(json.dumps(r))
'''),
 'jump12-current-runtime':('12',r'''
from pathlib import Path
import json,sys
sdk=Path('/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130');sys.path.insert(0,str(sdk))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
root=Path('/home/user/Nmsdk-builds/Jump12-observer-profiles-sdk-20261130');r={'base_exists':root.is_dir()}
paths=[]
for p in root.rglob('*runtime*.json'):
 if len(p.relative_to(root).parts)>5 or p.stat().st_size>256*1024:continue
 try:v=json.loads(p.read_bytes())
 except Exception:continue
 if type(v)is dict and v.get('schema_version')==2 and str(v.get('executable',{}).get('path','')).endswith('/NeuroModelerConsole'):
  ok=source_closure(sdk)==v['source_closure'];verify_runtime(v);paths.append(dict(record=file_record(p),runtime=v,source_closure_matches=ok))
r['runtimes']=paths;r['metadata_roots']=[str(p)for p in Path('/home/user').iterdir()if p.is_dir()and p.name.startswith('Nmsdk')];print(json.dumps(r))
'''),
 'elder-build-cache':('11',r'''
from pathlib import Path
import json,os,subprocess
B=Path('/home/user/timelearner-refactor');rows=[]
for p in B.iterdir():
 if not p.is_dir()or not p.name.startswith(('source','closure','build')):continue
 if not(p/'CMakeCache.txt').is_file()and not(p/'build/CMakeCache.txt').is_file():continue
 dirs=[p]if(p/'CMakeCache.txt').is_file()else[p/'build'];stats=[]
 for d in dirs:
  count=size=0
  for w,ds,fs in os.walk(d):
   ds[:]=[x for x in ds if x not in ('.git','node_modules')]
   for n in fs:
    f=Path(w)/n
    if f.suffix in ('.o','.obj','.pch')and not f.is_symlink():count+=1;size+=f.stat().st_blocks*512
  stats.append(dict(path=str(d),count=count,allocated=size))
 if any(x['allocated']for x in stats):rows.append(dict(directory=str(p),build_objects=stats))
print(json.dumps(sorted(rows,key=lambda r:sum(x['allocated']for x in r['build_objects']),reverse=True)))
''')}
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as ex:
 for name,value in ex.map(lambda kv:(kv[0],remote(kv[0],*kv[1])),scripts.items()):print(name,json.dumps(value)[:1500])
