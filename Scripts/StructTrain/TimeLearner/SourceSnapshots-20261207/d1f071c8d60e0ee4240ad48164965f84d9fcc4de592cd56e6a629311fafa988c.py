from pathlib import Path
import os,sys,json,hashlib,ast,importlib.util
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');hidden=importlib.util.module_from_spec(spec);spec.loader.exec_module(hidden)
j='win8-link-complete-88-and-con24-caches-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
w=r'''from pathlib import Path
import os,sys,json,hashlib,ctypes,msvcrt,shutil,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,V=map(Path,[q[k]for k in ['base','actor','data']]);M=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.report_cache import publish,collect
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):return write_json_record(p,v,output_root=C if p.is_relative_to(C)else M)['file']
host_lock=None
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256'] and not M.exists();api,k=_kernel();gate=B/'controls'/q['gate'];assert load(gate/'terminal.json')['testsRun']==20 and load(gate/'terminal.json')['skipped']==0 and not live(api,k,load(gate/'owner.json'));previous=B/'controls'/q['publisher'];assert load(previous/'gallery-terminal.json')['execution']=='completed'and not live(api,k,load(previous/'owner.json'));assert load(V/'data.root.json')['storage_id']==q['data_storage_id']and shutil.disk_usage(B).free>=32*1024**3+64*1024**2 and shutil.disk_usage(V).free>=32*1024**3+3*1024**3
 whole=api.create_job(None,'Local\\TimeLearner-report-link-complete-cache');api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8|0x2000;limits.basic.processes=64;limits.job_memory=2*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));write(C/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));host_lock=(B/'locks/worker.lock').open('a+b');host_lock.seek(0);msvcrt.locking(host_lock.fileno(),msvcrt.LK_NBLCK,1);M.mkdir(parents=True);before=_source_snapshot(A,q['actor_commit']);rows=[]
 for item in q['reports']:
  source=Path(item['source']);old=V/'cache/timelearner'/item['old_cache'];descriptor=old/'cache.json';r=file_record(descriptor);assert r['sha256']==item['old_cache_sha256'];body=load(descriptor);original=list(body['cache_inventory']);indexes=item['indexes'];entries=[item['source_prefix']+name for name in original]
  for name,expected in body['cache_inventory'].items():
   actual=file_record(source/(item['source_prefix']+name));assert actual['size']==expected['bytes']and actual['sha256']==expected['sha256']
  try:collect(old,original,item['old_indexes'])
  except (FileNotFoundError,EvidenceError)as e:negative=dict(old_cache_descriptor=r,reason=repr(e),missing_or_outside_root_source_link_detected=True)
  else:raise RuntimeError('Expected observed old source-link defect was not reproduced; inspect changed old cache before proceeding')
  dest=V/'cache/timelearner'/item['new_cache'];result=publish(source,dest,V,entries=entries,indexes=indexes,maximum_bytes=item['maximum_bytes']);new=load(dest/'cache.json');obs=[name for name in new['files']if name.startswith('prepared/primary/')];assert len(obs)==item['observations']and new['all_local_file_links_resolve'];rows.append(dict(report=item['name'],old_cache_failure=negative,new_cache=result,files=len(new['files']),source_observations_included=len(obs),expanded_bytes=new['expanded_bytes'],indexes=new['indexes'],full_destination_read_passes=new['full_destination_read_passes'],figures_recomputed=False,Native_calls=0,visual_QA_complete=False));write(M/(item['name']+'-result.json'),rows[-1])
 assert _source_snapshot(A,q['actor_commit'])==before and shutil.disk_usage(B).free>=32*1024**3;write(C/'terminal.json',dict(execution='completed',reports=rows,source_namespace_unchanged=True,Native_calls=0,old_caches_preserved=True))
except BaseException as e:write(C/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),Native_calls=0,source_reports_preserved=True));raise
finally:
 if host_lock:
  try:host_lock.seek(0);msvcrt.locking(host_lock.fileno(),msvcrt.LK_UNLCK,1)
  finally:host_lock.close()
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(job_id=j,base='D:/Projects/TimeLearnerWorker',actor='D:/Projects/TimeLearnerWorker/source-report-cache-timing-4188fa7749db-20261201',actor_commit='4188fa7749dbce937ebaa18597cb5c1df4e27d3e',data='//10.245.1.15/E/Nmsdk-StructTrainExpData',data_storage_id='53aa6baa-14da-4688-b16c-7bbd52b8dae3',gate='win8-report-cache-and-target-timing-gate-20261201',publisher='classic-rs-con-actual-primary-win8-20261201',reports=[dict(name='classic-rs-88',source='D:/Projects/TimeLearnerWorker/readbacks/win8-ClassicRs-88-independent-reader-and-temporal-20261201-r3',old_cache='win8-ClassicRs-88-independent-reader-and-temporal-20261201-r3',old_cache_sha256='aeb67155263e71c74d15ceac650fa9868faf8e52b103ea2dcb1b123d86baf576',old_indexes=['index.html','figures/index.html'],source_prefix='',indexes=['index.html','figures/index.html'],new_cache='ClassicRs-88-link-complete-20261201',maximum_bytes=2*1024**3,observations=88),dict(name='classic-rs-con24',source='D:/Projects/TimeLearnerWorker/jobs/classic-rs-con-actual-primary-win8-20261201',old_cache='classic-rs-con-actual-primary-win8-20261201',old_cache_sha256='1eefee905ec97184679f457f051983d8052cdf63ecdd4cc46d4e4d1a7a8bb496',old_indexes=['index.html'],source_prefix='figures/',indexes=['figures/index.html'],new_cache='ClassicRs-COn-24-link-complete-20261201',maximum_bytes=512*1024**2,observations=24)],worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(json.dumps(hidden.hidden_dispatch('8',q['base'],j,D,q['actor'],'C:/Python313/python.exe'),indent=2))
