from pathlib import Path
import os,sys,json,subprocess,hashlib,ast,shutil
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='classic-rs-cold32-snapshot-r6-jump12-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();name='Scripts/StructTrain/TimeLearner/linux_cold_rs_budget.py';raw=subprocess.check_output(['git','-C',str(R),'show',head+':'+name]);(D/'controller-module.py').write_bytes(raw)
old=T/'classic-rs-quarter-budget32-cold-win14-20261201-controls'
for n in ('source-job.json','source-initial.json','factor.json','source-provenance.json'):shutil.copyfile(old/n,D/n)
B='/home/user/Nmsdk-experiments';C=B+'/requests/'+job
r6=json.loads((T/'tl-physical-snapshot-native18-dispatch-20261202-r6.json').read_bytes())['request']['variants']['snapshot']
proof=json.loads((T/'tl-R6-evidence-and-Win14-task-20261202.json').read_bytes());linux=next(x['value']for x in proof if x['worker']=='Linux');rt=linux['Jump12-physical-before-history-native18-20261202-r6']['snapshot/test-runtime.json']['file']
worker="""from pathlib import Path
import json,sys,importlib.util
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
import Scripts.StructTrain.TimeLearner
spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.bound_cold_rs_budget',C/'controller-module.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.run(C/'request.json')
"""
ast.parse(worker,feature_version=(3,10));ast.parse(raw.decode('utf8'),feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q=dict(kind='timelearner_linux_cold_Rs_budget_search',schema_version=1,base=B,job_id=job,unit='timelearner-'+job,
 actor=B+'/operators/closed-catalogue-reader-69cad669d494-20261202',actor_commit='69cad669d4947e07b441c831328dca5c0439c3cf',
 controller_module=dict(path=C+'/controller-module.py',size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
 controller_source=dict(commit=head,path=name,git_blob=subprocess.check_output(['git','-C',str(R),'rev-parse',head+':'+name],text=True).strip()),
 sdk_source=r6['source'],runtime_directory=r6['runtime'],build_cache=r6['build']+'/CMakeCache.txt',test_runtime=rt,
 controller_memory_bytes=6*1024**3,native_memory_bytes=8*1024**3,maximum_output_bytes=12*1024**3,
 minimum_free_bytes=32*1024**3,native_wall_seconds=64800,maximum_wall_seconds=82800,
 old_terminal_attempt='classic-rs-quarter-budget32-cold-win14-20261201',old_failure_preserved='bad allocation during end-state export; no final model',
 new_cold_attempt=True,new_amplitude_target=False,new_tolerances=False,full_history_audit_is_separate=True)
q['assets']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.is_file()and p.name!='worker.py'};q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('12',B,job,D,memory=q['controller_memory_bytes'],wall=83100,transport_timeout=55,cpu_quota_percent=100)
(T/'tl-Jump12-cold-Rs32-snapshot-R6-dispatch-20261202.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8');print(json.dumps(dict(job_id=job,root_controller=head,launch=launch,new_cold_Train_attempts_declared=1)))
