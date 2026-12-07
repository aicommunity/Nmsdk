from tl_remote_api_20261130 import *
old=T/'M40-published-temporal-report-cache-20261130-controls';q=json.loads((old/'request.json').read_bytes());j=q['job_id']+'-r2';D=T/(j+'-controls');assert not D.exists();D.mkdir();w=(old/'worker.py').read_text('utf8');needle="try:\n first=main.reserve";assert w.count(needle)==1
replacement=r'''try:
 previous=B/'readbacks'/q['wait_for_closed_job'];waiting_since=time.monotonic();(O/'progress.json').write_text(json.dumps(dict(phase='waiting-for-Native-resource-release',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10))
 while True:
  if(C/'cancel.request').exists()or time.monotonic()-waiting_since>7200:raise RuntimeError('cache_resource_wait_stopped')
  if(previous/'terminal.json').is_file()or(previous/'failure.json').is_file():
   owner=load(previous/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat'
   if not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X']:break
  time.sleep(10)
 first=main.reserve'''
w=w.replace(needle,replacement,1);ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q.update(job_id=j,unit='timelearner-'+j,wait_for_closed_job='rs-baseline-short-continuous-rotation2-m40-20261130',previous_attempt=q['job_id'],previous_capacity_rejection_preserved=True,cache_target_unchanged_because_first_attempt_wrote_no_cache=True,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('17',q['base'],j,D,memory=3*1024**3,wall=19000))
