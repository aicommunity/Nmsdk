from pathlib import Path
import sys,json,os,subprocess,time
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,_owner_status
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']
main=Reservations.open_existing(B/'resource-reservations.sqlite3');own=main.reserve(q['job_id'],[dict(path=str(C),access='read'),dict(path=str(O),access='write')],ttl_seconds=600,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=1024**2))
try:
 old=q['closed_job'];oldC=B/'requests'/old;oldO=B/'readbacks'/old;oldq=json.loads((oldC/'request.json').read_bytes());W=Path(oldq['primary_output']);failure=json.loads((oldO/'failure.json').read_bytes())
 assert failure['reason']=="EvidenceError('collector_file_changed_during_read')" and 'native_gate_inputs.verify_inputs' in failure['traceback']
 assert not(W/'baseline/process').exists()and not list(W.rglob('request.json'))and not list((W/'baseline/native').iterdir())
 show=subprocess.run(['systemctl','--user','show','tl-'+old+'.service','-p','LoadState','-p','MainPID','-p','ActiveState','-p','SubState','-p','ControlGroup','-p','KillMode','-p','ExecMainStatus'],text=True,capture_output=True,check=True).stdout;state=dict(x.split('=',1)for x in show.splitlines())
 assert state['MainPID']=='0'and state['ActiveState']=='failed'and state['ControlGroup']==''and state['KillMode']=='control-group'and state['ExecMainStatus']=='1'
 assert not Path('/proc/1750797').exists()and not list(Path('/sys/fs/cgroup/user.slice/user-1000.slice').rglob('tl-'+old+'.service'))
 events=[]
 for name,token in q['leases'].items():
  pool=Reservations.open_existing(B/name)
  with pool._transaction()as con:
   row=con.execute('SELECT * FROM leases WHERE token=?',(token,)).fetchone();lease=pool._decode(row);assert lease['state']=='held'and lease['job_id']==old and lease['owner']['pid']==1750797 and lease['owner']['start_ticks']=='704224787' and _owner_status(lease['owner'])=='missing'
   event=dict(kind='explicit_administrative_pre_native_recovery',schema_version=1,token=token,job_id=old,original_owner=lease['owner'],unit=state,no_native_submission=True,no_process_directory=True,no_contained_intent=True,no_native_output=True,source_failure=file_record(oldO/'failure.json'),scientific_verdict=None,successful_execution_attested=False,recorded_unix=time.time(),note='Explicit administrative recovery of exactly two dead prelaunch leases. No production recovery acceptance is claimed.')
   con.execute('CREATE TABLE IF NOT EXISTS administrative_prelaunch_recoveries(token TEXT PRIMARY KEY, event TEXT NOT NULL)');con.execute('INSERT INTO administrative_prelaunch_recoveries VALUES(?,?)',(token,json.dumps(event,sort_keys=True)));assert con.execute("UPDATE leases SET state='released',updated=?,release_note=? WHERE token=? AND state='held'",(time.time(),event['note'],token)).rowcount==1;events.append(event)
 write_json_record(O/'terminal.json',dict(execution='completed',recoveries=events,new_Native_calls=0,new_Train=False,old_failure_preserved=True,general_automatic_recovery_claimed=False),output_root=O)
finally:main.release(own['token'],note='Administrative prelaunch recovery completed; no Native ran.')
