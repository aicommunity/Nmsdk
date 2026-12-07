from tl_remote_api_20261130 import *
old=T/'Win14-NsGen-cap32-33conditions-independent-reader4-20261130-controls';q=json.loads((old/'request.json').read_bytes());j=q['job_id']+'-r2';D=T/(j+'-controls');assert not D.exists();D.mkdir();w=(old/'worker.py').read_text('utf8');start=w.index('def guard():');end=w.index('thread=threading.Thread',start);replacement=r'''heartbeat_lock=threading.Lock()
def guard():
 if errors:raise RuntimeError('reader_watchdog_previously_failed:'+repr(errors))
 if time.monotonic()-started>=20000:raise RuntimeError('reader_wall_budget')
 if(C/'cancel.request').exists():raise RuntimeError('reader_cancel_requested')
 if shutil.disk_usage(B).free<16*1024**3:raise RuntimeError('reader_disk_floor')
 if _allocated_output_bytes(O)>8*1024**3:raise RuntimeError('reader_output_budget')
 with heartbeat_lock:pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   detail=dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),elapsed=time.monotonic()-started,free_bytes=shutil.disk_usage(B).free);errors.append(detail);write(O/'watchdog-failure.json',detail);import _thread;_thread.interrupt_main();return
''';w=w[:start]+replacement+w[end:];needle="packet=O/'packet';packet.mkdir();shutil.copyfile(resolve(cat['bundle'],arc),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',cat['primary']);restoration=restore_native_bundle(packet/'bundle.json',O/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==cat['members'];write(O/'restoration.json',restoration);R=O/'restored'";assert w.count(needle)==1
reuse=r'''previous=B/'readbacks'/q['previous_reader'];assert load(previous/'failure.json')['no_Native_retry'];owner=load(previous/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat';assert not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X'];R=previous/'restored';bundle_metadata=load(resolve(cat['bundle'],arc));assert bundle_metadata==load(previous/'packet/bundle.json');seen=set()
 for folder,dirs,names in os.walk(R):
  assert all(not(Path(folder)/d).is_symlink()for d in dirs)
  for name in names:
   path=Path(folder)/name;rel=path.relative_to(R).as_posix();assert not path.is_symlink()and rel in bundle_metadata['members'];record=file_record(path);expected=bundle_metadata['members'][rel];assert record['size']==expected['bytes']and record['sha256']==expected['sha256'];seen.add(rel)
 assert seen==set(bundle_metadata['members'])and len(seen)==cat['members'];restoration=dict(kind='timelearner_reused_closed_restoration_fresh_full_byte_verification',archive_members_verified=len(seen),original_bundle=file_record(previous/'packet/bundle.json'),source_restoration=file_record(previous/'restoration.json'),restored_directory=str(R),all_member_bytes_reverified=True,no_Native_calls=True);write(O/'restoration.json',restoration)'''
w=w.replace(needle,reuse);w=w.replace("write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc()","write(O/'failure.json',dict(reason=repr(e),watchdog_errors=errors,traceback=traceback.format_exc()");w=w.replace("(A,'read'),(C,'read'),(arc,'read'),(O,'write')","(A,'read'),(C,'read'),(arc,'read'),(B/'readbacks'/q['previous_reader'],'read'),(O,'write')");w=w.replace('Win14-NsGen-cap32-33conditions-independent-reader4-20261130.json','Win14-NsGen-cap32-33conditions-independent-reader4-20261130-r2.json');ast.parse(w);(D/'worker.py').write_text(w,'utf8');q.update(job_id=j,unit='timelearner-'+j,previous_reader=q['job_id'],previous_failure_preserved=True,previous_failure_cause='watchdog interruption without a retained condition diagnosis; not a demonstrated data or Git mismatch',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('4','/home/user/Nmsdk-experiments',j,D,memory=7*1024**3,wall=21000))
