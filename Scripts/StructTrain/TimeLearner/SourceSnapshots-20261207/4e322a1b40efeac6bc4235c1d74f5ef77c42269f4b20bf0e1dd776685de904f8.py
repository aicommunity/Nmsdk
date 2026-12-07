from tl_remote_api_20261130 import *
payload=dict(job='stockgen-ns-classic-baseline-jump12-20261130',source_job='stockgen-ns-classic-geometry2-jump12-20261130')
s=r'''from pathlib import Path
import json,subprocess,shutil,hashlib,sys
p=PAYLOAD;B=Path('/home/user/Nmsdk-experiments');C=B/'requests'/p['job'];S=B/'requests'/p['source_job'];assert not C.exists()and not(B/'readbacks'/p['job']).exists();q=json.loads((S/'request.json').read_bytes());assert q['maximum_n0_length_proposals']==2;q.update(schema_version=1,job_id=p['job'],run_id='StockGen-Ns-platform-control-2000Hz/Classic-sequential-Jump12');q.pop('maximum_n0_length_proposals');C.mkdir();(C/'.gitattributes').write_bytes(b'* -text\n');(C/'.gitignore').write_bytes(b'initial-state.json\n')
for key,name in [('original_job','original-job.json'),('original_initial_state','initial-state.json'),('runtime','runtime.json')]:
 source=Path(q[key]['path']);assert source.is_file()and source.stat().st_size==q[key]['size']and hashlib.sha256(source.read_bytes()).hexdigest()==q[key]['sha256'];shutil.copyfile(source,C/name);q[key]=dict(q[key],path=str(C/name))
(C/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');subprocess.run(['git','init','-q',str(C)],check=True,capture_output=True);subprocess.run(['git','-C',str(C),'add','.'],check=True,capture_output=True);subprocess.run(['git','-C',str(C),'-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Matched same-runtime Classic Ns Gen baseline for geometry2 comparison'],check=True,capture_output=True);head=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip();A=B/'operators/fleet-workspace-466-20261130';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.linux_count_training import launch
r=launch(C/'request.json');print(json.dumps(dict(control_commit=head,request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),same_runtime_as_geometry2=True,only_search_policy_factor_changed=True,dispatch=r)))
'''.replace('PAYLOAD',repr(payload))
print(remote('Jump12-baseline-matched-runtime-dispatch','12',s))
