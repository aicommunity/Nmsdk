from tl_remote_api_20261130 import *
j='Ctrim-declaration-tests-and-four-native-preflights-M40-20261130';D=T/(j+'-controls');D.mkdir()
w=r'''from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,subprocess,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.prepared_count_training import matched_count_job
from Scripts.StructTrain.TimeLearner.capacitance_training import declare_job
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and shutil.disk_usage(B).free>=17*1024**3;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(Path(q['sdk']),'read'),(Path(q['runtime']).parent,'read'),(B/'requests/stockgen-ns-classic-m40-20261130','read'),(B/'requests/stockgen-ns-branch-m40-20261130','read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=512*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);start=time.monotonic()
def guard(_=None):assert time.monotonic()-start<7200 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=16*1024**3 and _allocated_output_bytes(O)<=512*1024**2;pool.heartbeat(lease['token'],ttl_seconds=600)
try:
 with(O/'declaration-tests.stdout').open('xb')as out,(O/'declaration-tests.stderr').open('xb')as err:r=subprocess.run([sys.executable,'-B','-m','unittest','-v','Scripts.StructTrain.TimeLearner.tests.test_capacitance_training'],cwd=A,stdout=out,stderr=err,timeout=180,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
 write(O/'declaration-tests-result.json',dict(returncode=r.returncode,source_commit=q['actor_commit'],tests_declared=5,expected_skips=0));assert r.returncode==0,'C_factor_declaration_tests_failed';rows=[]
 factor=dict(kind='timelearner_capacitance_search_factor',schema_version=1,enabled=True,maximum_relative_change=.25,search=dict(enumeration='round_robin_absolute_C0_v1',minimum_scale=.75,maximum_scale=1.25,subdivision_depth=0,maximum_contexts=4,maximum_membranes=256,maximum_cursor_elements=8192))
 for branch in [False,True]:
  topology='branch'if branch else'classic';source=B/'requests'/('stockgen-ns-'+topology+'-m40-20261130');original=load(source/'original-job.json');old_initial=load(source/'initial-state.json');original_record=file_record(source/'original-job.json')
  for normalization in ['N0','N1']:
   name=topology+'-'+normalization+'-COn';raw=matched_count_job(original,q['job_id']+'/'+name)if normalization=='N0'else original;job=declare_job(raw,q['job_id']+'/'+name,factor);p=O/(name+'-job.json');write(p,job);out=O/name;result=run_job('preflight',p,None,Path(q['runtime']),out,900,process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=4*1024**3,tasks=64,cooperative_capture=True),monitor=guard);assert result['execution']=='completed'and result['validity']=='valid'and inspect(out/'process/contained')['all_processes_closed'];initial=load(out/'native/initial-state.json');assert initial['identity']['sha256']==old_initial['identity']['sha256']and initial['parameters']==old_initial['parameters']and initial['configuration_sha256']==digest(job['configuration'])and initial['training_started']is False;row=dict(topology=topology,normalization=normalization,C_search=factor['search'],job=file_record(p),native_initial=file_record(out/'native/initial-state.json'),native_execution=file_record(out/'native/execution.json'),initial_graph_equal_to_existing_C_Off=True,C0_values_not_manufactured=True,actual_C_edit_and_Train_pending=True,scientific_verdict=None);write(O/(name+'-result.json'),row);rows.append(row);gc.collect();guard()
  assert file_record(source/'original-job.json')==original_record
 assert _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(cases=rows,new_Train=False,native_initial_builds=4,actual_C_edit_and_Train_pending=True,scientific_verdict=None));write(O/'terminal.json',dict(execution='completed',declaration_tests=5,native_preflights=4,initial_graphs_equal_to_C_Off=True,result=file_record(O/'result.json'),new_Train=False,scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),existing_sources_unchanged=True,no_automatic_native_retry=True,new_Train=False));raise
finally:pool.release(lease['token'],note='Closed C search declarations/native initial build admission; no convergence or C edit proof.')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_C_factor_four_initial_build_admission',schema_version=1,job_id=j,unit='timelearner-'+j,actor='/media/user/Data/TimeLearnerRefactor/operators/capacitance-admission-ad97-20261130',actor_commit='ad97e7d522a412a5ab476c5656d9f4608a0f0f8f',sdk='/media/user/Data/TimeLearnerRefactor/source-Linux-window2-build-agent-20261129',runtime='/media/user/Data/TimeLearnerRefactor/readbacks/Linux-window2-build-agent-20261129/NeuroModelerConsole-runtime.json',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),new_Train=False);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('17','/media/user/Data/TimeLearnerRefactor',j,D,memory=2*1024**3,wall=8000))
