from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote,control_dispatch
B='/home/user/timelearner-refactor';A=B+'/operators/inhibition-launch-cd04b86193cd-20261203';commit='cd04b86193cd559f45dd337c1e461ed2a0338573'
script='''from pathlib import Path
import sys,json,subprocess
sys.dont_write_bytecode=True
B=Path('/home/user/timelearner-refactor');A=B/'operators/inhibition-launch-cd04b86193cd-20261203';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record
names=['Elder-inhibition-launch-four-actual-regressions-20261203-r1','Elder-inhibition-launch-four-actual-regressions-20261203-r2'];heads=['b464182621c1862f1c65ada55b5b71531033d10f','6dc2d14bc0a662b375f0c02cf69a2d7d6e3e46dc']
units=[]
for name in names:
 state=inspect(B/'readbacks'/name/'process/contained');assert state['all_processes_closed'];units.append(dict(directory=str(B/'readbacks'/name/'process/contained'),binding=state['binding']))
 state=subprocess.check_output(['systemctl','--user','show','tl-'+name+'.service','-p','MainPID'],text=True);assert state.strip()=='MainPID=0'
P=B/'readbacks/Elder-inhibition-launch-four-source-Git-20261203-r1';assert not P.exists();P.mkdir()
proofs=[]
for name,head in zip(names,heads):
 C=B/'requests'/name;assert subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip()==head
 bundle=P/(name+'.bundle');subprocess.run(['git','-C',str(C),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,timeout=60)
 proofs.append(dict(job_id=name,commit=head,bundle=file_record(bundle)))
(P/'source-controls.json').write_text(json.dumps(proofs,indent=2)+'\\n','utf8')
names.append(P.name);snap=snapshot(B/'readbacks',names);roots=[]
for name in names:
 roots.append(dict(directory=str(B/'readbacks'/name),prefix=name,files={n:{k:r[k]for k in('bytes','sha256')}for n,r in snap['regular'][name].items()},links=snap['links'][name]))
manifest=dict(kind='timelearner_closed_primary_bundle',schema_version=1,base=str(B),roots=roots,closed_units=units,bounds=dict(maximum_file_bytes=16*1024**2,maximum_total_bytes=32*1024**2,maximum_archive_bytes=16*1024**2),scientific_verdict=None)
print(json.dumps(manifest))
'''
manifest=remote('launch-four-primary-source-inventory-20261203','11',script)
job='Elder-inhibition-launch-four-complete-primary-20261203-r1';D=T/(job+'-controls');D.mkdir();(D/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n','utf8')
owned=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=job,worker_host='Elder-1',execution_root=B,tool_commit=commit,limits=dict(memory_bytes=2*1024**3,tasks=96,maximum_wall_seconds=900),disk=dict(minimum_free_bytes=1536*1024**2,maximum_output_bytes=64*1024**2),operation=dict(kind='closed-primary-bundle',manifest=dict(path=B+'/requests/'+job+'/manifest.json',sha256=hashlib.sha256((D/'manifest.json').read_bytes()).hexdigest())))
(D/'owned-request.json').write_text(json.dumps(owned,indent=2)+'\n','utf8')
worker='''from pathlib import Path
import sys,json,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.owned_python_job import run
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store_data2,resolve
if file_record(C/'worker.py')['sha256']!=q['worker_sha256']:raise ValueError('launch_four_archive_worker_changed')
code=run(C/'owned-request.json')
if code:raise SystemExit(code)
B=Path(q['base']);O=B/'readbacks'/(q['job_id']+'-publish');O.mkdir();pool=disk=lease=dl=None
try:
 source=B/'readbacks'/q['job_id'];proof=json.loads((source/'worker/terminal.json').read_bytes())
 if not proof['operation_passed']:raise ValueError('launch_four_primary_collection_not_passed')
 D=_data_root(q['data_root']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
 lease=pool.reserve(q['job_id']+'-publish',[dict(path=str(v),access=a)for v,a in[(C,'read'),(source,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=4*1024**2))
 dl=disk.reserve(q['job_id']+'-publish',[dict(path=str(D/'archive'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=32*1024**2))
 pack=source/'worker/packed-primary';objects={n:store_data2(pack/n,D)for n in('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,data_root=D)
 catalogue=dict(kind='timelearner_inhibition_launch_four_actual_regressions_complete_primary',schema_version=1,objects=objects,source_tool_commit=q['actor_commit'],original_validation=dict(executed_tests=4,failures=0,errors=0,skipped=0),original_closed_job='Elder-inhibition-launch-four-actual-regressions-20261203-r2',original_preparation_refusal_preserved='Elder-inhibition-launch-four-actual-regressions-20261203-r1',source_control_Git_bundles=2,collection_controller_terminal=file_record(source/'controller-result.json'),original_outcome_changed=False,new_Native_calls=0,new_tests_run=0,scientific_verdict=None)
 write_json_record(O/'catalogue.json',catalogue,output_root=O);ref=store_data2(O/'catalogue.json',D)
 write_json_record(O/'terminal.json',dict(execution='completed',validity='valid_primary_byte_and_group_closure',catalogue=ref,objects=objects,new_tests_run=0,new_Native_calls=0,scientific_verdict=None),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True),output_root=O);raise
finally:
 if dl is not None:disk.release(dl['token'],note='Four launch regressions primary publication ended')
 if lease is not None:pool.release(lease['token'],note='Four launch regressions primary publication ended; no tests repeated')
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q=dict(base=B,job_id=job,unit='tl-'+job,actor=A,actor_commit=commit,data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('11',B,job,D,memory=3*1024**3,wall=1200,cpu_quota_percent=100);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
