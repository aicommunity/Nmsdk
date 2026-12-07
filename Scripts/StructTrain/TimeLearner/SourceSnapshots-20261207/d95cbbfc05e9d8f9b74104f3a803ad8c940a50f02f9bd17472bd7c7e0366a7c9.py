from pathlib import Path
import os,sys,json,hashlib,importlib.util,unittest,time,shutil,threading,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'jobs'/q['job_id'];A=Path(q['actor']);assert os.name=='nt'and C==B/'controls'/q['job_id']and not O.exists();sys.path.insert(0,str(A));O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.windows_audited_pair_recognition import own_job
from Scripts.StructTrain.TimeLearner.windows_cold_frequency_matrix import live_output_bytes
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
api,k=_kernel();h=own_job(api,k,'Local\\TimeLearner-DeclaredPrimary-'+q['job_id'],q['memory_bytes'],16);stop=threading.Event();errors=[];thread=None;begun=time.monotonic()
def write(n,v):return write_json_record(O/n,v,output_root=O)['file']
def guard():
 assert not errors and not(C/'cancel.request').exists()and time.monotonic()-begun<q['maximum_wall_seconds'],'recovery_cancel_or_wall'
 assert shutil.disk_usage(B).free>=q['minimum_free_bytes']and live_output_bytes(O)<=q['maximum_output_bytes'],'recovery_disk_budget'
def monitor():
 while not stop.wait(5):
  try:guard()
  except BaseException as e:
   errors.append(repr(e));import _thread;_thread.interrupt_main();return
try:
 assert file_record(C/'selected-test.py')['sha256']==q['test_source_sha256']
 assert q['test_id']=='ClassicCountNewFoilPrimaryRestorationTest.test_complete_bytes_and_all_three_production_evaluations_restore'
 assert q['memory_bytes']==2*1024**3 and q['maximum_output_bytes']==1024**3 and q['minimum_free_bytes']>=32*1024**3
 memory=api.Memory();memory.length=__import__('ctypes').sizeof(memory);api.check(api.memory_status(__import__('ctypes').byref(memory)));assert memory.available_physical>=q['memory_bytes']+2*1024**3 and shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes']
 write('owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));before=_source_snapshot(A,q['actor_commit']);write('limits-readback.json',api.limits(h));(O/'scratch').mkdir();os.environ['TMPDIR']=str(O/'scratch');os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=q['archive_root'];os.environ['NMSDK_STRUCTTRAIN_DATA_ROOT']=q['data2_root'];os.environ['TIMELEARNER_CLASSIC_COUNT_NEW_FOIL_PRIMARY_PUBLICATION']=str(C/'publication');thread=threading.Thread(target=monitor,daemon=True);thread.start()
 spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.tests.declared_fixed_primary_acceptance',C/'selected-test.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);suite=unittest.defaultTestLoader.loadTestsFromName(q['test_id'],module);result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite);write('test-results.json',dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped)))
 assert result.testsRun==1 and not result.skipped and result.wasSuccessful(),'exact_primary_restoration_test_failed'
 proof=O/'scratch/classic-ns27-primary-restoration-proof.json';d=json.loads(proof.read_bytes());assert d['all_original_member_bytes_verified']and len(d['evaluations'])==1 and d['evaluations'][0]['trials']==27 and d['new_native_execution']is False;assert _source_snapshot(A,q['actor_commit'])==before;guard();write('terminal.json',dict(execution='completed',validity='valid',proof=file_record(proof),actual_limits=api.limits(h),source_outcome_unchanged=True,source_archive_unchanged=True,observations=27,primary_members=98,disposable_expanded_cache_removed=True,new_Native_calls=0,wall_seconds=time.monotonic()-begun,scientific_verdict=None))
except BaseException as e:write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),monitor_errors=errors,new_Native_calls=0));raise
finally:
 stop.set()
 if thread is not None:thread.join(8)
 log.flush()
