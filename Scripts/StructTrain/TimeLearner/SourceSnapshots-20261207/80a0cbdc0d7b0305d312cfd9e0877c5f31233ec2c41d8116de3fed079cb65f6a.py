from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old=json.loads((T/'tl-Elder-geometry8-full-audit-dispatch-20261202.json').read_bytes())['request'];job=old['job_id']+'-r2';D=T/(job+'-controls');D.mkdir()
builder=ast.parse((T/'tl-prepare-observer-sdk-pair-packets-20261202.py').read_text('utf8'))
for n in builder.body:
 if isinstance(n,ast.FunctionDef)and n.name in ('git','projection'):exec(compile(ast.Module(body=[n],type_ignores=[]),'<projection-builder>','exec'))
head=git(R,'rev-parse','HEAD').decode().strip()
names=git(R,'ls-tree','-r','--name-only',head,'Scripts').decode().splitlines();scope=[n for n in names if n.endswith('.py')and '/tests/'not in n]
p=projection(R,head,scope,'source');(D/'projection.json').write_bytes((D/'source.json').read_bytes())
original_worker=(T/(old['job_id']+'-controls')/'worker.py').read_text('utf8')
bootstrap='''from pathlib import Path
import sys,os,json,traceback,shutil
sys.dont_write_bytecode=True
if '--audit'not in sys.argv:
 C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);P=B/'readbacks'/(q['job_id']+'-prepare');P.mkdir()
 log=(P/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;sys.path.insert(0,q['bootstrap_actor'])
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
 def write(p,v):
  with p.open('x')as f:json.dump(v,f,indent=2)
 lease=None;pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
 try:
  if shutil.disk_usage(B).free<2*1024**3+16*1024**2:raise ValueError('geometry_audit_source_preparation_disk_floor')
  lease=pool.reserve(q['job_id']+'-source-preparation',[dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'write'),(P,'write')]],demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=16*1024**2),ttl_seconds=1200)
  result=restore_repository(A,json.loads((C/'projection.json').read_bytes()),C);write(P/'terminal.json',dict(execution='completed',source=result,new_Train=False))
 except BaseException as e:write(P/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));raise
 finally:
  if lease is not None:pool.release(lease['token'],note='Exact production Python projection prepared; audit takes a separate real Main lease.')
 os.execv(sys.executable,[sys.executable,'-B',str(C/'worker.py'),'--audit'])
'''
worker=bootstrap+'\n'+original_worker;ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q={**old,'job_id':job,'unit':'timelearner-'+job,'actor':old['base']+'/operators/geometry-audit-production-'+head[:12]+'-20261202','actor_commit':head,'bootstrap_actor':old['actor'],'worker_sha256':hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),'previous_preparation_failed_before_audit':old['job_id'],'original_Train_not_repeated':True}
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
v=dict(request=q,projection=dict(commit=head,selected_files=p['selected_files'],selected_bytes=sum(r['bytes']for r in p['inventory'].values()),pack=p['pack']),launch=control_dispatch('11',q['base'],job,D,memory=q['memory_bytes'],wall=11000))
(T/'tl-Elder-geometry8-full-audit-r2-dispatch-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=v['launch'],projection=v['projection'],new_Train=False)))
