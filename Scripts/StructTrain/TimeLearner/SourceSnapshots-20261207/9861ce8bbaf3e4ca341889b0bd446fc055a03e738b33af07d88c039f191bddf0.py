from pathlib import Path
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
original=ast.parse((T/'tl-dispatch-M40-BranchNs32-cache-publication-20261203.py').read_text('utf8'))
assignment=next(n for n in original.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='worker'for t in n.targets))
worker=ast.literal_eval(assignment.value)
changes=[("terminal['observations']==256 and terminal['output']==str(cache)","terminal['observations']==q['expected_observations'] and terminal['cache']==str(cache)"),
 ("('restored/prepared','restored/reader','soma','lt_potential')","('prepared','soma-figures','LT-figures')"),
 ("indexes=['soma/index.html','lt_potential/index.html']","indexes=['soma-figures/index.html','LT-figures/index.html']"),
 ("source_figure_count={r['channel']:r['figures']for r in terminal['manifests']}","source_figure_count={'soma':terminal['soma_figures'],'lt_potential':terminal['LT_figures']},independent_reader_object=reader_ref,renderer_terminal_object=terminal_ref")]
for before,after in changes:
 assert worker.count(before)==1,before
 worker=worker.replace(before,after)
before=" receipt=publish(cache,destination,data,entries=entries,indexes=indexes,maximum_bytes=q['maximum_bytes'])"
after="""  require(file_record(S/'owner.json')==q['source_owner'] and file_record(S/'terminal.json')==q['source_terminal'],'gallery_publish_source_identity_changed')
  owner=json.loads((S/'owner.json').read_bytes());require(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==owner['boot_id'],'gallery_publish_source_boot_changed')
  require(not Path('/proc/'+str(owner['pid'])).exists(),'gallery_publish_source_PID_still_exists')
  require(not Path('/sys/fs/cgroup'+q['source_control_group']).exists(),'gallery_publish_source_cgroup_not_removed')
  write(O/'source-administrative-closeout.json',dict(method='closed_unmanaged_user_unit_with_completed_renderer',source_owner=q['source_owner'],source_terminal=q['source_terminal'],PID_absent=True,cgroup_absent=True,managed_unit_recovery_claimed=False,new_Native_calls=0))
  import threading
  stopped=threading.Event();heartbeat_errors=[]
  def heartbeat():
   while not stopped.wait(20):
    try:pool.heartbeat(lease['token'],ttl_seconds=1200);volume.heartbeat(vl['token'],ttl_seconds=1200)
    except BaseException as e:heartbeat_errors.append(repr(e));return
  thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
  try:receipt=publish(cache,destination,data,entries=entries,indexes=indexes,maximum_bytes=q['maximum_bytes'])
  finally:stopped.set();thread.join(25)
  require(not thread.is_alive() and not heartbeat_errors,'gallery_publish_reservation_heartbeat_failed')
  reader_ref=store_data2(S/'independent-reader.json',data);terminal_ref=store_data2(S/'terminal.json',data)
  require(file_record(S/'terminal.json')==q['source_terminal'],'gallery_publish_source_terminal_changed_after')"""
after='\n'.join(line[1:]for line in after.splitlines())
assert worker.count(before)==1;worker=worker.replace(before,after);ast.parse(worker)
source=json.loads((T/'tl-M40-ClassicNs16-reader-current-20261203.json').read_bytes())
assert not source['source_cgroup_exists']and not source['source_pid_exists']and source['terminal.json']['observations']==128
job='m40-classicns-short16-cache-publication-20261203';D=T/(job+'-controls');assert not D.exists();D.mkdir();B='/media/user/Data/TimeLearnerRefactor';source_job='m40-classicns-short16-reader-gallery-20261203'
q=dict(kind='timelearner_closed_gallery_publication',schema_version=1,base=B,job_id=job,unit='timelearner-'+job,actor=B+'/operators/split-output-archive-55405cc0632a-20261202-r2',actor_commit='55405cc0632a9158b67646716aba51eafe2717a5',source_job=source_job,source_invocation_id='8a934044b8604488b4a6787e3ff452c3',source_owner=source['file_records']['owner.json'],source_terminal=source['file_records']['terminal.json'],source_control_group='/user.slice/user-1000.slice/user@1000.service/app.slice/timelearner-'+source_job+'.service',source_cache=source['terminal.json']['cache'],expected_observations=128,destination='/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/ClassicNs-balanced-short16-SomaLT-20261203',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',maximum_bytes=4*1024**3,memory_bytes=4*1024**3,maximum_wait_seconds=1800,new_Native_calls=0)
(D/'worker.py').write_text(worker,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
root_record=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner/ClassicNsShort16ReaderGallery-20261203.json');doc=json.loads(root_record.read_bytes());doc['cache_publication']=dict(state='declared_not_started',request=q);root_record.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n','utf8');r=control_dispatch('17',B,job,D,memory=q['memory_bytes'],wall=3600,transport_timeout=55,cpu_quota_percent=100)
doc['cache_publication'].update(state='dispatched',dispatch=r);root_record.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n','utf8');(T/'tl-ClassicNs-short16-cache-publication-20261203-dispatch.json').write_text(json.dumps(dict(request=q,launch=r),indent=2)+'\n','utf8');print(json.dumps(r))
