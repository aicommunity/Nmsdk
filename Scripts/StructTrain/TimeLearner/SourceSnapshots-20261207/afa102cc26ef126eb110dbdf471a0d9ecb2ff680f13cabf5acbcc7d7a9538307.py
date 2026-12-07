from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
s=r'''from pathlib import Path
import sys,json,subprocess,shutil
sys.dont_write_bytecode=True;A=Path('/home/user/Nmsdk-experiments/operators/inhibition-launch-cd04b86193cd-20261203');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.inhibition_modes import scientific_matrix
B=Path('/home/user/Nmsdk-experiments');old='Jump12-inhibition-ClassicRs-NextSeg-retained-recognition-20261203-r1';term=json.loads((B/'readbacks'/old/'terminal.json').read_bytes());assert term['execution']=='completed'and term['all_owned_Native_groups_closed'];state=subprocess.check_output(['systemctl','--user','show','tl-'+old,'-p','MainPID','-p','ActiveState'],text=True);assert 'MainPID=0\n'in state
H=Path('/home/user/Nmsdk-builds/Jump12-H1-native-SDK-20261203-r2');P=A/'Scripts/StructTrain/TimeLearner/specs/structural-inhibition-m4';plan=json.loads((P/'matrix.json').read_bytes());jobs,_=scientific_matrix({k:json.loads((P/v).read_bytes())for k,v in plan['source_files'].items()},plan['run_prefix']);assert len(jobs)==20
family=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/Jump12-structural-inhibition-H1-20261203');family.mkdir(exist_ok=True)
print(json.dumps(dict(case_ids=list(jobs),controller_module=file_record(A/'Scripts/StructTrain/TimeLearner/linux_inhibition_scientific.py'),runtime_manifest=file_record(H/'logs/NeuroModelerConsole-runtime.json'),previous_recognition=term,previous_closed_unit=state,home_free_bytes=shutil.disk_usage(B).free,data_free_bytes=shutil.disk_usage(family).free)))
'''
proof=remote('Jump12-new-runtime-scientific-gate-preflight','12',s);(T/'tl-Jump12-new-runtime-scientific-gate-preflight-20261203.json').write_text(json.dumps(proof,indent=2)+'\n','utf8')
job='Jump12-H1-inhibition-runtime-graph20-response32-gate-20261203-r1';D=T/(job+'-controls');D.mkdir();old=T/'M40-inhibition-Classic-Ns-Gen-segei-20261203-r1-controls'
q=json.loads((old/'request.json').read_bytes());H='/home/user/Nmsdk-builds/Jump12-H1-native-SDK-20261203-r2';B='/home/user/Nmsdk-experiments'
q.update(operation='gate',job_id=job,unit='tl-'+job,control_root=H,registry_root=B,actor=B+'/operators/inhibition-launch-cd04b86193cd-20261203',actor_commit='cd04b86193cd559f45dd337c1e461ed2a0338573',sdk_source=H+'/source',metadata_output=B+'/readbacks/'+job,primary_output='/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/Jump12-structural-inhibition-H1-20261203/'+job,primary_registry=B+'/resource-reservations-disk2tb.sqlite3',case_ids=proof['case_ids'],minimum_metadata_free_bytes=32*1024**3,runtime_manifest=proof['runtime_manifest'],controller_module=proof['controller_module'])
for key in ['accepted_gate','actual_metadata_regression','previous_cases_not_repeated','prior_cases_not_repeated','prior_scientific_state','preserved_preparation_refusal','declared_execution_basis']:q.pop(key,None)
q.update(purpose='One scientific runtime gate for the newly built GCC11/Ubuntu22.04 runtime. Existing M40 gate binds a different runtime fingerprint and cannot be relabelled; required before remaining four Off conditions on Jump12. Exactly20 cold graphs plus8 unwired graphs plus32 real burst responses. Existing algorithm and lifecycle contracts not reopened.',existing_M40_gate_reused_as_new_runtime=False,new_scientific_Train=False,declared_Native_calls=60)
w=(old/'worker.py').read_bytes();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w);q['worker_sha256']=hashlib.sha256(w).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('12',H,job,D,memory=4*1024**3,wall=43800,cpu_quota_percent=100)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(dispatch=r,previous_Test=proof['previous_recognition']['Test'],new_scientific_Train=False)))
