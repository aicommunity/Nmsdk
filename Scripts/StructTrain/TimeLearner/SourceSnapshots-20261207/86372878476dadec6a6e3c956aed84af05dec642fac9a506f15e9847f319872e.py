from tl_remote_api_20261130 import *
old=T/'Elder-retire-verified-Rs-short-pair-working-copies-20261130-controls';q=json.loads((old/'request.json').read_bytes());j=q['job_id']+'-r2';D=T/(j+'-controls');assert not D.exists();D.mkdir();w=(old/'worker.py').read_text('utf8');needle="assert load(wait/'terminal.json')['execution']=='completed';arc=Path(q['archive'])";assert w.count(needle)==1
replacement=r'''assert load(wait/'terminal.json')['execution']=='completed'
while True:
 owner=load(wait/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat'
 if not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X']:break
 if time.monotonic()-begun>4000 or(C/'cancel.request').exists():raise RuntimeError('retirement_owner_close_wait_stopped')
 time.sleep(2)
arc=Path(q['archive'])'''
w=w.replace(needle,replacement,1);ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q.update(job_id=j,unit='timelearner-'+j,wait_for_job='rs-candidate-short-continuous-target-first-elder11-20261130',previous_attempt=q['job_id'],previous_capacity_rejection_preserved=True,require_previous_scientific_controller_closed_before_reserving_sole_slot=True,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('11',q['base'],j,D,memory=1024**3,wall=19000))
