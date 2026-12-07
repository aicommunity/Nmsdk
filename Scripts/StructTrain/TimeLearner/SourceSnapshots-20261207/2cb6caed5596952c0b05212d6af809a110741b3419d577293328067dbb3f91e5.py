from pathlib import Path
import os,sys,json,ast,hashlib,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
j='M40-ClassicRs-quarter-effective-domain-read-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
raw=(R/'Scripts/StructTrain/TimeLearner/resistance_search_diagnostics.py').read_bytes();ast.parse(raw,feature_version=(3,10));(D/'resistance_search_diagnostics.py').write_bytes(raw)
worker=r'''from pathlib import Path
import sys,os,json,hashlib,importlib.util,traceback,shutil,datetime
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_evidence import load
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
assert not O.exists();O.mkdir();lease=None;before=_source_snapshot(A,q['actor_commit'])
write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]))
pool=Reservations(B/'Data2-gallery-io-20261201.sqlite3',capacity=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_bytes']));main=Reservations.open_existing(B/'resource-reservations.sqlite3')
def guard():
 v=main.inspect();assert v['reserved']['memory_bytes']+q['memory_bytes']<=v['capacity']['memory_bytes']and v['reserved']['disk_bytes']+q['maximum_local_bytes']<=v['capacity']['disk_bytes']
 assert not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=8*1024**3+q['maximum_local_bytes']and _allocated_output_bytes(O)<=q['maximum_local_bytes']
try:
 guard();S=Path(q['source']['path']);assert file_record(S)==q['source'];assert hashlib.sha256((C/'resistance_search_diagnostics.py').read_bytes()).hexdigest()==q['module_sha256']
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(S.parent,'read'),(A,'read'),(C,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_bytes']))
 write(O/'reservation.json',lease)
 name='Scripts.StructTrain.TimeLearner.resistance_search_diagnostics';assert name not in sys.modules;spec=importlib.util.spec_from_file_location(name,C/'resistance_search_diagnostics.py');module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
 source=load(S);result=module.describe_resistance_search(source);guard();assert file_record(S)==q['source']and _source_snapshot(A,q['actor_commit'])==before
 write(O/'domain-diagnostic.json',result)
 write(O/'terminal.json',dict(execution='completed',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source=q['source'],diagnostic=file_record(O/'domain-diagnostic.json'),source_unchanged=True,domains=len(result['domains']),verified_domains=sum(d['audit']['physics_verified']for d in result['domains']),new_Native_calls=0,new_Train=False,fresh_final_certificate=False,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 if lease is not None:pool.release(lease['token'],note='Retained domain metadata audited; Native and source bytes unchanged.')
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf-8')
B='/media/user/Data/TimeLearnerRefactor';q=dict(kind='timelearner_retained_Rs_effective_domain_read',schema_version=1,job_id=j,unit='timelearner-'+j,base=B,actor=B+'/operators/report-cache-timing-4188fa7749db-20261201',actor_commit='4188fa7749dbce937ebaa18597cb5c1df4e27d3e',source=dict(path=B+'/readbacks/M40-ClassicRs-AsymRm-C1nF-Cquarter-cold-pair-20261201/tau_h0_cquarter/train/native/train_stopped_summary.json',size=280931239,sha256='8e719bbe9e04458592c8c2696ccf6f9271fb7e168818df1cb216b7a0e9323f85'),memory_bytes=4*1024**3,maximum_local_bytes=32*1024**2,module_sha256=hashlib.sha256(raw).hexdigest(),worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8');print(json.dumps(control_dispatch('17',B,j,D,memory=q['memory_bytes'],wall=900),ensure_ascii=False))
