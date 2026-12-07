from tl_remote_api_20261130 import *
old=T/'rs-candidate-short-continuous-target-first-elder11-20261130-controls';q=json.loads((old/'request.json').read_bytes());j='rs-candidate-short-continuous-rotation2-elder11-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();w=(old/'worker.py').read_text('utf8');assert w.count('rotation=0')==1 and w.count("design['target_position']==0")==1;w=w.replace('rotation=0','rotation=2',1).replace("design['target_position']==0","design['target_position']==6",1).replace('timelearner_Classic_Rs_short_stream_target_first','timelearner_Classic_Rs_short_stream_rotation2',1);marker="assert file_record(C/'worker.py')['sha256']==q['worker_sha256']";assert w.count(marker)==1
wait=r'''waiting=B/'readbacks'/q['awaited_job'];waiting_since=time.monotonic();(C/'progress.json').write_text(json.dumps(dict(phase='waiting-for-previous-rotation',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))+chr(10))
while True:
 if(waiting/'failure.json').exists():raise RuntimeError('previous_rotation_failed_no_automatic_Train_or_retry')
 if(C/'cancel.request').exists()or time.monotonic()-waiting_since>7200:raise RuntimeError('rotation_wait_stopped')
 if(waiting/'terminal.json').is_file():
  assert load(waiting/'terminal.json')['execution']=='completed';owner=load(waiting/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat'
  if(not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X'])and inspect(B/'readbacks'/(q['awaited_job']+'-native')/'process/contained')['all_processes_closed']:break
 time.sleep(10)
'''
w=w.replace(marker,wait+marker,1);ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q.update(job_id=j,unit='timelearner-'+j,awaited_job=q['job_id'],paired_completed_stream_job=q['job_id'],only_scientific_factor='presentation_rotation_including_which_trial_has_final_quiet_tail',predecessor_duplicate_retirement_job='Elder-retire-verified-Rs-short-pair-working-copies-20261130',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('11',q['base'],j,D,memory=3*1024**3,wall=30000))
