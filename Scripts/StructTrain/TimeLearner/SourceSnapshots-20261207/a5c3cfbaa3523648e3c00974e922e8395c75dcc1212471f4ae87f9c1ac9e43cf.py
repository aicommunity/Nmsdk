from pathlib import Path
import hashlib,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];assert not O.exists()and hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
g=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/');assert g.name==q['unit']+'.service'and(g/'memory.max').read_text().strip()==str(8*1024**3)
os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1');sys.path[:0]=[q['matplotlib_libs'],q['actor']]
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.composite_training_temporal import render

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');native=Path(q['source_native']);audit=Path(q['source_audit']);assert load(audit/'terminal.json')['full_primary_data_audit_passed']and load(audit/'terminal.json')['training_outcome']=='invalid_observation'
lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(C,'read'),(Path(q['actor']),'read'),(Path(q['matplotlib_libs']),'read'),(native,'read'),(audit,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=512*1024**2));O.mkdir();write(O/'reservation.json',lease);write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],unit=q['unit'],control_group=str(g)))
stop=threading.Event();errors=[];begun=time.monotonic();cachelease=None

def guard():
 assert not errors and time.monotonic()-begun<7200 and not(C/'cancel.request').exists()
 assert shutil.disk_usage(B).free>16*1024**3 and _allocated_output_bytes(O)<512*1024**2
 pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 before=_source_snapshot(Path(q['actor']),q['actor_commit']);write(O/'source-before.json',before)
 import unittest
 os.environ.update(TIMELEARNER_TERMINAL_TEMPORAL_NATIVE=str(native),TIMELEARNER_TERMINAL_TEMPORAL_OUTPUT=str(O/'views'))
 suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_terminal_training_temporal_recorded')
 with(O/'unittest.log').open('x',encoding='utf8')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 validation=dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),successful=result.wasSuccessful());write(O/'validation.json',validation)
 assert validation==dict(testsRun=1,failures=0,errors=0,skipped=0,successful=True),'actual_terminal_temporal_validation_failed'
 report=load(O/'views/manifest.json');write(O/'report.json',report);guard();assert report['schema_version']==5 and not report['visual_acceptance_complete']
 data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';cache=data/'cache/timelearner'/q['job_id'];assert not cache.exists()
 volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');cachelease=volume.reserve(q['job_id']+'-cache',[dict(path=str(cache),access='write')],ttl_seconds=600,demands=dict(disk_bytes=512*1024**2));write(O/'cache-reservation.json',cachelease);shutil.copytree(O/'views',cache)
 expected={p.relative_to(O/'views').as_posix():file_record(p)for p in(O/'views').rglob('*')if p.is_file()};prev=None;settling=[]
 for attempt in range(6):
  try:
   actual={n:file_record(cache/n)for n in expected};assert all(actual[n]['size']==r['size']and actual[n]['sha256']==r['sha256']for n,r in expected.items())
   if prev==actual:break
   prev=actual
  except BaseException as e:prev=None;settling.append(dict(attempt=attempt,reason=str(e)))
  time.sleep(2)
 else:raise AssertionError('derived_cache_stable_readback_not_verified')
 write(O/'cache-readback.json',dict(files=actual,two_complete_stable_readbacks=True,settling=settling));assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before;guard();write(O/'source-after.json',before)
 write(O/'terminal.json',dict(execution='completed',groups=q['groups'],source_training_outcome='invalid_observation',source_model_revision='c7f1a1ad1826d7da22651e96b2d259bf85e5d3daaeda912cf123f86f9fd54813',cache=str(cache),html_viewer=str(cache/'index.html'),files=len(actual),cache_bytes=sum(v['size']for v in actual.values()),new_model_calls=0,peak_assignment_changed=False,visual_acceptance_complete=False,scientific_verdict=None));volume.release(cachelease['token'],note='Derived plots fully byte-verified twice against local production-rendered sources.');cachelease=None
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_model_calls=0));raise
finally:
 stop.set();thread.join(15);pool.release(lease['token'],note='Closed PSI2.5 primary audit and plotting; no native model processes started.')
