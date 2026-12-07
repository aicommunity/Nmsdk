from pathlib import Path
import sys,os,json,hashlib,subprocess,importlib.util,traceback
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.dont_write_bytecode=True

def write(n,v):
 with(O/n).open('x',encoding='utf8')as f:json.dump(v,f,indent=2)
try:
 raw=(C/'resource_reservations.py').read_bytes();assert hashlib.sha256(raw).hexdigest()==q['production_Git']['sha256']
 spec=importlib.util.spec_from_file_location('verified_idle_capacity_API',C/'resource_reservations.py');new=importlib.util.module_from_spec(spec);spec.loader.exec_module(new)
 sys.path.insert(0,q['actor'])
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations as OldReservations
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 p=B/'readbacks'/q['predecessor'];terminal=json.loads((p/'terminal.json').read_bytes());assert terminal['validity']==q['expected_terminal_validity'] and file_record(p/'terminal.json')==q['source_terminal']and json.loads((p/'final-closure.json').read_bytes())['all_processes_closed']
 state=subprocess.check_output(['systemctl','--user','show','tl-'+q['predecessor']+'.service','-p','MainPID'],text=True);assert state.strip()=='MainPID=0'
 groups=[]
 for row in q['contained_groups']:
  x=inspect(row['path']);assert x['all_processes_closed']and x['binding']==row['binding'];groups.append(x)
 import shutil
 assert shutil.disk_usage(B).free>=q['minimum_free_bytes']
 mem={l.split(':',1)[0]:int(l.split()[1])*1024 for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')}
 assert mem['MemAvailable']>=q['minimum_available_memory'] and len(os.sched_getaffinity(0))>=4
 ledger=new.Reservations.open_existing(B/'resource-reservations.sqlite3');record=ledger.resize_idle_capacity(q['expected_capacity'],q['new_capacity'],reason=q['reason']);legacy=OldReservations.open_existing(B/'resource-reservations.sqlite3');assert legacy.capacity==q['new_capacity'];snapshot=legacy.inspect();assert all(v['state']!='held'for v in snapshot['leases'])
 write('terminal.json',dict(execution='completed',validity='verified_idle_capacity_change',change=record,old_production_actor_reopens_new_policy=True,actual_capacity=legacy.capacity,old_schema2_retained=True,old_controller_closed=state,all_source_groups_closed=True,source_terminal=file_record(p/'terminal.json'),production_Git=q['production_Git'],new_Native_calls=0,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_retry=True));raise
