from pathlib import Path
import sys,os,ast,json,hashlib,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');T=Path(os.environ['TEMP']).resolve();sys.path[:0]=[str(R),str(T)]
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from tl_remote_api_20261130 import control_dispatch
job='Jump12-runtime-transition-policy16-20261202';D=T/(job+'-controls');D.mkdir();old=T/'Jump12-Windows-cadence-v2-admission8-20261202-controls';head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
def once(s,a,b):
 if s.count(a)!=1:raise ValueError('nonunique template clause: '+a)
 return s.replace(a,b,1)
w=(old/'worker.py').read_text('utf8');w=once(w,"t['testsRun']==8 and t['expected_tests']==8","t['testsRun']==16 and t['expected_tests']==16");w=once(w,'Windows_cadence_admission_policy_checks_on_Linux','Linux_frozen_orders_runtime_transition_policy_checks');w=once(w,'full_Windows_native_cohort_verified=False','full_scientific_cohort_verified=False')
r=(old/'test_runner.py').read_text('utf8');r=once(r,'tests.test_windows_parallel_frozen_cadence','tests.test_linux_parallel_frozen_orders');r=once(r,'expected_tests=8','expected_tests=16');r=once(r,'r.testsRun==8','r.testsRun==16')
for n,s in [('worker.py',w),('test_runner.py',r)]:ast.parse(s,feature_version=(3,10));(D/n).write_text(s,'utf8')
p=build_projection(R,head,['Scripts/'],D/'source.pack');p['pack']['path']='source.pack';(D/'projection.json').write_text(json.dumps(p,indent=2),'utf8')
q=dict(kind='timelearner_parallel_runtime_transition_policy_acceptance',schema_version=1,base='/home/user/Nmsdk-experiments',job_id=job,unit='timelearner-'+job,actor='/home/user/Nmsdk-experiments/operators/runtime-transition-policy-'+head[:12]+'-20261202',actor_commit=head,bootstrap_actor='/home/user/Nmsdk-experiments/operators/frozen-cadence-91d2b4f25720-20261201',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),maximum_wait_seconds=3600,maximum_output_bytes=256*1024**2,expected_tests=16,new_Native_calls=0,full_scientific_cohort_verified=False)
(D/'request.json').write_text(json.dumps(q,indent=2),'utf8');v=dict(request=q,launch=control_dispatch('12',q['base'],job,D,memory=512*1024**2,wall=4200),projection=dict(commit=head,selected_files=p['selected_files'],selected_bytes=sum(v['bytes']for n,v in p['inventory'].items()if n.startswith('Scripts/')),pack=p['pack']))
(T/'tl-runtime-transition16-dispatch-20261202.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))
