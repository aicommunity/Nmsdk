from tl_remote_api_20261130 import *
import shutil
q=json.loads(json.loads((T/'tl-cycle-geometry2-template-20261130.json').read_bytes())['stdout'])['request'];oldC=q['original_job']['path'].rsplit('/',1)[0];B='/home/user/Nmsdk-experiments';j='stockgen-ns-classic-geometry2-jump12-20261130';C=B+'/requests/'+j;D=T/(j+'-controls');D.mkdir()
r=json.loads(json.loads((T/'tl-cycle-worker4-full-runtime-20261130.json').read_bytes())['stdout'])['runtime'];(D/'runtime.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n','utf8')
q.update(job_id=j,worker_host='user-X99',execution_root=B,tool_commit='466cd421783e11753b544e2fd92c1b24d5e7fc86',sdk_source='/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130',run_id='StockGen-Ns-policy-2000Hz/Classic-geometry2-Jump12')
for k,n in [('original_job','original-job.json'),('original_initial_state','initial-state.json')]:q[k]=dict(q[k],path=C+'/'+n)
q['runtime']=dict(path=C+'/runtime.json',size=(D/'runtime.json').stat().st_size,sha256=hashlib.sha256((D/'runtime.json').read_bytes()).hexdigest());q['disk']['minimum_free_bytes']=32*1024**3
(D/'request.json').write_text(json.dumps(q,indent=2,allow_nan=False)+'\n','utf8');(D/'.gitignore').write_text('original-job.json\ninitial-state.json\n','ascii');(D/'provenance.json').write_text(json.dumps(dict(kind='timelearner_search_policy_worker_declaration',schema_version=1,source_inputs=oldC,original_archive='experiments/2026-11-30/Jump12-ClassicRs-Gen-complete-Train-primary-20261130.json',original_runtime_fingerprint=r['runtime_fingerprint'],native_SDK_unchanged=True,controller_workspace_extension='466cd421783e11753b544e2fd92c1b24d5e7fc86',factor='maximum_n0_length_proposals=2',cross_worker_comparison_requires_runtime_control=True,training_certificate=None),indent=2)+'\n','utf8')
p=pack_controls(D,'Declare Classic Ns Gen geometry-neighborhood2 using supplied Jump12 SDK and 32GiB disk floor');p.update(q=q,source=oldC)
s=r'''from pathlib import Path
import base64,hashlib,json,subprocess,sys,shutil
p=PAYLOAD;q=p['q'];B=Path(q['execution_root']);C=B/'requests'/q['job_id'];A=B/'operators/fleet-workspace-466-20261130';assert not C.exists()and not(B/'readbacks'/q['job_id']).exists()
assert shutil.disk_usage(B).free>=q['disk']['minimum_free_bytes']+q['disk']['maximum_output_bytes'];raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256'];C.mkdir();subprocess.run(['git','init','-q',str(C)],check=True,capture_output=True);subprocess.run(['git','-C',str(C),'index-pack','--stdin'],input=raw,check=True,capture_output=True);subprocess.run(['git','-C',str(C),'checkout','-qb','codex/ns-policy-jump12',p['commit']],check=True,capture_output=True)
source=Path('/mnt/disk4tb/TimeLearnerRefactor')/Path(p['source']).relative_to('/media/user/Data/TimeLearnerRefactor')
for k in ['original_job','original_initial_state']:
 record=q[k];target=Path(record['path']);assert target.parent==C;original=source/target.name;assert original.stat().st_size==record['size']and hashlib.sha256(original.read_bytes()).hexdigest()==record['sha256'];shutil.copyfile(original,target)
assert not subprocess.check_output(['git','-C',str(C),'status','--porcelain','--untracked-files=all']);sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.linux_count_training import context,launch
plan=context(C/'request.json');result=launch(C/'request.json');print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),context_validated=True,source_runtime_verified=True,disk_floor_bytes=q['disk']['minimum_free_bytes'],dispatch=result)))
'''.replace('PAYLOAD',repr(p))
r=remote('jump12-geometry2-dispatch','12',s,timeout=55);print(json.dumps(r))
