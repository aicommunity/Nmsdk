from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
previous=json.loads((T/'tl-Worker4-Ns32-independent-reader-dispatch-20261202.json').read_bytes())
job='Jump12-ClassicRs-balanced-long16-independent-reader-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
old=T/(previous['request']['job_id']+'-controls');(D/'reader-module.py').write_bytes((old/'reader-module.py').read_bytes())
B='/home/user/Nmsdk-experiments';q=previous['request'];q.update(job_id=job,unit='timelearner-'+job,
    actor=B+'/operators/split-output-archive-55405cc0632a-20261202',actor_commit='55405cc0632a9158b67646716aba51eafe2717a5',
    catalogue=dict(kind='nmsdk_structtrain_external_object',schema_version=1,archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',
        object='objects/sha256/20/20db2686731420d288d250a4f9edb251e7b940f250ce8d61f269139a458fd62f',sha256='20db2686731420d288d250a4f9edb251e7b940f250ce8d61f269139a458fd62f',bytes=177377),
    catalogue_relative_path='experiments/2026-12-02/M40-ClassicRs-balanced-long16-primary-Data2-20261202-r3.json',
    expected_case_ids=[f'{p}-{i}'for p in ('preserve','reset')for i in range(8)],
    predecessor_unit='timelearner-Jump12-physical-before-history-native18-20261202-r5',
    predecessor_invocation_id='dbfcc4c81a864b35bda2d0508bf482be',maximum_wait_seconds=12000)
q['reader_module']['path']=B+'/requests/'+job+'/reader-module.py'
worker="""from pathlib import Path
import importlib.util,json,sys,os,time,subprocess,hashlib
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);sys.path.insert(0,q['actor'])
if len(sys.argv)>1 and sys.argv[1]=='_read':
 import Scripts.StructTrain.TimeLearner
 spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.closed_catalogue_reader_run',C/'reader-module.py')
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.run(C/'request.json')
else:
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 def require(v,r):
  if not v:raise ValueError(r)
 require(hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'],'queued_reader_worker_changed')
 P=B/'readbacks'/(q['job_id']+'-wait');require(not P.exists(),'queued_reader_fresh_wait');P.mkdir()
 def write(n,v):
  with(P/n).open('x',encoding='utf8')as f:json.dump(v,f,indent=2)
 write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit'],executable=str(Path(sys.executable).resolve(strict=True))))
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');start=time.monotonic()
 write('declaration.json',dict(execution='waiting',predecessor=q['predecessor_unit'],new_Native_calls=0))
 while True:
  require(time.monotonic()-start<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'queued_reader_wait_or_cancel')
  state=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show',q['predecessor_unit'],'-p','MainPID','-p','InvocationID'],text=True).splitlines())
  require(state['InvocationID']in('',q['predecessor_invocation_id']),'queued_reader_predecessor_unit_reused')
  limits=pool.inspect()
  require(q['maximum_output_bytes']<=limits['capacity']['disk_bytes']and q['memory_bytes']<=limits['capacity']['memory_bytes'],'queued_reader_unrepresentable_capacity')
  mem={k:int(v.split()[0])*1024 for k,v in [l.split(':',1)for l in Path('/proc/meminfo').read_text().splitlines()]}
  require(mem['MemAvailable']>=q['memory_bytes']+3*1024**3,'queued_reader_host_headroom')
  if state['MainPID']=='0'and limits['reserved']['slots']==0:break
  time.sleep(5)
 write('terminal.json',dict(execution='completed',predecessor_closed=True,Main_slot_free_before_next_phase=True,new_Native_calls=0))
 os.execv(sys.executable,[sys.executable,'-B',str(C/'worker.py'),'_read'])
"""
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('12',B,job,D,memory=q['memory_bytes'],wall=33600,transport_timeout=55,cpu_quota_percent=100)
(T/'tl-Jump12-ClassicRs-long16-reader-dispatch-20261202.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=launch,new_Native_calls=0)))
