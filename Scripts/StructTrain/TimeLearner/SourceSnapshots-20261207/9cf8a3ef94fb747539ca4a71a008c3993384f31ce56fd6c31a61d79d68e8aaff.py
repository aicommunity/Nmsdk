from tl_data4_ops_20261206 import *
p=json.loads((T/'tl-data4-profile-a3-full-20261206.json').read_bytes())['profile'];rows=p['largest_files'];specs=[('NmsdkRuntime/TimeLearnerAudit-20261016',16746162100),('TLAgent-offload/dynamics-logs-20261024-inh-b',12973896663),('TLAgent-offload/dynamics-logs-20261024-inh-b',10507444753),('TLAgent-20261020/runs/W2_sim_k4_20261024T1831Z',6222978705)]
groups=[]
for root,size in specs:
 paths=[x[0][len(root)+1:]for x in rows if x[1]==size and x[0].startswith(root+'/')]
 assert len(paths)>=2,(root,size,paths);groups.append(dict(root='/media/user/Data/'+root,names=paths))
cfg=dict(groups=groups,output=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/extra-frozen-log-groups-a1')
w=r'''
from pathlib import Path
import sys,json,time,threading,traceback,os,hashlib,itertools
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-ae918ee33d04-20261206';O=Path(cfg['output']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.immutable_data_dedup import share_closed_group
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');results=[];negative=[];os.nice(10)
try:
 for i,g in enumerate(cfg['groups']):
  R=Path(g['root']);deadline=time.monotonic()+21600
  while True:
   try:
    lease=reg.reserve('Data4-extra-frozen-log-group-'+str(i)+'-20261206-a1',[dict(path=str(O),access='write'),dict(path=str(R),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2));break
   except ReservationError as e:
    if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
    time.sleep(10)
  stop=threading.Event()
  def beat():
   while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
  t=threading.Thread(target=beat,daemon=True);t.start()
  try:
   # These are explicit October offload trees, not a mutable runtime.
   paths=[R/n for n in g['names']];identities={};samples={}
   for path in paths:
    st=path.lstat();assert path.is_file()and not path.is_symlink()and st.st_nlink==1
    identities[(st.st_dev,st.st_ino)]=str(path);d=hashlib.sha256()
    with path.open('rb')as f:
     for offset in(0,st.st_size//3,2*st.st_size//3,max(0,st.st_size-1024**2)):
      f.seek(offset);d.update(f.read(1024**2))
    samples.setdefault(d.hexdigest(),[]).append(str(path.relative_to(R)))
   opened=[]
   for proc in Path('/proc').glob('[0-9]*'):
    try:
     if proc.stat().st_uid!=os.getuid():continue
     for fd in(proc/'fd').iterdir():
      try:
       st=fd.stat()
       if(st.st_dev,st.st_ino)in identities:opened.append(dict(pid=proc.name,path=identities[(st.st_dev,st.st_ino)]))
      except(FileNotFoundError,PermissionError,ProcessLookupError):pass
    except(FileNotFoundError,PermissionError,ProcessLookupError):pass
   assert not opened,opened
   evidence=dict(kind='explicit_October_closed_historical_log_tree',source_scope=str(R),source_used_as_current_runtime=False,observed_open_descriptors=opened,sample_hashes_are_candidate_filters_only=True)
   J=R/'_maintenance-dedup-extra-20261206-a1';J.mkdir(exist_ok=True)
   for j,names in enumerate(samples.values()):
    if len(names)<2:negative.append(dict(group=i,reason='different_samples',paths=names));continue
    try:z=share_closed_group(R,names,reg,lease['token'],J/(str(i)+'-'+str(j)+'.jsonl'),closure_evidence=evidence);results.append(z)
    except ValueError as e:
     if str(e)!='dedup_bytes_differ':raise
     negative.append(dict(group=i,reason=str(e),paths=names,copies_removed=0))
  finally:stop.set();t.join(15);reg.release(lease['token'],note='Additional frozen log group exact verification completed; every original name retained')
 write_json_record(O/'result.json',dict(groups_completed=results,nonidentical_groups=negative,allocated_bytes_reclaimed=sum(x['allocated_bytes_reclaimed']for x in results),all_original_names_preserved=True,source_content_bytes_unchanged=True),output_root=O);print(json.dumps(dict(completed=True,groups=len(results),bytes_reclaimed=sum(x['allocated_bytes_reclaimed']for x in results))),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),completed_groups=results,negative=negative),output_root=O);raise
'''
x=launch(17,BASE[17]+'/operators/data4-storage-ae918ee33d04-20261206',cfg['output'],'cfg='+repr(cfg)+'\n'+w,'Data4-additional-frozen-log-dedup',memory=512*1024**2,wall=24000);save('tl-data4-extra-frozen-log-groups-launch-20261206.json',x);print(json.dumps(x))
