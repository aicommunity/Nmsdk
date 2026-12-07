"""Run the production one-case coordinator after a repaired, closed shared admission."""
from pathlib import Path
import json,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;request=C/'request.json';q=json.loads(request.read_bytes());b=Path(q['execution_root'])
assert b==Path('/home/user/timelearner-refactor')and q['operation']=='cases'and q['case_subset']==['Classic-Rs-Gen-2000Hz']and q['resource_policy']=='whole_controller_pool_v2'
sys.path.insert(0,q['python_source'])
from Scripts.StructTrain.TimeLearner import contained_process as cp
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.stock_gen_psi_coordinator import run,validate_request
validate_request(q);K=Path(q['controller_directory']).parent
state=cp.inspect(K/'contained');assert state['binding']['initial_main_pid']==__import__('os').getpid()and state['memory_max']==16*1024**3
primary=Reservations.open_existing(b/'resource-reservations.sqlite3');aux=Reservations.open_existing(Path(q['resource_registry']));root=Reservations.open_existing(Path(q['root_volume_registry']))
assert primary.inspect()['available']['slots']==1 and not any(v['state']=='held'for v in aux.inspect()['leases'])
from shutil import disk_usage
assert disk_usage(b).free>=40*1024**3
available=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024;assert available>=31*1024**3
# The primary slot excludes its12GiB model pool. A1GiB bootstrap allowance
# covers this small wrapper until the production coordinator owns its16GiB.
fence=primary.reserve(q['job_id']+'-exclusive-primary',[dict(path=str(b/'genpsi-primary-slot-fence'),access='write')],ttl_seconds=86400,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=0))
extra=root.reserve(q['job_id']+'-controller-files',[dict(path=str(K),access='write')],ttl_seconds=86400,demands=dict(disk_bytes=8*1024**2))
with(K/'wrapper-reservations.json').open('x',encoding='utf8')as f:
 json.dump(dict(primary_fence=fence,controller_files=extra,aux_capacity=aux.capacity,
  release_policy='Typed recovery after this bound unit and all inventoried native/edit units close; controller files additionally require external archive handoff.',
  resource_partition='exclusive primary bootstrap1GiB + aux controller16GiB/native8GiB or edit9GiB; other primary jobs excluded'),f,indent=2);f.write('\n')
try:run(request)
except BaseException as error:
 with(K/'wrapper-failure.json').open('x',encoding='utf8')as f:json.dump(dict(reason=str(error),traceback=traceback.format_exc(),no_native_retry=True,all_reservations_retained=True),f,indent=2)
 raise
