from pathlib import Path
import json,hashlib,os,sys,shutil,subprocess,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R));sys.path.insert(0,str(T))
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from tl_remote_api_20261130 import control_dispatch
old=T/'Jump12-physical-before-history-native10-20261202-r3-controls';job='Jump12-physical-before-history-native10-20261202-r4';D=T/(job+'-controls');assert not D.exists();shutil.copytree(old,D,ignore=shutil.ignore_patterns('.git','root.pack'))
q=json.loads((D/'request.json').read_bytes());q.update(job_id=job,unit='timelearner-'+job,predecessor_output='/home/user/Nmsdk-experiments/readbacks/Jump12-physical-before-history-native10-20261202-r3',predecessor_unit='timelearner-Jump12-physical-before-history-native10-20261202-r3.service',predecessor_invocation_id='79b59520ea7444e7bcab1ee8076e7bb6')
v=q['variants']['snapshot'];v.update(source='/home/user/Nmsdk-operators/physical-before-history-r4-20261202',build='/home/user/Nmsdk-builds/'+job+'/snapshot/build',runtime='/home/user/Nmsdk-builds/'+job+'/snapshot/runtime')
root=subprocess.check_output(['git','-C',str(R),'rev-parse','codex/timelearner-physical-before-history-sdk-20261202'],text=True).strip();v['root_commit']=root
old_projection=json.loads((old/'root-projection.json').read_bytes());projection=build_projection(R,root,old_projection['prefixes'],D/'root.pack');projection['pack']['path']='root.pack';(D/'root-projection.json').write_text(json.dumps(projection,indent=2)+'\n','utf8')
receiver=T/'physical-snapshot-r4-root-offline-receiver-20261202';assert not receiver.exists();receipt=restore_repository(receiver,projection,D)
plan=json.loads((D/'source-plan.json').read_bytes());plan.update(job_id=job,root_commit=root,offline_root_restore=receipt,prior_native_syntax=json.loads((T/'tl-physical-snapshot-r3-syntax-and-build-20261202.json').read_bytes()),test_fix='Dependent member template qualifier; production Pulse and Console sources unchanged from four syntax-passed translation units.');(D/'source-plan.json').write_text(json.dumps(plan,indent=2)+'\n','utf8')
for n in ('worker.py','reader.py'):ast.parse((D/n).read_text('utf8'),feature_version=(3,10))
q['assets']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in D.iterdir()if p.is_file()and p.name not in ('worker.py','request.json')};q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('12',q['base'],job,D,memory=q['controller_memory_bytes'],wall=210000,transport_timeout=160,cpu_quota_percent=200);value=dict(request=q,launch=launch);(T/'tl-physical-snapshot-native10-dispatch-20261202-r4.json').write_text(json.dumps(value,indent=2)+'\n','utf8');print(json.dumps(dict(job_id=job,root=root,pulse=v['pulse_commit'],launch=launch,early_native_syntax_units=5)))
