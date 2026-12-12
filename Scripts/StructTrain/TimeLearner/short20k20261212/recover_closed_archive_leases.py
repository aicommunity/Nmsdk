"""Administrative release of exactly two dead archive-only claims; no DATA."""
import sys,subprocess,json,time
from pathlib import Path
sys.dont_write_bytecode=True
code='''import json,sys,subprocess,time,hashlib,os
from pathlib import Path
B=Path('/home/user/dendr-timelearner2');H=Path('/home/user/timelearner-refactor');S=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work/sdk/short20k-sdk-20261212-a1');J='short20k-historical-source-publication-20261212-a1';O=B/'readbacks'/J;sys.path.insert(0,str(S))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,_owner_status,_identity
q=json.loads((B/'controls'/J/'request.json').read_bytes());assert hashlib.sha256((B/'controls'/J/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'];terminal=json.loads((O/'terminal.json').read_bytes());assert terminal['replica_verified'] and terminal['Native_calls']==0 and terminal['scientific_DATA_decoders']==0
unit='dendr-timelearner2-'+J+'.service'
r=subprocess.run(['systemctl','--user','show',unit,'-p','MainPID','-p','ExecMainPID','-p','ActiveState','-p','InvocationID','-p','ControlGroup'],capture_output=True,text=True,check=True);handle=dict(l.split('=',1) for l in r.stdout.splitlines() if '=' in l);assert handle['MainPID']=='0' and handle['ActiveState']=='failed' and handle['InvocationID']=='b02e61106ee14e47acabe099fdf660b7'
# This exact pinned archive worker performs compression/copy in its Python
# process and starts no subprocesses. No Native group exists under this owner.
assert not list(O.rglob('contained/request.json'));group=Path('/sys/fs/cgroup')/handle['ControlGroup'].lstrip('/') if handle['ControlGroup'] else None
assert group is None or not group.exists() or not (group/'cgroup.procs').read_text().strip()
leases=json.loads((O/'reservations.json').read_bytes());out=[]
for key,name in [('primary','resource-reservations-disk2tb.sqlite3'),('main','resource-reservations.sqlite3')]:
 registry=Reservations.open_existing(H/name);old=leases[key];assert old['job_id']=='dtl2-'+J and old['owner']['pid']==int(handle['ExecMainPID']) and _owner_status(old['owner']) in ('missing','exited','pid_reused')
 assert old['owner']['uid']==os.getuid() and old['owner']['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 with registry._transaction() as db:
  row=db.execute('select * from leases where token=?',(old['token'],)).fetchone();observed=registry._decode(row);assert observed['owner']==old['owner'] and observed['resources']==old['resources'] and observed['job_id']==old['job_id']
  assert _owner_status(old['owner']) in ('missing','exited','pid_reused')
  event=dict(kind='dendr_timelearner2_exact_closed_archive_administrative_release',schema_version=1,token=old['token'],job_id=old['job_id'],old_state=observed['state'],owner=old['owner'],administrator=_identity(),handle=handle,pinned_archive_worker_sha256=q['worker_sha256'],Native_calls=0,scientific_verdict=None,recorded_unix=time.time(),reason='Archive E/Data4 verification finished; release failed on SQLite lock after terminal. Exact owner and all its process scope are closed. No scientific action repeated.')
  db.execute('create table if not exists short20k_closed_archive_admin_recoveries (token text primary key, event text not null)');db.execute('insert into short20k_closed_archive_admin_recoveries values (?,?)',(old['token'],json.dumps(event)))
  if observed['state']=='held':db.execute("update leases set state='released',updated=?,release_note=? where token=? and state='held'",(time.time(),event['reason'],old['token']))
  assert db.execute('select state from leases where token=?',(old['token'],)).fetchone()[0]=='released'
 out.append(event)
p=O/'administrative-resource-closure.json'
with p.open('x') as f:json.dump(dict(leases=out,source_files_changed=0,capacity_changed=False,other_leases_changed=False),f,indent=2)
print(json.dumps(dict(leases=out,source_files_changed=0,capacity_changed=False,other_leases_changed=False)))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],input=code,capture_output=True,text=True,timeout=60,creationflags=0x08000000);assert r.returncode==0,r.stderr;p=Path(__file__).with_name('historical-archive-administrative-closure.json');p.write_bytes((json.dumps(json.loads(r.stdout),indent=2)+'\n').encode());print(r.stdout)
