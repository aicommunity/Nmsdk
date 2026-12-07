from pathlib import Path
import os,sys,json,subprocess,hashlib,ast
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));sys.path.insert(0,str(R))
from tl_remote_api_20261130 import control_dispatch
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
def rawgit(*args):return subprocess.check_output(['git','-C',str(R),*args])
job='Jump12-final-Classic-Rs-AdditionalLT-cold-20261204-r1';D=T/(job+'-controls');assert not D.exists();D.mkdir()
old=T/'Jump12-final-Branch-Ns-SymInh-cold-20261204-r1-controls'
q=json.loads((old/'request.json').read_bytes());native=json.loads((T/'M40-final-Classic-Rs-SymInh-cold-20261204-r1-controls/job.json').read_bytes())
profile=json.loads((T/'tl-LT-admitted-profile-20261204.json').read_bytes());assert profile['graph']['component_class']=='TLAdditionalAsymRmC1e9LtExc3e10Inh4e10F2000_Neuron'
native['profile_archives']=[profile];native['configuration']['model']['neuron_class']=profile['graph']['component_class'];native['configuration']['run_id']=job;native['implementation_id']='storage-AdditionalLT-Classic-Rs-measured-reference-Window2-v1';native['sha256']=digest({k:v for k,v in native.items()if k!='sha256'})
C=q['base']+'/requests/'+job
q.update(job_id=job,unit='tl-'+job,condition_id='S-Classic-Rs-AsymRmC1e9LtExc3e10Inh4e10-M4-2000',primary_output=q['data']+'/experiments/timelearner/'+job)
(D/'job.json').write_bytes((json.dumps(native,ensure_ascii=False,indent=2)+'\n').encode());raw=(D/'job.json').read_bytes();q['job_record']=dict(path=C+'/job.json',size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
raw=(old/'console-runtime.json').read_bytes();(D/'console-runtime.json').write_bytes(raw);q['runtime']=dict(path=C+'/console-runtime.json',size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
path='Scripts/StructTrain/TimeLearner/profile_cold_scientific.py';raw=rawgit('show','HEAD:'+path);assert b'def closed_physical_snapshots'in raw;(D/'controller.py').write_bytes(raw);q['controller_record']=dict(path=C+'/controller.py',size=len(raw),sha256=hashlib.sha256(raw).hexdigest());q['controller_Git']=dict(commit=rawgit('rev-parse','HEAD').decode().strip(),path=path,blob=rawgit('rev-parse','HEAD:'+path).decode().strip())
q['profile_archive_source']=dict(path='/media/user/Data/TimeLearnerRefactor/readbacks/M40-final-three-profile-generation-20261204-r1/profiles/gate/test-artifacts/artifact-4/TLAdditionalAsymRmC1e9LtExc3e10Inh4e10F2000.json',size=1013215,sha256='cb1568e0f437c03f8633df0bab25305068d0cad44a4163fb30868972cfa3bbaa')
q['closed_snapshot_read_admission']=json.loads((T/'tl-goal-BranchNs-closed-final-bindings-20261204.json').read_bytes())
q['purpose']='First of four already declared additional-LT conditions, after all six non-LT cases were assigned. Only native storage profile changes from matched Classic/Rs/SymInh source. Same CapturedPerInput, assigned peaks, original tolerances/bounds/search budgets. A real closed Branch/Ns DATA4 strict-read recovery is checked before this new Native; original failed controller remains preserved and its Train is never repeated.'
q['source_scope']='Native service SDK8bf/Pulse216; source differs from M40 SDK1ed/Pulse0d only as declared by frozen closures. No same-binary or configured-V2 equivalence claim.'
w='''import sys,json,importlib.util
from pathlib import Path
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
import Scripts.StructTrain.TimeLearner
spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.profile_cold_scientific',C/'controller.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
A=Path(q['base'])/'readbacks'/(q['job_id']+'-closed-read-admission');assert not A.exists();A.mkdir();pool=Reservations.open_existing(Path(q['base'])/'resource-reservations.sqlite3')
lease=pool.reserve(q['job_id']+'-closed-read-admission',[dict(path=str(C),access='read'),dict(path=str(A),access='write')],ttl_seconds=600,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=1024**2))
try:
 original=q['closed_snapshot_read_admission'];S=Path(original['source_case']);assert inspect(S/'process/contained')['all_processes_closed']is True
 snapshots,reads=module.closed_physical_snapshots(S/'native');assert len(snapshots)==1 and snapshots[0]['file']==original['physical_DATA'] and len([r for r in reads if r.get('strict_capture_complete')])==2
 write_json_record(A/'terminal.json',dict(execution='completed',source_case=str(S),actual_closed_physical_DATA=original['physical_DATA'],strict_reads=reads,source_Train_repeated=False,new_Native_calls=0),output_root=A)
finally:pool.release(lease['token'],note='Actual closed source strict reads admitted; original Train not repeated.')
module.run(C/'request.json')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode());q['worker_sha256']=hashlib.sha256(w.encode()).hexdigest();(D/'request.json').write_bytes((json.dumps(q,ensure_ascii=False,indent=2)+'\n').encode())
r=control_dispatch('12',q['base'],job,D,memory=q['controller_memory_bytes'],wall=q['maximum_wall_seconds']+1800);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
